# Storage accountability — 3 Dec 2026

## What changed

At **15:34Z → 16:04Z**, free space fell from **15.38 GiB to 8.26 GiB** (**−7.12 GiB in 30 minutes**). The intermediate 15:49Z sample was 12.53 GiB free, so the last 15 minutes alone consumed another **4.27 GiB**. Inode use rose from **35.3% to 42.2%**. At 16:04Z the existing policy entered **blocked** state and kept exports paused. The 16:10Z `df` snapshot remained about **8.26 GiB free**.

The timing and measured paths make the likely storage consumers unusually clear: **five newly created Termux trees occupy 6.80 GiB**, and a separate new Git pack in the main repository is **0.40 GiB**. Their **7.20 GiB gross footprint** is close to the **7.12 GiB net free-space loss**. This is strong path-level correlation, not proof that each byte was newly allocated during the interval; there was no starting directory-size snapshot.

![Capacity, inode trend, and candidate tree sizes](storage-accountability.png)

## Event and consumer ledger

The five trees were born between **15:45:41Z and 15:56:43Z**:

| UTC | Consumer | Measured size at audit | Relationship |
|---|---|---:|---|
| 15:45:41 | `/workspace/termux-monorepo-doe-production-20261203` | 1.29 GiB | Main repo linked worktree; `cue/provider-doe-production-20261203` |
| 15:48:15 | `/tmp/termux-monorepo-vm-backup-exporter-20261203` | 1.28 GiB | Main repo linked worktree; `feat/vm-backup-exporter-integration-20261201` |
| 15:52:47 | `/tmp/cue-doe-baseline-origin-master-20261203` | 1.29 GiB | Main repo linked worktree; detached at `9e27353a4f` |
| 15:55:02 | `/workspace/termux-monorepo-pr5919-fix-seed` | 1.64 GiB | Standalone checkout, `master` at `3656a769ca` |
| 15:56:43 | `/workspace/termux-monorepo-pr5919-fix` | 1.29 GiB | Linked worktree in the seed checkout; `cue/mvt-reviewfix-20261203` |
| 15:47:21 | Main repo Git pack | 0.40 GiB | New pack under `/workspace/termux-monorepo/.git/objects/pack/` |

A second **0.33 GiB** Git pack was created inside the PR5919 seed checkout; it is already included in that checkout’s 1.64 GiB and is **not double-counted**. The event ledger is in [`storage-events.csv`](storage-events.csv); all watcher samples are in [`watcher-samples.csv`](watcher-samples.csv).

## Triggers and exclusions

- Watcher samples: **15:34Z warning** (free-space threshold), **15:49Z warning**, then **16:04Z blocked** (free space below the unchanged 10 GiB block threshold). The exporter was paused at every sample.
- `cue_backup.py` checks pressure before workspace scans or staging writes; `/home/ubuntu/vm-backup/staging` was only 4 KiB, and no >10 MiB files in its repo cache changed during the interval. The Cue exporter is therefore an unlikely source of this growth.
- Existing watcher log is path-blind and PID-blind. At 15:46:53Z the Storage+coordinator agent reported 43 shell sessions in the main repo and no MVT/test process; that is contemporaneous activity, not proof of which process wrote the trees. Agent/task searches did not tie the exact paths to a named writer. No active Git clone/fetch was found at 16:08Z.
- A separate unexplained reversal preceded the growth: **15:19Z → 15:34Z free space rose by 12.48 GiB**, while inode use also rose (33.8% → 35.3%; free inodes fell by 28,321). The existing log cannot identify which path or process caused that release.

## Current large consumers

Allocated-size snapshot: `/workspace` **22.34 GiB**, `/home/ubuntu/vm-backup` **12.43 GiB** (the repo cache), `/tmp` **12.15 GiB**, `/home/ubuntu/.local/share/manus/desktops` **4.07 GiB**, and `/workspace/muse-vm-workspace-backup` **3.80 GiB**. These include nested paths—do not add the nested rows to their parent totals. Backup, staging, cache, and worktree data were left intact.

## Audit boundary

This is a one-time, read-only investigation plus report files. No cleanup/deletion, retention change, threshold change, watcher edit/restart, or persistent PID-audit collector was made. Exact process-level attribution for past writes is unavailable because it was not being recorded; future PID/path attribution would require separate monitoring instrumentation.
