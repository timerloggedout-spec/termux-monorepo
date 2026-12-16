# Compute Backlog Registry — consolidated 2026-11-18

One registry for the fleet's compute backlog, gathered from the scattered surfaces {QUE filings - compute-jobs dirs - goal workspaces - RFPs}. VM capacity card: 4 vCPU - ~8 GB RAM - CPU-only - <=2 GB RAM/job - 0% tokens for VM-local work. Intake route: QUE -> QDesk -> VM seat.

| # | Item | Home | State 2026-11-18 | Route |
|---|------|------|------------------|-------|
| 1 | Wired-89 stress test + pool participation vs 100% | QUE #5587 | First invoke wave fired 2026-11-18 (8 providers) - fraction unestablished | provider-invoke / provider-batch |
| 2 | Brain 21-family wiring + E2E receipt | QUE #5588 | Kernel landed (PR #5525) - wiring claimed, build failed on dead arms | QUE machinery + VM host |
| 3 | Rate-limit consolidation build | QUE #5309 | Claimed + escalated - 4 build attempts failed - route = pool selection | DoE pool selection pipeline |
| 4 | Pool alias reconciliation (3,443 unmapped endpoints-db rows) | ops/quota/endpoints-db.csv | Measured 2026-11-18 | vm-pool-refresh + vm-endpoints-db-rebuild crons |
| 5 | BRR x commits x regressions x comment-graph join | QUE #5640 | MESH continuity registered FLY-050; latest VM snapshot 2026-12-15; API-compare-delta; local-Git path retired | QDesk 3h full inventory/QUE + Muse daily delta + Hark daily fallback; Dynamic via #5628 / FLY-045 |
| 6 | BRR delta cycles | BRR v2 registry + MESH allocation | 2026-12-15 snapshot: 4,564 branches; 3,074 DIVERGED; 1,489 BEHIND; 46,901 stranded; API-only, no local Git; parity pending | Muse VM daily delta; Hark daily fallback; QDesk 3h full inventory/QUE; unified-registry Dynamic cutover pending |
| 7 | DreamBeans mapping fold-in | QUE #5588 input | Map complete (200) at compute-jobs/2026-11-17-dreambeans-map | VM read + register |
| 8 | Jules harvest publish-2 verification | compute-jobs/2026-11-17-jules-harvest | Collection 417/417 - publish unverified | VM |
| 9 | PR #5518 AWS Emulator pull-forward | QUE #5639 | Filed - admitted - queued | QUE machinery |
| 10 | D5 Understudy build | QUE #5580 | STALLED (lease-release stall-events) - wall Nov 19 12:00 PT | QUE machinery |
| 11 | Local small-model participants (model-layer matching) | QUE #5549 stamp c.6985076966 | Design stamped - placement unbuilt | VM local inference |
| 12 | Ranking step-2 cohort (v1 binding + L-shadow) | QUE #5546 | Unblocked - sequenced after #5587 | DoE scoring |
| 13 | clf-lab tier replication | PR #5609 | Tier1 replicated on Muse VM 2026-11-18 (12/12 cells) - further tiers gated on token-scope answer | VM |
| 14 | ML Ops daily + HindSight census | vm-mlops-daily cron | Running daily | VM |
| 15 | Mesh probe + availability census | #5549 | Probe-watch cron hourly - schedule starvation on the Actions leg | VM cron + Actions |

| 16 | BOINC-template adoption: registry cadence jobs as cross-surface work units | refTemplates boinc-distributed-compute-template | Template of record 2026-11-18 - adoption unbuilt | VM + Hark VM hosts |

| 17 | ADE-SYNAPSE brain architecture integration: rebase + land the diverged package, wire the brain-region registry into the #5588 family wiring | branch feat/ade-synapse-brain-architecture (head 67a6435129ba; owner-quoted 240812da5d59 in history) | DIVERGED ahead 22 / behind 167 - 15 files all-additive - status proposed_architecture - unlanded | QUE machinery |

| 18 | CompactifAI window (owner ruling 2026-11-18): burn the pre-Dec-2 post-usage window on bulk inference - endpoints-db alias reconciliation (3,443 unmapped rows) + System-1 intake classification; arm-agnostic wiring (OpenAI-compatible), own arms after Dec 2 | api.compactif.ai (carina-60b $0.022/1M in - quasar-1-2-358b 1M ctx) | Window OPEN until 2026-12-02 (pre-paid wallet flip; no top-up route under no-CC) - account billing state NOT ESTABLISHED, verify before volume | Pool arm via provider machinery |

Rules: a backlog item leaves this registry only with done-evidence (receipt + landed state). New compute work registers here at intake.

## 2026-12-16 — BRR adaptive continuity

BRR is wired into the MESH allocation through `ops/compute/ALLOCATION.md` and FLY-050. Current configured producers: QDesk self-repair every 3h (full inventory + QUE intake); Muse VM `vm-brr-delta` daily 05:52:19 America/Los_Angeles (timeout 7,200s; API-compare-delta); Hark VM fallback daily 07:30 PT (skip if Muse published); repo-export-sync separate daily 03:40:44 user-local (timeout 3,600s). These are configured baselines, not proof of effective Dynamic mode. Dynamic RUN/SKIP_UNCHANGED/BACKOFF/RETRY/EXPEDITE decisions and cadence changes route through unified registry #5628 and scheduler design FLY-045. FLY-050 records distinct per-lane receipts, source watermarks, host health, scheduler read-back, regression evidence, and 24-hour parity. Live Dynamic state and parity remain pending.

### Latest published VM BRR evidence — 2026-12-15

Generated 2026-12-15T14:19:55.635396Z against master SHA `66c852c3e9db5fc7e8584e4b5020d66d4ac20e1f`; 4,564 branches; 3,074 DIVERGED; 1,489 BEHIND; 1 IN_MASTER; 0 AHEAD/UNKNOWN; 46,901 stranded-ahead commits; method=API-compare-delta, explicitly `no local git`.