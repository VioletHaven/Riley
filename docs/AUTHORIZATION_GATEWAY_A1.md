# A1 Authorization Gateway — First Code Prototype

Status: isolated authorization and audit prototypes; not connected to Riley Core execution.
Branch: `feature/shared-authorization-gateway`

## Decision layer

The new `riley/authorization.py` module introduces:

- `Capability`: an explicit description of one narrow action, its existing policy action, accepted arguments, and risk.
- `CapabilityRegistry`: an in-memory allowlist. Unknown or disabled capabilities are rejected.
- `ActionRequest`: the proposed capability, exact target, arguments, source/session identifiers, and request lifetime.
- `AuthorizationGateway`: validates the request and asks the existing deny-by-default policy for a decision.

The first registry contains only:

| Capability | Existing policy action | Expected result |
|---|---|---|
| `workspace.file.read` | `workspace.read` | Allow if the target is inside the configured workspace |
| `workspace.file.write` | `workspace.write` | Ask; it never writes a file |

The request lifetime is capped at 120 seconds. Arguments are recursively frozen after request construction; only JSON-compatible values with string keys are accepted. This prevents nested lists or dictionaries from changing after an approval fingerprint is created. Medium- and high-risk capabilities require approval even if their underlying policy would otherwise allow them.

## One-use approval experiment

The new `riley/approvals.py` module adds a separate, process-local approval store:

- A `TrustedApprovalController` owns its gateway and re-evaluates the exact request at approval time.
- It requires a trusted UI confirmation callback that receives the request and fresh gateway decision. There is no caller-supplied `user_confirmed=True` flag or caller-supplied decision object.
- The callback must display the exact proposal and obtain a real user response; it must never be wired to model output or exposed as a model-facing tool. After the user responds, the controller evaluates the request again so a policy change while the dialog was open invalidates the approval.
- Only requests whose gateway decision is `ask` can receive an approval.
- The token is random; only its SHA-256 hash is stored.
- The approval is bound to a fingerprint of the full request, including capability, target, arguments, source, session, and request lifetime.
- Tokens expire after at most 60 seconds or at the request's earlier expiry.
- Consumption is atomic and one-use. A mismatch burns the token instead of leaving it available for another attempt.
- The store is in memory only; restarting Riley invalidates outstanding approvals.

**Trust boundary:** the controller and callback must remain exclusively in trusted UI code. The callback must be a real UI confirmation path, not a model tool or a boolean derived from model output. The controller re-evaluates policy itself. The approval token is not an execution token; a separately reviewed executor must still revalidate policy and scope.

## Structured audit experiment

The new `riley/audit.py` module adds a separate SQLite audit log with a deliberately limited metadata-only event model.

- Records request ID, capability, safe target label, source, decision, status, reason code, timestamp, and optional duration/correlation ID.
- Does not define fields for prompts, file contents, arguments, audio, images, credentials, or approval tokens.
- Requires callers to provide a short, user-safe target label.
- Validates decisions and status values, field lengths, timestamps, and durations.
- Exposes append and list operations only; duplicate event IDs are rejected.
- Uses a file-backed SQLite database so records persist across instances.

The new `riley/authorization_service.py` module now connects gateway decisions to this audit log without executing actions. It records `allow`, `ask`, and `deny` outcomes using a short non-path target label, stable reason codes, and metadata only. The decision is returned only after the audit write succeeds; an audit-storage failure propagates and therefore blocks a caller from treating the decision as usable. This is still not connected to Core routes or action execution. The log is append-only through this module's API, not a tamper-proof ledger; file permissions, backups, and retention need review before integration.

## Important safety boundary

These are **not yet the complete runtime authorization gateway described in the architecture**.

- They do not execute file operations or device actions.
- They do not consult temporary or standing grants.
- The approval controller is not connected to an actual trusted UI.
- The audited gateway is not connected to Core routes.
- They are not connected to the browser, Home, or Holopad.
- The existing Core file-read and file-write protections have not been replaced or modified.

An `allow` result means only that the current policy evaluator permits the request at this decision stage. It is not an execution token and must not be used to bypass the existing Core checks.

## Why the prototypes are isolated

The existing Core has a separate one-time file-write preview token tied to the exact path and content, followed by path revalidation. The policy/grant modules are also not yet connected to the real file execution routes. Replacing those paths before the new design has a trusted approval controller and equivalent tests would weaken the current safety boundary.

These steps give us small, testable pieces without changing the running application.

## Test coverage

`tests/test_authorization.py` contains 20 focused tests covering:

- allowed in-workspace read decisions;
- write requests returning `ask`, without creating a file;
- path traversal and symlink escape denial;
- missing workspace denial;
- unknown and disabled capability denial;
- missing, extra, and incorrectly typed arguments;
- expired, future-dated, overlong, and unrepresentable timestamps (maximum lifetime: 120 seconds);
- empty target rejection;
- deeply immutable request arguments, including nested dictionaries/lists;
- rejection of non-JSON values and non-string argument keys;
- medium/high-risk capabilities requiring approval;
- duplicate capability registration rejection.

`tests/test_approvals.py` contains 20 focused tests covering:

- trusted UI callback confirmation of the exact request;
- gateway re-evaluation inside the controller, both before and after user confirmation;
- rejection of caller-supplied decision objects;
- one-use consumption and replay rejection;
- target, argument, and source mismatch rejection;
- expiry and request-expiry handling;
- invalid tokens and token hashing;
- overlong and unrepresentable request rejection;
- concurrent consumption, ensuring only one caller succeeds.

`tests/test_audit.py` contains 16 tests covering persistence, ordering, duplicate IDs, input validation, metadata-only fields, allowed-decision status, and bounded listing.

`tests/test_authorization_service.py` contains 7 tests covering recorded allow/ask/deny outcomes, metadata-only logging, path-safe target labels, and fail-closed behavior when the audit store is unavailable.

The existing read-permission tests now also verify that a symlinked folder and a folder reached through a symlinked parent cannot receive a persistent read grant.

The latest GitHub Actions run passed all **105 repository tests** (42 existing, 20 authorization, 20 approval, 16 audit, and 7 audited-gateway tests), as well as Python syntax and browser JavaScript syntax checks. The run is recorded as successful in GitHub Actions (run `49053407409` (the latest approval-policy revalidation changes are awaiting their own CI run)). These tests verify isolated decision, approval, and audit components only; they do not prove that Core execution routes use them.

## Run the tests

From the repository root:

```bash
python -m unittest tests.test_authorization tests.test_approvals tests.test_audit tests.test_authorization_service -v
```

Or run the complete suite:

```bash
python -m unittest discover -s tests -v
```

## Beginner notes

- A **class** groups related data and functions.
- A **dataclass** creates a class mainly used to hold structured data.
- A **registry** is a controlled list of supported capabilities.
- A **mapping** is a collection of key/value pairs, like a dictionary.
- A **hash** is a one-way fingerprint used here to avoid storing raw approval tokens.
- A **lock** makes token consumption atomic when multiple requests arrive at once.
- A **database table** stores related records in rows with named columns.

## Next safe milestones

1. Review the decision, approval, and audit prototypes, including the new fail-closed audit wrapper.
2. Design the trusted UI approval flow and verify it cannot be reached from model-facing tools.
3. Keep the audited gateway isolated until a trusted UI/controller and executor boundary can be tested together.
4. Only after those pieces are tested, integrate one low-risk read-only Core operation while keeping the existing path checks.
5. Migrate file writes last, preserving preview, expiry, one-time use, and immediate path revalidation.

Do not merge this branch into Core until the user has reviewed it and integration tests demonstrate that no execution route bypasses authorization.
