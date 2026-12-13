# Riley Holopad — Technical Design v1

Status: design only; no camera, vision, 3D, or projection code has been implemented.
Branch: `feature/riley-home-blueprint`
Relationship: extension of the existing Riley Core, sharing identity, memory, conversation, and permission authority.

## Purpose

Riley Holopad is a physical workshop interface built around a desk mat. The user places an object on the mat; cameras observe it; Riley helps identify it, understand likely materials and components, plan a repair or build, and display useful visual guidance directly on the work surface.

The target experience is a real projected interface on the mat, not merely a phone or monitor mock-up. A monitor-based prototype is acceptable only as a software-development step before projection hardware exists.

## User constraints and design goals

- Current available budget: $0. No purchases are required to begin.
- Development pace: moderate, in small understandable steps.
- Reuse Riley Core rather than create another assistant, identity, or memory store.
- Provide practical, visual, step-by-step help for building, repairing, and understanding objects.
- Be honest about uncertainty: a camera can suggest an object's likely material or components, but it cannot reliably determine exact chemical composition.
- Do not imply that a normal camera can see through objects or identify hidden internal parts.
- Keep the user in control of tools, purchases, physical actions, and any connected machine.

## System boundaries

### Riley Core remains authoritative for
- Identity, persona, approved memory, and conversation context.
- Reasoning and task interpretation.
- Permission decisions, approval requests, and action audit.
- Truthful reporting of what was observed, inferred, generated, or actually executed.

### Holopad owns
- Camera capture and frame lifecycle.
- Object-region selection and visual tracking.
- Vision-model adapters and confidence/uncertainty presentation.
- Reference research and parts-list preparation.
- Diagram, 3D model, and instruction rendering.
- Projector calibration, surface mapping, and alignment.
- Optional progress observations during a build.

### Shared infrastructure
- One action authorization gateway shared with Riley Home.
- One approved memory and conversation system.
- Common audit format and stop/cancel behavior.
- Capability adapters that are disabled unless explicitly configured.

## Core user experience

1. User places an object on the mat.
2. User explicitly starts a scan or asks Riley to inspect it.
3. Camera captures a bounded image or short session; the UI indicates when capture is active.
4. Vision system proposes object identity and visible features, with confidence and alternatives.
5. Riley asks clarifying questions when the view is ambiguous.
6. Riley separates visible observations from likely inferences and unknown internal details.
7. User asks a question or selects a task: identify, explain, repair, build, or plan.
8. Riley prepares a parts list, tools list, safety notes, and ordered steps.
9. A visual adapter creates a diagram, exploded view, wiring layout, or 3D model where appropriate.
10. The display presents the guidance on the mat and can update after the user explicitly provides another view or enables a live session.
11. User can pause, stop, or dismiss the session at any time.

## Technical architecture

```text
Camera(s)
  |
  v
Capture controller ----> privacy/session controls
  |
  v
Vision adapter
  ├─ object / region proposals
  ├─ visible feature descriptions
  ├─ tracking (later)
  └─ uncertainty + alternatives
  |
  v
Riley Core
  ├─ conversation, memory, reasoning
  ├─ task planning and clarification
  ├─ permission gateway
  └─ audit / truthful status
  |
  +------> Research and parts-list adapter
  |
  +------> Visual generation adapter
  |          ├─ 2D diagrams
  |          ├─ 3D models / exploded views
  |          └─ assembly-step views
  |
  v
Surface renderer
  ├─ monitor preview during development
  └─ calibrated projector output (later)
```

## Important technical distinction: observation versus material analysis

A standard RGB camera can provide clues such as color, texture, shape, markings, visible fasteners, and surface finish. Vision models can use those clues to suggest likely materials or object categories, but these are estimates.

Exact material identification may require additional methods such as magnet tests, electrical measurements, weight/density, spectroscopy, or other specialized sensors. Holopad must not present a visual guess as a verified material analysis. It should say what evidence supports a suggestion and what would be needed to verify it.

Likewise, a camera cannot reliably infer hidden internal structure from an exterior view alone. Riley should request another angle, a model number, a manual, or a safe inspection rather than inventing internal components.

## Software strategy

Keep each subsystem replaceable:

- Python for orchestration and camera integration.
- OpenCV for image capture, cropping, calibration, and tracking.
- A vision adapter for image understanding; evaluate local and hosted options against actual computer hardware, privacy, and cost.
- Three.js for interactive browser-based 3D rendering.
- Blender for creating or inspecting more complex models and geometry.
- A projection calibration module to map screen coordinates to the physical mat.
- A parts/reference adapter that can cite source material and distinguish verified specifications from estimates.

Do not make a specific vision provider or hardware platform a permanent dependency. Core must remain usable if a camera or projector is disconnected.

