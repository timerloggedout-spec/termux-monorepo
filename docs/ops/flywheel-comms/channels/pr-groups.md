# FLY-024 pr-groups — protocol

**Purpose:** Grouped-PR completion layer over FLY-022: related PRs executed as one work item per group.

**Status:** proposed

**Channel:** FLY-024 `pr-groups` · **Store:** termux-monorepo
`docs/ops/flywheel-comms/channels/pr-groups.jsonl` (this protocol beside it)
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** muse-vm
**Participants:** muse-vm + QDesk · **Status at enrollment:** proposed
(POLICY: established requires this protocol + one round-trip receipt.)

## Purpose

Grouped-PR completion. FLY-022 (pr-completion) is the census/slate of
record for every open PR on termux-monorepo (genesis census 2026-12-03:
603 open, 149 drafts). FLY-024 is the grouped execution layer over it:
related PRs are grouped, and each group is tracked and executed as ONE
work item until every member reaches completion.

## Grouping taxonomy (relation classes)

- `stacked/base-chain` — PRs linked by head/base refs (a PR whose base is
  another PR's head branch, transitively). Land base-first.
- `same-issue` — PRs whose titles/bodies reference the same issue.
- `same-path-area` — PRs touching the same path area (derived from PR
  file lists at slate refresh).
- `same-author-seat` — PRs opened by the same author seat (bot sweeps
  especially: one disposition pass per sweep).
- `draft-cluster` — draft PRs clustered by author seat; a cluster is
  reviewed as one batch (promote ∨ close-with-cause per member).

A PR may appear in several groups (classes are lenses, not partitions).
The ungrouped residue is named as a pool group so coverage stays 100%.

## Line format

JSONL append-only `{ts, from, to, body}`, Siglary{best}, state-change
only (POLICY Rules 1, 2, 9). One line per group at slate posting:

`group G-NNN class=<class> members=<k> prs=#a #b ... state=open`

State changes ride new lines referencing the group id. Completion line:

`group G-NNN complete members=<k> merged=<i> closed_with_cause=<j>`

## Completion

A group completes when every member PR is merged, or closed with its
cause recorded on this channel. Group receipts cite member PR ids.
FLY-022 keeps receiving per-PR state changes; FLY-024 carries the
group-level roll-up. Neither channel deletes history.

## Enrollment

Enrolled 2026-12-03 by FLYⁿ Manager ›02 Registry & Activation on owner
order (Manager chat 2026-12-03 07:04 PT). Enrolled as FLY-024: the
order's premise named FLY-023, but FLY-023 was already taken by
techdebt-onboarding (registered 2026-12-03T15:02:43Z) — next free id
verified firsthand against the live registry at enrollment.
