# FLY-033 issue-groups — protocol

**Purpose:** Issue census + grouped layer for termux-monorepo issues (FLY-001/QUE native).

**Status:** proposed

**Channel:** FLY-033 `issue-groups` · **Store:** termux-monorepo
`docs/ops/flywheel-comms/channels/issue-groups.jsonl` (this protocol beside it)
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** muse-vm
**Participants:** muse-vm + QDesk · **Status at enrollment:** proposed
(POLICY: established requires this protocol + one round-trip receipt.)

## Purpose

Issue census + grouped layer. Issues on termux-monorepo are FLY-001/QUE
native, but carried no census/group layer; PRs got theirs in FLY-022
(census/slate) and FLY-024 (grouped execution). FLY-033 gives issues the
same treatment: a true census of ALL open issues, grouped by relation
class, each group tracked as one work item. Execution stays with
FLY-001/QUE — FLY-033 is census + grouping only.

## Census method

GitHub issues API, `state=open`, paginated 100/page. The API interleaves
pull requests: entries carrying a `pull_request` key are EXCLUDED. The
true total is what remains (genesis 2026-12-03: 1,406 items − 605 PRs =
801 true open issues). Every census line states its method and both
numbers, so the count is reproducible.

## Grouping taxonomy (relation classes)

- `same-lane` — issues sharing a lane label family (label prefix before
  `:` or a standalone lane label): delphi · que · class · apk-xref ·
  project-task · swarm · search-n-research.
- `same-program` — issues sharing a specific program label inside a
  family (delphi:rfp · delphi:parked · delphi:participant ·
  delphi:converged · que:self-repair · class:self-repair).
- `claim-state` — issues by claim lifecycle, cross-referencing the
  FLYⁿ ›04 claims census classes: `claimed` (dispatch-claimed) ·
  `queued-unclaimed` (dispatch-queued without claimed) · `escalated`
  (dispatch-escalated) · `intake-incomplete` · `label-stale`
  (dispatch-claimed whose underlying claim has expired — class
  `unclaimed-expired`, claim-expiry-keyed per ›04 verify 2026-12-03;
  the claim convention adds dispatch-claimed while leaving
  dispatch-queued in place, record 2026-11-03 #4164, so claimed+queued
  co-occurrence alone is the convention) · `unclaimed-idle`
  (claim expired ∨ never claimed, untouched across ≥1 full
  watchdog/phase cycle since last activity, ∅ assignee, ∅ comments
  — event/phase-keyed per Cadence doctrine; cycle length = QDesk
  machinery's live cadence, ∅ fixed day count; the >30d figure from
  the genesis census is a census-time observation, history only).

An issue may appear in several groups (classes are lenses, not
partitions).

## Line format

JSONL append-only `{ts, from, to, body}`, Siglary{best}, state-change
only (POLICY Rules 1, 2, 9). One line per group at slate posting:

`group G-NNN class=<class> members=<k> issues=#a #b ... state=open`

Census refreshes ride new genesis-form lines (`census <ts> total=<n>`)
when QUE issue cycles move the total materially.

## Enrollment

Enrolled 2026-12-03 by FLYⁿ Manager ›02 Registry & Activation on owner
order via main (2026-12-03 07:23 PT). Enrolled as FLY-033: the order's
expectation named FLY-025, but FLY-025…FLY-032 were already taken by the
per-PR channels (landed 2026-12-03T15:26:00Z) — next free id computed
from the live registry at enrollment.
