"""Tool Permission System: classifies tools as 'safe', 'needs-approval', or 'blocked'."""

from enum import Enum
from typing import Dict, Optional
from pydantic import BaseModel, Field

from app.safety.audit import AuditLog


class ToolPermissionLevel(str, Enum):
    SAFE = "safe"
    NEEDS_APPROVAL = "needs-approval"
    BLOCKED = "blocked"


class ToolPermissionRule(BaseModel):
    tool_name: str
    level: ToolPermissionLevel
    reason: str = ""


class PermissionPolicy:
    """Manages tool classification rules (safe / needs-approval / blocked)."""

    DEFAULT_PERMISSIONS: Dict[str, ToolPermissionLevel] = {
        "web_search": ToolPermissionLevel.SAFE,
        "read_file": ToolPermissionLevel.SAFE,
        "call_skill": ToolPermissionLevel.SAFE,
        "write_file": ToolPermissionLevel.NEEDS_APPROVAL,
        "run_python_in_sandbox": ToolPermissionLevel.NEEDS_APPROVAL,
        "shell_exec": ToolPermissionLevel.BLOCKED,
        "delete_system_files": ToolPermissionLevel.BLOCKED,
        "network_request_raw": ToolPermissionLevel.BLOCKED,
    }

    def __init__(
        self,
        overrides: Optional[Dict[str, ToolPermissionLevel]] = None,
        audit_log: Optional[AuditLog] = None,
    ) -> None:
        self._rules: Dict[str, ToolPermissionLevel] = dict(self.DEFAULT_PERMISSIONS)
        if overrides:
            self._rules.update(overrides)
        self.audit_log = audit_log

    def get_permission(self, tool_name: str, default_is_risky: bool = False) -> ToolPermissionLevel:
        """Return the effective permission level for a tool."""
        if tool_name in self._rules:
            return self._rules[tool_name]
        return ToolPermissionLevel.NEEDS_APPROVAL if default_is_risky else ToolPermissionLevel.SAFE

    def set_permission(
        self,
        tool_name: str,
        level: ToolPermissionLevel,
        actor: str = "human",
        reason: str = "",
    ) -> ToolPermissionRule:
        """Update the permission classification for a tool and record it in the audit log."""
        old_level = self._rules.get(tool_name)
        self._rules[tool_name] = level
        if self.audit_log:
            self.audit_log.log(
                action_type="permission_changed",
                target=tool_name,
                status="allowed",
                actor=actor,
                risk_level="medium" if level != ToolPermissionLevel.BLOCKED else "high",
                details={
                    "old_level": old_level.value if old_level else None,
                    "new_level": level.value,
                    "reason": reason,
                },
            )
        return ToolPermissionRule(tool_name=tool_name, level=level, reason=reason)

    def list_rules(self) -> Dict[str, str]:
        return {name: level.value for name, level in sorted(self._rules.items())}
