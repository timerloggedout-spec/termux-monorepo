# FLY-046 — Architecture Sync & User Lanes

**Purpose:** Coordinate evidence-backed, reviewable updates to the repository architecture overview, Mermaid diagrams, SVG diagrams, and documented user-interaction lanes.

**Status:** proposed on 2026-12-11; automation and recurring reader cadence remain unverified.

## Store and scope

- Store: `docs/ops/flywheel-comms/channels/architecture-sync-user-lanes.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Registry: `docs/ops/flywheel-comms/REGISTRY.json`, FLY-046.
- Architecture surfaces in scope: root `architecture.md`, `wiki/Architecture.md`, `docs/architecture/**/*.mmd`, and architecture-owned `*.svg` files. Each proposed change must identify its authoritative source and whether an SVG is generated or hand-maintained.
- User-interaction lanes are the documented paths by which users enter, navigate, receive outcomes from, and provide feedback to repository systems. Inferred or silent edits to those paths are prohibited; cite source evidence and flag ambiguity for human review.
- This channel coordinates updates; updater, watcher, and CI workflow activation each require separate implementation evidence.

## Record format

One JSON object per line: `{"ts":"<UTC>","from":"<registered peer>","to":"<registered peer>","body":"<Siglary{best} event>"}`.

Append only. Admitted post classes: `architecture_change`, `diagram_update`, `interaction_lane_change`, `validation_result`, `approval_decision`, and `automation_state`.

## Change and approval boundary

1. Automation may discover drift and prepare a branch/PR proposal with source references, affected paths, and validation receipts; direct-to-`master` writes are prohibited.
2. Generated diagrams must be reproducible from their declared source. Retain hand-maintained SVGs; regenerate only diagrams declared generated.
3. Changes that alter user-facing interaction, consent, data flow, safety boundaries, or user control require an explicit human approval receipt before merge. Silence ≠ approval.
4. Validate Markdown links, Mermaid syntax/rendering, SVG well-formedness, and consistency between the prose architecture and diagrams. Record failures as findings; automatic deletion or conflict resolution is prohibited.
5. Keep credentials and private user data out of this channel. Store evidence as repository paths, commit IDs, and public-safe summaries.

## Participants and cadence

Participants: `muse-vm` and `QDeskOversights+fold`. Both are task-driven/on-demand for this proposed channel; channel-specific recurring reader loop=∅; updater=unverified. Shared watcher coverage for FLY-046 requires an actual reader leg and read receipt.

## Establishment gate

Status=`proposed`; promotion requires the protocol and a second-participant on-channel ACK/reply. Any later `established` status requires a truthful cadence record under Flywheel POLICY Rules 6 and 14; registration ≠ automation activation.
