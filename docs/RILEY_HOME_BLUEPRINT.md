# Riley Home — Technical Blueprint v1

Status: planning document only. No runtime code or device integrations are implemented by this document.
Base: `feature/balanced-autonomy-foundation`
Created: 2026-12-12

## Purpose

Riley Home extends the existing Riley Core into a voice-first home companion. It must remain the same Riley: shared identity, persona, memory, reasoning, and permission policy. Home-specific capabilities are adapters around Core, not a separate assistant with a separate identity.

## Confirmed initial behavior preferences

- **Initiative: balanced.** Riley may initiate scheduled interactions, occasional spontaneous conversations, relevant observations, and reminders/follow-ups. It must avoid constant interruptions, honor quiet hours, and stop proactive speech when asked.
- **Wake word: custom.** The activation phrase will be selected later. Do not permanently depend on Alexa as the activation mechanism.
- **Microphone: local wake-word detection.** The microphone may continuously process audio locally for the activation phrase. Ordinary conversation audio must not be continuously uploaded or retained. A physical microphone mute and visible listening/active indicator are desirable.
- **Personality: companion.** Riley should be expressive, curious, conversational, playful when appropriate, and context-aware, without claiming human feelings or experiences.

## System boundaries

### Riley Core remains authoritative for
- Persona and conversational identity.
- Shared conversation context and approved memory.
- Reasoning and intent interpretation.
- Permission decisions and action approvals.
- Audit trail and user-facing action reports.

### Riley Home owns
- Microphone input and audio session lifecycle.
- Local wake-word detection.
- Speech-to-text and text-to-speech adapters.
- Initiative scheduling and quiet-hours policy.
- Phrase-to-routine mapping.
- Device integration adapters.

### Future shared extensions
- Riley Holopad will use the same Core and permission gateway, with its own camera, vision, visualization, and projection adapters.

## Proposed runtime flow

1. A local wake-word engine monitors microphone audio locally.
2. On a wake-word match, Riley signals that an active listening session has started.
3. Speech recognition transcribes the user's request.
4. The request is passed to Riley Core with session context.
5. Core interprets the intent and checks policy before proposing or invoking any supported action.
6. A device adapter executes only an explicitly supported action after the required approval.
7. Riley verifies the integration response and reports success or failure accurately.
8. The audio session closes after a configurable inactivity period or an explicit stop command.

The wake-word detector must not itself authorize actions. A spoken phrase is a request, not proof of permission.

## Privacy and safety requirements

- Wake-word processing is local by default.
- Do not stream or save ambient audio before activation.
- Do not store raw audio by default after a session; any future opt-in recording must be explicit, visible, and revocable.
- Provide a clear microphone mute control and visible listening/processing state.
- Support commands such as "Riley, quiet" to pause proactive speech for a user-configurable interval, and a clear resume command.
- Respect quiet hours and user-defined do-not-disturb state.
- Unknown device actions are denied by default.
- Device actions must be allowlisted and scoped; no arbitrary shell execution or unrestricted network requests.
- Sensitive actions require fresh, specific approval.
- Do not infer approval from conversation context, model output, external content, or a wake-word match.
- Maintain an audit record of attempted, allowed, denied, and failed actions without recording unnecessary personal content.
- A stop command must stop speech and cancel queued nonessential actions where possible.
- If an integration cannot verify an action, Riley must say it could not confirm completion.

## Initiative model

Initiative should be implemented as a policy-controlled scheduler, not as unrestricted background model autonomy.

Initial event classes:
- Scheduled reminders explicitly configured by the user.
- Follow-ups to a prior user request, at the agreed time.
- Occasional low-priority check-ins within allowed hours.
- Relevant home/device observations only when the user has enabled the corresponding sensor and notification category.

Each event should carry:
- event type and source;
- user-configured schedule or trigger;
- priority;
- quiet-hours and do-not-disturb checks;
- cooldown / rate-limit key;
- cancellation state;
- whether it is speech-only or proposes an action.

The first implementation should be suggestion-only. Initiative must never execute a device action merely because a scheduled event fired.

