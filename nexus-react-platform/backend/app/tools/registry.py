"""Pluggable Tool Registry with zero-trust permissions and fallback mapping."""

from __future__ import annotations
import logging
from typing import Any
from backend.app.tools.base import BaseTool, ToolDefinition, ToolExecutionResult, ToolPermissionScope
from backend.app.tools.calculator import CalculatorTool
from backend.app.tools.code_sandbox import PythonCodeRunnerTool
from backend.app.tools.dataset_query import DatasetQueryTool
from backend.app.tools.file_reader import WorkspaceFileReaderTool
from backend.app.tools.http_fetch import HttpFetchTool
from backend.app.tools.search import KnowledgeSearchTool

logger = logging.getLogger("nexus.tools")


class ToolRegistry:
    """Central registry for discovering, verifying, and dispatching agent tools."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}
        # Fallback tool routing ladder for degradation level 2
        self._fallback_mappings: dict[str, str] = {
            "python_code_runner": "math_calculator",
            "http_fetch": "knowledge_search",
            "dataset_query": "workspace_file_reader",
        }
        self._register_default_tools()

    def _register_default_tools(self) -> None:
        """Register the built-in foundational tool fleet."""
        self.register(PythonCodeRunnerTool())
        self.register(CalculatorTool())
        self.register(DatasetQueryTool())
        self.register(KnowledgeSearchTool())
        self.register(HttpFetchTool())
        self.register(WorkspaceFileReaderTool())

    def register(self, tool: BaseTool) -> None:
        """Register a new or custom plugin tool."""
        self._tools[tool.name] = tool
        logger.info(f"Registered tool: {tool.name} (Scope: {tool.scope.value})")

    def unregister(self, tool_name: str) -> None:
        if tool_name in self._tools:
            del self._tools[tool_name]

    def get_tool(self, tool_name: str) -> BaseTool | None:
        return self._tools.get(tool_name)

    def get_fallback_tool_name(self, failed_tool_name: str) -> str | None:
        """Retrieve the designated fallback tool when Level 2 degradation triggers."""
        fallback = self._fallback_mappings.get(failed_tool_name)
        if fallback and fallback in self._tools:
            return fallback
        return None

    def list_tools(self) -> list[ToolDefinition]:
        """List all registered tools."""
        return [tool.definition for tool in self._tools.values()]

    def get_tools_prompt_spec(self, allowed_scopes: set[ToolPermissionScope] | None = None) -> list[dict[str, Any]]:
        """Return formatted tool specifications for LLM context."""
        specs: list[dict[str, Any]] = []
        for tool in self._tools.values():
            if allowed_scopes and tool.scope not in allowed_scopes:
                continue
            specs.append({
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters_schema,
                "scope": tool.scope.value,
                "is_sandboxed": tool.is_sandboxed,
            })
        return specs

    async def execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        call_id: str,
        allowed_scopes: set[ToolPermissionScope] | None = None
    ) -> ToolExecutionResult:
        """Dispatch tool execution with boundary verification."""
        tool = self._tools.get(tool_name)
        if not tool:
            return ToolExecutionResult(
                tool_name=tool_name,
                call_id=call_id,
                success=False,
                output=None,
                error_message=f"Unknown tool '{tool_name}'. Available: {list(self._tools.keys())}",
                is_untrusted=True,
            )

        if allowed_scopes and tool.scope not in allowed_scopes:
            return ToolExecutionResult(
                tool_name=tool_name,
                call_id=call_id,
                success=False,
                output=None,
                error_message=f"Permission Denied: Execution of tool '{tool_name}' requires scope '{tool.scope.value}'.",
                is_untrusted=True,
            )

        logger.info(f"Executing tool '{tool_name}' [call_id={call_id}]")
        return await tool.run(call_id=call_id, arguments=arguments)


# Global singleton instance
default_tool_registry = ToolRegistry()
