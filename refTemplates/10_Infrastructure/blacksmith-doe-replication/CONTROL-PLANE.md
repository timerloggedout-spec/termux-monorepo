# DoE source control-plane contract

## Authority

`timerloggedout-spec/termux-monorepo` is the authoritative DoE control plane for the related organization repositories. The source repository owns the canonical tournament definitions, factor and treatment specifications, test-suite revisions, acceptance criteria, adjudication rules, and version history.

`Research-Astute` is the confirmed organization-level Blacksmith candidate; the Nov 25 integration-mesh poll recorded a `blacksmith-sh` installation there. `Research-Astute/glowing-rotary-phone` is the designated Research Staging target. PR #5873 transferred the former `search-astute-ly` repositories to `AsAstraNeoNexus`; a current Blacksmith installation and repository-selection receipt for that destination remains pending. Selected organization repositories act as execution adapters, consuming version-pinned instructions from the source control plane and returning attributable evidence.

The authority chain is:

1. **Define** — source DoE Tournaments records the tournament, suite revision, factors, treatments, input data revision, metric definitions, and acceptance contract.
2. **Approve** — source control-plane validation checks schema, provenance, security preflight, and immutable revision pins.
3. **Dispatch** — the source control plane sends the approved run contract to each selected organization repository.
4. **Execute** — organization workflows run the exact approved contract on their assigned lane: GitHub-hosted standard runners or Blacksmith-managed organization runners. The owner-defined fleet self-host plane exposes service surfaces through GitHub Workflows and owner accounts. Gravitee selfhost is the reference implementation: an ephemeral APIM stack on `ubuntu-latest`, with image-cache and mesh-state handoff and dual-gateway verification. Fresh repeat run [47713658606](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47713658606) passed with a 393-second job queue, 154-second execution, cache hits, and a 2,894-byte state export. VM-native hosting remains outside scope.
5. **Attest** — each organization returns a signed or hash-addressed run receipt and immutable evidence artifacts.
6. **Adjudicate** — source DoE Tournaments evaluates the returned evidence against the source-owned acceptance contract and records the verdict.

Runner completion is execution telemetry. The source DoE adjudication is the acceptance decision.

## Version-pinned run contract

The source validates the dispatch contract using these fields before dispatch:

| Dispatch field | Source of authority | Purpose |
|---|---|---|
| `tournament_id` | Source DoE Tournaments | Stable experiment identity |
| `suite_id` / `suite_revision` | Source repository | Exact test definition |
| `control_plane_sha` | Source repository | Immutable control-plane revision |
| `source_baseline_sha` | Source repository | Immutable Termux baseline |
| `target_repository` | Source dispatch manifest | Organization execution destination |
| `incumbent_version` | Tournament manifest | Established system under comparison |
| `candidate_version` | Tournament manifest | Candidate system under comparison |
| `input_revision` | Tournament manifest | Reproducible input/data set |

The source pins `control_plane_sha`, `source_baseline_sha`, `suite_revision`, and `input_revision` before dispatch. Official comparisons use full 40-character commit SHAs; branch names support exploratory refreshes.

Each returned execution receipt carries these fields:

| Receipt field | Source of authority | Purpose |
|---|---|---|
| `runner_lane` / `runner_image` | Execution receipt | Compute provenance |
| `workflow_run_id` / `attempt` | GitHub Actions | Execution trace |
| `started_at` / `completed_at` | Execution receipt | Timing and resource accounting |
| `outcome` / `metrics` / `artifact_digests` | Execution receipt | Evidence returned for adjudication |

Receipt validation requires every listed receipt field. Source DoE adjudication rejects a receipt with any required field missing.

## Dispatch and execution boundary

