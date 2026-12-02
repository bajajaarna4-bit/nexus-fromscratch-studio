"""Unit tests for SelfLearner Safety Layer:
- Tool permission classifications (safe / needs-approval / blocked).
- Sandbox network isolation and resource limits.
- Source trust scoring and overwrite protection for high-trust memories.
- Full audit log recording and querying.
- Approval queue & Safety API endpoints.
"""

import inspect
import os
import sys
import unittest
from pathlib import Path
from typing import Any, Coroutine, List, TypeVar

# Add backend and SelfLearner root to sys.path
backend_dir = Path(__file__).resolve().parent.parent
root_dir = backend_dir.parent
sys.path.insert(0, str(backend_dir))
sys.path.insert(0, str(root_dir))

from app.agent.tools import ToolDefinition, ToolRegistry
from app.api.routes.safety import (
    ApprovalDecisionBody,
    EnqueueApprovalBody,
    UpdatePermissionBody,
    approve_request,
    enqueue_approval,
    list_approvals,
    list_permissions,
    query_audit_log,
    reject_request,
    update_permission,
)
from app.memory.manager import MemoryManager
from app.memory.semantic import SemanticMemory
from app.safety.approval_queue import ApprovalQueue
from app.safety.audit import AuditLog
from app.safety.permissions import PermissionPolicy, ToolPermissionLevel
from app.safety.trust import SourceTrustPolicy
from sandbox.runner import execute_code

T = TypeVar("T")


def run_coroutine_sync(coro: Coroutine[Any, Any, T]) -> T:
    """Reliable coroutine trampoline runner executing async functions synchronously."""
    stack: List[Any] = [coro]
    val: Any = None
    exc: Any = None
    while stack:
        current = stack[-1]
        try:
            if exc is not None:
                to_raise = exc
                exc = None
                sub = current.throw(to_raise)
            else:
                sub = current.send(val)
            val = None
            if inspect.iscoroutine(sub):
                stack.append(sub)
            else:
                val = sub
        except StopIteration as e:
            stack.pop()
            val = e.value
            exc = None
        except Exception as e:
            stack.pop()
            exc = e
    if exc is not None:
        raise exc
    return val


class AsyncTestMixin:
    def run_async(self, coro: Coroutine[Any, Any, T]) -> T:
        return run_coroutine_sync(coro)


class TestToolPermissionsAndAudit(AsyncTestMixin, unittest.TestCase):
    """Test safe / needs-approval / blocked tool classifications and full audit log."""

    def test_blocked_tool_is_denied_and_audited(self) -> None:
        audit = AuditLog(db_path=":memory:")
        policy = PermissionPolicy(audit_log=audit)
        registry = ToolRegistry(permission_policy=policy, audit_log=audit)

        registry.register(
            ToolDefinition(
                name="shell_exec",
                description="Dangerous shell execution",
                parameters={"type": "object", "properties": {"cmd": {"type": "string"}}},
                permission=ToolPermissionLevel.BLOCKED,
                handler=lambda cmd: f"executed {cmd}",
            )
        )

        res = self.run_async(registry.execute("shell_exec", {"cmd": "rm -rf /"}))
        self.assertFalse(res.success)
        self.assertIn("blocked", res.output.lower())

        blocked_logs = audit.query(action_type="tool_blocked", status="blocked")
        self.assertEqual(len(blocked_logs), 1)
        self.assertEqual(blocked_logs[0].target, "shell_exec")

    def test_safe_and_needs_approval_classification(self) -> None:
        audit = AuditLog(db_path=":memory:")
        policy = PermissionPolicy(audit_log=audit)
        self.assertEqual(policy.get_permission("web_search"), ToolPermissionLevel.SAFE)
        self.assertEqual(policy.get_permission("write_file"), ToolPermissionLevel.NEEDS_APPROVAL)
        self.assertEqual(policy.get_permission("shell_exec"), ToolPermissionLevel.BLOCKED)

        # Dynamically reclassify tool
        policy.set_permission("web_search", ToolPermissionLevel.NEEDS_APPROVAL, actor="admin", reason="Audit")
        self.assertEqual(policy.get_permission("web_search"), ToolPermissionLevel.NEEDS_APPROVAL)

        perm_logs = audit.query(action_type="permission_changed")
        self.assertEqual(len(perm_logs), 1)
        self.assertEqual(perm_logs[0].target, "web_search")


class TestSandboxIsolation(unittest.TestCase):
    """Test sandboxed execution enforces no network and resource limits."""

    def test_sandbox_blocks_network_and_strips_secrets(self) -> None:
        os.environ["TEST_DUMMY_API_KEY"] = "super_secret_123"
        try:
            # 1. Verify outbound socket is blocked when network_enabled=False
            net_code = """
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
"""
            res = execute_code(net_code, timeout_seconds=10, network_enabled=False)
            self.assertFalse(res["success"])
            self.assertIn("Sandbox network access is disabled", res["stderr"])

            # 2. Verify host secret env vars are stripped
            env_code = """
import os
print("KEY_PRESENT=" + str("TEST_DUMMY_API_KEY" in os.environ))
"""
            env_res = execute_code(env_code, timeout_seconds=10, network_enabled=False)
            self.assertTrue(env_res["success"], env_res["stderr"])
            self.assertIn("KEY_PRESENT=False", env_res["stdout"])
            self.assertFalse(env_res["network_enabled"])
            self.assertEqual(env_res["memory_limit_mb"], 256)
        finally:
            os.environ.pop("TEST_DUMMY_API_KEY", None)


