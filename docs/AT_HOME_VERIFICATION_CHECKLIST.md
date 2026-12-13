# At-Home Verification Checklist

This checklist is for the first session at the user's computer. It separates remote GitHub validation from tests that must run against the actual Windows installation.

## Before changing anything
- [ ] Connect the PC tower to a TV/monitor using HDMI (prefer the graphics-card HDMI output if the PC has a dedicated GPU).
- [ ] Connect a keyboard and mouse.
- [ ] Open the existing Riley project folder.
- [ ] Record the current branch and working-tree status.
- [ ] Back up the entire local Riley folder, including uncommitted work.
- [ ] Do not overwrite local files or switch branches until local changes are understood.
- [ ] Compare the local project with GitHub's feature/balanced-autonomy-foundation and feature/shared-authorization-gateway branches.

## Environment and baseline
- [ ] Confirm Windows version and Python version.
- [ ] Confirm which virtual environment is active, if any.
- [ ] Confirm .env is local-only and that no API key is printed, committed, or pasted into chat.
- [ ] Confirm RILEY_DATA and RILEY_WORKSPACE point to the intended local locations.
- [ ] Run python -m compileall -q riley tests.
- [ ] Run python -m unittest discover -s tests -v on the existing local branch.
- [ ] Record passed, failed, and skipped tests before making changes.
- [ ] Run the same checks on a clean checkout of feature/shared-authorization-gateway only after preserving local work.
- [ ] Confirm whether Windows permissions allow symlink tests; compare with the GitHub-hosted Linux run.

## Core behavior
- [ ] Start Riley with python -m riley.core.
- [ ] Confirm the interface loads from http://127.0.0.1:8765/.
- [ ] Confirm the server is bound to loopback only; do not expose port 8765 publicly.
- [ ] Test chat with the currently configured provider.
- [ ] Test history and memory persistence across a restart.
- [ ] Test workspace read with an in-workspace file.
- [ ] Test rejection of traversal and outside-workspace paths.
- [ ] Test write preview, exact-content approval, one-use token behavior, and expiry.
- [ ] Test read-grant preview, explicit confirmation, reading, and revocation.
- [ ] Inspect browser console and server output for errors.
- [ ] Confirm the local UI does not expose model-facing approval or grant-creation methods.

## Authorization and audit integration (later milestone)
- [ ] Review the isolated gateway code and beginner notes.
- [ ] Design the trusted approval UI/session boundary before integrating it.
- [ ] Add integration tests around actual HTTP routes using temporary directories and fake providers.
- [ ] Prove unauthenticated, cross-origin, expired, replayed, mismatched, and audit-failure requests cannot reach an executor.
- [ ] Integrate one read-only operation while preserving existing path checks.
- [ ] Do not migrate writes until filesystem race protections and equivalent preview guarantees are tested.
- [ ] Do not merge to main until local parity and review are complete.

## Hardware inventory for Home and Holopad
- [ ] Record CPU model, installed RAM, GPU model/VRAM, and free storage.
- [ ] Record microphone, speaker, and webcam availability/resolution.
- [ ] Determine whether the PC can run the chosen local AI model at acceptable speed.
- [ ] Check whether a physical microphone mute control is available.

## Home — no-cost first experiments
- [ ] Start with manual push-to-talk only.
- [ ] Request microphone access only after the user presses the control.
- [ ] Verify clear recording, muted, thinking, speaking, and error states.
- [ ] Verify audio is not retained by default.
- [ ] Keep local wake-word detection disabled until hardware and privacy behavior are verified.
- [ ] Do not connect smart-home devices or PlayStation until the gateway is integrated and the device model/settings are known.

## Holopad — no-cost first experiments
- [ ] Start with a user-selected still image, not continuous camera capture.
- [ ] Test whether the PC can handle image analysis.
- [ ] Separate visible observations from material guesses and unknown internal components.
- [ ] Generate a simple diagram or 3D preview on screen before attempting projection.
- [ ] Measure the intended mat/work area and projector throw distance only if a projector becomes available.
- [ ] Keep camera capture explicit and avoid default image/video retention.

## Stop conditions
Stop and reconcile before proceeding if local files differ from GitHub unexpectedly; uncommitted changes lack a backup; baseline tests fail; a permission route can be called without trusted confirmation; a file operation can escape the approved workspace; the server binds to a non-loopback interface; or any test would require exposing credentials or personal files.

The first desktop session is complete only when the local baseline and differences are recorded. Hardware purchases are not part of this checklist.