import tempfile
import unittest
from pathlib import Path

from riley.audit import AuditLog
from riley.authorization import ActionRequest, AuthorizationGateway
from riley.authorization_service import AuditedAuthorizationGateway


class AuditedAuthorizationGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.workspace = root / "workspace"
        self.workspace.mkdir()
        self.log = AuditLog(root / "audit.sqlite3")
        self.gateway = AuthorizationGateway(
            str(self.workspace),
            clock=lambda: 100.0,
        )
        self.audited = AuditedAuthorizationGateway(
            self.gateway,
            self.log,
            clock=lambda: 101.0,
        )

    def request(self, *, capability="workspace.file.read", target="notes.txt", arguments=None):
        return ActionRequest(
            request_id="request-1",
            capability=capability,
            target=target,
            arguments={} if arguments is None else arguments,
            source="desktop",
            session_id="session-1",
            created_at=90.0,
            expires_at=110.0,
            correlation_id="task-1",
        )

    def test_allowed_decision_is_recorded_before_return(self):
        decision = self.audited.evaluate(
            self.request(),
            target_label="workspace document",
        )
        self.assertEqual(decision.decision, "allow")
        events = self.log.list_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].status, "decision_allowed")
        self.assertEqual(events[0].reason_code, "policy_allowed")
        self.assertEqual(events[0].target_label, "workspace document")

    def test_approval_required_decision_is_recorded_without_content(self):
        decision = self.audited.evaluate(
            self.request(
                capability="workspace.file.write",
                arguments={"content": "PRIVATE FILE CONTENT"},
            ),
            target_label="workspace document",
        )
        self.assertEqual(decision.decision, "ask")
        event = self.log.list_events()[0]
        self.assertEqual(event.status, "approval_required")
        self.assertNotIn("PRIVATE FILE CONTENT", repr(event))
        self.assertFalse(hasattr(event, "arguments"))

    def test_denied_decision_is_recorded(self):
        decision = self.audited.evaluate(
            self.request(target="../outside.txt"),
            target_label="workspace document",
        )
        self.assertEqual(decision.decision, "deny")
        self.assertEqual(self.log.list_events()[0].status, "denied")

    def test_target_label_must_not_be_a_path(self):
        with self.assertRaises(ValueError):
            self.audited.evaluate(
                self.request(),
                target_label="folder/notes.txt",
            )
        self.assertEqual(self.log.list_events(), [])

    def test_target_label_rejects_windows_paths_and_control_characters(self):
        for label in ("folder\\\\notes.txt", "C:private", "line\\nbreak", "tab\\rreturn"):
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    self.audited.evaluate(
                        self.request(),
                        target_label=label,
                    )
        self.assertEqual(self.log.list_events(), [])

    def test_target_label_cannot_repeat_raw_target(self):
        with self.assertRaises(ValueError):
            self.audited.evaluate(
                self.request(),
                target_label="notes.txt",
            )
        self.assertEqual(self.log.list_events(), [])

    def test_audit_failure_prevents_decision_from_returning(self):
        class BrokenLog:
            def record(self, event):
                raise OSError("audit storage unavailable")

        service = AuditedAuthorizationGateway(
            self.gateway,
            BrokenLog(),
            clock=lambda: 101.0,
        )
        with self.assertRaisesRegex(OSError, "audit storage unavailable"):
            service.evaluate(self.request(), target_label="workspace document")


if __name__ == "__main__":
    unittest.main()