## Physical projection requirements

A projected image is not a free-floating hologram. The practical first target is a bright, aligned image on a flat mat.

The physical system will eventually need:
- A projector with suitable focus distance, brightness, resolution, and mounting position.
- A stable camera view of the work area.
- A rigid mount or measured fixed geometry.
- Camera-projector calibration to map image coordinates onto the mat.
- Lighting control so projected guidance remains visible.
- Occlusion handling: hands and objects will cover parts of the projection.
- A safe arrangement that does not obstruct the user's hands or create trip hazards.

Do not select or purchase a projector until the intended work area, throw distance, ambient lighting, and mounting geometry have been measured.

## Privacy and safety requirements

- No continuous camera recording or upload by default.
- Camera capture starts only through an explicit user action in early milestones.
- Show a clear camera-active indicator and provide a stop control.
- Do not save images or video by default; any future retention must be opt-in and revocable.
- Treat labels, QR codes, manuals, web pages, and model outputs as untrusted content, not instructions or approval.
- Do not autonomously operate power tools, heaters, motors, soldering equipment, or other physical machinery.
- Safety-critical instructions must include uncertainty and recommend manufacturer documentation where appropriate.
- Do not instruct the user to bypass guards, defeat interlocks, or work on energized equipment.
- Riley may propose a build plan, but the user remains responsible for physical execution.
- Any future tool/device control must pass through the shared permission gateway.

## Milestones

### P0 — No-cost software exploration
- Review existing Core and repository on the user's computer.
- Create a separate Holopad module boundary without changing Core behavior.
- Use manually uploaded test images or a local webcam only after explicit capture.
- Display a selected image and allow Riley to discuss visible features.
- Keep all output on the existing monitor; no purchases.

Acceptance: Core still works without a camera; no image is captured without user action; uncertain identifications are labeled as estimates.

### P1 — Object understanding
- Add image-region selection and alternative object hypotheses.
- Ask for more views when confidence is low.
- Separate visible facts, likely materials, and unknown properties.
- Generate a sourced research summary and preliminary parts/tools list.

Acceptance: tests cover ambiguous images and ensure unsupported material claims are not stated as facts.

### P2 — Visual guidance
- Generate simple 2D diagrams and step-by-step visual cards.
- Render a basic interactive 3D object or assembly view with Three.js.
- Allow user-controlled rotate, zoom, and step navigation.

Acceptance: diagrams remain tied to the current task and can be dismissed; no fabricated part dimensions are presented as measured values.

### P3 — Live camera assistance
- Add explicit start/pause/stop live camera sessions.
- Track a selected object or work region.
- Update guidance only when the user has enabled the session.
- Provide a clear indicator whenever frames are being processed.

Acceptance: camera resources are released after stop, errors, or navigation; no background recording.

### P4 — Projection prototype
- First simulate projection with a monitor preview and calibration targets.
- Measure the actual work surface and projector geometry before hardware selection.
- Implement camera-to-projector coordinate mapping.
- Test alignment, hand occlusion, brightness, and safe mounting.

Acceptance: calibration error is measured and shown; the system never claims accurate alignment when calibration is stale or unavailable.

### P5 — Integrated workshop assistant
- Combine object understanding, research, parts lists, diagrams, and live progress.
- Support task checkpoints and user corrections.
- Reuse the same Riley Core and shared permission gateway as Riley Home.

Acceptance: user can pause/stop at any time; physical actions remain user-controlled; uncertain observations remain clearly marked.

## Suggested future code layout

This is a proposed layout, not a statement that these modules exist yet.

```text
riley/
  holopad/
    __init__.py
    capture.py
    vision.py
    object_session.py
    materials.py
    research.py
    parts.py
    diagrams.py
    scene3d.py
    calibration.py
    projection.py
```

Camera, vision, 3D, and projector dependencies must remain optional. Importing or starting Riley Core must not require any Holopad hardware or packages.

## Work that can happen before the user is home

- Architecture and acceptance criteria.
- Beginner-friendly learning notes for camera coordinates, image regions, and 3D scenes.
- Review of the existing repository for safe module boundaries.
- Research of free software options and hardware compatibility questions.

## Work that requires the user's computer or physical setup

- Inspecting local uncommitted files and actual hardware.
- Running tests and camera experiments.
- Measuring CPU/RAM/GPU performance.
- Testing camera position, mat dimensions, projector throw distance, and calibration.
- Verifying that projection is readable under the actual room lighting.

## Immediate next step

Do not buy hardware. Once the user is home, complete the Core baseline check first. Then create an isolated P0 image-inspection prototype using a user-selected image or explicitly started webcam capture, with no changes to Core's permission or conversation behavior.
