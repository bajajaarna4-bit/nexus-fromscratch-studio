"""Tool discovery, permission inspection, and sandboxed test execution endpoints."""

from __future__ import annotations
from typing import Annotated, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.app.api.deps import CurrentUser, get_current_user, require_role
from backend.app.core.security import UserRole
from backend.app.tools.base import ToolExecutionResult, ToolPermissionScope
from backend.app.tools.registry import default_tool_registry

router = APIRouter(prefix="/tools", tags=["Tool Registry & Sandboxing"])


class ToolExecuteTestRequest(BaseModel):
    arguments: dict[str, Any]


@router.get("/")
async def list_tools(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> list[dict[str, Any]]:
    """List all registered tools, schemas, and sandbox permission scopes."""
    tools = default_tool_registry.list_tools()
    return [
        {
            "name": t.name,
            "description": t.description,
            "parameters_schema": t.parameters_schema,
            "scope": t.scope.value,
            "is_sandboxed": t.is_sandboxed,
            "timeout_seconds": t.timeout_seconds,
            "fallback_tool": default_tool_registry.get_fallback_tool_name(t.name),
        }
        for t in tools
    ]


@router.post("/{tool_name}/execute", response_model=dict[str, Any])
async def execute_tool_test(
    tool_name: str,
    payload: ToolExecuteTestRequest,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Test tool directly in the secure sandbox with timing and safety cages."""
    tool = default_tool_registry.get_tool(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found.")

    res: ToolExecutionResult = await tool.run(call_id=f"test_{tool_name}", arguments=payload.arguments)
    return {
        "tool_name": res.tool_name,
        "success": res.success,
        "output": res.output,
        "error_message": res.error_message,
        "latency_ms": res.latency_ms,
        "sanitized_preview": res.get_sanitized_observation(),
    }
