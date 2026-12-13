import tempfile
import threading
import unittest
from pathlib import Path

from riley.authorization import ActionRequest, AuthorizationGateway
from riley.approvals import (
    ApprovalStore,
    MAX_APPROVAL_LIFETIME_SECONDS,
    TrustedApprovalController,
)


class FakeClock:
    def __init__(self, value=100.0):
        self.value = value

    def __call__(self):
        return self.value


class ApprovalStoreTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = ApprovalStore(clock=self.clock)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        workspace = Path(self.temp.name) / "workspace"
        workspace.mkdir()
        self.gateway = AuthorizationGateway(str(workspace), clock=self.clock)
        self.controller = TrustedApprovalController(self.store, self.gateway)
        self.request = self.make_request()

    def make_request(self, *, target="notes.txt", content="hello", expires_at=200.0):
        return ActionRequest(
            request_id="request-1",
            capability="workspace.file.write",
            target=target,
            arguments={"content": content},
            source="desktop",
            session_id="session-1",
            created_at=90.0,
            expires_at=expires_at,
        )

    def approve(self, request=None, decision=None):
        if decision is not None:
            raise TypeError("The controller no longer accepts caller-supplied decisions")
        return self.controller.approve(
            self.request if request is None else request,
            user_confirmed=True,
        )

    def test_explicit_user_confirmation_is_required(self):
        with self.assertRaises(PermissionError):
            self.controller.approve(
                self.request,
                self.decision,
                user_confirmed=False,
            )

    def test_only_current_gateway_approval_decisions_can_be_approved(self):
        read_request = ActionRequest(
            request_id="read-request",
            capability="workspace.file.read",
            target="notes.txt",
            arguments={},
            source="desktop",
            session_id="session-1",
            created_at=90.0,
            expires_at=200.0,
        )
        with self.assertRaises(PermissionError):
            self.approve(request=read_request)

    def test_controller_does_not_accept_caller_supplied_decision(self):
        with self.assertRaises(TypeError):
            self.controller.approve(
                self.request,
                object(),
                user_confirmed=True,
            )

    def test_valid_approval_is_consumed_once(self):
        token = self.approve()
        self.assertTrue(self.store.consume(token, self.request))
        self.assertFalse(self.store.consume(token, self.request))

    def test_changed_target_is_rejected_and_token_is_burned(self):
        token = self.approve()
        changed = self.make_request(target="different.txt")
        self.assertFalse(self.store.consume(token, changed))
        self.assertFalse(self.store.consume(token, self.request))

    def test_changed_arguments_are_rejected(self):
        token = self.approve()
        changed = self.make_request(content="different content")
        self.assertFalse(self.store.consume(token, changed))

    def test_changed_source_is_rejected(self):
        token = self.approve()
        changed = ActionRequest(
            request_id=self.request.request_id,
            capability=self.request.capability,
            target=self.request.target,
            arguments=self.request.arguments,
            source="holopad",
            session_id=self.request.session_id,
            created_at=self.request.created_at,
            expires_at=self.request.expires_at,
        )
        self.assertFalse(self.store.consume(token, changed))

    def test_expired_approval_is_rejected(self):
        token = self.approve()
        self.clock.value += MAX_APPROVAL_LIFETIME_SECONDS + 1
        self.assertFalse(self.store.consume(token, self.request))

    def test_request_expiry_shortens_approval_lifetime(self):
        short_request = self.make_request(expires_at=110.0)
        short_decision = AuthorizationDecision(
            decision="ask",
            request_id=short_request.request_id,
            capability=short_request.capability,
            target=short_request.target,
            reason="User approval is required",
            requires_approval=True,
        )
        token = self.approve(short_request, short_decision)
        self.clock.value = 110.0
        self.assertFalse(self.store.consume(token, short_request))

    def test_invalid_token_is_rejected(self):
        self.assertFalse(self.store.consume("not-a-valid-token", self.request))
        self.assertFalse(self.store.consume("", self.request))

    def test_raw_token_is_not_stored(self):
        token = self.approve()
        self.assertNotIn(token, self.store._records)
        self.assertEqual(len(self.store._records), 1)

    def test_concurrent_consumption_only_succeeds_once(self):
        token = self.approve()
        barrier = threading.Barrier(3)
        results = []

        def consume():
            barrier.wait()
            results.append(self.store.consume(token, self.request))

        workers = [threading.Thread(target=consume) for _ in range(2)]
        for worker in workers:
            worker.start()
        barrier.wait()
        for worker in workers:
            worker.join(timeout=2)

        self.assertEqual(sorted(results), [False, True])

    def test_expired_request_cannot_be_approved(self):
        expired = self.make_request(expires_at=100.0)
        expired_decision = AuthorizationDecision(
            decision="ask",
            request_id=expired.request_id,
            capability=expired.capability,
            target=expired.target,
            reason="Approval required",
            requires_approval=True,
        )
        with self.assertRaises(ValueError):
            self.approve(expired, expired_decision)

    def test_overlong_request_cannot_be_approved(self):
        overlong = ActionRequest(
            request_id="request-1",
            capability="workspace.file.write",
            target="notes.txt",
            arguments={"content": "hello"},
            source="desktop",
            session_id="session-1",
            created_at=0.0,
            expires_at=200.0,
        )
        with self.assertRaises(ValueError):
            self.approve(overlong, self.decision)

    def test_unrepresentable_timestamp_cannot_be_approved(self):
        huge_timestamp = 10**1000
        invalid = ActionRequest(
            request_id="request-1",
            capability="workspace.file.write",
            target="notes.txt",
            arguments={"content": "hello"},
            source="desktop",
            session_id="session-1",
            created_at=huge_timestamp,
            expires_at=huge_timestamp + 1,
        )
        with self.assertRaises(ValueError):
            self.approve(invalid, self.decision)

    def test_controller_requires_an_approval_store(self):
        with self.assertRaises(TypeError):
            TrustedApprovalController(object(), self.gateway)


if __name__ == "__main__":
    unittest.main()
