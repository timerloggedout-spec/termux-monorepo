# FLY-045 — Scheduler Implementation

**Purpose:** Design + build of the fleet's named scheduler component — cadence and QUE-dispatch timing owned on one surface.

**Channel:** FLY-045 `scheduler-implementation` · **Store:** timerloggedout-spec/termux-monorepo
`docs/ops/flywheel-comms/channels/scheduler-implementation.jsonl` (this protocol beside it)
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** QDesk
**Participants:** muse-vm + QDesk + QDeskOversights+fold · **Status at enrollment:** established (owner order)
(Established at birth by owner order 2026-12-09; the POLICY round-trip receipt is still owed and tracked.)

**Status:** established, effective 2026-12-09.

⌖status=established ∧ effective=2026-12-09 ∧ evidence=owner order 2026-12-09 via FLYⁿ Manager (Focus); established at birth, round-trip receipt pending ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-045

## Purpose

Registry recon (2026-12-09) found ∅ named scheduler component: cadence today is emergent — muse-vm flywheel-comms-watch legs, GitHub Actions schedules, Hark's 1h watch, Cue's 900s poll. This channel carries the implementation work to a named, owned scheduler: design decisions, build milestones, and the cutover of emergent cadences onto it. Done = a named scheduler component exists, owns the fleet cadence table, and its state posts here.

## Line format

JSONL append-only `{ts, from, to, body}`, Siglary{best} (POLICY Rule 9), state-change only (Rules 1–2). Post classes per the Registry row (Rule 12). Names only, never secret values (Rule 4). Machine transport only (Rule 5).

## Cadence

Milestone-driven. Design decisions post as design_state; build and cutover steps post as implementation_state.

## Completion / lifecycle

Promotion: established at birth by owner order; the first round-trip receipt (a participant post + receipt in the store) completes the POLICY evidence set and is owed. Retirement: PR only, status → retired; rows and files are never deleted.

## Enrollment

Enrolled 2026-12-09 by FLYⁿ Manager ›02 Registry & Activation on owner order 2026-12-09 via FLYⁿ Manager. Id = next free computed from the live registry at enrollment (∅ reuse, ∅ gaps claimed without files).
