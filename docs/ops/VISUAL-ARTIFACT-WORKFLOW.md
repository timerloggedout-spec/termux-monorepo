# Visual Artifact Workflow — cross-lane integration

**Source:** [Claude Code Just Changed Gaussian Splatting Videos (Free Skill)](https://youtu.be/4k7oZA1oZlw), Radiance Fields, 2026-12-04.  
**Upstream implementation:** [michaelrubloff/splat-walkthrough](https://github.com/michaelrubloff/splat-walkthrough), Apache-2.0.  
**Repository skill:** [`.agents/skills/visual-artifact-workflow/SKILL.md`](../../.agents/skills/visual-artifact-workflow/SKILL.md).

## Harvest

The video demonstrates an AI-assisted production pipeline that converts an existing Gaussian-splat reconstruction into a reviewed, polished walkthrough. Its reusable engineering contribution is the production system around the 3D renderer:

1. A reusable skill holds process, starter code, lessons, diagnostics, and engine adapters.
2. A one-time survey records orientation, scale, scene quality, and limitations.
3. A storyboard and camera path express one audience-facing purpose.
4. A cheap preview validates motion before audio or high-resolution rendering consumes resources.
5. Human review approves the visual path and sound independently.
6. Automated measurements and still-frame inspection complement human listening and viewing.
7. Final masters are compared against the approved baseline.
8. Verified fixes become reusable symptom → cause → rule → check lessons.
9. `STATE.md` carries approvals and the exact next action across sessions.

The video describes a simulated handheld camera, gait/hand motion, delayed stabilization, exposure changes, grain, surface-aware footsteps, optional sourced narration, and scene effects such as splat transforms, portals, weather/time changes, and in-scene graphics. These are capabilities of the upstream 3DGS workflow; each lane selects applicable capabilities according to its task.

## Shared workflow contract

`RECON → PREFLIGHT → SURVEY → PLAN → PREVIEW → REVIEW → MASTER → QA → DELIVER → RETRO`

The shared skill owns stage order, state persistence, human review gates, provenance, and learning. Lane adapters own their tools, authority, domain-specific evidence, and acceptance criteria.

| Reusable pattern | Repository application |
|---|---|
| Reusable core + thin engine adapters | Shared workflow skill + lane-owned adapters; preserve current engines and toolchains |
| Survey once; persist scene/source notes | Store findings with the project; later stages reuse the verified survey |
| Storyboard before expensive render | Produce a cheap preview/contact sheet before full build, render, or capture |
| Separate picture and sound approval | Split visual/content review from narration/audio review where relevant |
| Machine QA + human sensory review | Keep deterministic checks and human inspection as separate evidence |
| Versioned fixes + lessons | Record symptom/cause/rule/check and add repeated defects to automated checks |
| Session state checkpoint | Update `STATE.md` at every review gate; resume from saved approvals and exact next action |
| Engine capability matrix | Preserve one canonical core and explicit adapter capability/limit declarations |

## Lane applications

### Reverse Engineering / Interoperability

Use for authorized visual reconstruction, interface walkthroughs, geometry/scene evidence, reconstructed-flow demonstrations, and technical explainers.

- Preserve authorization, acquisition provenance, source hashes, and the existing target-specific taxonomy.
- Keep the RE handoff chain authoritative: `acquire → identify → extract → analyze-static/observe-dynamic → validate → document`.
- Treat rendered visuals as derived evidence; retain source artifacts and reproducible tool outputs.
- Record visual observations as observed, inferred, reproduced, contradicted, or unknown.
- Apply human review to ambiguous visual interpretation; keep candidates separate from verified findings.

### Game Development & Production

Use for environment walkthroughs, cinematic previews, camera paths, lighting, animation, VFX, graphics, and trailer capture.

- Preserve the selected engine and version; integrate through an adapter rather than replacing the game runtime.
- Reuse the preview → review → master sequence for expensive renders and asset-heavy scenes.
- Verify frame budget, asset references, camera clipping, scene scale, platform compatibility, and reproducibility.
- Keep Game QA independent: the production lane creates; QA reproduces and verifies.
- Treat Gaussian splatting as an optional environment/visualization technique; keep engine and asset-format choices within the lane's project constraints.

### Certifications & Roles

Use for course-project demonstrations, lab walkthroughs, portfolio videos, and evidence packaging.

- Plan the deliverable before paid enrolment or tool spend, following the program's existing prioritization rules.
- Capture source notes, project versions, screenshots, demo recordings, and references during the work.
- Review factual narration and overlays against cited sources.
- Preserve issuer artifacts, run IDs, telemetry references, model attribution, and evidence-index rules.
- A demo, portfolio artifact, completed lesson, or AI-generated media remains learning evidence; certification completion follows the governing program rule.

### Conditional adoption

Research, visualization, product/design, and documentation lanes may adopt the pattern when a visual artifact is an explicit deliverable. Data-only tasks and workflows without a visual output retain their native process.

## Upstream capability and licensing boundary

The upstream skill supports Remotion, HyperFrames, and PlayCanvas adapters with different capability envelopes. Its README documents platform prerequisites, GPU/disk costs, and platform-specific testing limits. The upstream repository is Apache-2.0; the sample scan is CC BY-NC. Repository adoption here is pattern-level and link-based. Any later code vendoring requires preserving applicable LICENSE/NOTICE material and separately reviewing asset licenses.

## Acceptance criteria for future lane implementations

- A lane adapter names its source identity, authority, tools, output paths, and QA.
- A low-cost preview exists before expensive final production.
- Human review gates and exact approvals are persisted.
- Machine QA and human sensory review have separate verdicts.
- Final output carries source, version, tool, license, and evidence provenance.
- Repeated verified lessons become automated checks where feasible.
- Existing lane authority, safety, and promotion gates remain intact.

## Evidence

- Video title/channel/duration and transcript inspected from the supplied URL.
- Upstream README and `SKILL.md` inspected.
- Upstream Windows and macOS installation guides inspected for environment and permission boundaries.
- Source-specific details are distinguished from this repository's proposed workflow integration.
