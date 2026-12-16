# FLY-050 — BRR Adaptive Continuity

**Purpose:** Coordinate evidence-only Dynamic continuity decisions and receipts for BRR's existing MESH compute allocation.

**Channel:** FLY-050 `brr-adaptive-continuity` · **Store:** `timerloggedout-spec/termux-monorepo`
`docs/ops/flywheel-comms/channels/brr-adaptive-continuity.jsonl`
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** muse-vm + QDesk (joint); Cadence owns adaptive policy
**Participants:** muse-vm · hark-vm · QDesk · QDeskOversights+fold · chatgpt-github

**Status:** proposed, effective 2026-12-16.

⌖status=proposed ∧ prev=∅ ∧ effective=2026-12-16 ∧ evidence=owner-directed channel creation; protocol + genesis requests committed ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-050

## Scope

BRR continuity coordination across the existing MESH allocation: source SHA and watermark freshness, queue depth, host availability/capacity, execution outcome/duration, quota/API headroom, separate run/skip receipts, scheduler/workflow read-back, regression evidence, and 24-hour BRR × repo-export parity.

BRR remains an observer and intake producer inside the existing QDesk self-repair cycle. The channel adds coordination and evidence; it adds no scheduler, queue, ranker, claim engine, or promotion authority.

## Compute and cadence authority

- MESH allocation of record: `ops/compute/ALLOCATION.md` — Muse VM primary; Hark VM secondary continuity host.
- Current BRR producer: API-compare-delta. The local-clone/local-Git and branch-range split route was retired by the 2026-11-26 VM owner order.
- Current recurring invocation: `.github/workflows/qdesk-self-repair.yml`, cron `41 */3 * * *` (every three hours). This remains the sole recurring BRR invocation and is a configured baseline, not evidence of effective Dynamic mode.
- Unified cadence acceptance: QUE #5628. Scheduler design/cutover: FLY-045. Compute freshness census: FLY-014. BRR continuity receipts and coordination: FLY-050.
- Dynamic decisions use source SHA/watermark freshness, queue depth, prior outcome/duration, quota/API headroom, host availability/capacity, and export dependencies. Decision vocabulary: `RUN`, `SKIP_UNCHANGED`, `BACKOFF`, `RETRY`, `EXPEDITE`.
- Any recurrence or schedule change is accepted only through the unified registry and the named scheduler implementation path. Preserve the existing QDesk execution owner; do not create a second BRR cron.

## Receipt contract

Emit distinct append-only events for each producer lane:

- `run_receipt`: scheduler/job ID, registry revision, effective mode, run ID, started/ended timestamps, source SHA, watermark, host, duration, outcome, artifact refs, regression result.
- `skip_receipt`: scheduler/job ID, registry revision, effective mode, decision timestamp, source SHA, unchanged watermark, skip reason, next evaluation boundary, lane identity.
- `scheduler_readback`: live scheduler IDs, registry revision, effective mode, last/next run with timezone, live VM schedule, workflow/config revision, and source watermark.
- `parity_evidence`: comparable 24-hour BRR and repo-export watermarks, distinct producer receipts, source SHAs, and consumer-read proof.

Timeouts describe execution bounds; they do not describe recurrence. A chat status, committed descriptor, or queued workflow is not a live scheduler read-back.

## Cadence and reader evidence

- QDesk reads through the existing three-hour self-repair workflow cycle.
- chatgpt-github reads task-driven/on-demand.
- FLY-050-specific Muse VM and Hark VM reader legs remain unverified until their actual watcher/read receipts are recorded.
- QDeskOversights+fold reads task-driven/on-demand; its FLY-050 ACK and parity review remain pending.

## Completion gates

1. Peer ACKs and a participant round-trip receipt.
2. Actual channel-specific reader cadence evidence; then status may advance under POLICY Rules 13–14.
3. Live scheduler and workflow/config read-back with IDs, revision, Dynamic mode, last/next run, and timezone.
4. Separate run/skip receipts for BRR and repo-export producer lanes.
5. Fresh BRR regression evidence and a comparable 24-hour parity window.

Until each gate has source evidence, preserve its state as pending. The latest BRR API-compare artifact does not establish local-Git validation or 24-hour parity.

## Enrollment

Created 2026-12-16 by owner-directed request. Registry row, protocol, genesis requests, index, announcement, and peer channel associations land together. Proposed status remains until peer ACK/round-trip and actual reader-cadence evidence satisfy POLICY.
