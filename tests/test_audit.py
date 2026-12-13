import sqlite3
import tempfile
import unittest
from dataclasses import fields
from pathlib import Path

from riley.audit import AuditEvent, AuditLog


class AuditLogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "nested" / "audit.sqlite3"
        self.log = AuditLog(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def event(self, **changes):
        values = {
            "event_id": "event-1",
            "occurred_at": 100.0,
            "request_id": "request-1",
            "capability": "workspace.file.read",
            "target_label": "workspace file",
            "source": "desktop",
            "decision": "allow",
            "status": "succeeded",
            "reason_code": "policy_allowed",
            "correlation_id": "task-1",
            "duration_ms": 25,
        }
        values.update(changes)
        return AuditEvent(**values)

    def test_record_and_list_round_trip(self):
        event = self.event()
        self.log.record(event)
        self.assertEqual(self.log.list_events(), [event])

    def test_events_persist_across_log_instances(self):
        event = self.event()
        self.log.record(event)
        reopened = AuditLog(self.db_path)
        self.assertEqual(reopened.list_events(), [event])

    def test_events_are_listed_in_time_order(self):
        later = self.event(event_id="event-later", occurred_at=200.0)
        earlier = self.event(event_id="event-earlier", occurred_at=100.0)
        self.log.record(later)
        self.log.record(earlier)
        self.assertEqual(
            [item.event_id for item in self.log.list_events()],
            ["event-earlier", "event-later"],
        )

    def test_list_limit_is_enforced(self):
        self.log.record(self.event())
        with self.assertRaises(ValueError):
            self.log.list_events(limit=0)
        with self.assertRaises(ValueError):
            self.log.list_events(limit=1001)
        with self.assertRaises(ValueError):
            self.log.list_events(limit=True)

    def test_unknown_decision_is_rejected(self):
        with self.assertRaises(ValueError):
            self.event(decision="maybe")

    def test_decision_allowed_status_is_supported(self):
        event = self.event(status="decision_allowed")
        self.log.record(event)
        self.assertEqual(self.log.list_events(), [event])

    def test_unknown_status_is_rejected(self):
        with self.assertRaises(ValueError):
            self.event(status="probably_done")

    def test_unrepresentable_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            self.event(occurred_at=10**1000)

    def test_invalid_duration_is_rejected(self):
        with self.assertRaises(ValueError):
            self.event(duration_ms=-1)
        with self.assertRaises(ValueError):
            self.event(duration_ms=True)

    def test_oversized_field_is_rejected(self):
        with self.assertRaises(ValueError):
            self.event(target_label="x" * 257)

    def test_blank_correlation_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.event(correlation_id=" ")

    def test_duplicate_event_id_is_rejected(self):
        event = self.event()
        self.log.record(event)
        with self.assertRaises(sqlite3.IntegrityError):
            self.log.record(event)

    def test_record_requires_audit_event(self):
        with self.assertRaises(TypeError):
            self.log.record({"event_id": "not-an-event"})

    def test_audit_model_does_not_accept_raw_content_or_tokens(self):
        names = {item.name for item in fields(AuditEvent)}
        self.assertNotIn("content", names)
        self.assertNotIn("arguments", names)
        self.assertNotIn("token", names)
        self.assertNotIn("audio", names)
        self.assertNotIn("image", names)

    def test_memory_database_is_rejected(self):
        with self.assertRaises(ValueError):
            AuditLog(":memory:")

    def test_blank_database_path_is_rejected(self):
        with self.assertRaises(ValueError):
            AuditLog(" ")


if __name__ == "__main__":
    unittest.main()
