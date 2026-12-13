# Riley Development Roadmap — Beginner-Friendly Build Plan

Status: working roadmap; planning only. No application code is implemented by this document.
Target branch: `feature/riley-home-blueprint`
Date: 2026-12-12
Budget assumption: $0 for the current phase.
Pace: moderate, small milestones, learn while building.

## 1. The destination

Build one Riley with one identity, one authoritative memory system, and one permission system, accessible through several interfaces:

- **Riley Core:** the foundation—conversation, reasoning, identity, memory, permissions, and audit.
- **Riley Desktop:** the existing computer interface and approved workspace abilities.
- **Riley Home:** voice conversations, a custom wake phrase later, balanced initiative, routines, and smart-home integrations.
- **Riley Holopad:** object inspection, workshop help, diagrams, 3D views, and eventually projection onto a physical mat.

The interfaces are not separate assistants. They are different ways to interact with the same Core.

## 2. Rules for how we build

1. **Protect the working version.** Do not experiment directly on `main`. Work on feature branches.
2. **Check before changing.** Compare the local repository with GitHub before source-code work. Your local copy may contain changes that are not on GitHub.
3. **One small change at a time.** Make one understandable change, explain it, test it, and record what happened.
4. **Keep Core usable by itself.** Microphones, cameras, projectors, and smart-home libraries must remain optional.
5. **Keep permissions centralized.** Home and Holopad must never invent their own approval systems or bypass Core.
6. **Fail safely.** Unknown actions are denied. A model suggestion is not approval. Never report an action as successful without evidence.
7. **No purchases for now.** Use existing hardware and free software. Evaluate hardware only after a software prototype proves what is actually needed.
8. **No unreviewed self-modification.** Riley may suggest improvements, but it cannot rewrite its own live code or grant itself new permissions.
9. **Keep a learning record.** Explain new code concepts in plain language and add small challenges so the user can practice.
10. **Be honest about testing.** A change is not "tested" just because it was written or committed to GitHub.

## 3. The roadmap at a glance

| Phase | Main goal | What we will have at the end |
|---|---|---|
| 0 | Establish a trustworthy baseline | Known local branch, clean backup, test results |
| 1 | Understand and document Core | A clear map of how the current Riley works |
| 2 | Build the shared authorization gateway | One tested place for action permission decisions |
| 3 | Connect one existing Core capability | A real operation safely uses the gateway |
| 4 | Add optional voice foundations | Manual push-to-talk conversation, no wake word yet |
| 5 | Add Home behavior | Local wake phrase, quiet mode, initiative, routines |
| 6 | Start Holopad software | User-selected image inspection and object discussion |
| 7 | Add visual workshop guidance | Diagrams, parts lists, and simple 3D scenes |
| 8 | Add real-world integrations | Home Assistant and carefully selected devices |
| 9 | Build the physical Holopad | Camera, mat, projector, calibration, live guidance |
| 10 | Reliability and long-term improvements | Strong tests, recovery, documentation, and portfolio-quality releases |

Phases can overlap only when their dependencies are satisfied. The permission gateway and Core baseline come before actions that affect devices or the physical world.

## 4. Phase 0 — Establish the local baseline

**When:** first session at the desktop.

### Tasks
- Open the local Riley repository.
- Check the current branch and working-tree status.
- Make a backup or preserve uncommitted work before switching branches.
- Compare the local files with `feature/balanced-autonomy-foundation` and `feature/riley-home-blueprint`.
- Confirm the Python version and environment.
- Run the existing test suite without changing code.
- Record failures exactly as they appear; do not assume every failure is caused by our new work.

### Completion checklist
- [ ] Local changes are preserved.
- [ ] We know which branch contains the current working copy.
- [ ] We know whether local files differ from GitHub.
- [ ] Existing tests have been run and results recorded.
- [ ] A safe working branch has been selected.

**Do not skip this phase.** The GitHub branch is not proof that it matches the files on the user's computer.

## 5. Phase 1 — Understand the current Core

Before changing the architecture, make a simple map of the code that already exists.

### Tasks
- Trace how a user message enters Core and how a response is returned.
- Identify where conversation history and memory are stored.
- Trace the current read and write paths.
- Identify how the browser interface talks to the local server.
- Identify where model/provider settings are read.
- Map the existing tests to the features they protect.

### Learning concepts
- A Python module is a file that groups related code.
- A function performs a defined task.
- An argument is information passed into a function.
- A return value is what a function gives back.
- A test checks whether code behaves as expected.

### Completion checklist
- [ ] We can explain the message-to-response path.
- [ ] We can explain where memory/history live.
- [ ] We can explain how file access is currently protected.
- [ ] We know which tests protect those behaviors.
- [ ] No existing behavior has been changed just to make the architecture look cleaner.

