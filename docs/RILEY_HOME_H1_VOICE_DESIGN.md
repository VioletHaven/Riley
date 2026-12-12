# Riley Home — H1 Voice Layer Design

Status: design only; no voice code or dependencies have been added.
Branch: `feature/riley-home-blueprint`
Depends on: `docs/RILEY_HOME_BLUEPRINT.md`

## Goal

Add an optional, manually activated voice interface to the existing Riley Core. The first version is a hands-on experiment, not an always-listening assistant. It must work without changing the existing text chat path.

## What H1 includes

- A push-to-talk control in a separate, optional voice interface.
- Explicit microphone permission requested by the browser only after the user presses the control.
- A short recording session with a visible state: idle, recording, transcribing, waiting for Riley, speaking, or error.
- Speech-to-text and text-to-speech behind replaceable provider interfaces.
- The transcript is sent through the same Core conversation path as typed messages.
- Riley's existing persona, history, memory, provider selection, and permission rules remain authoritative.
- A typed fallback remains available at every stage.

## What H1 does not include

- Wake-word detection or a continuously open microphone.
- Ambient recording, background audio upload, or default audio retention.
- Home Assistant, Spotify, PlayStation, or smart-device actions.
- Autonomous initiative or scheduled speech.
- A new memory store, new persona, or a second conversation engine.

## Component boundaries

```text
Browser voice panel
  ├─ Push-to-talk / stop / mute controls
  ├─ Microphone capture (only during an explicit session)
  ├─ Playback of Riley's spoken response
  └─ Existing text chat remains available
          |
          v
Local HTTP voice routes (optional)
  ├─ Validate session, origin, content type, and size
  ├─ Reject requests when voice is disabled
  └─ Do not write audio to disk
          |
          v
Voice adapters
  ├─ SpeechToText.transcribe(audio, settings) -> transcript
  └─ TextToSpeech.synthesize(text, settings) -> audio response
          |
          v
Existing Riley Core conversation function
  ├─ persona + approved memories + recent history
  ├─ existing configured model provider
  └─ same conversation history storage
```

The adapter interfaces should not import browser code, Home Assistant, or a specific speech engine. Core must still start and serve text chat when optional voice packages are missing.

## Session state machine

Allowed states:

- `IDLE`: no microphone capture.
- `RECORDING`: capture is active because the user explicitly started it.
- `TRANSCRIBING`: audio is being converted to text.
- `THINKING`: transcript has been passed to Riley Core.
- `SPEAKING`: response audio is playing.
- `MUTED`: voice capture is disabled until explicitly unmuted.
- `ERROR`: show a useful error, release microphone resources, and return to idle.

Rules:

1. Microphone capture starts only after a direct user action.
2. Releasing push-to-talk ends capture; a maximum recording duration is enforced as a second safeguard.
3. Stop cancels playback and any cancellable pending work.
4. Mute immediately stops capture and prevents new capture sessions.
5. Microphone tracks are stopped after capture, error, navigation, and component teardown.
6. No raw audio is saved by default. Temporary in-memory buffers are discarded after transcription.
7. A transcript is shown before or as it is sent to Core; the user can cancel it.
8. The UI must never display "listening" unless the microphone is actually active.

## Provider strategy

Use provider interfaces so Riley can change engines without rewriting the UI or Core.

- Speech-to-text: evaluate a local engine only after checking the desktop's CPU, RAM, and GPU. Whisper is open-ended but can be resource intensive; Speech-to-Phrase is lighter but intended for a limited set of known commands.
- Text-to-speech: evaluate Piper as a local option.
- Do not use browser speech-recognition APIs as the default: browser implementations may send audio to a remote service and do not provide the privacy guarantee required by the Home blueprint.
- If no local provider is installed, voice should be marked unavailable while typed chat continues to work.

Home Assistant's official voice architecture separates wake-word detection, speech-to-text, conversation, and text-to-speech into independent stages. Its Wyoming integration can connect local engines such as Whisper, Piper, and openWakeWord. This is useful future compatibility, but H1 should not require Home Assistant to be installed.

## Proposed interfaces (illustrative, not implemented)

```python
class SpeechToText:
    def transcribe(self, audio: bytes, content_type: str) -> str:
        raise NotImplementedError

class TextToSpeech:
    def synthesize(self, text: str) -> tuple[bytes, str]:
        raise NotImplementedError
```

Provider construction belongs in a small factory/configuration module. Importing Riley Core must not import optional speech packages. Provider errors should be converted into safe, user-readable voice errors and must not crash the HTTP server.

## HTTP/API requirements before implementation

Any new route must follow the existing local session and origin protections, and must additionally:

- Be disabled unless voice is explicitly enabled in local configuration.
- Accept only a narrow allowlist of audio MIME types.
- Enforce a small request-size limit and recording-duration limit.
- Reject empty, malformed, or unsupported audio.
- Avoid logging audio, transcripts containing personal information, API keys, or raw request bodies.
- Never accept a filesystem path, shell command, arbitrary URL, or model name from the browser.
- Reuse the existing conversation path rather than duplicating model calls and history writes.
- Return explicit status and content type for generated audio; do not claim speech played until the browser confirms playback started.

The existing server currently has local-session, origin, host, and request-size checks for its current routes. New voice routes must be reviewed against those controls rather than assuming the existing checks automatically secure new endpoints.

## Test plan

### Adapter tests
- A fake STT provider returns a known transcript.
- A fake TTS provider returns known audio bytes and a content type.
- Missing optional providers produce a controlled unavailable response.
- Provider exceptions do not crash Core.

### Session/UI tests
- No microphone access before push-to-talk.
- Stop ends recording and playback.
- Mute prevents capture.
- Empty/too-long recordings are rejected.
- Microphone tracks are released after success, failure, and cancellation.
- Typed chat still works when voice is disabled.

### Integration tests
- A transcript is passed through the same Core conversation flow as a typed message.
- Exactly one user message and one assistant response are stored.
- Audio bytes are not written to disk or included in logs.
- Invalid origin/session/content type/oversized request is rejected.
- No device action can be triggered through the voice route in H1.

## Beginner-sized implementation sequence

1. Add provider interface files with no external dependencies.
2. Add fake-provider unit tests first.
3. Add a local configuration flag that leaves voice off by default.
4. Add one local STT adapter after checking the target PC's capabilities.
5. Add one local TTS adapter.
6. Add a separate push-to-talk UI and the smallest possible protected routes.
7. Test with short recordings and confirm the original typed chat is unchanged.

Do not begin steps 4–6 until H0 has been completed on the user's actual computer: inspect local changes, confirm branch, run the existing test suite, and record the baseline. The local working tree may contain work that is not present on GitHub.

## Future compatibility

- H2 may add local wake-word detection, physical mute, visible indicators, and inactivity timeout.
- Home Assistant may later provide a local voice pipeline or device bridge through Wyoming and its Assist APIs.
- Holopad may reuse the same Core conversation and permission gateway, but its camera, vision, 3D, and projection systems remain separate adapters.
- Wake-word detection is never an authorization mechanism. Every future device action must pass the Core permission gateway.