Reuse the existing [Receiver Mesh](../../../docs/ops/RECEIVER-MESH.md) envelope, HMAC verification, dedupe, allowlist, dead-letter, and replay discipline as the design reference. Its documented state is PROTOTYPE: the Worker `RECEIVER_REPO` points to the source repository, and `RECEIVER_DISPATCH_TOKEN` is scoped to that repository alone. The source GitHub App inventory records one source-repository installation with read-only permissions. Current receiver credentials remain scoped to the source repository. Organization dispatch requires a separately approved GitHub App installation scoped to the selected target repositories, with the permissions required by the receiver workflow. Each installation owner approves the scope. Keep source receiver credentials separate and source-scoped. Store the target installation credential in a protected source Actions environment. The source dispatch payload contains identifiers, immutable SHAs, and non-secret run parameters.

When deployed, each selected organization repository provides a thin receiver workflow:

- Accept the approved tournament event and validate its payload schema.
- Verify the source repository, allowed suite identifier, immutable source SHA, and target repository identity.
- Check out the source baseline at the supplied SHA with full history and submodule hydration disabled by default.
- Execute only the approved suite revision and selected treatment.
- Record the local workflow run, runner image, resource use, and artifact digests.
- Return a machine-readable receipt to the source evidence intake.

Organization adapters provide execution mechanics. The source repository remains authoritative for test definitions and adjudication. Organization-local edits to a suite or acceptance rule create a proposed source change and a new versioned comparison.

## Matched infrastructure lanes

Run the same approved input, suite revision, source SHA, candidate version, and output schema across:

- **Incumbent runner lane:** GitHub-hosted `ubuntu-latest` on the public Research Staging repository.
- **Blacksmith candidate lane:** organization-managed `blacksmith-4vcpu-ubuntu-2604`, matched to the public GitHub runner's 4-vCPU class.
- **Fleet self-host plane:** owner-defined service surfaces reachable via GitHub Workflows and owner accounts; Gravitee selfhost is the reference implementation (ephemeral APIM stack on `ubuntu-latest` with image-cache and mesh-state handoff). Record the service plane separately from the physical runner label.
- **Optional independent lanes:** independently attributable OS, architecture, or treatment partitions.

Keep credentials, caches, and artifacts scoped to their execution lane. Start with one Blacksmith job per comparison. Expand concurrency when suite partitioning and evidence justify it. Record actual vCPU, memory, storage, image version, and any free runner-size upgrade in every receipt.

## Optimization and decision gate

Keep the Blacksmith free-trial lane active alongside the incumbent until the comparison is complete. Record live trial entitlements and expiry before planning the cohort. Optimize each lane independently, then run matched workloads with identical source SHA, suite revision, inputs, and acceptance criteria.

Compare queue time, wall-clock duration, throughput, cache hit rate, failure/retry rate, resource use, and trial/steady-state cost. Repeat cohorts sufficiently to characterize variance and preserve immutable receipts for every run.

The source DoE authority makes the keep/adopt/retire decision after optimization, matched execution, and evidence adjudication. PR lifecycle state, architecture preference, and isolated successful runs remain separate from that decision gate.

## Schedule-delivery verdict — 2026-12-06

The executor and watchdog schedule events remain far below their declared 15-minute cadence. The mesh-tailnet probe remains below its declared 2-hour cadence. Re-registration restored schedule-event activity; current inter-event spacing still shows cadence durability pending.

| Workflow | Declared cron | Latest 20 schedule events | Median gap | p90 gap | Queue p50/p90 s | Duration p50/p90 s |
|---|---|---:|---:|---:|---:|---:|
| Dispatch executor 416155269 | */15 * * * * | 20 success | 8.38 h | 20.75 h | 8/77 | 19/24 |
| Dispatch watchdog 405572638 | */15 * * * * | 18 success / 2 failure | 8.51 h | 18.90 h | 7/178 | 238/276 |
| Mesh tailnet probe 422441966 | 17 */2 * * * | 19 success / 1 failure | 9.76 h | 22.91 h | 7/139 | 22/25 |

