"""Audited authorization decisions; deliberately no action executor.

The audit write happens before a decision is returned to a caller. If the
audit store is unavailable, evaluation raises so a future executor cannot
mistake an unrecorded decision for permission to proceed.
"""
from __future__ import annotations

import time
from uuid import uuid4

from riley.audit import AuditEvent, AuditLog
from riley.authorization import ActionRequest, AuthorizationDecision, AuthorizationGateway


class AuditedAuthorizationGateway:
    """Evaluate requests and durably record metadata before returning."""

    def __init__(
        self,
        gateway: AuthorizationGateway,
        audit_log: AuditLog,
        *,
        clock=time.time,
    ) -> None:
        if not isinstance(gateway, AuthorizationGateway):
            raise TypeError("An AuthorizationGateway is required")
        if not callable(getattr(audit_log, "record", None)):
            raise TypeError("An audit log with a record method is required")
        self.gateway = gateway
        self.audit_log = audit_log
        self._clock = clock

    @staticmethod
    def _validate_target_label(label: str, request: ActionRequest) -> None:
        if (
            not isinstance(label, str)
            or not label.strip()
            or len(label) > 128
            or label == request.target
            or any(character in label for character in ("/", "\\\\", ":", "\\x00", "\\n", "\\r"))
        ):
            raise ValueError("Use a short, non-path target label for the audit record")

    def evaluate(
        self,
        request: ActionRequest,
        *,
        target_label: str,
    ) -> AuthorizationDecision:
        """Return a decision only after its metadata event has been recorded.

        No arguments, prompt text, file contents, or approval tokens are
        copied into the audit event. A recording failure is propagated.
        """
        if not isinstance(request, ActionRequest):
            raise TypeError("An ActionRequest is required")
        self._validate_target_label(target_label, request)

        decision = self.gateway.evaluate(request)
        if decision.decision == "deny":
            status = "denied"
            reason_code = "authorization_denied"
        elif decision.decision == "ask":
            status = "approval_required"
            reason_code = "approval_required"
        elif decision.decision == "allow":
            status = "decision_allowed"
            reason_code = "policy_allowed"
        else:
            raise ValueError("Gateway returned an unsupported decision")

        event = AuditEvent(
            event_id=uuid4().hex,
            occurred_at=self._clock(),
            request_id=request.request_id,
            capability=request.capability,
            target_label=target_label,
            source=request.source,
            decision=decision.decision,
            status=status,
            reason_code=reason_code,
            correlation_id=request.correlation_id,
        )
        self.audit_log.record(event)
        return decision
