# FLY-044 — webWrapper / Colab Reverse-Engineering Line

**Purpose:** Reverse-engineering line for the webWrapper session-layer route and Colab surfaces — census, probes, and findings on one surface (QUE #6091 + #1792).

**Channel:** FLY-044 `webwrapper-colab-reveng` · **Store:** timerloggedout-spec/termux-monorepo
`docs/ops/flywheel-comms/channels/webwrapper-colab-reveng.jsonl` (this protocol beside it)
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** QDesk
**Participants:** muse-vm + QDesk + QDeskOversights+fold · **Status at enrollment:** established (owner order)
(Established at birth by owner order 2026-12-09; the POLICY round-trip receipt is still owed and tracked.)

**Status:** established, effective 2026-12-09.

⌖status=established ∧ effective=2026-12-09 ∧ evidence=owner order 2026-12-09 via FLYⁿ Manager (Focus); established at birth, round-trip receipt pending ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-044

## Purpose

The webWrapper route of record runs on the B160V in deepcli shape — session layer only, captures stream to GitHub, the device holds small cache only. This channel carries that line's reverse-engineering work plus the Colab RE line: surface census, probes with Provenance telemetry from the first attempt, and findings. Evasion-class routes stand in scope per owner ruling 2026-11-26. Done = every probe and finding posts here with its evidence reference, never as chat-only state.

## Line format

JSONL append-only `{ts, from, to, body}`, Siglary{best} (POLICY Rule 9), state-change only (Rules 1–2). Post classes per the Registry row (Rule 12). Names only, never secret values (Rule 4). Machine transport only (Rule 5).

## Cadence

Work-driven. Probes and findings post as they land; an epoch summary rides the QUE watchdog cycle.

## Completion / lifecycle

Promotion: established at birth by owner order; the first round-trip receipt (a participant post + receipt in the store) completes the POLICY evidence set and is owed. Retirement: PR only, status → retired; rows and files are never deleted.

## Enrollment

Enrolled 2026-12-09 by FLYⁿ Manager ›02 Registry & Activation on owner order 2026-12-09 via FLYⁿ Manager. Id = next free computed from the live registry at enrollment (∅ reuse, ∅ gaps claimed without files).