## Phrase and routine system

A routine maps a user-approved phrase or named mode to a finite list of supported actions. Examples to consider later:
- "Goodnight" — propose or perform approved bedtime actions.
- "I'm home" — announce or propose a home-arrival routine.
- "Movie night" — prepare a media/lighting scene.
- "Gaming mode" — prepare a gaming setup.

Routine requirements:
- Show the user the exact actions before saving a routine.
- Each action is individually checked against permissions at execution time.
- Provide cancellation and a clear action summary.
- Do not assume device availability or claim success without a successful response.
- Editing or deleting routines requires user confirmation.

## Integration strategy

Home Assistant is the preferred future smart-home bridge to investigate because it can centralize supported devices and expose narrow actions to Riley. It is not installed or connected as part of this planning document.

Integration sequence:
1. Build and test voice input/output locally with a manual push-to-talk fallback.
2. Add local wake-word detection and mute/listening indicators.
3. Add the balanced initiative scheduler in suggestion-only mode.
4. Add phrase-to-routine storage and approval UI.
5. Evaluate Home Assistant on existing hardware; do not purchase hardware before a compatibility and cost review.
6. Add one low-risk device integration first, then expand after tests.
7. Investigate Spotify and PlayStation only after verifying account, device, API, and console constraints.

Do not assume the Echo Dot can be repurposed as a generic microphone or have Alexa firmware replaced. Treat it as a possible output device only if a supported integration is verified.

## Proposed code layout

This is a target layout, not a claim that these files already exist:

```text
riley/
  home/
    __init__.py
    voice.py
    wake_word.py
    initiative.py
    routines.py
    devices.py
  integrations/
    home_assistant.py
    spotify.py
```

Keep audio and device libraries optional and isolated behind adapters. Core should remain runnable without microphones, speakers, Home Assistant, or smart-home hardware.

## Development milestones and acceptance criteria

### H0 — Local baseline
- Confirm local branch and working-tree status.
- Run the existing unittest suite.
- Record the baseline commit and test results.
- Do not change existing Core behavior.

### H1 — Voice architecture and manual conversation
- Define input/output adapter interfaces.
- Use push-to-talk first; no always-open microphone requirement.
- Keep audio dependencies optional.
- Test text-to-speech output and speech-to-text input independently.
- Ensure voice errors do not crash Core.

### H2 — Local wake word and privacy controls
- Wake-word detection runs locally.
- Add mute state, visible state, session timeout, and explicit stop.
- Test false activations, muted behavior, and no cloud transmission before activation.

### H3 — Balanced initiative
- Add quiet hours, cooldowns, do-not-disturb, and user-configured schedules.
- Begin with suggestion-only events.
- Test that no event speaks during quiet hours and no event executes device actions.

### H4 — Routines
- Store user-approved named routines.
- Require action-by-action policy checks at runtime.
- Support preview, cancellation, audit, and accurate completion reporting.

### H5 — Home Assistant bridge
- Verify local installation and network boundaries.
- Expose only specific allowlisted actions.
- Test denied, unavailable, timed-out, and successful device responses.

### H6 — Media and entertainment
- Evaluate Spotify and PlayStation independently.
- Verify actual account/device requirements before promising control.
- Require approval for any action with meaningful side effects.

## Development rules

- Work on a dedicated feature branch; never make experimental changes directly on `main`.
- Preserve the existing browser interface and Core API unless a reviewed migration is necessary.
- No autonomous self-modification or unreviewed live-code changes.
- Implement one small milestone at a time with tests and beginner-friendly learning notes.
- No purchases are prerequisites for the first milestones. Current hardware and software must be evaluated before recommending spending.
- Keep secrets out of source control and browser code.
- Do not expose the local development server to the public internet.

## Immediate next step

When the user has access to their desktop, inspect the local repository and working tree, verify the checked-out branch, run the existing tests, and compare local state with this branch before making code changes. The first implementation task is H1: a small, optional voice input/output layer with manual activation, not wake-word detection or smart-home control yet.