Job queue p50/p90 uses workflow created_at to first job started_at; job duration uses first job start to last job completion. Latest 20 schedule runs show queue p50/p90 of 8/77 seconds for executor, 7/178 seconds for watchdog, and 7/139 seconds for mesh probe. Job duration p50/p90 is 19/24, 238/276, and 22/25 seconds respectively. This separates schedule-event starvation from runner queue delay. The continuity pointer and Flywheel registry record the 15-minute VM que-drain-drive as the established prosthesis for starved Actions schedules. Keep it as the executor/watchdog cadence mechanism until repeated schedule events meet the declared cadence. Runner-provider changes address execution capacity; the drain-drive addresses schedule-event starvation.

## Evidence integrity and security gates

Run repository hygiene and secret scanning before executing organization-controlled code. Review tracked shell histories, session files, workflow scripts, package hooks, and credential-bearing configuration. Rotate or revoke exposed credentials and remove sensitive artifacts from repository history as indicated by the scan.

Use read-only checkout permissions for baseline acquisition. Scope dispatch credentials to the intended repositories and event. Keep secrets out of pull-request and fork execution paths. Store receipts and artifacts with content digests and source revision metadata.

A source adjudication requires a complete receipt, matching immutable pins, and all acceptance metrics. Missing evidence is recorded as pending or incomplete according to the source-owned contract. Preserve incumbent and candidate observations as separate versioned records.

## Rollout sequence

1. Confirm the Research Staging target repository ID, default branch, and Blacksmith app repository selection.
2. Compare candidate repositories by complete Git tree and commit ancestry; preserve the source SHA as the experiment baseline.
3. Complete repository hygiene and secret preflight for the selected workload.
4. Validate the source-owned tournament and dispatch/receipt schemas.
5. Obtain the separately scoped, owner-approved GitHub integration write access required to install the receiver workflow.
6. Install the matched benchmark workflow in Research-Astute/glowing-rotary-phone.
7. Run cold-cache and warm-cache cohorts on GitHub-hosted ubuntu-latest and Blacksmith 4-vCPU runners.
8. Capture run queue latency, job duration, checkout duration, smoke duration, runner resources, cache hits, and free-credit consumption.
9. Return immutable receipts and artifacts to source DoE Tournaments for adjudication.
10. Record the Gravitee self-host plane as the third execution plane; compare its weekly boot/verify/sync receipt separately from compute-runner cohorts.

## Operational status

The source PR documents the architecture and reusable execution pattern. Organization workflow deployment, dispatch credentials, live runner execution, and first tournament adjudication remain separate rollout milestones. The initial pilot is staged in Research-Astute/glowing-rotary-phone; current repository write integration and Blacksmith app repository selection are prerequisites to the first run. Record each milestone against its actual repository commit and workflow evidence.


## Source-owned DoE records

The control plane is grounded in the existing DoE records and implementation in `timerloggedout-spec/termux-monorepo`:

- [DoE Family](../../../docs/ops/DOE-FAMILY.md) defines the DoE family, campaign membership, and ownership boundaries.
- [DoE Taxonomy](../../../docs/ops/DOE-TAXONOMY.md) defines design classes and terminology.
- [DoE Methods of the Epoch](../../../docs/ops/DOE-METHODS-EPOCH-2026-11-03.md) records implemented methods, design discipline, and verdict criteria.
- [DoE Scoring Intake](../../../docs/ops/DOE-SCORING-INTAKE.md) defines the evidence consumed by DoE scoring.
- [DoE Proof Coverage](../../../docs/ops/DOE-PROOF-COVERAGE.md) points to the canonical [proof index](../../../experiments/doe/proofs/INDEX.md) and [proof manifest](../../../experiments/doe/proofs/MANIFEST.json).
- [Manager Tournament Contract](../../../docs/research/MANAGER-TOURNAMENT-CONTRACT.md) defines the manager-policy comparison protocol.
- [Receiver Mesh](../../../docs/ops/RECEIVER-MESH.md) defines the current prototype's HMAC, dedupe, allowlist, dead-letter, and repository-dispatch envelope.
- [GitHub App Process](../../../docs/ops/GITHUB-APP-PROCESS.md) and [GitHub App Credential Readiness](../../../docs/ops/GITHUB-APP-CREDENTIAL-READINESS.md) define installation scope, permission approval, and credential custody.