## 6. Phase 2 — Design and test the shared authorization gateway

This is the most important shared foundation for Home and Holopad.

The current repository has useful permission and grant prototypes, but the source review found that they are not yet one integrated execution boundary. The existing Core file-write preview has its own safeguards. We must preserve those safeguards while designing the shared gateway.

### Tasks
1. Define a small, typed action request.
2. Define a capability registry containing only explicitly supported actions.
3. Validate action names and arguments.
4. Apply deny-by-default policy and exact target scope.
5. Define how a trusted UI asks the user for approval.
6. Define short-lived, one-use approvals and how they are revalidated.
7. Define a consistent audit event for allowed, denied, failed, and cancelled actions.
8. Add unit tests before connecting real actions.

### Beginner learning concepts
- A dictionary stores related values under named keys.
- A class groups data and behavior into one object.
- A type/schema describes what data is allowed.
- An allowlist names the small set of things a system may do.
- Deny-by-default means an action is rejected unless it is explicitly supported and authorized.

### Required tests
- Unknown action is denied.
- Invalid or extra arguments are rejected.
- A request cannot change its target after approval.
- Expired or reused approval is rejected.
- Model output cannot approve its own request.
- Audit records the outcome without exposing secrets.

### Completion checklist
- [ ] Gateway behavior is covered by unit tests.
- [ ] Approval is controlled by trusted user interaction, not model output.
- [ ] Existing file-write protections remain untouched.
- [ ] No Home or Holopad device action is enabled yet.

## 7. Phase 3 — Move one existing Core capability through the gateway

Start with a low-risk, read-only workspace operation.

### Tasks
- Select one existing read operation.
- Route it through the gateway.
- Keep the existing path validation.
- Add tests proving there is no alternate route around authorization.
- Compare old and new behavior.
- Only then plan the next capability.

File writes come later. Preserve the existing exact-path/content preview, one-time token, expiry, and immediate path revalidation until the replacement has equivalent or stronger tested protection.

### Completion checklist
- [ ] The chosen operation uses the gateway.
- [ ] Tests prove unauthorized requests cannot execute.
- [ ] Existing Core behavior still works.
- [ ] No broad file or shell permission has been introduced.

## 8. Phase 4 — Add optional voice foundations

Begin with manual push-to-talk. Do not start with an always-listening microphone.

### Tasks
- Define a voice input adapter and a voice output adapter.
- Add a manual start/stop control.
- Show clear states: idle, recording, transcribing, thinking, speaking, muted, and error.
- Connect speech transcription to the same Core message path used by text.
- Connect spoken responses to Core's normal response.
- Keep audio libraries optional so Core still starts without them.
- Test using fake audio providers before choosing real local engines.

### Privacy requirements
- No ambient audio upload before activation.
- No raw audio retention by default.
- Show when the microphone is active.
- Provide a clear stop and mute control.
- Do not let voice recognition authorize actions.

### Completion checklist
- [ ] User can start and stop a voice turn manually.
- [ ] Core receives the transcription as an ordinary user message.
- [ ] Riley can speak a response.
- [ ] Voice failures do not crash text-based Riley.
- [ ] No wake-word or smart-home action is required yet.

## 9. Phase 5 — Build Riley Home behavior

Only after basic voice works reliably.

### H5.1 — Local wake phrase
- Choose the custom phrase with the user.
- Evaluate local wake-word options against actual computer hardware.
- Add physical/visible mute and listening state.
- Test false activations and muted behavior.
- Keep the manual push-to-talk fallback.

### H5.2 — Balanced initiative
- Add quiet hours and do-not-disturb.
- Add user-configured reminders and follow-ups.
- Add cooldowns so Riley does not constantly interrupt.
- Begin with suggestions and speech only.
- Test that scheduled events cannot execute device actions.

### H5.3 — Routines
- Let the user define named routines such as "goodnight", "movie night", or "gaming mode".
- Show the exact steps before saving.
- Check permission for every action at execution time.
- Support preview, cancellation, and an action summary.
- Do not assume a routine succeeded if a device did not confirm it.

### Completion checklist
- [ ] Wake phrase is processed locally.
- [ ] Quiet mode and stop behavior work.
- [ ] Initiative respects schedules and cooldowns.
- [ ] Routines show their exact actions.
- [ ] Each side effect uses the shared authorization gateway.

## 10. Phase 6 — Start Riley Holopad with no-cost image inspection

Start with a picture the user deliberately selects. A live camera is not required for the first prototype.

### Tasks
- Create an isolated `riley/holopad/` package.
- Keep Holopad dependencies optional.
- Let the user select an image.
- Display the image in the existing interface.
- Ask Core to describe visible features and discuss the object.
- Separate visible observations from guesses and unknown details.
- Ask for another view or a model number when needed.
- Do not store the image by default.

