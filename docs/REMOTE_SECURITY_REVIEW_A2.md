# A2 Remote Security Review — Current Core and Gateway Prototypes

Status: remote source review completed; one read-grant symlink validation defect fixed and regression-tested.
Scope: repository source on `feature/balanced-autonomy-foundation` compared with isolated work on `feature/shared-authorization-gateway`.
This is a source review, not a penetration test or a local-machine verification.

## Changes completed

### Read-grant folder canonicalization

The previous `ReadPermissions.grant_folder()` resolved the selected folder and then checked `path.is_symlink()`. Because resolving a symlink produces its destination, that check could no longer detect that the user had selected a symlink.

The gateway branch now:
- retains the original input path;
- resolves it to a canonical destination;
- compares the normalized input path with the canonical destination;
- rejects the selected folder if it or any parent component traverses a symlink;
- has regression tests for a symlinked folder and a folder beneath a symlinked parent.

### Local HTTP session and origin checks

The Core handler's exact Host and Origin allowlists now derive the port from the server instance instead of hard-coding 8765 in the handler. The production entry point still binds to 127.0.0.1:8765; deriving the port also allows the HTTP tests to use an ephemeral loopback port without weakening the exact host/origin match. Regression tests now exercise authenticated local GET and POST, missing session cookies, missing Origin, cross-origin requests, invalid Host values, and ensure rejected POST requests never call the model provider.

### Audited authorization decisions

`riley/authorization_service.py` provides a narrow wrapper around the isolated decision gateway:
- evaluates a request using the existing deny-by-default policy;
- records allow, ask, and deny outcomes;
- requires a short, non-path target label;
- records only event metadata, not request arguments, prompt text, file contents, or approval tokens;
- returns the decision only after the audit write succeeds;
- propagates audit-storage errors so a caller cannot proceed on an unrecorded decision.

This wrapper is not called by Core routes and performs no action execution.

## Findings still requiring local or later engineering work

### 1. Filesystem check/use races

Core validates paths and then performs filesystem operations. A separate local process with the ability to alter the workspace concurrently could potentially change a directory or symlink between validation and open/write. The existing preview token is bound to the exact path and content and the path is rechecked before writing, which is useful protection, but it is not a complete defense against every filesystem race.

Before enabling broader write access, design and test platform-appropriate descriptor-relative operations / no-follow behavior, atomic replacement, and immediate revalidation. Windows and POSIX behavior must both be tested on real supported machines.

### 2. Trusted approval boundary

The current browser prototype uses explicit confirmation dialogs and same-origin local API requests. The server's approval routes still accept a boolean approval field from the local browser request. The isolated approval controller now re-evaluates requests through its own gateway and requires an injected confirmation callback. It no longer accepts a caller-supplied decision object or a boolean confirmation flag. It also re-evaluates policy after the confirmation callback returns, preventing a stale approval if capability or workspace policy changes while the dialog is open. The callback still must be implemented as a trusted UI that visibly presents the exact proposal; the controller is not connected to Core routes or a hardened browser session.

Do not expose controller methods, confirmation flags, or approval-token issuance to model-facing tools. A future integration must bind the human confirmation to the exact request fingerprint and UI session, and must not allow model-generated content to manufacture confirmation.

### 3. Audit durability and tamper resistance

The metadata-only audit log is file-backed and rejects duplicate event IDs, but it is not tamper-proof. A process with write access to the database file can alter or delete records. Before production use, decide on file permissions, retention, backup, corruption handling, and whether stronger integrity protection is warranted.

### 4. No integrated executor boundary yet

The existing Core file-read/write routes still use their existing checks. The policy module, temporary grants, standing grants, A1 authorization gateway, approval prototype, and audit wrapper are not yet one unified runtime boundary. Do not replace existing checks until an integration test proves every route uses the same authorization path and cannot bypass it.

### 5. Local runtime and device checks

The repository's GitHub Actions tests do not validate the user's local Windows installation, actual workspace contents, browser behavior on their machine, microphone/camera hardware, or projector calibration. Those checks remain for an at-home session.

## Current verification

GitHub Actions run `49053736262` completed successfully:
- Python syntax compilation;
- all 113 repository unit tests (including the post-confirmation policy revalidation change);
- browser JavaScript syntax checks.

The suite includes symlink read-grant tests, audited authorization service tests, controller-owned gateway re-evaluation / trusted confirmation callback tests, and HTTP session/origin/host rejection tests. Passing tests are not a penetration test and do not establish that the gateway is integrated into Core.

## Safe next steps

1. Design a trusted UI approval protocol bound to a single-use request fingerprint and session.
2. Add an integration test harness around the actual Core HTTP routes, with fake filesystem/model providers.
3. Migrate one read-only route through the audited gateway while retaining its existing path validation.
4. Prove unauthenticated, cross-origin, stale-token, replay, changed-target, and audit-failure requests cannot reach an executor.
5. Only then consider write integration, after filesystem race mitigations are designed and tested.
