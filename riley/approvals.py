"""One-use, in-memory approvals for the isolated Riley gateway prototype.

Only trusted UI code should construct or receive TrustedApprovalController.
Never expose it, its approve method, or its confirmation callback as a
model-facing tool. The controller re-evaluates policy before asking the UI to
confirm the exact request. Consuming an approval does not execute an action;
callers must re-evaluate policy and use a separately reviewed executor.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import hashlib
import hmac
import json
import math
import secrets
import threading
import time

from riley.authorization import (
    MAX_REQUEST_LIFETIME_SECONDS,
    ActionRequest,
    AuthorizationDecision,
    AuthorizationGateway,
)

MAX_APPROVAL_LIFETIME_SECONDS = 60


@dataclass(frozen=True)
class _ApprovalRecord:
    request_fingerprint: bytes
    expires_at: float


def _thaw_value(value: object) -> object:
    """Convert frozen request arguments into deterministic JSON containers."""
    if isinstance(value, Mapping):
        return {key: _thaw_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_value(item) for item in value]
    return value


def _fingerprint(request: ActionRequest) -> bytes:
    """Create a stable digest of every field that an approval is bound to."""

    if not isinstance(request, ActionRequest):
        raise TypeError("An ActionRequest is required")
    try:
        payload = {
            "request_id": request.request_id,
            "capability": request.capability,
            "target": request.target,
            "arguments": _thaw_value(request.arguments),
            "source": request.source,
            "session_id": request.session_id,
            "created_at": request.created_at,
            "expires_at": request.expires_at,
            "correlation_id": request.correlation_id,
        }
        encoded = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Request cannot be safely fingerprinted") from error
    return hashlib.sha256(encoded).digest()


class ApprovalStore:
    """Thread-safe, process-local store for one-use approval records."""

    def __init__(self, *, clock=time.time) -> None:
        self._clock = clock
        self._records: dict[str, _ApprovalRecord] = {}
        self._lock = threading.Lock()

    def _issue(
        self,
        request: ActionRequest,
        decision: AuthorizationDecision,
    ) -> str:
        if not isinstance(request, ActionRequest):
            raise TypeError("An ActionRequest is required")
        if not isinstance(decision, AuthorizationDecision):
            raise TypeError("An AuthorizationDecision is required")
        if decision.decision != "ask" or decision.requires_approval is not True:
            raise PermissionError("Only requests requiring user approval may be approved")
        if (
            decision.request_id != request.request_id
            or decision.capability != request.capability
            or decision.target != request.target
        ):
            raise ValueError("Approval decision does not match the request")

        text_fields = (
            request.request_id,
            request.capability,
            request.target,
            request.source,
            request.session_id,
        )
        if any(not isinstance(value, str) or not value.strip() for value in text_fields):
            raise ValueError("Request identity, source, session, and target are required")
        if not isinstance(request.arguments, Mapping):
            raise ValueError("Request arguments must be a mapping")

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
            raise ValueError("Invalid request lifetime")
        if request.expires_at - request.created_at > MAX_REQUEST_LIFETIME_SECONDS:
            raise ValueError("Request lifetime is too long")

        now = self._clock()
        if request.created_at > now or request.expires_at <= now:
            raise ValueError("Cannot approve an expired or not-yet-valid request")
        fingerprint = _fingerprint(request)
        expiry = min(float(request.expires_at), now + MAX_APPROVAL_LIFETIME_SECONDS)
        if expiry <= now:
            raise ValueError("Approval would already be expired")

        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        record = _ApprovalRecord(fingerprint, expiry)
        with self._lock:
            for old_hash, old_record in list(self._records.items()):
                if old_record.expires_at <= now:
                    del self._records[old_hash]
            self._records[token_hash] = record
        return token

    def consume(self, token: str, request: ActionRequest) -> bool:
        """Consume a token once, only for the exact request it was issued for."""

        if not isinstance(token, str) or not token:
            return False
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with self._lock:
            record = self._records.pop(token_hash, None)
        if record is None or record.expires_at <= self._clock():
            return False
        try:
            fingerprint = _fingerprint(request)
        except (TypeError, ValueError):
            return False
        return hmac.compare_digest(record.request_fingerprint, fingerprint)


class TrustedApprovalController:
    """UI-side facade; do not pass this object to model-facing capabilities."""

    def __init__(
        self,
        store: ApprovalStore,
        gateway: AuthorizationGateway,
        *,
        confirm: Callable[[ActionRequest, AuthorizationDecision], bool],
    ) -> None:
        if not isinstance(store, ApprovalStore):
            raise TypeError("An ApprovalStore is required")
        if not isinstance(gateway, AuthorizationGateway):
            raise TypeError("An AuthorizationGateway is required")
        if not callable(confirm):
            raise TypeError("A trusted UI confirmation callback is required")
        self._store = store
        self._gateway = gateway
        self._confirm = confirm

    def approve(self, request: ActionRequest) -> str:
        """Re-evaluate, then ask the trusted UI to confirm the exact request.

        The callback must display the proposal and obtain a real user response.
        Never wire it to model output or a model-facing tool.
        """

        # Never trust a caller-supplied decision object: it could be fabricated.
        # Re-evaluate against the controller's own gateway at approval time.
        decision = self._gateway.evaluate(request)
        if decision.decision != "ask" or decision.requires_approval is not True:
            raise PermissionError("The current gateway decision does not require approval")
        if self._confirm(request, decision) is not True:
            raise PermissionError("Trusted UI confirmation was not granted")
        # The UI may remain open while policy or capability state changes.
        # Re-evaluate after the user responds so stale approval cannot survive
        # a policy change during the confirmation dialog.
        refreshed = self._gateway.evaluate(request)
        if refreshed.decision != "ask" or refreshed.requires_approval is not True:
            raise PermissionError("The request is no longer eligible for approval")
        return self._store._issue(request, refreshed)