### Important limitation
A normal camera can suggest likely materials based on appearance, but cannot reliably determine exact chemical composition or hidden internal components. Riley must label those as estimates, not facts.

### Completion checklist
- [ ] Core starts without Holopad packages installed.
- [ ] Image inspection starts only after user selection.
- [ ] The user can remove/close the image.
- [ ] Uncertain material claims are labeled as uncertain.
- [ ] No background camera capture is running.

## 11. Phase 7 — Visual workshop guidance

Once image inspection works.

### Tasks
- Generate simple 2D diagrams tied to the current task.
- Build step-by-step visual cards.
- Create a basic interactive 3D scene.
- Add rotate, zoom, and step navigation.
- Generate parts and tools lists with sources where possible.
- Distinguish verified dimensions from estimates.
- Let the user correct the object or plan.

### Completion checklist
- [ ] Diagrams match the current task.
- [ ] User can navigate and dismiss guidance.
- [ ] No guessed measurements are presented as measured values.
- [ ] Parts lists distinguish confirmed parts from suggested alternatives.

## 12. Phase 8 — Carefully add external integrations

Do this only after the gateway is working and the relevant service requirements have been verified.

Possible order:
1. Evaluate Home Assistant as the local smart-home bridge.
2. Test one reversible, low-risk light action.
3. Add a user-approved scene or routine.
4. Investigate Spotify playback controls and account/device limitations.
5. Investigate PlayStation wake/control limits for the user's actual console model.

Each integration stays disabled until configured. Test unavailable devices, timeouts, denied requests, cancellation, and confirmed success. Do not buy devices until compatibility and total cost are understood.

## 13. Phase 9 — Build the physical Holopad

Physical projection comes after the software prototype, not before.

### Tasks
- Measure the intended mat/work area.
- Test camera placement and field of view.
- Determine projector throw distance, focus, brightness, and mount geometry.
- Simulate the projected layout on a monitor first.
- Build calibration targets and map display coordinates to the physical surface.
- Measure alignment error.
- Test hand/object occlusion and room lighting.
- Add explicit camera session controls and a clear active indicator.

### Safety requirements
- No autonomous power-tool or machinery operation.
- Do not obstruct hands or create trip hazards.
- Stop camera processing when the session ends.
- Never claim projection alignment is accurate if calibration is missing or stale.

## 14. Phase 10 — Reliability and release quality

Before calling a milestone complete:
- Run the full test suite.
- Test both the new feature and the old text-only Core path.
- Test missing dependencies and unavailable devices.
- Test timeouts, cancellation, and restart behavior.
- Review logs for secrets or unnecessary personal data.
- Update the relevant documentation.
- Record known limitations.
- Commit the completed milestone on its feature branch.
- Review the diff before considering a pull request or merge.

## 15. How each coding session will work

Keep each session small and repeatable:

1. **Goal:** one sentence describing what we are building.
2. **Why:** explain where it fits in Riley.
3. **Lesson:** introduce only the Python concepts needed for that change.
4. **Plan:** identify the files to change before editing.
5. **Build:** make the smallest useful change.
6. **Test:** run the relevant tests and explain the output.
7. **Challenge:** give the user one small optional exercise.
8. **Notes:** record what changed, what was learned, and what comes next.

Do not introduce several new programming concepts in one session unless the task truly requires them. The user should understand the purpose of the code, not just copy it.

## 16. What we can do remotely versus at the desktop

### Can do remotely
- Review repository files and architecture.
- Write documentation and learning notes.
- Plan interfaces and tests.
- Review code through GitHub.
- Make isolated documentation changes on the feature branch.

### Requires the user's computer
- Inspect uncommitted local changes.
- Run Python and the test suite against the real working copy.
- Check CPU, RAM, GPU, microphone, speaker, and camera availability.
- Test local speech and vision models.
- Measure camera placement and projector alignment.

Do not treat a GitHub commit as a substitute for local testing.

## 17. First action when the user returns home

Start at Phase 0. Do not begin by installing new packages or rewriting Core.

The first session should only establish:
- which local branch is checked out;
- whether there are uncommitted changes;
- whether the local files match the intended GitHub branch;
- whether the existing tests pass;
- what hardware is available.

Then choose the first small implementation task together, starting with the Core baseline and shared authorization tests.

## 18. Definition of success

Riley is progressing when each new ability makes the same assistant more useful without weakening the foundation.

The goal is not to add the most features quickly. The goal is to build a system that is understandable, reliable, private by default, permission-aware, and still recognizably the same Riley whether the user is talking to it at the computer, in the house, or at the Holopad.
