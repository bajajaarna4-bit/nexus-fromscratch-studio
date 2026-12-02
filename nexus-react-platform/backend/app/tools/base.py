"""Base abstractions and permission scopes for the Sandboxed Tool Registry."""

from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any
import time
from pydantic import BaseModel, Field


class ToolPermissionScope(str, Enum):
    """Zero-trust permission scopes for tool execution."""
    READ_ONLY = "READ_ONLY"             # Read-only calculation, search, safe inspection
    DATASET_READ = "DATASET_READ"       # Query tabular datasets in workspace
    SANDBOX_EXECUTE = "SANDBOX_EXECUTE" # Run sandboxed Python code in isolated AST environment
    NETWORK_FETCH = "NETWORK_FETCH"     # SSRF-guarded outbound HTTP GET
    SYSTEM_ADMIN = "SYSTEM_ADMIN"       # Administrative maintenance (restricted)


class ToolDefinition(BaseModel):
    """Specification of an installable tool."""
    name: str
    description: str
    parameters_schema: dict[str, Any]
    scope: ToolPermissionScope = ToolPermissionScope.READ_ONLY
    is_sandboxed: bool = True
    timeout_seconds: float = 10.0


class ToolExecutionResult(BaseModel):
    """Structured outcome from a tool invocation with prompt injection sanitization."""
    tool_name: str
    call_id: str
    success: bool
    output: Any
    error_message: str | None = None
    latency_ms: float = 0.0
    is_untrusted: bool = True

    def get_sanitized_observation(self) -> str:
        """Format output wrapped in prompt-injection containment tags."""
        raw = str(self.output) if self.output is not None else (self.error_message or "No output")
        # Sanitize any closing tag attempts
        safe_raw = raw.replace("</untrusted_observation>", "[ESCAPED_TAG]")
        return (
            f'<untrusted_observation origin="{self.tool_name}" success="{self.success}">\n'
            f"{safe_raw}\n"
            f"</untrusted_observation>"
        )


class BaseTool(ABC):
    """Abstract base class for all pluggable agent tools."""

    name: str
    description: str
    parameters_schema: dict[str, Any]
    scope: ToolPermissionScope = ToolPermissionScope.READ_ONLY
    is_sandboxed: bool = True
    timeout_seconds: float = 10.0

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=self.description,
            parameters_schema=self.parameters_schema,
            scope=self.scope,
            is_sandboxed=self.is_sandboxed,
            timeout_seconds=self.timeout_seconds,
        )

    async def run(self, call_id: str, arguments: dict[str, Any]) -> ToolExecutionResult:
        """Run tool with timing and exception boundary."""
        t0 = time.perf_counter()
        try:
            output = await self.execute(arguments)
            latency = (time.perf_counter() - t0) * 1000.0

            # If tool returned explicit failure dict
            is_success = True
            err_msg = None
            if isinstance(output, dict) and output.get("success") is False:
                is_success = False
                err_msg = str(output.get("error") or output.get("error_message") or "Tool reported execution failure.")

            return ToolExecutionResult(
                tool_name=self.name,
                call_id=call_id,
                success=is_success,
                output=output,
                error_message=err_msg,
                latency_ms=round(latency, 2),
                is_untrusted=True,
            )
        except Exception as e:
            latency = (time.perf_counter() - t0) * 1000.0
            return ToolExecutionResult(
                tool_name=self.name,
                call_id=call_id,
                success=False,
                output=None,
                error_message=f"Tool execution failed: {type(e).__name__}: {str(e)}",
                latency_ms=round(latency, 2),
                is_untrusted=True,
            )

    @abstractmethod
    async def execute(self, arguments: dict[str, Any]) -> Any:
        """Core asynchronous execution logic."""
        raise NotImplementedError
