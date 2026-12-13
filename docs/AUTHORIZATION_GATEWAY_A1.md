# A1 Authorization Gateway — First Code Prototype

Status: isolated authorization prototypes; not connected to Riley Core execution.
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

The request lifetime is capped at 120 seconds. Arguments are frozen after request construction. Medium- and high-risk capabilities require approval even if their underlying policy would otherwise allow them.

## One-use approval experiment

The new `riley/approvals.py` module adds a separate, process-local approval store:

- A `TrustedApprovalController` issues a token only after an explicit trusted-UI confirmation flag.
- Only requests whose gateway decision is `ask` can receive an approval.
- The token is random; only its SHA-256 hash is stored.
- The approval is bound to a fingerprint of the full request, including capability, target, arguments, source, session, and request lifetime.
- Tokens expire after at most 60 seconds or at the request's earlier expiry.
- Consumption is atomic and one-use. A mismatch burns the token instead of leaving it available for another attempt.
- The store is in memory only; restarting Riley invalidates outstanding approvals.

**Trust boundary:** the controller object and its `approve` method must remain exclusively in trusted UI code. Never expose them, or a user-confirmation flag, as a model-facing tool. The approval token is not an execution token. The caller must re-evaluate policy and use a separately reviewed executor.

## Important safety boundary

These are **not yet the complete runtime authorization gateway described in the architecture**.

- They do not execute file operations or device actions.
- They do not consult temporary or standing grants.
- They do not write audit events.
- They are not connected to HTTP routes, the browser, Home, or Holopad.
- The existing Core file-read and file-write protections have not been replaced or modified.

An `allow` result means only that the current policy evaluator permits the request at this decision stage. It is not an execution token and must not be used to bypass the existing Core checks.

## Why the prototypes are isolated

The existing Core has a separate one-time file-write preview token tied to the exact path and content, followed by path revalidation. The policy/grant modules are also not yet connected to the real file execution routes. Replacing those paths before the new design has a trusted approval controller and equivalent tests would weaken the current safety boundary.

These steps give us small, testable pieces without changing the running application.

## Test coverage

`tests/test_authorization.py` contains 18 focused tests covering:

- allowed in-workspace read decisions;
- write requests returning `ask`, without creating a file;
- path traversal and symlink escape denial;
- missing workspace denial;
- unknown and disabled capability denial;
- missing, extra, and incorrectly typed arguments;
- expired, future-dated, overlong, and unrepresentable timestamps (maximum lifetime: 120 seconds);
- empty target rejection;
- immutable request arguments after construction;
- medium/high-risk capabilities requiring approval;
- duplicate capability registration rejection.

`tests/test_approvals.py` contains 16 focused tests covering:

- explicit confirmation and approval-required decision checks;
- exact request identity matching;
- one-use consumption and replay rejection;
- target, argument, and source mismatch rejection;
- expiry and request-expiry handling;
- invalid tokens and token hashing;
- overlong and unrepresentable request rejection;
- concurrent consumption, ensuring only one caller succeeds.

The full GitHub Actions run passed all **74 repository tests** (40 existing, 18 authorization, and 16 approval tests), as well as Python syntax and browser JavaScript syntax checks. These tests verify isolated decision and approval components only; they do not prove that Core execution routes use them.

## Run the tests

From the repository root:

```bash
python -m unittest tests.test_authorization tests.test_approvals -v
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

## Next safe milestones

1. Review the decision and approval prototypes.
2. Add structured audit outcomes.
3. Design the trusted UI approval flow and verify it cannot be reached from model-facing tools.
4. Only after those pieces are tested, integrate one low-risk read-only Core operation while keeping the existing path checks.
5. Migrate file writes last, preserving preview, expiry, one-time use, and immediate path revalidation.

Do not merge this branch into Core until the user has reviewed it and integration tests demonstrate that no execution route bypasses authorization.