- `deepcli/deepcli/observatory/doe.py` provides the implemented factorial, Taguchi L9, and randomized assignment helpers; `deepcli/deepcli/observatory/tournament.py` provides campaign ranking helpers.

The manager-tournament contract applies to manager-policy cohorts. Other DoE family campaigns retain their own registered experiment contracts, schemas, and acceptance criteria.

These records remain the source authority. The organization dispatch/receipt adapter described in this document is a rollout design; its deployment and first end-to-end adjudication require separate evidence.


## Observed repository inventory — 2026-11-25

- `search-astute-ly/termux-monorepo_enterprise` and `search-astute-ly/termux-monorepo_enterprise_too` are public forks of the source repository. Their `master` heads are identical (`6567e175ef1b1abe808fb76ca333d2f6ceeaccd8`) and their complete Git tree SHAs are identical (`9e13a7d3d3f454075c32b8018ae1df4238a3856d`). The GitHub page reports 33,369 commits behind upstream. Treat them as duplicate mirrors rather than independent experimental treatments.
- The source repository and both Search-Astute forks track the same root `.Xauthority` and `.bash_history` blobs (`17aef6f21bac696605551e441295f21788ee3b1a` and `2f6af338f9bdf8a04346c2eeac2e7391d480b00a`). The history contains 501 lines; the targeted pattern scan returned zero matches for common GitHub tokens, AWS keys, bearer tokens, password assignments, or private-key patterns. This bounded result records the tested patterns; full secret review remains a separate security gate. The 57-byte binary `.Xauthority` artifact remains sensitive session material. Source cleanup is proposed in [PR #5866](https://github.com/timerloggedout-spec/termux-monorepo/pull/5866), which removes both files from the current tree and adds ignore rules. Historical blob removal across the source and forks, session rotation, and fork cleanup remain pending.
- The linked GitHub organization-member inventory for `Research-Astute` exposes five repositories. None is a Termux-monorepo fork or an identifiable DoE execution receiver. `glowing-rotary-phone` is a one-file repository described as Research Staging; `manus-ui-research-hub` is the Manus UI research integration hub. Treat the Research-Astute DoE target as unresolved until its repository identity is verified.
- The source GitHub App inventory records one installation limited to the source repository with read-only permissions. Organization repository writes through the current GitHub connector returned HTTP 403. The authenticated browser profile exposed repository controls, while the attempted security-remediation browser runs ended in execution failure or budget exhaustion. These attempts produced zero verified organization-repository changes.

This inventory is a dated observation. Refresh repository IDs, heads, tree SHAs, access, and security findings before dispatching a tournament.


## Ownership and access update — 2026-12-06

- PR #5873 merged on 2026-12-02 and transferred the former search-astute-ly repositories to AsAstraNeoNexus. The Nov 25 installation observation remains historical evidence; the destination organization's current Blacksmith installation and repository-selection scope require a fresh receipt.
- Research-Astute/glowing-rotary-phone is the public Research Staging repository and currently contains only its staging README. It is the designated pilot target for the matched runner workflow.
- Research-Astute/manus-ui-research-hub is the integration hub. Its README constrains it to documentation, repository metadata, and local tests; it remains outside the runner benchmark.
- The blacksmith-sh installation is recorded for Research-Astute by integration-mesh run https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/45582407792. A successful benchmark workflow run in the staging repository will provide definitive repository-selection and runner-eligibility evidence.
- The connected GitHub integration currently has read access to the staging repository metadata. Repository branch creation returned HTTP 403 integration access denial; obtain approved Contents: write access before deploying the benchmark workflow.
