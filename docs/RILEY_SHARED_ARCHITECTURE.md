# Riley Shared Architecture — Core, Home, and Holopad

Status: architecture proposal; documentation only. No runtime code is implemented by this document.
Target branch: `feature/riley-home-blueprint`
Date: 2026-12-12

## 1. The central design decision

Riley is one assistant with multiple ways to interact with the world—not three separate assistants.

- **Riley Core** owns identity, persona, reasoning, conversation context, approved memory, authorization, and audit.
- **Riley Desktop** is the existing computer-facing interface and workspace capability set.
- **Riley Home** adds voice, initiative, routines, and home-device adapters.
- **Riley Holopad** adds camera capture, object understanding, workshop planning, visual guidance, and projection.

Home and Holopad must not create their own independent identity, memory authority, permission policy, or unrestricted tool execution path. They ask Core to interpret requests and authorize capabilities. Their adapters handle the device-specific mechanics only.

“One Core” initially means one authoritative Core process and data store on the trusted host computer. Other devices should connect to that Core as clients. Do not create multiple writable copies of memory or attempt cross-device synchronization in the first milestone.

## 2. Logical architecture

```text
Desktop UI       Home voice/UI       Holopad surface UI
    |                  |                    |
    v                  v                    v
Desktop adapters   Home adapters       Holopad adapters
(files, UI)        (audio, routines)    (camera, vision, visuals)
    |                  |                    |
    +------------------+--------------------+
                       |
                       v
                RILEY CORE
        identity / persona / reasoning
        conversation / approved memory
        intent interpretation
        capability registry
        authorization gateway
        audit / truthful action status
                       |
             approved capability calls
                       |
                       v
              Narrow action adapters
       workspace | home devices | media
             camera session | display
```

This is a logical boundary diagram, not a claim that these modules or interfaces already exist.

## 3. Ownership boundaries

| Area | Authoritative owner | Rule |
|---|---|---|
| Identity and personality | Core | Interfaces may display or speak it; they do not define separate personalities. |
| Conversation context | Core | Interfaces submit messages with session metadata; they do not maintain competing canonical histories. |
| Long-term memory | Core | Memory writes follow the existing approval and memory policy. |
| Permissions and approvals | Core authorization gateway | An adapter or model cannot approve its own request. |
| Action execution | Narrow capability adapter | Executes only the exact authorized operation and scope. |
| Audit | Core | Every attempted action gets a structured outcome. |
| Audio capture and playback | Home | Audio is not a permission mechanism. |
| Camera capture and projection | Holopad | Images and visual observations are not permission signals. |
| Device-specific protocols | Integration adapters | Adapters expose narrow actions, never arbitrary device access. |
| User interface and physical controls | Each interface | Must provide clear active, muted, paused, error, and stop states where relevant. |

An adapter may validate its own technical inputs, but it must not independently decide that a user has granted permission.

## 4. The shared capability and authorization path

All actions with side effects must eventually pass through one Core-controlled path:

1. **Receive:** accept a typed request from an authenticated interface or internal scheduler.
2. **Normalize:** resolve it to a registered capability and validate arguments against that capability's schema.
3. **Scope:** identify the exact target and effect (for example, one named light, one workspace file, or one active camera session).
4. **Evaluate:** apply deny-by-default policy, current permissions, temporary grants, standing grants, and risk rules.
5. **Approve:** if required, ask through a trusted user interface. Approval must be specific to the action, target, arguments, and relevant time window.
6. **Revalidate:** immediately before execution, recheck the authorization and target conditions that could have changed.
7. **Execute:** call only the registered adapter operation. Never turn model text into a shell command or arbitrary network request.
8. **Record:** write an audit event for allowed, denied, failed, cancelled, and completed attempts.
9. **Report:** tell the user what happened based on the adapter's actual result, not on the model's expectation.

A model, prompt, web page, email, QR code, device name, wake word, camera observation, scheduled event, or routine must never be able to manufacture approval.

### Authorization request (conceptual)

A request should carry, at minimum:

- a unique request identifier;
- a registered capability name;
- validated arguments;
- requesting interface and session;
- target resource and requested scope;
- reason / user-visible explanation;
- creation time and expiry;
- correlation identifier for a routine or multi-step task, if applicable.

The authorization decision should return a clear outcome such as **deny**, **allow**, or **approval required**, plus a reason and the exact scope. These are conceptual fields, not a committed API or Python class design.

