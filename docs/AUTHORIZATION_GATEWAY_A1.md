# A1 Authorization Gateway — First Code Prototype

Status: isolated decision-layer prototype; not connected to Riley Core execution.
Branch: `feature/shared-authorization-gateway`

## What this adds

The new `riley/authorization.py` module introduces four small pieces:

- `Capability`: an explicit description of one narrow action, its existing policy action, accepted arguments, and risk.
- `CapabilityRegistry`: an in-memory allowlist. Unknown or disabled capabilities are rejected.
- `ActionRequest`: the proposed capability, exact target, arguments, source/session identifiers, and request lifetime.
- `AuthorizationGateway`: validates the request and asks the existing deny-by-default policy for a decision.

The first registry contains only:

| Capability | Existing policy action | Expected result |
|---|---|---|
| `workspace.file.read` | `workspace.read` | Allow if the target is inside the configured workspace |
| `workspace.file.write` | `workspace.write` | Ask; it never writes a file |

## Important safety boundary

This is **not yet the complete authorization gateway described in the architecture**.

- It does not execute file operations or device actions.
- It does not issue, verify, or consume approvals.
- It does not consult temporary or standing grants.
- It does not write audit events.
- It is not connected to HTTP routes, the browser, Home, or Holopad.
- The existing Core file-read and file-write protections have not been replaced or modified.

An `allow` result means only that the current policy evaluator permits the request at this decision stage. It is not an execution token and must not be used to bypass the existing Core checks.

## Why the prototype is isolated

The existing Core has a separate one-time file-write preview token tied to the exact path and content, followed by path revalidation. The policy/grant modules are also not yet connected to the real file execution routes. Replacing those paths before the new design has a trusted approval controller and equivalent tests would weaken the current safety boundary.

This first step gives us a small, testable place to validate capability names, arguments, request lifetime, and workspace scope without changing the running application.

## Test coverage in this milestone

The new test module contains 18 focused tests covering:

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

The GitHub Actions run for this prototype passed all **58 repository tests** (40 existing tests plus 18 new authorization tests), as well as Python syntax and browser JavaScript syntax checks. These tests verify the decision layer only; they do not prove that Core execution routes use it.

## Run the tests

From the repository root:

```bash
python -m unittest tests.test_authorization -v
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
- A **deny-by-default allowlist** means a new action is unavailable until it is explicitly registered and reviewed.

## Next safe milestones

1. Review the prototype and its tests.
2. Add a separate trusted approval-controller design; do not expose approval methods to the model.
3. Add one-use, expiring approval records bound to the exact request, with replay and mismatch tests.
4. Add structured audit outcomes.
5. Only after those pieces are tested, integrate one low-risk read-only Core operation while keeping the existing path checks.
6. Migrate file writes last, preserving preview, expiry, one-time use, and immediate path revalidation.

Do not merge this branch into Core until the user has reviewed it and the integration tests demonstrate that no execution route bypasses authorization.
