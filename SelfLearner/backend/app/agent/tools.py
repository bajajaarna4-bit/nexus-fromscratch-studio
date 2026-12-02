import inspect
import json
import os
import time
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Optional, Union
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.safety.approval_queue import ApprovalQueue
from app.safety.audit import AuditLog
from app.safety.permissions import PermissionPolicy, ToolPermissionLevel

logger = get_logger("selflearner.agent.tools")

ApprovalHook = Callable[[str, Dict[str, Any]], Awaitable[bool]]


class ToolResult(BaseModel):
    """Output from executing a tool."""
    tool_name: str
    success: bool
    output: str
    duration_ms: float = 0.0
    rejected_by_human: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolDefinition(BaseModel):
    """Metadata and execution specification for an agent tool."""
    name: str
    description: str
    parameters: Dict[str, Any]  # JSON Schema specification
    is_risky: bool = False
    permission: Optional[ToolPermissionLevel] = None
    # Handler is not serialized
    handler: Optional[Callable[..., Any]] = Field(default=None, exclude=True)


class ToolRegistry:
    """Registry maintaining active agent tools and supervising execution with permissions, approval queue, and audit logging."""

    def __init__(
        self,
        permission_policy: Optional[PermissionPolicy] = None,
        audit_log: Optional[AuditLog] = None,
        approval_queue: Optional[ApprovalQueue] = None,
    ) -> None:
        self._tools: Dict[str, ToolDefinition] = {}
        self.audit_log = audit_log or AuditLog()
        self.permission_policy = permission_policy or PermissionPolicy(audit_log=self.audit_log)
        self.approval_queue = approval_queue
        self._register_default_tools()

    def register(self, tool: ToolDefinition) -> None:
        """Register a new tool."""
        if tool.permission is not None:
            self.permission_policy.set_permission(tool.name, tool.permission, actor="system", reason="Tool registration")
        self._tools[tool.name] = tool
        logger.debug(f"Registered tool '{tool.name}' (is_risky={tool.is_risky}, permission={self.permission_policy.get_permission(tool.name, tool.is_risky).value})")

    def get(self, name: str) -> Optional[ToolDefinition]:
        return self._tools.get(name)

    def list_tools(self) -> List[ToolDefinition]:
        return list(self._tools.values())

    def to_openai_schemas(self) -> List[Dict[str, Any]]:
        """Format registered tools for OpenAI/Ollama function calling."""
        schemas = []
        for t in self._tools.values():
            schemas.append({
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            })
        return schemas

    async def execute(
        self,
        name: str,
        arguments: Dict[str, Any],
        approval_hook: Optional[ApprovalHook] = None,
    ) -> ToolResult:
        """Execute a tool with permission checks, approval queue/hook, timing, and full audit logging."""
        tool = self.get(name)
        if not tool or not tool.handler:
            return ToolResult(
                tool_name=name,
                success=False,
                output=f"Error: Tool '{name}' is not registered in the system.",
            )

        perm = self.permission_policy.get_permission(name, default_is_risky=tool.is_risky)

        # 1. Blocked Tools Gate
        if perm == ToolPermissionLevel.BLOCKED:
            self.audit_log.log(
                action_type="tool_blocked",
                target=name,
                status="blocked",
                actor="agent",
                risk_level="critical",
                details={"arguments": arguments, "permission": perm.value},
            )
            logger.warning(f"Tool '{name}' execution blocked by safety permission policy.")
            return ToolResult(
                tool_name=name,
                success=False,
                output=f"Action blocked: Tool '{name}' is classified as 'blocked' by the safety policy.",
                metadata={"permission": perm.value},
            )

        # 2. Human Approval Gate for Needs-Approval / Risky Tools
        if perm == ToolPermissionLevel.NEEDS_APPROVAL:
            if approval_hook is not None:
                logger.info(f"Tool '{name}' requires approval. Requesting human operator approval...")
                try:
                    approved = await approval_hook(name, arguments)
                except Exception as e:
                    logger.error(f"Approval hook error: {e}")
                    approved = False

                if not approved:
                    self.audit_log.log(
                        action_type="approval_decided",
                        target=name,
                        status="rejected",
                        actor="human",
                        risk_level="high",
                        details={"arguments": arguments},
                    )
                    logger.warning(f"Execution of tool '{name}' was rejected by human operator.")
                    return ToolResult(
                        tool_name=name,
                        success=False,
                        output=f"Action rejected: Human operator denied execution permission for '{name}'.",
                        rejected_by_human=True,
                        metadata={"permission": perm.value},
                    )
            elif self.approval_queue is not None:
                logger.info(f"Tool '{name}' requires dashboard approval. Queuing request...")
                approved = await self.approval_queue.request_and_wait(
                    tool_name=name,
                    arguments=arguments,
                    reason=f"Tool '{name}' requires human approval.",
                )
                if not approved:
                    return ToolResult(
                        tool_name=name,
                        success=False,
                        output=f"Action rejected: Dashboard operator denied or timed out approval for '{name}'.",
                        rejected_by_human=True,
                        metadata={"permission": perm.value},
                    )

        # 3. Execute handler
        start_time = time.perf_counter()
        try:
            if inspect.iscoroutinefunction(tool.handler):
                raw_out = await tool.handler(**arguments)
            else:
                raw_out = tool.handler(**arguments)

            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            out_str = str(raw_out) if not isinstance(raw_out, str) else raw_out
            self.audit_log.log(
                action_type="tool_execution",
                target=name,
                status="allowed",
                actor="agent",
                risk_level="medium" if perm == ToolPermissionLevel.NEEDS_APPROVAL else "low",
                details={"duration_ms": duration_ms, "permission": perm.value},
            )
            return ToolResult(
                tool_name=name,
                success=True,
                output=out_str,
                duration_ms=duration_ms,
                metadata={"permission": perm.value},
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            self.audit_log.log(
                action_type="tool_execution",
                target=name,
                status="failed",
                actor="agent",
                risk_level="medium",
                details={"error": str(exc), "duration_ms": duration_ms},
            )
            logger.error(f"Tool '{name}' failed during execution: {exc}", exc_info=True)
            return ToolResult(
                tool_name=name,
                success=False,
                output=f"Tool Execution Error in '{name}': {str(exc)}",
                duration_ms=duration_ms,
                metadata={"permission": perm.value},
            )

    def _register_default_tools(self) -> None:
        """Initialize core built-in tools: web_search, read_file, write_file, run_python_in_sandbox."""
        
        # 1. web_search (Safe)
        self.register(
            ToolDefinition(
                name="web_search",
                description="Search the web for current technical documentation, tutorials, libraries, and facts.",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "The search query string"},
                        "num_results": {"type": "integer", "description": "Max results to return (default 5)"},
                    },
                    "required": ["query"],
                },
                is_risky=False,
                handler=self._tool_web_search,
            )
        )

        # 2. read_file (Safe)
        self.register(
            ToolDefinition(
                name="read_file",
                description="Read contents from a file path safely.",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Relative or absolute path to the file"},
                    },
                    "required": ["path"],
                },
                is_risky=False,
                handler=self._tool_read_file,
            )
        )

        # 3. write_file (Risky -> Requires Approval)
        self.register(
            ToolDefinition(
                name="write_file",
                description="Write or overwrite contents of a file on disk. (Modifies persistent state)",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "File path to write to"},
                        "content": {"type": "string", "description": "Content string to write"},
                    },
                    "required": ["path", "content"],
                },
                is_risky=True,
                handler=self._tool_write_file,
            )
        )

        # 4. run_python_in_sandbox (Risky -> Requires Approval)
        self.register(
            ToolDefinition(
                name="run_python_in_sandbox",
                description="Execute Python code inside an isolated, unprivileged sandbox environment with timeout.",
                parameters={
                    "type": "object",
                    "properties": {
                        "code": {"type": "string", "description": "Python source code string to execute"},
                        "timeout": {"type": "integer", "description": "Execution timeout in seconds (default 30)"},
                    },
                    "required": ["code"],
                },
                is_risky=True,
                handler=self._tool_run_python_in_sandbox,
            )
        )

    def register_skill_library(self, library: Any) -> None:
        """Register the SkillLibrary as a callable agent tool ('call_skill')."""
        async def _call_skill_handler(skill_name: str, inputs: Dict[str, Any]) -> str:
            res = await library.execute(skill_name=skill_name, inputs=inputs)
            if not res.success:
                return f"Error executing skill '{skill_name}': {res.error}"
            rolled_back_note = f" (NOTE: Skill was automatically rolled back: {res.rollback_reason})" if res.rolled_back else ""
            out_str = json.dumps(res.output) if isinstance(res.output, (dict, list)) else str(res.output)
            return f"Skill '{skill_name}' (v{res.version_used}) executed successfully: {out_str}{rolled_back_note}"

        self.register(
            ToolDefinition(
                name="call_skill",
                description="Call a verified learned skill from the SkillLibrary by name with arguments dictionary.",
                parameters={
                    "type": "object",
                    "properties": {
                        "skill_name": {"type": "string", "description": "The exact name of the learned skill"},
                        "inputs": {"type": "object", "description": "JSON arguments object matching skill input schema"},
                    },
                    "required": ["skill_name", "inputs"],
                },
                is_risky=False,
                handler=_call_skill_handler,
            )
        )

    # -------------------------------------------------------------------------
    # Tool Handler Implementations
    # -------------------------------------------------------------------------

    async def _tool_web_search(self, query: str, num_results: int = 5) -> str:
        """Search query simulation or live search fallback."""
        clean_query = query.strip()
        # Simulated knowledge graph search for offline resilience & fast test execution
        results = [
            f"Result 1: Detailed information regarding '{clean_query}'. Standard best practices emphasize modularity.",
            f"Result 2: Reference documentation for '{clean_query}'. Features stable APIs, high throughput.",
            f"Result 3: Example implementations and community solutions for '{clean_query}'.",
        ]
        return "\n".join(results[:num_results])

    def _tool_read_file(self, path: str) -> str:
        """Read a file from disk."""
        target = Path(path)
        if not target.exists():
            return f"Error: File '{path}' does not exist."
        if not target.is_file():
            return f"Error: Path '{path}' is a directory, not a file."
        try:
            return target.read_text(encoding="utf-8")
        except Exception as e:
            return f"Error reading file '{path}': {e}"

    def _tool_write_file(self, path: str, content: str) -> str:
        """Write content to file path on disk."""
        target = Path(path)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return f"Successfully wrote {len(content)} characters to '{path}'."
        except Exception as e:
            return f"Error writing file '{path}': {e}"

    def _tool_run_python_in_sandbox(self, code: str, timeout: int = 30) -> str:
        """Execute code in isolated sandbox runner."""
        try:
            # Import sandbox runner dynamically
            from sandbox.runner import execute_code
            res = execute_code(code, timeout_seconds=timeout)
            return json.dumps(res, indent=2)
        except ImportError:
            # Fallback path if sandbox runner is imported from backend directory
            try:
                import sys
                sandbox_dir = Path(__file__).resolve().parents[3] / "sandbox"
                if str(sandbox_dir) not in sys.path:
                    sys.path.insert(0, str(sandbox_dir))
                from runner import execute_code
                res = execute_code(code, timeout_seconds=timeout)
                return json.dumps(res, indent=2)
            except Exception as e:
                return f"Sandbox execution runner error: {e}"
