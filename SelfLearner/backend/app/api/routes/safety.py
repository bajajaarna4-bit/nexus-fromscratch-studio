"""Safety Layer REST API routes:
Exposes tool permissions (safe/needs-approval/blocked), full audit log,
and the human-in-the-loop approval queue for the dashboard.
"""

from typing import Annotated, Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.safety.approval_queue import ApprovalQueue, ApprovalRequest
from app.safety.audit import AuditEntry, AuditLog
from app.safety.permissions import PermissionPolicy, ToolPermissionLevel, ToolPermissionRule

router = APIRouter(prefix="/safety", tags=["Safety & Approvals"])

_audit_log: Optional[AuditLog] = None
_permission_policy: Optional[PermissionPolicy] = None
_approval_queue: Optional[ApprovalQueue] = None


def get_audit_log() -> AuditLog:
    global _audit_log
    if _audit_log is None:
        _audit_log = AuditLog()
    return _audit_log


def get_permission_policy() -> PermissionPolicy:
    global _permission_policy
    if _permission_policy is None:
        _permission_policy = PermissionPolicy(audit_log=get_audit_log())
    return _permission_policy


def get_approval_queue() -> ApprovalQueue:
    global _approval_queue
    if _approval_queue is None:
        _approval_queue = ApprovalQueue(audit_log=get_audit_log())
    return _approval_queue


class EnqueueApprovalBody(BaseModel):
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    reason: str = "Risky action requested"


class ApprovalDecisionBody(BaseModel):
    decided_by: str = "dashboard_user"
    note: str = ""


class UpdatePermissionBody(BaseModel):
    level: ToolPermissionLevel
    reason: str = ""
    actor: str = "human"


@router.get(
    "/approvals",
    response_model=List[ApprovalRequest],
    summary="List Approval Queue Requests",
    description="Lists pending or historical risky tool requests awaiting human approval.",
)
async def list_approvals(
    status_filter: Annotated[Optional[str], Query(alias="status")] = None,
) -> List[ApprovalRequest]:
    return get_approval_queue().list_requests(status=status_filter)


@router.post(
    "/approvals",
    response_model=ApprovalRequest,
    status_code=status.HTTP_201_CREATED,
    summary="Enqueue Approval Request",
)
async def enqueue_approval(body: EnqueueApprovalBody) -> ApprovalRequest:
    return get_approval_queue().enqueue(
        tool_name=body.tool_name,
        arguments=body.arguments,
        reason=body.reason,
    )


@router.post(
    "/approvals/{request_id}/approve",
    response_model=ApprovalRequest,
    summary="Approve Risky Action",
)
async def approve_request(
    request_id: str,
    body: Optional[ApprovalDecisionBody] = None,
) -> ApprovalRequest:
    queue = get_approval_queue()
    payload = body or ApprovalDecisionBody()
    try:
        return queue.approve(request_id=request_id, decided_by=payload.decided_by, note=payload.note)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Approval request '{request_id}' not found.")


@router.post(
    "/approvals/{request_id}/reject",
    response_model=ApprovalRequest,
    summary="Reject Risky Action",
)
async def reject_request(
    request_id: str,
    body: Optional[ApprovalDecisionBody] = None,
) -> ApprovalRequest:
    queue = get_approval_queue()
    payload = body or ApprovalDecisionBody()
    try:
        return queue.reject(request_id=request_id, decided_by=payload.decided_by, note=payload.note)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Approval request '{request_id}' not found.")


@router.get(
    "/permissions",
    response_model=Dict[str, str],
    summary="List Tool Permissions",
    description="Returns all tool permission classifications (safe, needs-approval, blocked).",
)
async def list_permissions() -> Dict[str, str]:
    return get_permission_policy().list_rules()


@router.put(
    "/permissions/{tool_name}",
    response_model=ToolPermissionRule,
    summary="Update Tool Permission",
)
async def update_permission(tool_name: str, body: UpdatePermissionBody) -> ToolPermissionRule:
    return get_permission_policy().set_permission(
        tool_name=tool_name,
        level=body.level,
        actor=body.actor,
        reason=body.reason,
    )


@router.get(
    "/audit",
    response_model=List[AuditEntry],
    summary="Query Safety Audit Log",
)
async def query_audit_log(
    action_type: Annotated[Optional[str], Query()] = None,
    status_filter: Annotated[Optional[str], Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> List[AuditEntry]:
    return get_audit_log().query(action_type=action_type, status=status_filter, limit=limit)
