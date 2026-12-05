---
name: visual-artifact-workflow
description: Plan, produce, inspect, review, deliver, or improve visual artifacts such as 3D scenes, game captures, walkthroughs, technical demonstrations, rendered diagrams, course demonstrations, and portfolio media. Use when a task benefits from staged visual previews, human review gates, measurable render QA, reusable lessons, or engine-specific adapters.
---

# Visual Artifact Workflow

## Purpose and scope

Produce trustworthy visual artifacts through a staged, reviewable pipeline. Apply this skill when a task's outcome includes a rendered scene, video, interactive capture, visual explanation, game build capture, technical demo, or portfolio artifact.

Use the owning lane's authority, safety, toolchain, evidence, and promotion contracts as the source of truth. This skill composes with those contracts and preserves their authority.

## Source-derived operating principles

The workflow adapts the staged production pattern demonstrated by the upstream `splat-walkthrough` skill:

- Keep a reusable core separate from domain-specific adapters.
- Survey source material once and preserve findings for later stages.
- Plan around one audience-facing promise and a coherent sequence.
- Produce a low-cost preview before expensive final work.
- Separate visual approval from sound, narration, and final mastering.
- Combine machine-measured checks with human sensory review.
- Turn each verified fix into a symptom → cause → rule → check lesson.
- Persist project state at every review gate so work can resume in a fresh session.
- Keep version history and compare each revision against its approved baseline.

The upstream repository is Apache-2.0. This skill adopts workflow ideas and links to the upstream implementation; upstream code remains in its original repository.

## Operating sequence

1. **RECON — establish the brief.**
   - Identify the artifact, audience, intended use, delivery formats, source materials, authority, license, privacy class, and success criteria.
   - Identify the owning workflow lane and its source-of-truth records.
   - Record constraints, available compute/GPU, tool versions, runtime, storage, and expected cost.
   - Resolve all permission and asset-rights questions before production.

2. **PREFLIGHT — verify the environment.**
   - Inspect installed tools and versions before installation.
   - Map required capabilities to reviewed tool profiles and adapters.
   - Estimate disk, memory, GPU, render time, and external service cost.
   - Ask before installing system software, incurring paid usage, or transmitting private source material.
   - Run a bounded smoke test when the source and environment are available.

3. **SURVEY — understand the source once.**
   - Inspect geometry, dimensions, orientation, scale, lighting, materials, source quality, missing regions, sensitive content, and known limitations as applicable.
   - For software/game artifacts, record build identity, engine/runtime version, target platform, scene dependencies, and reproducible launch path.
   - For reverse-engineering targets, record authorization, hashes, acquisition provenance, and toolchain stage outputs.
   - Save durable findings in the project README or equivalent scene/source notes.
   - Treat uncertain observations as candidates until corroborated.

4. **PLAN — define the story or demonstration.**
   - State the artifact's single primary promise and target audience.
   - Define sequence, duration, camera/interaction path, focal moments, narration, sound, graphics, and delivery shape as applicable.
   - Resolve dependencies and assign one accountable owner per work package.
   - Keep optional effects and advanced rendering outside the minimum viable first pass.

5. **PREVIEW — spend cheaply first.**
   - Produce a route sketch, storyboard, contact sheet, low-resolution preview, test scene, or short capture.
   - Measure output dimensions, duration, frame rate, frame timing, asset loading, and other deterministic properties.
   - Present the preview with explicit review questions.
   - Persist approvals, requested changes, and the next exact action in `STATE.md`.

6. **REVIEW — use human judgment at the right boundary.**
   - Obtain approval for motion, sequence, framing, content, and factual claims before expensive mastering.
   - Review audio, ambience, footsteps, narration, subtitles, and mix separately when present.
   - Have a human listen to audio and inspect visual quality directly; automated agents can measure and inspect stills but may lack reliable full-motion or audio perception.
   - Preserve the exact approved script, voice take, and visual baseline.

7. **MASTER — produce final deliverables.**
   - Render the approved composition at the requested quality and format.
   - Generate higher-resolution masters only after the 1080p or equivalent baseline passes review.
   - Compare each master against the approved baseline using frame, asset, or image-difference checks appropriate to the medium.
   - Keep source files, final masters, review copies, captions/subtitles, and evidence receipts clearly separated.

