"""Human-in-the-Loop Approval Queue for risky agent actions, controllable from the dashboard."""

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.safety.audit import AuditLog, RiskLevel

logger = logging.getLogger("selflearner.safety.approval_queue")


class ApprovalRequest(BaseModel):
    """Represents a risky tool invocation awaiting human operator decision."""
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    reason: str = "Risky tool requires human approval"
    risk_level: RiskLevel = "high"
    status: Literal["pending", "approved", "rejected", "expired"] = "pending"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    decided_at: Optional[str] = None
    decided_by: Optional[str] = None
    decision_note: Optional[str] = None


class ApprovalQueue:
    """Manages pending risky actions so users can approve or reject them from the dashboard."""

    def __init__(self, audit_log: Optional[AuditLog] = None) -> None:
        self._requests: Dict[str, ApprovalRequest] = {}
        self._events: Dict[str, asyncio.Event] = {}
        self.audit_log = audit_log

    def enqueue(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        reason: str = "Risky tool execution requested",
        risk_level: RiskLevel = "high",
    ) -> ApprovalRequest:
        """Create and queue a new pending approval request."""
        req = ApprovalRequest(
            tool_name=tool_name,
            arguments=arguments,
            reason=reason,
            risk_level=risk_level,
            status="pending",
        )
        self._requests[req.request_id] = req
        self._events[req.request_id] = asyncio.Event()

        if self.audit_log:
            self.audit_log.log(
                action_type="approval_requested",
                target=tool_name,
                status="pending",
                actor="agent",
                risk_level=risk_level,
                details={"request_id": req.request_id, "arguments": arguments, "reason": reason},
            )
        logger.info(f"Queued approval request '{req.request_id}' for tool '{tool_name}'.")
        return req

    async def request_and_wait(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        reason: str = "Risky tool execution requested",
        timeout_seconds: float = 300.0,
    ) -> bool:
        """Queue an approval request and asynchronously wait until approved, rejected, or timed out."""
        req = self.enqueue(tool_name=tool_name, arguments=arguments, reason=reason)
        evt = self._events[req.request_id]

        try:
            await asyncio.wait_for(evt.wait(), timeout=timeout_seconds)
        except asyncio.TimeoutError:
            req.status = "expired"
            req.decided_at = datetime.now(timezone.utc).isoformat()
            req.decision_note = f"Timed out after {timeout_seconds}s"
            if self.audit_log:
                self.audit_log.log(
                    action_type="approval_decided",
                    target=tool_name,
                    status="rejected",
                    actor="system",
                    risk_level="medium",
                    details={"request_id": req.request_id, "reason": "timeout"},
                )
            return False

        return req.status == "approved"

    def approve(
        self,
        request_id: str,
        decided_by: str = "dashboard_user",
        note: str = "",
    ) -> ApprovalRequest:
        """Approve a pending request and wake any awaiting agent coroutine."""
        req = self._requests.get(request_id)
        if not req:
            raise KeyError(f"Approval request '{request_id}' not found.")
        if req.status != "pending":
            return req

        req.status = "approved"
        req.decided_at = datetime.now(timezone.utc).isoformat()
        req.decided_by = decided_by
        req.decision_note = note or "Approved via dashboard"

        evt = self._events.get(request_id)
        if evt:
            evt.set()

        if self.audit_log:
            self.audit_log.log(
                action_type="approval_decided",
                target=req.tool_name,
                status="approved",
                actor=decided_by,
                risk_level=req.risk_level,
                details={"request_id": request_id, "note": req.decision_note},
            )
        logger.info(f"Approval request '{request_id}' ({req.tool_name}) APPROVED by {decided_by}.")
        return req

    def reject(
        self,
        request_id: str,
        decided_by: str = "dashboard_user",
        note: str = "",
    ) -> ApprovalRequest:
        """Reject a pending request and wake any awaiting agent coroutine."""
        req = self._requests.get(request_id)
        if not req:
            raise KeyError(f"Approval request '{request_id}' not found.")
        if req.status != "pending":
            return req

        req.status = "rejected"
        req.decided_at = datetime.now(timezone.utc).isoformat()
        req.decided_by = decided_by
        req.decision_note = note or "Rejected via dashboard"

        evt = self._events.get(request_id)
        if evt:
            evt.set()

        if self.audit_log:
            self.audit_log.log(
                action_type="approval_decided",
                target=req.tool_name,
                status="rejected",
                actor=decided_by,
                risk_level=req.risk_level,
                details={"request_id": request_id, "note": req.decision_note},
            )
        logger.warning(f"Approval request '{request_id}' ({req.tool_name}) REJECTED by {decided_by}.")
        return req

    def get(self, request_id: str) -> Optional[ApprovalRequest]:
        return self._requests.get(request_id)

    def list_requests(self, status: Optional[str] = None) -> List[ApprovalRequest]:
        reqs = list(self._requests.values())
        if status:
            reqs = [r for r in reqs if r.status == status]
        return sorted(reqs, key=lambda r: r.created_at, reverse=True)