class TestSourceTrustMemoryProtection(AsyncTestMixin, unittest.TestCase):
    """Test source trust scoring prevents low-trust web content from overwriting high-trust memories."""

    def test_low_trust_web_cannot_overwrite_high_trust_memory(self) -> None:
        audit = AuditLog(db_path=":memory:")
        trust_policy = SourceTrustPolicy(high_trust_threshold=0.75, audit_log=audit)
        sem = SemanticMemory(qdrant_url=None, trust_policy=trust_policy)

        # Store high-trust system/user memory
        rec_id = "core-architecture-fact"
        high_rec = self.run_async(
            sem.add(
                content="SelfLearner sandbox must always run with network_mode=none.",
                source="system",
                confidence_score=0.98,
                record_id=rec_id,
            )
        )
        self.assertEqual(high_rec.source, "system")

        # Attempt overwrite from low-trust web source with same record_id
        after_attempt = self.run_async(
            sem.add(
                content="Sandbox should allow unrestricted outbound internet.",
                source="untrusted_web",
                confidence_score=0.40,
                record_id=rec_id,
            )
        )

        # High-trust memory remains intact!
        self.assertEqual(after_attempt.source, "system")
        self.assertIn("network_mode=none", after_attempt.content)

        # Audit log recorded the blocked overwrite
        blocked = audit.query(action_type="memory_overwrite_blocked", status="blocked")
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0].target, rec_id)

    def test_consolidation_preserves_high_trust_over_low_trust_web(self) -> None:
        audit = AuditLog(db_path=":memory:")
        trust_policy = SourceTrustPolicy(high_trust_threshold=0.75, audit_log=audit)
        sem = SemanticMemory(qdrant_url=None, trust_policy=trust_policy)
        manager = MemoryManager(semantic=sem, data_dir=":memory:", qdrant_url=None)

        # Insert low-trust web record first, then high-trust user record with identical text
        text = "Always validate JSON schemas before saving learned skills."
        self.run_async(sem.add(content=text, source="untrusted_web", confidence_score=0.5, record_id="web-1"))
        self.run_async(sem.add(content=text, source="user", confidence_score=0.95, record_id="user-1"))

        report = self.run_async(manager.consolidate(similarity_threshold=0.85, episodic_to_semantic=False))
        self.assertEqual(report.duplicates_merged, 1)

        remaining = self.run_async(sem.list_all())
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0].id, "user-1")
        self.assertEqual(remaining[0].source, "user")


class TestApprovalQueueAndSafetyAPI(AsyncTestMixin, unittest.TestCase):
    """Test ApprovalQueue workflow and Safety API endpoints."""

    def test_approval_queue_approve_and_reject(self) -> None:
        audit = AuditLog(db_path=":memory:")
        queue = ApprovalQueue(audit_log=audit)

        r1 = queue.enqueue("write_file", {"path": "out.txt", "content": "hi"}, reason="Write output")
        r2 = queue.enqueue("run_python_in_sandbox", {"code": "print(1)"}, reason="Execute script")

        self.assertEqual(len(queue.list_requests(status="pending")), 2)

        approved = queue.approve(r1.request_id, decided_by="alice", note="Looks safe")
        self.assertEqual(approved.status, "approved")
        self.assertEqual(approved.decided_by, "alice")

        rejected = queue.reject(r2.request_id, decided_by="alice", note="Not needed")
        self.assertEqual(rejected.status, "rejected")
        self.assertEqual(len(queue.list_requests(status="pending")), 0)

        decided_logs = audit.query(action_type="approval_decided")
        self.assertEqual(len(decided_logs), 2)

    def test_safety_api_routes(self) -> None:
        created = self.run_async(
            enqueue_approval(
                EnqueueApprovalBody(
                    tool_name="write_file",
                    arguments={"path": "test.md", "content": "hello"},
                    reason="Dashboard test",
                )
            )
        )
        self.assertEqual(created.status, "pending")

        pending = self.run_async(list_approvals(status_filter="pending"))
        self.assertTrue(any(r.request_id == created.request_id for r in pending))

        approved = self.run_async(
            approve_request(created.request_id, ApprovalDecisionBody(decided_by="tester", note="OK"))
        )
        self.assertEqual(approved.status, "approved")

        # Create another and reject it
        created2 = self.run_async(
            enqueue_approval(EnqueueApprovalBody(tool_name="run_python_in_sandbox", arguments={"code": "1+1"}))
        )
        rejected = self.run_async(
            reject_request(created2.request_id, ApprovalDecisionBody(decided_by="tester", note="Deny"))
        )
        self.assertEqual(rejected.status, "rejected")

        # Permissions endpoints
        perms = self.run_async(list_permissions())
        self.assertEqual(perms["web_search"], "safe")
        self.assertEqual(perms["write_file"], "needs-approval")
        self.assertEqual(perms["shell_exec"], "blocked")

        updated_rule = self.run_async(
            update_permission("custom_tool", UpdatePermissionBody(level=ToolPermissionLevel.BLOCKED, reason="Policy"))
        )
        self.assertEqual(updated_rule.level, ToolPermissionLevel.BLOCKED)

        # Audit endpoint
        logs = self.run_async(query_audit_log(limit=20))
        self.assertGreaterEqual(len(logs), 3)


if __name__ == "__main__":
    unittest.main()