### Capability registry

Capabilities should be explicit, narrow, versioned, and disabled until configured. Examples:

- `workspace.file.read` for an allowed workspace path;
- `workspace.file.write` for an exact path and approved content;
- `home.light.turn_on` for a configured light or group;
- `home.scene.activate` for a named, user-approved scene;
- `media.spotify.play` for a supported playback request;
- `holopad.camera.capture` for an explicitly started capture session;
- `holopad.display.show_guidance` for rendering guidance on the selected display.

These names are examples, not currently implemented capabilities. Avoid broad permissions such as `home.control`, `camera.access`, `computer.execute`, or `filesystem.write_anywhere`.

The registry should describe each capability's argument schema, target scope, risk level, required approval, adapter, timeout, and whether it is available. If a capability is missing, disabled, malformed, or unavailable, fail closed.

## 5. Approval and trust boundary

The trusted approval controller must be separate from model-facing tools and adapters.

- The user sees the proposed action, exact target, meaningful arguments, and consequences.
- Approval is bound to that proposal; changing the target or arguments invalidates it.
- Expired, reused, cancelled, or mismatched approvals are rejected.
- A model cannot call an approval method, set a trusted-confirmation flag, or change permission storage.
- Standing grants are created only through a trusted user-controlled flow and remain limited to a defined resource and action.
- High-impact actions require fresh approval even if a broad routine or standing grant exists.
- Delete, rename, purchases, security changes, and physical machinery remain separately guarded; do not silently inherit write permission.

The existing one-time file-write preview and path revalidation in Core must remain in place until an integrated replacement has equivalent or stronger tested guarantees. The current permission modules are not yet a complete shared execution boundary; see `RILEY_CORE_INTEGRATION_AUDIT.md`.

## 6. Shared events, scheduling, and multi-step tasks

Use internal events for coordination, not as a second authorization system.

Examples include:

- `conversation.message_received`
- `home.wake_word_detected`
- `home.quiet_mode_changed`
- `routine.proposed`
- `holopad.capture_started`
- `holopad.object_hypothesis_ready`
- `capability.execution_finished`

Events should identify their source, timestamp, correlation ID, and minimal necessary payload. Treat event payloads as untrusted input. Receiving an event never authorizes a side effect.

The Home initiative scheduler may create a reminder or suggestion event. It may not directly execute device actions. A routine is a plan containing explicit capability requests; each step is authorized at execution time. If a step fails, times out, or is cancelled, stop or pause dependent steps and report partial completion accurately. Do not assume a multi-step routine is atomic or that earlier steps can always be undone.

Holopad sessions follow the same rule: camera observations can inform a plan, but physical actions remain user-controlled. A live camera session must have explicit start, pause, and stop controls.

## 7. Memory, files, and data locality

- Keep the existing Core memory/history store authoritative until a reviewed migration says otherwise.
- Do not create separate Home or Holopad long-term memory databases.
- Store device configuration and interface preferences separately from conversational memory, with explicit ownership and access controls.
- Store only what is needed. Raw audio and camera frames are not retained by default.
- Home wake-word processing should be local. Ordinary ambient audio must not be uploaded before activation.
- Holopad capture should begin only after explicit user action in early milestones; no continuous recording by default.
- Secrets and access tokens belong in local secret/configuration storage, never source control, browser code, logs, or memory.
- If remote access or multiple hosts are considered later, design authentication, encryption, revocation, conflict handling, and data residency before enabling it. Do not expose the local Core server publicly as a shortcut.

The initial deployment should favor a single trusted host and local network boundaries. Remote access is a separate security project, not an automatic consequence of adding phone or home interfaces.

## 8. Failure handling and user control

Every interface should make the system's state understandable.

- **Unavailable:** adapter or device is not configured or reachable; do not claim the action happened.
- **Denied:** policy rejected the request; give a brief, useful reason.
- **Approval required:** show the exact action and wait.
- **Running:** show or communicate that execution is in progress.
- **Succeeded:** report only after a verified success response.
- **Failed / timed out:** report uncertainty honestly; do not retry side effects blindly.
- **Cancelled:** stop queued work where possible and record what had already completed.

Provide a consistent stop/cancel mechanism. Stop speech immediately when requested. Cancel queued nonessential actions and active camera/audio sessions where possible. A stop request should not be blocked by a model response.

