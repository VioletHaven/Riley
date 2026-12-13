import tempfile
import unittest
from pathlib import Path

from riley.authorization import (
    ActionRequest,
    AuthorizationGateway,
    Capability,
    CapabilityRegistry,
)


class AuthorizationGatewayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.tmp.name) / "workspace"
        self.workspace.mkdir()
        self.gateway = AuthorizationGateway(
            str(self.workspace),
            clock=lambda: 100.0,
        )

    def tearDown(self):
        self.tmp.cleanup()

    def request(
        self,
        *,
        capability="workspace.file.read",
        target="notes.txt",
        arguments=None,
        created_at=90.0,
        expires_at=110.0,
    ):
        return ActionRequest(
            request_id="request-1",
            capability=capability,
            target=target,
            arguments={} if arguments is None else arguments,
            source="desktop",
            session_id="session-1",
            created_at=created_at,
            expires_at=expires_at,
        )

    def test_known_workspace_read_is_allowed_by_policy(self):
        result = self.gateway.evaluate(self.request())
        self.assertEqual(result.decision, "allow")
        self.assertFalse(result.requires_approval)
        self.assertEqual(result.target, "notes.txt")

    def test_workspace_write_requires_approval(self):
        result = self.gateway.evaluate(
            self.request(
                capability="workspace.file.write",
                arguments={"content": "hello"},
            )
        )
        self.assertEqual(result.decision, "ask")
        self.assertTrue(result.requires_approval)
        self.assertFalse((self.workspace / "notes.txt").exists())

    def test_path_escape_is_denied(self):
        result = self.gateway.evaluate(self.request(target="../outside.txt"))
        self.assertEqual(result.decision, "deny")
        self.assertIn("outside", result.reason.lower())

    def test_symlink_escape_is_denied(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        link = self.workspace / "linked"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable in this environment")
        result = self.gateway.evaluate(self.request(target="linked/secret.txt"))
        self.assertEqual(result.decision, "deny")

    def test_missing_workspace_is_denied(self):
        missing = self.workspace / "does-not-exist"
        gateway = AuthorizationGateway(str(missing), clock=lambda: 100.0)
        result = gateway.evaluate(self.request())
        self.assertEqual(result.decision, "deny")

    def test_unknown_capability_is_denied(self):
        result = self.gateway.evaluate(self.request(capability="computer.run_shell"))
        self.assertEqual(result.decision, "deny")
        self.assertEqual(result.reason, "Unknown capability")

    def test_missing_required_argument_is_denied(self):
        result = self.gateway.evaluate(
            self.request(capability="workspace.file.write")
        )
        self.assertEqual(result.decision, "deny")
        self.assertEqual(result.reason, "Missing required arguments")

    def test_extra_argument_is_denied(self):
        result = self.gateway.evaluate(
            self.request(arguments={"unexpected": "value"})
        )
        self.assertEqual(result.decision, "deny")
        self.assertEqual(result.reason, "Unsupported arguments")

    def test_wrong_argument_type_is_denied(self):
        result = self.gateway.evaluate(
            self.request(
                capability="workspace.file.write",
                arguments={"content": 123},
            )
        )
        self.assertEqual(result.decision, "deny")
        self.assertIn("argument type", result.reason.lower())

    def test_expired_request_is_denied(self):
        result = self.gateway.evaluate(
            self.request(created_at=80.0, expires_at=100.0)
        )
        self.assertEqual(result.decision, "deny")
        self.assertEqual(result.reason, "Request is not currently valid")

    def test_future_request_is_denied(self):
        result = self.gateway.evaluate(
            self.request(created_at=101.0, expires_at=120.0)
        )
        self.assertEqual(result.decision, "deny")

    def test_request_lifetime_is_bounded(self):
        result = self.gateway.evaluate(
            self.request(created_at=90.0, expires_at=211.0)
        )
        self.assertEqual(result.decision, "deny")
        self.assertEqual(result.reason, "Request lifetime is too long")

    def test_unrepresentable_timestamp_is_denied(self):
        huge_timestamp = 10**1000
        result = self.gateway.evaluate(
            self.request(
                created_at=huge_timestamp,
                expires_at=huge_timestamp + 1,
            )
        )
        self.assertEqual(result.decision, "deny")
        self.assertEqual(result.reason, "Invalid request lifetime")

    def test_empty_target_is_denied(self):
        result = self.gateway.evaluate(self.request(target=""))
        self.assertEqual(result.decision, "deny")

    def test_disabled_capability_is_denied(self):
        registry = CapabilityRegistry(
            (
                Capability(
                    name="workspace.file.read",
                    policy_action="workspace.read",
                    enabled=False,
                ),
            )
        )
        gateway = AuthorizationGateway(
            str(self.workspace),
            registry,
            clock=lambda: 100.0,
        )
        result = gateway.evaluate(self.request())
        self.assertEqual(result.decision, "deny")
        self.assertEqual(result.reason, "Capability is disabled")

    def test_medium_or_high_risk_capability_requires_approval(self):
        registry = CapabilityRegistry(
            (
                Capability(
                    name="workspace.file.read",
                    policy_action="workspace.read",
                    risk="high",
                ),
            )
        )
        gateway = AuthorizationGateway(
            str(self.workspace),
            registry,
            clock=lambda: 100.0,
        )
        result = gateway.evaluate(self.request())
        self.assertEqual(result.decision, "ask")
        self.assertTrue(result.requires_approval)

    def test_request_arguments_are_frozen(self):
        arguments = {"content": "original"}
        request = self.request(
            capability="workspace.file.write",
            arguments=arguments,
        )
        arguments["content"] = "changed"
        self.assertEqual(request.arguments["content"], "original")
        with self.assertRaises(TypeError):
            request.arguments["content"] = "later change"

    def test_nested_request_arguments_are_deeply_frozen(self):
        nested = {"options": ["one", {"enabled": True}]}
        request = self.request(arguments=nested)
        nested["options"][1]["enabled"] = False
        self.assertTrue(request.arguments["options"][1]["enabled"])
        with self.assertRaises(TypeError):
            request.arguments["options"][1]["enabled"] = False
        with self.assertRaises(AttributeError):
            request.arguments["options"].append("two")

    def test_request_arguments_reject_non_json_values(self):
        with self.assertRaises(ValueError):
            self.request(arguments={"bad": object()})
        with self.assertRaises(ValueError):
            self.request(arguments={1: "non-string key"})

    def test_duplicate_capability_registration_is_rejected(self):
        capability = Capability(
            name="workspace.file.read",
            policy_action="workspace.read",
        )
        registry = CapabilityRegistry((capability,))
        with self.assertRaises(ValueError):
            registry.register(capability)


if __name__ == "__main__":
    unittest.main()
