---
name: adaptive-dynamic-awareness
description: Design, coordinate, and verify evidence-driven cadence across VM jobs, GitHub workflows, export producers, and collaborator surfaces using one registry-owned Dynamic policy.
---

# Adaptive Dynamic Awareness

Use this skill when creating, reconciling, or operating recurring VM/workflow jobs; coordinating producer lanes; changing run/skip behavior; or verifying cross-surface cadence propagation.

## Control objective

Derive each lane's next decision from current source, freshness, work, capacity, quota, and dependency evidence. Preserve one unified cadence authority and distinct producer identities.

## Authority and source order

1. Read the live Flywheel / unified cadence Registry and its policy.
2. Read the owning QUE issue and current channel protocol/store.
3. Read each VM job descriptor and GitHub workflow/config independently.
4. Read latest producer artifacts, watermarks, run/skip receipts, and consumer evidence.
5. Use CLAUDE.md, COMMS indexes, and cached summaries as discovery aids; re-fetch the Registry before mutation.

Route BRR continuity through FLY-050, unified acceptance issue #5628, and scheduler design lane FLY-045. MESH allocation of record: ops/compute/ALLOCATION.md.

## Classify schedule evidence

| Dimension | Meaning |
|---|---|
| schedule / cron | Configured admission recurrence |
| timeout_secs / timeout-minutes | Per-run execution bound |
| cron:timing-window | Metadata hint or operating window |
| observed_at | Actual evidence observation |
| last_run / next_due_at | Scheduler read-back and computed decision |

A timeout or timing-window value does not establish recurrence. A committed descriptor proves configuration content, not live scheduler state. A chat status or dispatch receipt does not replace scheduler read-back.

## Dynamic decision contract

Evaluate each producer independently under one registry-owned policy:

- RUN — changed source, stale evidence, or a dependency makes work useful.
- SKIP_UNCHANGED — source and relevant inputs match the prior watermark; emit a skip receipt.
- BACKOFF — evidence remains current while capacity, quota, or execution pressure is elevated.
- RETRY — a changed input or evidence-backed recovery condition justifies another attempt.
- EXPEDITE — material source change or freshness risk justifies earlier execution.

Inputs: source SHA, mirror freshness, prior watermark, queue depth, last outcome/duration, dependency state, quota/API headroom, host availability/capacity, rate limits, and downstream consumer deadlines.

## Required receipt fields

Every decision records policy/registry revision, lane identity, scheduler/job ID, effective mode, decision and reason, observed inputs, source SHA, prior/current watermark, run identity, timestamps, quota/capacity evidence, duration, outcome, artifact location, consumer, and next due time.

Keep run_receipt and skip_receipt separate for every producer lane. Preserve failed, skipped, and retried attempts as evidence.

## Cross-surface read-back gate

A cadence change is verified only when all surfaces agree:

1. Unified Registry records the accepted Dynamic policy and decision.
2. VM scheduler read-back confirms job IDs, registry revision, effective mode, last/next run, and timezone.
3. GitHub workflow/config read-back confirms the same revision and policy.
4. Each producer emits its own run or skip receipt with comparable source watermarks.
5. At least 24 hours of comparable receipts demonstrate coordinated decisions and consumer-read parity.

If a field lacks evidence, classify it as pending and retain the current configured schedule. Route schedule mutations through the owning Registry/QUE authority; keep one scheduler, queue, claim, and promotion authority.

## BRR MESH example — current evidence baseline

Configured producers as of 2026-12-16:

- QDesk self-repair: every three hours; full inventory + QUE intake.
- Muse VM vm-brr-delta: daily 05:52:19 America/Los_Angeles; 7,200s timeout; API-compare-delta.
- Hark VM: daily 07:30 PT fallback; skip if Muse published.
- Repo export: daily 03:40:44 user-local; 3,600s timeout; separate export watermark.

These are configured baselines, not proof of effective Dynamic mode.

Latest published VM artifact (2026-12-15): 4,564 branches; 3,074 DIVERGED; 1,489 BEHIND; 1 IN_MASTER; 0 AHEAD/UNKNOWN; 46,901 stranded-ahead commits. Method explicitly records API-compare-delta and no local git. The 2026-11-26 owner order retired the local-clone/local-Git route for the current VM producer.

Validation state:
- Current local-Git ancestry validation: unestablished for the current producer.
- Historical regression evidence: PR #5865 records focused BRR 6/6, legacy BRR 5/5, QUE intake 3/3, repo gate/DO style/portable smoke pass.
- Fresh regression rerun: pending.
- Separate per-lane run/skip receipts: pending.
- Live scheduler IDs/revision/effective Dynamic mode/last-next run: pending.
- 24-hour BRR × repo-export parity: pending.

FLY-050 remains proposed until peer ACK/round-trip and actual reader-cadence evidence. Treat configured producer schedules as baselines; report effective Dynamic mode only after live scheduler read-back.

## Closeout

Report the watched SHA, Registry revision, producer lanes, configured versus live cadence, decision receipts, regression evidence, parity window, verified state, and exact remaining evidence gaps. Use adaptive WAIT while runs are progressing; continue disjoint bounded work and re-fetch after every material change.
