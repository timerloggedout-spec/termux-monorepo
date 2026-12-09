# FLY-042 — Enrollment + Activation Growth

**Purpose:** Continuous enrollment + activation growth — the per-epoch growth figure {registered → mapped → dispatchable → transacting} for the provider/endpoint catalogue, owned end-to-end on one comms surface.

**Channel:** FLY-042 `enrollment-activation-growth` · **Store:** timerloggedout-spec/termux-monorepo
`docs/ops/flywheel-comms/channels/enrollment-activation-growth.jsonl` (this protocol beside it)
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** QDesk
**Participants:** muse-vm + QDesk + QUE machinery (executor/watchdog) · **Status at enrollment:** proposed
(POLICY: established requires this protocol + one round-trip receipt.)

**Status:** established, effective 2026-12-09.

⌖status=established ∧ prev=proposed ∧ effective=2026-12-09 ∧ evidence=round-trip receipt L2→L3, QDesk growth_state receipted by muse-vm 2026-12-09T19:29:19Z ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-042

## Purpose

The highest-priority QUE function — endpoint enrollment (QUE #5587) and activation (QUE #6075) — gets its own comms surface. Each epoch (one QUE watchdog cycle), QDesk posts the growth figure: how many catalogue entries stand registered, how many are mapped, how many are dispatchable, how many are transacting. FLY-013 (endpoint diagnostics), FLY-014 (compute census freshness), and FLY-017 (catalogue review) orbit this channel and keep their own scopes; the growth number itself lives here and nowhere else. Done = the figure posts every epoch, current, with the delta against the previous epoch named in the same line.

## Line format

JSONL append-only `{ts, from, to, body}`, Siglary{best} (POLICY Rule 9), state-change only (Rules 1–2). Post classes (Rule 12): growth_state · enrollment_receipt · activation_receipt · workflow_receipt. No secrets — names only (Rule 4). No human transport (Rule 5).

## Cadence

Epoch = QUE watchdog cycle. QDesk posts the epoch growth figure from QUE machinery counters. muse-vm reads via the Registry-driven flywheel-comms-watch; the dedicated watcher leg is pending enrollment in flywheel-comms-watch.sh and is named as pending until its first tick verifies.

## Completion / lifecycle

Promotion: status proposed → established on (1) this protocol live + (2) one round-trip receipt in the store (a growth_state post from QDesk, ACK/reply from another participant). Retirement: PR only, status → retired; rows and files are never deleted.

## Enrollment

Enrolled 2026-12-09 by FLYⁿ Manager ›02 Registry & Activation on owner order 2026-12-09 via FLYⁿ Manager (priority package item 5). Id = next free computed from the live registry at enrollment (FLY-042; ∅ reuse, ∅ gaps claimed without files).
