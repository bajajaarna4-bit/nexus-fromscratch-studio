"""Agent state machine control, WebSocket streaming, and trace replay endpoints."""

from __future__ import annotations
import json
from typing import Annotated, Any
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from backend.app.api.deps import CurrentUser, get_current_user
from backend.app.schemas.agent_state import (
    AgentExecutionResult,
    AgentTaskRequest,
)
from backend.app.services.orchestrator import default_orchestrator

router = APIRouter(prefix="/agent", tags=["Agent Orchestrator"])


@router.post("/run", response_model=dict[str, Any])
async def trigger_agent_run(
    request: AgentTaskRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Launch an autonomous agent run. Streams live progress over WebSockets/SSE."""
    default_orchestrator.start_run(request)
    return {
        "task_id": request.task_id,
        "status": "RUNNING",
        "websocket_stream_url": f"/api/v1/agent/stream/{request.task_id}",
        "sse_stream_url": f"/api/v1/agent/sse/{request.task_id}",
    }


@router.get("/runs", response_model=list[dict[str, Any]])
async def list_runs(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> list[dict[str, Any]]:
    """List all previous and active execution runs."""
    runs = default_orchestrator.list_runs()
    return [
        {
            "task_id": r.task_id,
            "status": r.status,
            "final_answer": r.final_answer[:160] + ("..." if len(r.final_answer) > 160 else ""),
            "confidence": r.confidence,
            "iterations": r.total_iterations,
            "tool_calls": r.total_tool_calls,
            "tokens": r.total_tokens,
            "cost_usd": r.total_cost_usd,
            "duration_seconds": r.total_duration_seconds,
            "degradation_level": r.degradation_level.value,
        }
        for r in runs
    ]


@router.get("/runs/{task_id}", response_model=AgentExecutionResult)
async def get_run_details(
    task_id: str,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> AgentExecutionResult:
    """Retrieve full step-by-step trace and reflection breakdown for replay."""
    run = default_orchestrator.get_run(task_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{task_id}' not found.")
    return run


@router.post("/cancel/{task_id}")
async def cancel_run(
    task_id: str,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Cancel a running task immediately."""
    cancelled = default_orchestrator.cancel_run(task_id)
    return {"task_id": task_id, "cancelled": cancelled}


@router.get("/sse/{task_id}")
async def sse_agent_stream(
    task_id: str,
    goal: str | None = None,
    force_bad_first_step: bool = False,
    force_degrade: bool = False,
) -> StreamingResponse:
    """Server-Sent Events (SSE) live stream of Observe->Think->Act->Reflect states."""
    async def event_generator():
        # If task is not in memory (e.g., stateless serverless instance) and goal is provided,
        # stream directly from the ReAct engine in this invocation.
        if (
            goal
            and task_id not in default_orchestrator._runs
            and task_id not in default_orchestrator._event_buffers
        ):
            req = AgentTaskRequest(
                task_id=task_id,
                goal=goal,
                context={
                    "force_bad_first_step": force_bad_first_step,
                    "force_degrade": force_degrade,
                },
            )
            async for event in default_orchestrator.engine.execute_task_stream(req):
                yield f"data: {json.dumps(event)}\n\n"
            return

        async for event in default_orchestrator.subscribe_events(task_id):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.websocket("/stream/{task_id}")
async def websocket_agent_stream(websocket: WebSocket, task_id: str) -> None:
    """Real-time 60fps WebSocket feed of agent state transitions and telemetry."""
    await websocket.accept()
    try:
        async for event in default_orchestrator.subscribe_events(task_id):
            await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
