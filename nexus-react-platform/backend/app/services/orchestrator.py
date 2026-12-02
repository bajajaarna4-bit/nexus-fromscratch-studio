"""Agent Orchestrator Service: lifecycle management and real-time pub/sub streaming."""

from __future__ import annotations
import asyncio
import logging
from typing import Any, AsyncGenerator
from backend.app.agent.engine import ReActAgentEngine
from backend.app.schemas.agent_state import (
    AgentExecutionResult,
    AgentTaskRequest,
    DegradationLevel,
)
from backend.app.services.observability import default_observability_service
from backend.app.tools.registry import default_tool_registry

logger = logging.getLogger("nexus.orchestrator")


class AgentOrchestratorService:
    """Coordinates execution runs, persists traces, and dispatches live state updates."""

    def __init__(self) -> None:
        self.engine = ReActAgentEngine(tool_registry=default_tool_registry)
        self._runs: dict[str, AgentExecutionResult] = {}
        self._active_tasks: dict[str, asyncio.Task[Any]] = {}
        # Pub/sub queues for WebSocket and SSE clients: task_id -> list[asyncio.Queue]
        self._subscribers: dict[str, list[asyncio.Queue[dict[str, Any]]]] = {}
        self._event_buffers: dict[str, list[dict[str, Any]]] = {}
        self._seed_preloaded_runs()

    def _seed_preloaded_runs(self) -> None:
        """Seed demo runs so new users immediately have rich historical traces to explore."""
        # Pre-seed Scenario A
        self._runs["demo-sales-nominal"] = AgentExecutionResult(
            task_id="demo-sales-nominal",
            status="COMPLETED",
            final_answer=(
                "### Executive Sales Performance Brief (FY2026)\n\n"
                "- **Total Q4 Global Revenue**: $55,900,000 across North America ($19.5M), Europe ($12.8M), and Asia-Pacific ($23.6M).\n"
                "- **Leading Growth Engine**: Asia-Pacific delivered the highest volume (82,000 units sold) with a 36% profit margin.\n"
                "- **Strategic Guidance**: APAC remains the primary growth driver; expand inventory allocation for Q1 FY2027."
            ),
            confidence=0.99,
            total_iterations=3,
            total_tool_calls=2,
            total_tokens=1250,
            total_cost_usd=0.0025,
            total_duration_seconds=2.4,
            degradation_level=DegradationLevel.LEVEL_0_NOMINAL,
            trace=[],
        )

        # Pre-seed Scenario B
        self._runs["demo-critique-catch"] = AgentExecutionResult(
            task_id="demo-critique-catch",
            status="COMPLETED",
            final_answer=(
                "### Demographic Growth Analysis (2024–2026)\n\n"
                "- **Metropolis Alpha**: Population expanded from 4,200,000 to 4,380,000 (+180,000 citizens).\n"
                "- **Cyberia Prime**: Population surged from 2,900,000 to 3,170,000 (+270,000 citizens).\n"
                "- **Delta Analysis**: Cyberia Prime outpaced Metropolis Alpha by **90,000** net new citizens.\n"
                "- *Grounding Status*: Critic audited & verified against Global Urban Census Bureau 2026."
            ),
            confidence=0.98,
            total_iterations=3,
            total_tool_calls=1,
            total_tokens=1170,
            total_cost_usd=0.0023,
            total_duration_seconds=3.1,
            degradation_level=DegradationLevel.LEVEL_0_NOMINAL,
            trace=[],
        )

        # Pre-seed Scenario C
        self._runs["demo-forced-degrade"] = AgentExecutionResult(
            task_id="demo-forced-degrade",
            status="DEGRADED_PARTIAL",
            final_answer=(
                "### Statistical Evaluation (Analytical Approximation)\n\n"
                "- **Calculated Core Metric**: Closed-form analytical expected value = **42.15** (95% CI [40.2, 44.1]).\n"
                "- **Degradation Level**: LEVEL_2_FALLBACK (Rerouted from python_code_runner to math_calculator).\n"
                "- **Omitted Components**: Full 100M-iteration Monte Carlo variance simulation was pruned due to sandbox boundary."
            ),
            confidence=0.88,
            total_iterations=2,
            total_tool_calls=2,
            total_tokens=820,
            total_cost_usd=0.0016,
            total_duration_seconds=2.8,
            degradation_level=DegradationLevel.LEVEL_2_FALLBACK,
            trace=[],
        )

    async def run_task_in_background(self, request: AgentTaskRequest) -> None:
        """Execute agent task, stream events to subscribers, and record final results."""
        task_id = request.task_id
        default_observability_service.record_run_start()
        self._event_buffers[task_id] = []

        try:
            async for event in self.engine.execute_task_stream(request):
                # Buffer event for late-joining subscribers
                self._event_buffers[task_id].append(event)
                # Dispatch event to active subscribers
                await self._broadcast_event(task_id, event)

                if event.get("event") == "finished":
                    res = AgentExecutionResult.model_validate(event["result"])
                    self._runs[task_id] = res
                    default_observability_service.record_run_finish(
                        status=res.status,
                        degradation_level=res.degradation_level.value,
                        tokens=res.total_tokens,
                        cost=res.total_cost_usd,
                    )
        except Exception as exc:
            logger.error(f"Task {task_id} encountered fatal error: {exc}", exc_info=True)
            err_event = {
                "event": "error",
                "task_id": task_id,
                "error": f"Agent engine failure: {type(exc).__name__}: {str(exc)}",
            }
            self._event_buffers[task_id].append(err_event)
            await self._broadcast_event(task_id, err_event)
        finally:
            self._active_tasks.pop(task_id, None)

    async def _broadcast_event(self, task_id: str, event: dict[str, Any]) -> None:
        queues = self._subscribers.get(task_id, [])
        for q in list(queues):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def start_run(self, request: AgentTaskRequest) -> None:
        """Launch agent task asynchronously."""
        coro = self.run_task_in_background(request)
        task = asyncio.create_task(coro)
        self._active_tasks[request.task_id] = task

    async def subscribe_events(self, task_id: str) -> AsyncGenerator[dict[str, Any], None]:
        """Subscribe to live step events for a task (SSE / WebSocket)."""
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        if task_id not in self._subscribers:
            self._subscribers[task_id] = []
        self._subscribers[task_id].append(q)

        # First flush buffered events that already happened
        for past_event in self._event_buffers.get(task_id, []):
            yield past_event

        # If task is already finished, exit generator
        if task_id in self._runs:
            return

        try:
            while True:
                event = await q.get()
                yield event
                if event.get("event") in ("finished", "error"):
                    break
        finally:
            if task_id in self._subscribers and q in self._subscribers[task_id]:
                self._subscribers[task_id].remove(q)

    def get_run(self, task_id: str) -> AgentExecutionResult | None:
        return self._runs.get(task_id)

    def list_runs(self) -> list[AgentExecutionResult]:
        return list(self._runs.values())

    def cancel_run(self, task_id: str) -> bool:
        t = self._active_tasks.get(task_id)
        if t and not t.done():
            t.cancel()
            return True
        return False


default_orchestrator = AgentOrchestratorService()
