# Riley Core — Integration and Safety Review

Review date: 2026-12-13
Reviewed branch: `feature/balanced-autonomy-foundation`
Purpose: identify integration work before adding Riley Home or Holopad capabilities.
This is a source review, not a runtime test or penetration test. The separate A2 review records subsequent remote changes and findings.

## Scope reviewed

- `riley/core.py`
- `riley/permissions.py`
- `riley/grants.py`
- `riley/standing_permissions.py`
- `tests/test_core.py`
- `tests/test_permissions.py`

## Findings

### 0. Persistent read-grant folder symlink check — fixed on the isolated gateway branch

A follow-up source review found that ReadPermissions.grant_folder() resolved the selected path before checking is_symlink(). The check therefore inspected the resolved destination rather than the user's original path. The isolated gateway branch now compares the normalized input path with its canonical resolved destination and rejects symlinked folders or symlinked parent components. Regression tests cover both cases. This fix is not merged into the user's local Core branch.

### 1. The policy modules are not yet the single runtime authorization gateway

The policy module describes itself as a decision-only layer and says a separate executor must enforce its decisions. The grant modules also describe themselves as policy-only. In the reviewed `riley/core.py`, file reads and writes use the Core's own `safe_path`, read-grant, and preview-token checks; the file write path does not call `permissions.decide`, `GrantStore.check`, or `StandingPermissions.check`.

**Why it matters:** there are currently two parallel permission concepts. Future Home, Holopad, and computer-control tools must not each invent their own approval rules.

**Recommended next step:** design one explicit action gateway that calls policy, checks temporary/standing grants, obtains trusted approval where required, executes only allowlisted actions, and writes an audit event. Migrate one capability at a time with tests; do not delete the current safeguards before equivalent tests pass.

### 2. The current Core file-write preview is a separate, one-time approval mechanism

The Core's `write_file` creates a short-lived, one-use token tied to an exact relative path and exact content. The approved write revalidates the workspace path. This is useful protection and must be preserved until a replacement has equivalent or stronger guarantees.

**Recommended next step:** keep this mechanism intact while the unified gateway is designed. Add tests for expiry, concurrent previews, symlink/path changes between preview and approval, and audit behavior before changing it.

### 3. Standing permissions are a policy prototype, not a complete execution boundary

The standing permission store persists exact-file or existing-folder write grants. Its module documentation says it must only be called by a trusted approval UI/controller. It does not itself perform writes, and the reviewed Core does not currently consult it in the file-write route.

**Recommended next step:** keep the trusted approval controller separate from model/tool calls. A model-generated request must never be able to call the approval method or set a trusted-confirmation flag.

### 4. The permission policy is deny-by-default for unknown action names

The policy has an explicit action allowlist and returns deny for unknown actions. Workspace actions require a valid target under the configured workspace. This is a strong foundation for future device capabilities.

**Recommended next step:** keep action names explicit and narrow (for example, `home.light.turn_on` for a specific allowed target), rather than adding broad capabilities such as `home.control` or `computer.execute`.

### 5. Existing tests cover important foundations but not the complete runtime boundary

The reviewed tests cover policy decisions, path traversal, symlink escape where supported, preview-token behavior, memory/history basics, and missing model configuration. They do not yet demonstrate that every actual execution route passes through one central authorization gateway, because that gateway is not integrated.

**Recommended next step:** before adding device actions, add integration tests proving that every execution path is denied by default, requires the right approval/grant, cannot exceed its scope, and records success/failure accurately.

## Architecture decision for Home and Holopad

- Riley Core remains the single identity, conversation, memory, and permission authority.
- Home and Holopad provide adapters, not independent permission systems.
- Audio, camera, projection, and device integrations are optional and disabled unless configured.
- External or model-produced content is untrusted input, never an approval signal.
- A wake word, voice match, routine name, or sensor event does not grant permission.
- No arbitrary shell, unrestricted network, or self-modifying code path is introduced.
- Preserve the current text-only path while new adapters are developed.

## Recommended implementation order

1. Complete H0 on the user's actual computer: inspect the working tree, compare local and remote branches, run the existing tests, and record the baseline.
2. Add tests around the current file-write and read-grant routes before refactoring.
3. Design the central authorization gateway and its trusted approval boundary.
4. Integrate one existing workspace operation through the gateway while preserving existing protections.
5. Only after tests pass, expose narrow Home or Holopad actions through the same gateway.
6. Add optional voice adapters independently; voice must not bypass authorization.

## Follow-up remote prototype status

The isolated feature/shared-authorization-gateway branch now contains a typed capability/decision prototype, deeply immutable request arguments, one-use request-bound approval tokens, metadata-only audit storage, and an audited decision wrapper that fails closed if the audit write fails. GitHub Actions run 49053046946 passed 101 tests. These pieces still do not replace Core route checks or provide a trusted browser approval boundary. See REMOTE_SECURITY_REVIEW_A2.md on that branch for remaining risks.

## Limitations of this review

- No code was executed; no tests were run.
- The local working tree was not available for inspection and may differ from GitHub.
- This is not a full security audit. Concurrency, browser UI behavior, dependency state, deployment configuration, and the complete repository history still need review on the user's computer.
