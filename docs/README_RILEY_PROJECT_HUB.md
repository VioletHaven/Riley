# Riley Project Hub

Status date: 2026-12-13
Planning branch: `feature/riley-home-blueprint`
Current available budget: $0.
Development pace: moderate, one small tested milestone at a time.

## Start here

1. Read the [Beginner-Friendly Development Roadmap](RILEY_DEVELOPMENT_ROADMAP.md) for the overall order of work.
2. Read the [Shared Architecture](RILEY_SHARED_ARCHITECTURE.md) to understand how Desktop, Home, and Holopad share one Core.
3. Use the [Core Integration Audit](RILEY_CORE_INTEGRATION_AUDIT.md) to understand why the permission gateway must be handled carefully.
4. Use the feature-specific designs below when we reach those milestones.

## Current project status

| Area | Status | Next meaningful step |
|---|---|---|
| Riley Core | Existing prototype | Verify local copy and run baseline tests (A0). |
| Shared authorization gateway | Isolated decision, approval, and audited-decision prototypes; 113 GitHub Actions tests passing; not integrated | Design trusted UI approval and route one read-only Core operation through the gateway after local baseline. |
| Riley Desktop | Existing interface | Preserve its behavior while Core foundations are improved. |
| Riley Home voice | Design only | Complete Core baseline, then optional manual push-to-talk layer. |
| Home initiative and routines | Design only | Wait until voice and authorization foundations are ready. |
| Smart-home integrations | Not connected | Evaluate Home Assistant only after gateway tests and local hardware review. |
| Holopad image inspection | Design only | Start with user-selected images after Core baseline. |
| Holopad diagrams / 3D | Planned | Build after image inspection is reliable. |
| Physical projection | Long-term concept | Measure work area and hardware geometry before considering purchases. |

## Design documents

- [Development roadmap](RILEY_DEVELOPMENT_ROADMAP.md) — phased plan, learning approach, and acceptance criteria.
- [Shared architecture](RILEY_SHARED_ARCHITECTURE.md) — one Core, capability gateway, interfaces, events, memory, and audit.
- [Core integration audit](RILEY_CORE_INTEGRATION_AUDIT.md) — current permission-system gaps and safe migration order.
- [Riley Home blueprint](RILEY_HOME_BLUEPRINT.md) — voice, initiative, routines, privacy, and home-device integration.
- [Home H1 voice design](RILEY_HOME_H1_VOICE_DESIGN.md) — first manual voice milestone.
- [Holopad technical design](RILEY_HOLOPAD_TECHNICAL_DESIGN.md) — object inspection, workshop guidance, visuals, and projection.

## Remote implementation experiment

