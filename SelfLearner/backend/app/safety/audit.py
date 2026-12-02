"""Full persistent Audit Log for SelfLearner safety, tool executions, approvals, and memory guards."""

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("selflearner.safety.audit")

AuditActionType = Literal[
    "tool_execution",
    "tool_blocked",
    "approval_requested",
    "approval_decided",
    "memory_write",
    "memory_overwrite_blocked",
    "sandbox_execution",
    "permission_changed",
]

AuditStatus = Literal["allowed", "blocked", "approved", "rejected", "pending", "failed"]
RiskLevel = Literal["low", "medium", "high", "critical"]


class AuditEntry(BaseModel):
    """Immutable audit log record of a safety-relevant event."""
    entry_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    actor: str = "agent"
    action_type: AuditActionType
    target: str
    status: AuditStatus
    risk_level: RiskLevel = "low"
    details: Dict[str, Any] = Field(default_factory=dict)


class AuditLog:
    """SQLite-backed audit trail recording all tool calls, blocks, approvals, and trust guards."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        self._shared_conn: Optional[sqlite3.Connection] = None
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        if self.db_path == ":memory:":
            if self._shared_conn is None:
                self._shared_conn = sqlite3.connect(":memory:")
                self._shared_conn.row_factory = sqlite3.Row
            return self._shared_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS safety_audit_log (
                entry_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                actor TEXT NOT NULL,
                action_type TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                details TEXT NOT NULL
            )
            """
        )
        conn.commit()
        if self.db_path != ":memory:":
            conn.close()

    def log(
        self,
        action_type: AuditActionType,
        target: str,
        status: AuditStatus,
        actor: str = "agent",
        risk_level: RiskLevel = "low",
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Append a new event to the audit log."""
        entry = AuditEntry(
            actor=actor,
            action_type=action_type,
            target=target,
            status=status,
            risk_level=risk_level,
            details=details or {},
        )
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO safety_audit_log (
                entry_id, timestamp, actor, action_type, target, status, risk_level, details
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.entry_id,
                entry.timestamp,
                entry.actor,
                entry.action_type,
                entry.target,
                entry.status,
                entry.risk_level,
                json.dumps(entry.details),
            ),
        )
        conn.commit()
        if self.db_path != ":memory:":
            conn.close()

        logger.info(
            f"AUDIT [{entry.action_type}] target='{entry.target}' status={entry.status} risk={entry.risk_level}"
        )
        return entry

    def query(
        self,
        action_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> List[AuditEntry]:
        """Query recent audit log entries with optional filters."""
        sql = "SELECT * FROM safety_audit_log WHERE 1=1"
        params: List[Any] = []
        if action_type:
            sql += " AND action_type = ?"
            params.append(action_type)
        if status:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        if self.db_path != ":memory:":
            conn.close()

        return [
            AuditEntry(
                entry_id=r["entry_id"],
                timestamp=r["timestamp"],
                actor=r["actor"],
                action_type=r["action_type"],
                target=r["target"],
                status=r["status"],
                risk_level=r["risk_level"],
                details=json.loads(r["details"]),
            )
            for r in rows
        ]

    def count(self) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM safety_audit_log")
        total = int(cursor.fetchone()[0])
        if self.db_path != ":memory:":
            conn.close()
        return total
