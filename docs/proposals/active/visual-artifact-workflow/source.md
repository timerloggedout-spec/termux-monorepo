# Source harvest — visual artifact workflow

## Primary source

- Video: [Claude Code Just Changed Gaussian Splatting Videos (Free Skill)](https://youtu.be/4k7oZA1oZlw)
- Channel: Radiance Fields (Gaussian Splatting, NeRF, & More)
- Published: 2026-12-04
- Duration: 10:13
- Upstream skill: https://github.com/michaelrubloff/splat-walkthrough
- Upstream license: Apache-2.0
- Sample scan license: CC BY-NC (source README; asset-specific, separate from code license)

## Chapter map

| Time | Topic | Workflow implication |
|---|---|---|
| 0:00 | Output possibilities | Define deliverable and audience |
| 0:44 | Prerequisites | Preflight source, agent, platform, GPU |
| 1:13 | Realistic walkthrough | Model medium-specific behavior, including camera motion and scene cues |
| 1:59 | Setup and first prompt | Start from a reusable skill and project context |
| 2:39 | Scan interpretation | Survey orientation, scale, people, and scene limitations |
| 3:29 | Storyboard and review | Preview cheaply; gather natural-language feedback |
| 4:29 | Resolution | Reserve high-resolution work for approved finals |
| 4:47 | Sound | Match ambience and footsteps to the environment |
| 5:33 | Voiceover | Use sourced facts and review script before synthesis |
| 6:23 | Effects | Treat effects as optional, separately validated capabilities |
| 7:01 | Portals | Model multi-source transitions and per-place context |
| 7:29 | Weather/time-of-day | Keep effect choices explicit and testable |
| 8:08 | In-scene graphics | Validate scale, occlusion, and physical grounding |
| 8:25 | Engine choice | Select by capability and project continuity |
| 9:02 | Future use | Explore new outputs through bounded experiments |
| 9:35 | Open-source contribution | Convert verified learning into shared improvements |

## Core extracted practices

1. **Reusable process knowledge:** one skill contains stages, lessons, diagnostics, starter structure, and engine adapters.
2. **One-time survey:** record orientation, scale, scene limits, and source-specific findings so later stages reuse them.
3. **Preview-first:** use a rough storyboard/contact sheet and low-cost render before audio or high-resolution output.
4. **Separate review gates:** approve visual movement first; review sound and narration as separate deliverables.
5. **Human sensory verification:** inspect the moving output and listen to the mix directly; automated measures and still frames complement this review.
6. **Measured rendering:** compare final masters to the approved baseline; keep versions.
7. **Learning loop:** record symptom, cause, rule, and check; turn repeated mistakes into automatic preflight/QA checks.
8. **Session persistence:** save approvals, pending questions, next exact step, and key paths in `STATE.md`.
9. **Resource discipline:** test the environment, estimate GPU/disk/render cost, and defer expensive masters until approval.
10. **Adapter architecture:** shared core carries the workflow; engines supply rendering/capture/encoding capabilities and explicit gaps.

## Upstream implementation details

The upstream README describes a trained Gaussian splat `.ply`, an AI coding agent, a capable GPU, Python 3.12, Node 22.18+ or 24+, ffmpeg, and per-engine dependencies. It describes Remotion, HyperFrames, and PlayCanvas as adapters over a shared core. The upstream skill uses stage-specific lesson loading, `STATE.md` checkpoints, contact sheets, deterministic video QA, and human review gates.

The upstream README says the skill has been tested on Windows 11/NVIDIA and on an Apple Silicon laptop for low-resolution tests; larger Mac renders and other platforms have limits explicitly documented by the upstream project. Treat the upstream README and its current test matrix as the authority for exact support.

## Application boundary

The repository adopts the production methodology and keeps the 3DGS implementation as an optional specialist technique. Reverse Engineering, Game Development, and Certifications receive distinct adapters. Gaussian splatting applies to suitable authorized scene/asset tasks as an optional dependency.

## Inspected sources

- https://www.youtube.com/watch?v=4k7oZA1oZlw
- https://github.com/michaelrubloff/splat-walkthrough/blob/main/README.md
- https://github.com/michaelrubloff/splat-walkthrough/blob/main/SKILL.md
- https://github.com/michaelrubloff/splat-walkthrough/blob/main/INSTALL-windows.md
- https://github.com/michaelrubloff/splat-walkthrough/blob/main/INSTALL-mac.md
- Repository lanes: `docs/ops/REVERSE-ENGINEERING-TAXONOMY.md`, `docs/recon/team-formation/GAME_DEVELOPMENT_LANES.md`, `docs/ops/CERTIFICATIONS-PROGRAM.md`.
