"""One-use, in-memory approvals for the isolated Riley gateway prototype.

Only a trusted UI controller should receive TrustedApprovalController.
Never expose it, its approve method, or a trusted-confirmation flag as a
model-facing tool. Consuming an approval does not execute an action; callers
must re-evaluate policy and use a separately reviewed executor.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
import secrets
import threading
import time

from riley.authorization import ActionRequest, AuthorizationDecision

MAX_APPROVAL_LIFETIME_SECONDS = 60


@dataclass(frozen=True)
class _ApprovalRecord:
    request_fingerprint: bytes
    expires_at: float


def _fingerprint(request: ActionRequest) -> bytes:
    """Create a stable digest of every field that an approval is bound to."""

    if not isinstance(request, ActionRequest):
        raise TypeError("An ActionRequest is required")
    try:
        payload = {
            "request_id": request.request_id,
            "capability": request.capability,
            "target": request.target,
            "arguments": dict(request.arguments),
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

    def __init__(self, store: ApprovalStore) -> None:
        if not isinstance(store, ApprovalStore):
            raise TypeError("An ApprovalStore is required")
        self._store = store

    def approve(
        self,
        request: ActionRequest,
        decision: AuthorizationDecision,
        *,
        user_confirmed: bool = False,
    ) -> str:
        """Issue a token only after the trusted UI confirms the exact proposal."""

        if user_confirmed is not True:
            raise PermissionError("Explicit trusted UI confirmation is required")
        return self._store._issue(request, decision)
