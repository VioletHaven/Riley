"""Shared authorization decision layer for Riley.

This is an A1 prototype only: it evaluates requests but does not approve,
execute, persist grants, or write audit events. Existing Core file protections
remain authoritative until a separately tested integration replaces them.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
import math
import time
from types import MappingProxyType
from typing import Literal

from riley.permissions import decide

Decision = Literal["allow", "ask", "deny"]
Risk = Literal["low", "medium", "high"]
MAX_REQUEST_LIFETIME_SECONDS = 120


@dataclass(frozen=True)
class Capability:
    """An explicitly registered, narrow operation Riley may consider."""

    name: str
    policy_action: str
    required_arguments: frozenset[str] = frozenset()
    optional_arguments: frozenset[str] = frozenset()
    argument_types: Mapping[str, type] = field(default_factory=dict)
    enabled: bool = True
    approval_required: bool = False
    risk: Risk = "low"

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Capability name is required")
        if not isinstance(self.policy_action, str) or not self.policy_action.strip():
            raise ValueError("Capability policy action is required")
        required = frozenset(self.required_arguments)
        optional = frozenset(self.optional_arguments)
        if required & optional:
            raise ValueError("An argument cannot be both required and optional")
        if any(not isinstance(name, str) or not name for name in required | optional):
            raise ValueError("Argument names must be non-empty strings")
        if not isinstance(self.argument_types, Mapping):
            raise ValueError("Argument types must be a mapping")
        argument_types = dict(self.argument_types)
        if not set(argument_types).issubset(required | optional):
            raise ValueError("Argument types may only describe declared arguments")
        if any(not isinstance(value, type) for value in argument_types.values()):
            raise ValueError("Argument type declarations must be Python types")
        if self.risk not in ("low", "medium", "high"):
            raise ValueError("Invalid capability risk")
        if not isinstance(self.enabled, bool) or not isinstance(self.approval_required, bool):
            raise ValueError("Capability flags must be booleans")
        object.__setattr__(self, "required_arguments", required)
        object.__setattr__(self, "optional_arguments", optional)
        object.__setattr__(self, "argument_types", MappingProxyType(argument_types))


class CapabilityRegistry:
    """In-memory allowlist of capabilities; unknown names never inherit access."""

    def __init__(self, capabilities: Iterable[Capability] = ()) -> None:
        self._capabilities: dict[str, Capability] = {}
        for capability in capabilities:
            self.register(capability)

    def register(self, capability: Capability) -> None:
        if not isinstance(capability, Capability):
            raise TypeError("Only Capability definitions may be registered")
        if capability.name in self._capabilities:
            raise ValueError(f"Capability already registered: {capability.name}")
        self._capabilities[capability.name] = capability

    def get(self, name: str) -> Capability | None:
        return self._capabilities.get(name)


@dataclass(frozen=True)
class ActionRequest:
    """A proposed action, including the exact target and validated arguments."""

    request_id: str
    capability: str
    target: str
    arguments: Mapping[str, object]
    source: str
    session_id: str
    created_at: float
    expires_at: float
    correlation_id: str | None = None

    def __post_init__(self) -> None:
        # Deep-freeze JSON-like arguments. A shallow mapping proxy is not
        # enough: nested lists/dicts could otherwise change after approval.
        if not isinstance(self.arguments, Mapping):
            raise TypeError("Request arguments must be a mapping")
        object.__setattr__(self, "arguments", _freeze_arguments(self.arguments))


def _freeze_value(value: object) -> object:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Request arguments must contain finite numbers")
        return value
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("Request argument keys must be strings")
        return MappingProxyType({key: _freeze_value(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_value(item) for item in value)
    raise ValueError("Request arguments must contain only JSON-compatible values")


def _freeze_arguments(arguments: Mapping[str, object]) -> Mapping[str, object]:
    if any(not isinstance(key, str) for key in arguments):
        raise ValueError("Request argument keys must be strings")
    return MappingProxyType({key: _freeze_value(value) for key, value in arguments.items()})


@dataclass(frozen=True)
class AuthorizationDecision:
    """A policy outcome only; 'allow' is not an execution token."""

    decision: Decision
    request_id: str
    capability: str
    target: str
    reason: str
    requires_approval: bool = False


def default_registry() -> CapabilityRegistry:
    """Return the deliberately small initial Core capability allowlist."""

    return CapabilityRegistry(
        (
            Capability(
                name="workspace.file.read",
                policy_action="workspace.read",
                risk="low",
            ),
            Capability(
                name="workspace.file.write",
                policy_action="workspace.write",
                required_arguments=frozenset({"content"}),
                argument_types={"content": str},
                approval_required=True,
                risk="medium",
            ),
        )
    )


class AuthorizationGateway:
    """Validate a request and evaluate existing deny-by-default policy.

    This class deliberately has no approval or execution method. A trusted
    approval controller and a narrow executor must be designed separately.
    """

    def __init__(
        self,
        workspace: str,
        registry: CapabilityRegistry | None = None,
        *,
        clock=time.time,
    ) -> None:
        self.workspace = workspace
        self.registry = registry if registry is not None else default_registry()
        self._clock = clock

    @staticmethod
    def _denied(request: ActionRequest, reason: str) -> AuthorizationDecision:
        return AuthorizationDecision(
            decision="deny",
            request_id=request.request_id,
            capability=request.capability,
            target=request.target,
            reason=reason,
        )

    def evaluate(self, request: ActionRequest) -> AuthorizationDecision:
        """Return deny, ask, or allow without performing any side effect."""

        if not isinstance(request, ActionRequest):
            raise TypeError("An ActionRequest is required")

        text_fields = (
            request.request_id,
            request.capability,
            request.target,
            request.source,
            request.session_id,
        )
        if any(not isinstance(value, str) or not value.strip() for value in text_fields):
            return self._denied(request, "Request identity, source, session, and target are required")
        if not isinstance(request.arguments, Mapping):
            return self._denied(request, "Arguments must be a mapping")

        valid_timestamps = (
            not isinstance(request.created_at, bool)
            and not isinstance(request.expires_at, bool)
            and isinstance(request.created_at, (int, float))
            and isinstance(request.expires_at, (int, float))
        )
        if valid_timestamps:
            try:
                valid_timestamps = (
                    math.isfinite(float(request.created_at))
                    and math.isfinite(float(request.expires_at))
                )
            except (OverflowError, TypeError, ValueError):
                valid_timestamps = False
        if not valid_timestamps or request.expires_at <= request.created_at:
            return self._denied(request, "Invalid request lifetime")
        if request.expires_at - request.created_at > MAX_REQUEST_LIFETIME_SECONDS:
            return self._denied(request, "Request lifetime is too long")

        now = self._clock()
        if request.created_at > now or now >= request.expires_at:
            return self._denied(request, "Request is not currently valid")

        capability = self.registry.get(request.capability)
        if capability is None:
            return self._denied(request, "Unknown capability")
        if not capability.enabled:
            return self._denied(request, "Capability is disabled")

        supplied = set(request.arguments)
        allowed = capability.required_arguments | capability.optional_arguments
        missing = capability.required_arguments - supplied
        extra = supplied - allowed
        if missing:
            return self._denied(request, "Missing required arguments")
        if extra:
            return self._denied(request, "Unsupported arguments")
        for name, expected_type in capability.argument_types.items():
            if name in request.arguments and not isinstance(request.arguments[name], expected_type):
                return self._denied(request, f"Invalid argument type: {name}")

        policy = decide(
            capability.policy_action,
            target=request.target,
            workspace=self.workspace,
        )
        if policy.decision == "deny":
            return self._denied(request, policy.reason)

        decision: Decision = policy.decision
        requires_approval = (
            decision == "ask"
            or capability.approval_required
            or capability.risk in ("medium", "high")
        )
        if requires_approval and decision == "allow":
            decision = "ask"

        return AuthorizationDecision(
            decision=decision,
            request_id=request.request_id,
            capability=request.capability,
            target=request.target,
            reason=policy.reason if not requires_approval else "User approval is required",
            requires_approval=requires_approval,
        )