## 9. Audit event model

The Core audit trail should capture enough to answer “what did Riley attempt, why, under whose authority, and what happened?” without collecting unnecessary personal content.

Suggested fields:

- event ID and timestamp;
- request and correlation IDs;
- capability and target;
- requesting interface / source;
- decision and reason code;
- approval reference, if any;
- execution status and adapter result category;
- duration and timeout/cancellation information.

Do not log raw audio, full camera frames, secrets, or complete private conversations by default. Redact sensitive arguments. Audit storage access and retention should be reviewed before implementation.

## 10. Phased implementation and migration

Do not implement all of this in one change. The sequence below intentionally protects the existing working Core.

### A0 — Local baseline (required first)
- Inspect the user's local branch, uncommitted changes, and Python environment.
- Compare local files with the remote feature branch.
- Run the existing test suite and record results.
- Resolve any divergence before changing source code.

### A1 — Specify and test the gateway without replacing current protections
- Convert the conceptual request, decision, and audit fields into small typed structures.
- Add unit tests for unknown capabilities, malformed arguments, scope mismatch, expiry, replay, and deny-by-default behavior.
- Define the trusted approval controller boundary.
- Do not yet route real file writes or device actions through it.

### A2 — Integrate one low-risk existing operation
- Choose one read-only workspace operation first.
- Route it through the gateway while preserving existing path validation.
- Add integration tests proving that bypass paths are rejected.
- Keep the old path until parity is demonstrated.

### A3 — Migrate file writes carefully
- Preserve exact-path/content preview, one-time use, expiry, and immediate path revalidation.
- Add tests for concurrent previews, symlink changes, path changes, and audit outcomes.
- Remove duplicate authorization logic only after equivalent behavior is proven.

### A4 — Add interface adapters
- Add optional Home voice interfaces and Holopad image/visual interfaces without making their dependencies mandatory for Core.
- Interfaces submit requests; they do not execute privileged actions directly.

### A5 — Add one narrow external capability at a time
- Start with a reversible, low-risk integration.
- Keep each capability disabled until explicitly configured.
- Test denial, approval, timeout, device unavailability, cancellation, and verified success.
- Expand only after the previous capability is understood and tested.

### A6 — Consider multiple devices / remote access
- Only after the single-host design is reliable.
- Add authenticated clients, encrypted transport, revocable device identity, and carefully defined data synchronization.
- Keep one authoritative memory and authorization service unless a deliberate, tested replication design is adopted.

## 11. Required security and reliability tests

Before a capability is considered usable, tests should demonstrate:

- Unknown capability is denied.
- Invalid or extra arguments are rejected.
- A request cannot expand its target or scope after approval.
- Expired, replayed, cancelled, and mismatched approvals are rejected.
- Model output and untrusted external content cannot approve actions.
- Every execution route passes through the gateway.
- Adapter failure and timeout do not become false success.
- Retries cannot duplicate non-idempotent side effects.
- Audit records denial, approval, execution, failure, and cancellation without leaking secrets.
- Optional Home/Holopad packages are not required to start or test Core.
- Stop/cancel works even when an adapter or model is slow.

## 12. Explicit non-goals for the first implementation

- Multiple independent Riley agents with separately managed identities.
- Automatic synchronization of writable memory databases across devices.
- Public internet exposure or unauthenticated remote control.
- Arbitrary shell, unrestricted browser, or unrestricted network access.
- Autonomous code modification or self-granted permissions.
- Always-on cloud audio or continuous camera recording.
- Autonomous operation of physical tools or machinery.
- A large rewrite of Core before the existing baseline is understood.

## 13. Relationship to the other design documents

- `RILEY_HOME_BLUEPRINT.md` defines voice, initiative, routines, privacy, and home-device integration.
- `RILEY_HOME_H1_VOICE_DESIGN.md` defines the first optional, manually activated voice milestone.
- `RILEY_CORE_INTEGRATION_AUDIT.md` records the current source-level permission integration gap.
- `RILEY_HOLOPAD_TECHNICAL_DESIGN.md` defines object inspection, workshop guidance, visualization, and projection.

This document connects those plans. It does not supersede their milestone requirements or claim any feature is implemented.

## Immediate next step

When the user is back at the desktop, complete A0 before coding. Until then, keep work to design, learning notes, and source review on the isolated feature branch.