8. **QA — validate the artifact and its claims.**
   - Run deterministic preflight and output QA.
   - Inspect a contact sheet plus decisive full-resolution frames.
   - Check visual continuity, geometry, clipping, text legibility, scale, occlusion, color, exposure, and artifact-specific requirements.
   - Verify audio synchronization and sound-to-surface/environment fit when applicable.
   - Verify facts and cite sources for educational narration or explanatory overlays.
   - Record human review as a distinct result from machine checks.

9. **DELIVER — publish with provenance.**
   - Record artifact path/URI, version, source SHA or source identity, tool/engine versions, settings, QA results, approvals, license, and known limitations.
   - Create a compressed share copy for review and retain the full-quality master separately.
   - Treat delivery, acceptance, and promotion as distinct states.

10. **RETRO — compound learning.**
    - Record the symptom, cause, rule, and reproducible check for each verified defect or improvement.
    - Add repeated failures to preflight or automated QA.
    - Update the lane adapter and project lessons without promoting one project's source-specific choices into universal defaults.
    - Preserve earlier versions and commit only scoped changes.

## Persistent project state

At every user review gate, update `STATE.md` with approximately ten concise lines:

- Current stage and date.
- Approved version and exact approval scope.
- Pending review artifact and questions.
- Next action and exact command or edit.
- Standing decisions: authority, privacy, people/likeness, license, approved copy.
- Key source and output paths.
- Latest version and QA verdicts.
- Open questions and unresolved risks.

A fresh session resumes from `STATE.md` and the project README. Trust recorded approvals and rerun only checks whose inputs or source identity changed.

## Adapter contract

A lane-specific adapter declares:

- Supported artifact types and source formats.
- Authorization, privacy, and licensing requirements.
- Required survey fields and source identity.
- Environment/preflight commands.
- Preview and final-render commands.
- Machine QA and human-review requirements.
- Evidence record and output locations.
- Unsupported capabilities and known platform limits.

The shared workflow owns stage order, state persistence, review gates, provenance, and retro. The adapter owns domain-specific tools and acceptance checks.

## Lane routing

- **Reverse Engineering / Interoperability:** use for visual recon sheets, authorized artifact demonstrations, reconstructed interfaces, scene/geometry evidence, and technical explainers. Preserve acquisition hashes, authorization, and the existing `acquire → identify → extract → analyze → validate → document` toolchain.
- **Game Development & Production:** use for environment walkthroughs, cinematic previews, camera paths, graphics, animation, lighting, VFX, and trailer captures. Preserve engine/runtime ownership and independent Game QA authority.
- **Certifications & Roles:** use for project demonstrations, lab walkthroughs, course artefacts, and portfolio media. Preserve issuer evidence, fleet-run attribution, and the program's completion rules; a polished artifact supports the portfolio; certification completion requires the program's governing evidence and issuer checks.
- **Other lanes:** adopt only when a visual deliverable is part of the accepted task. Keep data-only, security-sensitive, and nonvisual tasks on their native workflows.

## Resource and safety controls

- Prefer bounded previews and incremental renders over speculative full-resolution work.
- Pin tool/engine versions and record platform-specific support.
- Treat GPU memory, disk, and render time as admission constraints.
- Keep API keys in approved user/environment secret storage.
- Preserve originals; write derived or cleaned copies.
- Obtain explicit approval before paid rendering, external uploads, publication, or changes to shared production state.
- Record unsupported platforms and untested paths as UNVERIFIED.

## Completion states

Track `BRIEFED → PREFLIGHTED → SURVEYED → PREVIEWED → REVIEWED → MASTERED → QA-VERIFIED → DELIVERED → RETRO-RECORDED`.

A stage advances only with its named evidence. Machine QA, human review, delivery, and lane promotion remain separate verdicts.

## References

- Video: https://youtu.be/4k7oZA1oZlw
- Upstream skill: https://github.com/michaelrubloff/splat-walkthrough
- Upstream license: Apache-2.0
- Repository integration map: `docs/ops/VISUAL-ARTIFACT-WORKFLOW.md`
- Repository mandate: `docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md`
