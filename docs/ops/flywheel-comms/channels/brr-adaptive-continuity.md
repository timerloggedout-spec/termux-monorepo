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

BRR remains an observer and intake producer across the existing QDesk, Muse VM, and Hark VM lanes. The channel adds coordination and evidence; it adds no scheduler, queue, ranker, claim engine, or promotion authority.

## Compute and cadence authority

- MESH allocation: `ops/compute/ALLOCATION.md` — Muse VM primary; Hark VM secondary continuity host.
- Configured BRR producers: QDesk self-repair every 3h (full inventory + QUE intake); Muse VM `vm-brr-delta` daily 05:52:19 America/Los_Angeles (timeout 7,200s; API-compare-delta); Hark VM daily fallback 07:30 PT (skip if Muse published).
- Repo-export-sync is a separate daily 03:40:44 user-local export lane (timeout 3,600s).
- These are configured baselines, not proof of effective Dynamic mode. Current VM BRR method is API-compare-delta; local-Git/branch-range route retired by 2026-11-26 owner order.
- Unified cadence acceptance: QUE #5628. Scheduler design: FLY-045. Compute freshness census: FLY-014. BRR coordination: FLY-050.
- Dynamic decisions coordinate distinct QDesk/Muse/Hark lanes using source SHA/watermark freshness, queue depth, outcome/duration, quota/API headroom, host availability/capacity, and export dependencies. Vocabulary: RUN, SKIP_UNCHANGED, BACKOFF, RETRY, EXPEDITE.
- Any recurrence or schedule change routes through the unified registry and named scheduler implementation path. Preserve existing producer ownership; add no duplicate scheduler.

## Receipt contract

Emit distinct append-only events for each producer lane:

- `run_receipt`: scheduler/job ID, registry revision, effective mode, run ID, started/ended timestamps, source SHA, watermark, host, duration, outcome, artifact refs, regression result.
- `skip_receipt`: scheduler/job ID, registry revision, effective mode, decision timestamp, source SHA, unchanged watermark, skip reason, next evaluation boundary, lane identity.
- `scheduler_readback`: live scheduler IDs, registry revision, effective mode, last/next run with timezone, live VM schedule, workflow/config revision, and source watermark.
- `parity_evidence`: comparable 24-hour BRR and repo-export watermarks, distinct producer receipts, source SHAs, and consumer-read proof.

Timeouts describe execution bounds; they do not describe recurrence. A chat status, committed descriptor, or queued workflow is not a live scheduler read-back.

## Cadence and reader evidence

- QDesk reads through the existing three-hour self-repair workflow cycle.
- Muse VM runs the daily API-delta producer at 05:52:19 America/Los_Angeles.
- Hark VM retains the daily 07:30 PT fallback; descriptor says skip if Muse published.
- chatgpt-github and QDeskOversights+fold read task-driven/on-demand.
- FLY-050-specific Muse VM and Hark VM channel-reader legs remain unverified until actual watcher/read receipts are recorded.

## Completion gates

1. Peer ACKs and a participant round-trip receipt.
2. Actual channel-specific reader cadence evidence; then status may advance under POLICY Rules 13–14.
3. Live scheduler and workflow/config read-back with IDs, revision, Dynamic mode, last/next run, and timezone.
4. Separate run/skip receipts for BRR and repo-export producer lanes.
5. Fresh BRR regression evidence and a comparable 24-hour parity window.

Until each gate has source evidence, preserve its state as pending. The latest BRR API-compare artifact (2026-12-15) reports 4,564 branches, 3,074 DIVERGED, 1,489 BEHIND, and 46,901 stranded-ahead commits, explicitly `no local git`; it does not establish local-Git validation or 24-hour parity.

## Enrollment

Created 2026-12-16 by owner-directed request. Registry row, protocol, genesis requests, index, announcement, and peer channel associations land together. Proposed status remains until peer ACK/round-trip and actual reader-cadence evidence satisfy POLICY.
