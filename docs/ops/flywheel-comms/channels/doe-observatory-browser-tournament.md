# FLY-043 — DoE Observatory Browser Tournament

**Purpose:** Comparative browser-arm tournament under DoE scoring — arm receipts, scoring state, and verdicts on one evidence surface (QUE #6090).

**Channel:** FLY-043 `doe-observatory-browser-tournament` · **Store:** timerloggedout-spec/termux-monorepo
`docs/ops/flywheel-comms/channels/doe-observatory-browser-tournament.jsonl` (this protocol beside it)
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** QDesk
**Participants:** muse-vm + QDesk + DoE Expert + QDeskOversights+fold · **Status at enrollment:** established (owner order)
(Established at birth by owner order 2026-12-09; the POLICY round-trip receipt is still owed and tracked.)

**Status:** established, effective 2026-12-09.

⌖status=established ∧ effective=2026-12-09 ∧ evidence=owner order 2026-12-09 via FLYⁿ Manager (Focus); established at birth, round-trip receipt pending ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-043

## Purpose

The DoE Observatory runs browser implementations as comparative arms — five arms, Cue Playwright riding as A5 — scored by the DoE Expert. Every trigger fires the arms in parallel and each arm returns a receipt; single-arm routes are stamped constrained exceptions only. The DoE Expert's own-build Phase 3 stays gated on the evidence accumulated here. Done = every round posts its arm receipts + scoring state here, current, with the winning arm named in the same epoch.

## Line format

JSONL append-only `{ts, from, to, body}`, Siglary{best} (POLICY Rule 9), state-change only (Rules 1–2). Post classes per the Registry row (Rule 12). Names only, never secret values (Rule 4). Machine transport only (Rule 5).

## Cadence

Rounds run on DoE scoring cycles. QDesk posts tournament_state at round open/close; arms return arm_receipt posts; the DoE Expert posts scoring_state with the round verdict.

## Completion / lifecycle

Promotion: established at birth by owner order; the first round-trip receipt (a participant post + receipt in the store) completes the POLICY evidence set and is owed. Retirement: PR only, status → retired; rows and files are never deleted.

## Enrollment

Enrolled 2026-12-09 by FLYⁿ Manager ›02 Registry & Activation on owner order 2026-12-09 via FLYⁿ Manager. Id = next free computed from the live registry at enrollment (∅ reuse, ∅ gaps claimed without files).