The authorization and audit prototypes are isolated on [`feature/shared-authorization-gateway`](https://github.com/VioletHaven/Riley/tree/feature/shared-authorization-gateway).

- `riley/authorization.py` defines a narrow capability registry, action request, decision result, and policy evaluator.
- `riley/approvals.py` adds a short-lived, one-use approval token store bound to the exact request. Its controller re-evaluates requests itself and requires a trusted UI confirmation callback rather than accepting a caller-supplied decision or boolean confirmation flag.
- `riley/audit.py` adds a metadata-only SQLite audit log with an append/list API.
- `riley/authorization_service.py` records allow/ask/deny decisions before returning them; audit failures propagate (fail closed).
- Request arguments are recursively immutable, and unsupported non-JSON values are rejected.
- Persistent read grants now reject symlinked folder selections and symlinked parent paths.
- The Core HTTP handler's exact loopback Host/Origin checks are now tested against real local HTTP requests, including missing sessions, cross-origin requests, and invalid hosts.
- `tests/test_authorization.py`, `tests/test_approvals.py`, `tests/test_audit.py`, `tests/test_authorization_service.py`, and read-permission regression tests cover these additions.
- [A1 prototype notes](https://github.com/VioletHaven/Riley/blob/feature/shared-authorization-gateway/docs/AUTHORIZATION_GATEWAY_A1.md) explain the design, tests, and limitations.
- [A2 remote security review](https://github.com/VioletHaven/Riley/blob/feature/shared-authorization-gateway/docs/REMOTE_SECURITY_REVIEW_A2.md) records the symlink finding, remaining filesystem race/trusted-UI risks, and safe integration order.

These are not yet the runtime authorization gateway. They do not execute actions or consult existing grants. The approval controller is not connected to an actual trusted UI, and the audit log is not connected to Core routes. Neither should be exposed to model-facing tools. Existing Core protections remain unchanged.

## Remote validation

GitHub Actions runs Python syntax checks, the Python regression suite, and JavaScript syntax checks for the browser interfaces.

- The Home/Holopad planning branch passed all checks on its latest validated planning commit.
- The authorization prototype branch passed all checks with **113 Python tests**: 50 existing tests, 20 decision-layer tests, 20 approval tests, 16 audit tests, and 7 audited-gateway tests. The successful run is [GitHub Actions run 49053736262](https://github.com/VioletHaven/Riley/actions/runs/49053736262).
- The first workflow run exposed a faulty JavaScript extraction pattern; it was corrected, and the corrected workflow passed.
- These are GitHub-hosted Linux checks. They do not replace running Riley on the user's computer or checking the local working tree.

## First desktop session checklist

Do not start by installing packages, changing permissions, or rewriting code. First establish what is actually on the user's computer.

- [ ] Open the existing local Riley project folder.
- [ ] Check the current branch.
- [ ] Check for uncommitted changes.
- [ ] Preserve or back up local work before switching branches.
- [ ] Compare the local branch and files with the intended GitHub branch.
- [ ] Confirm Python version and active virtual environment.
- [ ] Run the existing test suite without changing source.
- [ ] Record the test summary and any failures.
- [ ] Check available CPU, RAM, GPU, microphone, speakers, and camera.
- [ ] Decide the first implementation task only after reviewing the baseline.

If local files differ from GitHub, stop and reconcile the differences before overwriting or switching anything.

## Prioritized backlog

### Priority 0 — Required foundations
- [ ] Verify local baseline and tests.
- [ ] Map Core message, memory, and file-access paths.
- [x] Build and remotely test the isolated A1 authorization decision prototype.
- [x] Build and remotely test one-use, request-bound approval tokens.
- [x] Build and remotely test the metadata-only audit log prototype.
- [x] Connect isolated gateway decisions to a metadata-only audit wrapper (not Core routes).
- [ ] Design and bind approval to a trusted UI session; do not expose approval methods to model-facing tools.
- [ ] Integrate one low-risk read-only operation through the gateway.
- [ ] Preserve and test existing file-write preview safeguards during any later migration.

### Priority 1 — First user-facing extensions
- [ ] Optional manual push-to-talk voice input/output.
- [ ] Clear microphone state, mute, and stop controls.
- [ ] User-selected image inspection for Holopad.
- [ ] Clear distinction between visual observation and uncertain inference.

### Priority 2 — Useful capabilities
- [ ] Local wake phrase.
- [ ] Quiet hours and balanced initiative.
- [ ] User-approved routines.
- [ ] Workshop diagrams and parts lists.
- [ ] Basic interactive 3D scene.

### Priority 3 — Hardware and integrations
- [ ] Home Assistant evaluation.
- [ ] One low-risk smart-light integration.
- [ ] Spotify and PlayStation feasibility review.
- [ ] Live camera session for Holopad.
- [ ] Projector calibration and physical mat prototype.

Do not treat backlog items as permission to skip dependencies. A feature moves forward only when its prerequisites and tests are satisfied.

## Learning notebook format

For each coding session, add a dated note under the existing learning area using this structure:

### Session: [short title]
- **Goal:** what we are building.
- **Why it matters:** where it fits into Riley.
- **New concepts:** plain-language explanations.
- **Files changed:** exact paths.
- **What changed:** short summary.
- **Tests:** commands run and actual results.
- **What I learned:** the user's own explanation or notes.
- **Challenge:** one small optional exercise.
- **Next step:** the next smallest task.

Keep explanations beginner-friendly. Introduce only the Python concepts needed for the current task. Do not claim a lesson is completed until the user has had a chance to understand and practice it.

## Working agreement

- Work on feature branches, not directly on `main`.
- Keep Home and Holopad optional; Core must run without their hardware or packages.
- No broad shell, filesystem, camera, or device permissions.
- No self-granted permissions or autonomous live-code changes.
- Do not store raw ambient audio or camera footage by default.
- No purchases are required for current milestones.
- No merge or pull request until the user has reviewed the changes.
- Report clearly whether a change is documentation, code, tested code, or an untested proposal.

## Next action

When the user is back at the desktop, begin with the [at-home verification checklist](AT_HOME_VERIFICATION_CHECKLIST.md). Until then, continue only with isolated code prototypes, design review, repository inspection, and changes that can be validated safely in GitHub Actions.
