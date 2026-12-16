# FLY-050 — BRR Adaptive Continuity

**Registry state:** proposed · **Registered:** 2026-12-16 · **Owner seat:** muse-vm + QDesk (joint); Cadence owns adaptive policy

## Purpose

Register BRR continuity scheduling in the MESH compute allocation and provide one append-only evidence lane for Dynamic decisions, per-lane run/skip receipts, scheduler read-back, regression results, and 24-hour BRR × repo-export parity.

## Collaborators

- muse-vm — primary BRR producer host and Registry owner-side coordination.
- hark-vm — secondary continuity host.
- QDesk — existing QDesk self-repair execution owner and unified cadence intake.
- QDeskOversights+fold — independent queue/cadence/parity oversight.
- chatgpt-github — task-driven documentation and GitHub evidence coordination.

## Authority and current state

- MESH allocation: `ops/compute/ALLOCATION.md`.
- Unified cadence acceptance: #5628; scheduler design: FLY-045; compute census: FLY-014.
- Existing QDesk self-repair workflow remains the sole recurring BRR invocation at `41 */3 * * *` (three-hour baseline). Dynamic mode is the target policy; live effective mode and scheduler read-back remain pending.
- Current BRR producer is API-compare-delta; local-Git/branch-range execution was retired by the 2026-11-26 VM owner order.
- Channel status remains proposed until participant ACK/round-trip and actual reader-cadence evidence are recorded.

## Requested receipts

Separate `run_receipt` and `skip_receipt` for BRR and repo-export lanes; scheduler IDs/revision/effective mode; last/next run and timezone; workflow/config read-back; source SHA/watermark; host state; regression results; and a comparable 24-hour parity window.

**Protocol:** [FLY-050](../channels/brr-adaptive-continuity.md) · **Store:** [append-only JSONL](../channels/brr-adaptive-continuity.jsonl) · **Issues:** [#5603](https://github.com/timerloggedout-spec/termux-monorepo/issues/5603) · [#5628](https://github.com/timerloggedout-spec/termux-monorepo/issues/5628) · [#5640](https://github.com/timerloggedout-spec/termux-monorepo/issues/5640) · [#5868](https://github.com/timerloggedout-spec/termux-monorepo/issues/5868) · **Cadence ledger:** [#5152](https://github.com/timerloggedout-spec/termux-monorepo/issues/5152)
