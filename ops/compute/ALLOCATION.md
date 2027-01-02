# Large Job Allocation — 2026-11-18

Allocation of the fleet's large jobs across the extended compute surface. Companion to ops/compute/BACKLOG.md. Templates: BOINC work units - mesh-RFP pattern - Temporal chaining - Actions slice chaining (a set, never a sole route).

## Surface capacity cards

| Surface | Card | Standing load |
|---|---|---|
| Muse VM | 4 vCPU EPYC - ~8 GB RAM - CPU-only - 0% tokens | Temporal - staging index - registry cadence jobs |
| Hark VM | same class - seat capped to 2026-11-19 00:46 PT, compute live | export cadence (2h) |
| Actions | free minutes (public repo) - per-job wall cap - API bucket = binding constraint | QUE machinery - dispatch - gates |
| Free-tier planes | Workers - Deno - Lambda - Cloud Run (~233k req/day in registry) | request-shaped slices |
| Pool | 9,588 inference endpoints - unmetered bulk | inference only |

## Coordination/control surface candidates

| Surface | Mesh role | State | Evidence / gate |
|---|---|---|---|
| Linear | Coordination/control: issues, projects, docs, comments. | `PENDING CANDIDATE` | Connected surface available; feedback→issue run skipped issue creation at the workspace Free issue limit. Compute Mesh routing remains pending evidence. |
| Workbench cloud coding | Candidate executor only for Linear-coordinated repo work. | `EXECUTION UNVERIFIED` | Workbench enabled; Small `termux-monorepo` environment exists; coding sessions = 0 reported. Verify an actual run, run-specific credits/quota, and mesh routing before execution promotion. Cloud coding ∧ Automations consume shared AI credits; both remain `UNTRIGGERED`. |

## Allocation

| Large job | Surface | Pattern |
|---|---|---|
| #5587 stress-test waves | Pool via Actions dispatch slices | provider-invoke / provider-batch, one provider per slice |
| Brain family wiring #5588 | QUE machinery builds - Muse VM hosts E2E passes | build slices + VM verification |
| ADE-SYNAPSE landing (backlog 17) | QUE machinery rebase/merge - VM registry wiring | all-additive branch, clean rebase |
| MiroFish / OASIS pilot sims | Muse VM orchestration (Temporal) - agents on pool | checkpointed units, state in staging index |
| BiFrost routing gateway | Hark VM | standing service, separate host from Temporal |
| BRR full + delta cycles | Muse VM primary (daily 05:52:19 PT); Hark VM fallback (daily 07:30 PT; skip if Muse published); QDesk full inventory + QUE intake (every 3h) | API-compare-delta is the current VM producer; local-clone/branch-range split retired by 2026-11-26 owner order. These remain distinct producer lanes under Dynamic coordination via unified registry #5628 + FLY-045; retain separate run/skip receipts and watermark parity evidence. |
| Pool generation + probe rotation | Muse VM (vm-pool-refresh) - probe slices via Actions | rotating slice grows probe_ok coverage |
| Endpoints-db rebuild | Muse VM (vm-endpoints-db-rebuild) | daily join |
| Linguist Zipf + notation corpus runs | Muse VM weekly (vm-compute-cycle) | corpus statistics batch |
| clf-lab tier replication | Muse VM | per-tier cells |
| HindSight + ML Ops | Muse VM (vm-mlops-daily) | daily |
| Jules publish-2 + harvest processing | Muse VM | chunked, idempotent |

## BRR adaptive continuity registration (2026-12-16)

- MESH allocation: Muse VM primary; Hark VM daily fallback; QDesk three-hour full-inventory/QUE lane. Repo-export-sync remains a separate daily export lane.
- Current VM BRR producer is API-compare-delta; local-Git and branch-range partitioning are retired by the 2026-11-26 VM owner order.
- Cadence authority: unified registry #5628; scheduler design FLY-045; BRR coordination FLY-050. Dynamic scheduling coordinates distinct producer lanes without creating another scheduler.
- Dynamic inputs: source SHA/watermark freshness, queue depth, outcome/duration, quota/API headroom, host availability/capacity, export dependencies. Emit distinct run_receipt and skip_receipt per lane.
- Latest VM artifact: 2026-12-15; Generated 2026-12-15T14:19:55.635396Z against master SHA `66c852c3e9db5fc7e8584e4b5020d66d4ac20e1f`; 4,564 branches; 3,074 DIVERGED; 1,489 BEHIND; 1 IN_MASTER; 0 AHEAD/UNKNOWN; 46,901 stranded-ahead commits; method=API-compare-delta, explicitly `no local git`.
- Live scheduler revision, effective Dynamic mode, last/next run, reader cadence, separate receipts, and 24-hour parity remain pending. Timeout values describe execution bounds, not recurrence.

## Rules

- A job larger than one slice MUST checkpoint (Temporal or staging index) before it starts; uncheckpointed long work does not allocate.
- Slice size follows the tightest cap on its surface; the mesh, not the slice, carries the duration.
- Every allocation records participation credit in the run's export (which surface ran which unit).
- Reallocation on surface loss is automatic by template: units return to the registry unclaimed.
