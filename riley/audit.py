"""Structured, metadata-only audit records for Riley's authorization prototype.

This module is not connected to Core execution yet. Callers must provide a
short, user-safe target label; never store raw file contents, prompts, audio,
camera frames, credentials, or approval tokens in audit events.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import math
from pathlib import Path
import sqlite3

DECISIONS = frozenset({"allow", "ask", "deny"})
STATUSES = frozenset(
    {
        "denied",
        "decision_allowed",
        "approval_required",
        "approval_granted",
        "execution_started",
        "succeeded",
        "failed",
        "cancelled",
    }
)


@dataclass(frozen=True)
class AuditEvent:
    event_id: str
    occurred_at: float
    request_id: str
    capability: str
    target_label: str
    source: str
    decision: str
    status: str
    reason_code: str
    correlation_id: str | None = None
    duration_ms: int | None = None

    def __post_init__(self) -> None:
        text_fields = {
            "event_id": (self.event_id, 128),
            "request_id": (self.request_id, 128),
            "capability": (self.capability, 128),
            "target_label": (self.target_label, 256),
            "source": (self.source, 64),
            "reason_code": (self.reason_code, 100),
        }
        for name, (value, max_length) in text_fields.items():
            if not isinstance(value, str) or not value.strip() or len(value) > max_length:
                raise ValueError(f"Invalid audit field: {name}")
        if self.correlation_id is not None and (
            not isinstance(self.correlation_id, str)
            or not self.correlation_id.strip()
            or len(self.correlation_id) > 128
        ):
            raise ValueError("Invalid correlation_id")

        valid_timestamp = (
            not isinstance(self.occurred_at, bool)
            and isinstance(self.occurred_at, (int, float))
        )
        if valid_timestamp:
            try:
                valid_timestamp = math.isfinite(float(self.occurred_at))
            except (OverflowError, TypeError, ValueError):
                valid_timestamp = False
        if not valid_timestamp:
            raise ValueError("Invalid audit timestamp")
        if not isinstance(self.decision, str) or self.decision not in DECISIONS:
            raise ValueError("Invalid authorization decision")
        if not isinstance(self.status, str) or self.status not in STATUSES:
            raise ValueError("Invalid audit status")
        if self.duration_ms is not None and (
            isinstance(self.duration_ms, bool)
            or not isinstance(self.duration_ms, int)
            or self.duration_ms < 0
        ):
            raise ValueError("Invalid duration_ms")


class AuditLog:
    """Append-only API for structured authorization metadata."""

    def __init__(self, db_path: str | Path) -> None:
        if not isinstance(db_path, (str, Path)) or not str(db_path).strip():
            raise ValueError("A database file path is required")
        self.db_path = str(db_path)
        if self.db_path == ":memory:":
            raise ValueError("AuditLog requires a file-backed database")
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS authorization_events (
                    event_id TEXT PRIMARY KEY,
                    occurred_at REAL NOT NULL,
                    request_id TEXT NOT NULL,
                    capability TEXT NOT NULL,
                    target_label TEXT NOT NULL,
                    source TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reason_code TEXT NOT NULL,
                    correlation_id TEXT,
                    duration_ms INTEGER
                )"""
            )

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.db_path)
        try:
            with db:
                yield db
        finally:
            db.close()

    def record(self, event: AuditEvent) -> None:
        if not isinstance(event, AuditEvent):
            raise TypeError("An AuditEvent is required")
        with self._connect() as db:
            db.execute(
                """INSERT INTO authorization_events (
                    event_id, occurred_at, request_id, capability, target_label,
                    source, decision, status, reason_code, correlation_id, duration_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    event.event_id,
                    event.occurred_at,
                    event.request_id,
                    event.capability,
                    event.target_label,
                    event.source,
                    event.decision,
                    event.status,
                    event.reason_code,
                    event.correlation_id,
                    event.duration_ms,
                ),
            )

    def list_events(self, *, limit: int = 100) -> list[AuditEvent]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000")
        with self._connect() as db:
            rows = db.execute(
                """SELECT event_id, occurred_at, request_id, capability, target_label,
                          source, decision, status, reason_code, correlation_id, duration_ms
                   FROM authorization_events
                   ORDER BY occurred_at, rowid
                   LIMIT ?""",
                (limit,),
            ).fetchall()
        return [AuditEvent(*row) for row in rows]
