# GVS5H → DoE Participants Pool Tournament Integration

**State:** candidate design · review requested · dispatch held  
**Campaign:** `gvs5h-ledger-pool-tournament`  
**Reference pin:** `slee-persis/GVS5H@40ec3d29a809e0c0a64a4f360fae3085d8f2464f`

## Decision

Adapt the GVS5H ledger-based manager/worker pattern as a repository-native DoE tournament treatment. Keep GVS5H in the `refTemplates/smods/INSPIRATION-SOURCES.md` metadata register for this increment. The tournament consumes the existing DoE participant pool, Scout selection, configured-instance identity, Mesh execution path, experiment records, and manager-tournament contract.

The adaptation extracts the orchestration method: fresh contexts, a shared task ledger, manager planning and task maintenance, isolated worker assignments, and independent verification. GVS5H's paper describes a serial manager → worker → manager → worker loop over shared workspace state. The paper's control flow is serial rather than a five-worker parallel fan-out. This integration preserves the serial control loop and makes team composition an explicit DoE factor.

GVS5H's reported benchmark outcomes remain source-specific claims. They carry zero prior weight in this campaign; only repository-local run evidence determines standings.

## Source findings

The pinned GVS5H source describes:

- a manager that writes an overarching plan and a bounded task list;
- fresh model contexts that recover state from shared ledger files;
- an ideation worker that records candidate approaches and pitfalls;
- a manager pass that folds findings into the task list;
- workers that receive the ledger plus one assigned task;
- an external verifier whose deterministic failure feedback overrides a manager's completion claim;
- a finalizer that emits the terminal artifact.

Source code is MIT-licensed under `codebase/v2-current/`. The paper, figures, assets, run results, and agent workspaces are CC BY 4.0. The LiveCodeBench fork, benchmark problem statements, and paper template dependencies retain separate terms. This integration uses high-level method extraction and attribution; source code, benchmark tasks, paper figures, and run artifacts remain outside the repository-native implementation.

## Repository authority mapping

| GVS5H concept | DoE / pool destination | Authority |
|---|---|---|
| Manager | Manager policy treatment; requests capability class + task | `docs/research/MANAGER-TOURNAMENT-CONTRACT.md` |
| Worker | DoE participant selected for one assigned task | `docs/ops/DOE-FAMILY.md` |
| Shared workspace | Ephemeral task/plan/task-list/notes/current-artifact workspace | Campaign implementation contract |
| Shared ledger | Append-only event and experiment evidence, with artifact hashes/references | `docs/research/AGENT-EVIDENCE-CONTRACT.md` + `EXPERIMENT.schema.json` |
| Manager arm | `manager_policy_id` | Manager tournament contract |
| Provider/model arm | Resolved provider/model + configured `instance_key` | `docs/ops/DOE-FAMILY.md` |
| Worker roster | Scout-selected team composed from live pool feed | DoE pool feed |
| Integrated result | Team-level outcome with its own `team_key`, n, posterior, and standing | DoE team-selection rule |
| Verifier | Deterministic verifier first; independent evaluator and human adjudication for unresolved cases | Manager tournament judge hierarchy |

### Selection boundary

Managers submit requests containing a capability class and task. For the factorial campaign, each request also carries the allocated `team_composition` level; Scout returns a roster that satisfies the requested homogeneous or heterogeneous specialty composition. A mismatch remains an EXPERIMENT observation with the requested and observed composition and is excluded from valid factorial-cell estimates. For the independent manager-version arena, Scout selects one roster and the exact roster is reused across both manager versions within the matched pair. Scout owns arm selection and selects from the live DoE pool feed. The manager policy remains the tournament treatment; provider selection remains a separate Scout decision. The feed's arm health, accumulated n, target, and posterior form the selection basis.

Team composition is a selectable unit. The pool generator uses specialty as its composition key and supports heterogeneous specialty mixes, with like-for-like comparisons within specialty. Each team receives its own evidence stratum: team n and posterior derive from team observations, while member-level n remains attached to each configured instance.

Mesh remains the compute/inference execution fabric. The tournament uses existing dispatch and admission paths; provider registry, queue, and runtime ownership remain with existing systems.

## Tournament design

The candidate design is a blocked 2×2 comparison:

| Factor | Levels |
|---|---|
| `manager_policy_id` | incumbent manager policy · `gvs5h-ledger-v1` |
| `team_composition` | homogeneous specialty · heterogeneous specialty |

A matched single-call control anchors the orchestration effect for the same task and resolved instance where the pool supports that match. The pilot design caps the GVS5H-inspired worker sequence at five worker turns as a repository budget choice; the cap is independent of the source paper's claims.

Blocks:

- task family;
- difficulty stratum;
- required specialty profile;
- frozen pool-feed / quota-snapshot revision.

Use the existing `mvt_shuffle` assignment mechanism within blocks. For the manager-version arena, draw one complete order from the two version permutations with `mvt_shuffle(orders, 1, seed)`; retain the seed, planned allocation, observed allocation, and sample-ratio-mismatch check. Freeze the task cohort, environment/tool inventory, evaluation rubric, budget, manager policy versions, and pool snapshot before the first dispatch. A changed task suite, manager policy, roster rule, or rubric starts a new cohort/version.

## Independent competitive version arena

The standalone campaign `gvs5h-manager-version-arena` compares two frozen manager versions:

- `incumbent-native` — incumbent manager policy and current execution path.
- `gvs5h-ledger-v1` — shared task ledger, serial fresh-context workers, manager integration, and deterministic verifier feedback.

The arena treats manager version as its sole experimental factor. Each matched pair reuses the same frozen task, exact Scout-selected roster and configured worker instances, environment, rubric, and equal resource ceilings. Each version receives an isolated copy of the same initial workspace; `mvt_shuffle` randomizes pair order. The pre-registered minimum is 30 completed matched pairs, with the standing DoE significance and minority-count rules governing promotion.

Campaign home: `experiments/doe/gvs5h-manager-version-arena/`.

The two studies answer different questions and retain separate records and standings:

| Campaign | Primary estimate |
|---|---|
| `gvs5h-ledger-pool-tournament` | Manager policy × team-composition effects |
| `gvs5h-manager-version-arena` | Incumbent vs GVS5H manager-version effect under matched rosters |

The version arena holds team composition constant within each pair. Its outcomes therefore remain independent of the factorial campaign's composition interaction estimate.

## Shared-ledger adaptation

The execution workspace carries the minimum state required for fresh-context continuation:

| Workspace item | Purpose |
|---|---|
| `task.md` | Frozen task statement or approved task reference |
| `plan.md` | Manager strategy and task decomposition |
| `tasks.json` | Task IDs, assigned arm references, dependencies, and states |
| `notes.md` | Curated findings and partial results |
| current artifact reference | Current candidate artifact path and digest |
| `events.jsonl` | Append-only local event sequence and state transitions |

Each worker starts in a fresh context and receives the shared ledger plus its single assigned task. Workers exchange state through the ledger; direct worker-to-worker messaging remains outside this treatment. The manager integrates worker outputs and decides the next task. A deterministic verifier evaluates each candidate artifact and returns structured feedback to the manager.

The canonical evidence plane stores allowlisted metadata, identities, timestamps, status, hashes, and artifact references. Prompt text, completions, credentials, secrets, arbitrary messages, and raw tool payloads remain outside canonical JSONL evidence. Workspace retention follows the campaign's approved artifact/privacy policy.

## Evidence and scoring

Every dispatched manager or worker invocation emits an `EXPERIMENT.schema.json` record with:

- `manager_policy_id`;
- resolved provider/model and arm;
- complete `treatment.instance` stamp and `instance_key`;
- cohort, task, repetition, status, provenance, confidence, and evidence references;
- `metrics.manager_instance_key`, `metrics.worker_index`, `metrics.task_id`, `metrics.pool_snapshot_sha256`, `metrics.scout_id`, and `metrics.team_key` where applicable.

The integrated match emits its team-stratum observation with a stable `team_key` and roster digest. Team-level outcomes remain separate from member-level observations; member n remains distinct from team n.

Primary outcomes:

1. deterministic correctness / verifier result;
2. integrated task acceptance.

Secondary observations:

- time-to-integration;
- measured input/output tokens and usage cost;
- feedback cycles and worker turns;
- retries and conflicts;
- human interventions;
- provider and model failures;
- task complexity;
- attribution confidence;
- Scout selection quality;
- team-level outcomes by specialty composition.

Missing evidence remains null / unscored. Execution status, task outcome, correctness, integration, regression, and resource cost remain separate axes. Throughput supports diagnosis and comparison; correctness and acceptance govern promotion.

Competition remains class-specific: arms compete on task outcomes, Scouts on selection quality, managers on integrated outcomes, and teams on team-stratum outcomes. The significance and accumulation bars in the existing DoE rules govern every standing claim. Culls and cherry-picked policy features are appended as design events with their wallet consequence where the participant has a wallet of record.

## Admission gates and current state

The candidate design is ready for review. Live dispatch remains held pending the existing pool and quota evidence:

- a fresh `arm-census/v1` and `pool-cadence/v1` derived from current source inputs;
- a published, fresh `ledger-snapshot/v1` with complete coverage and per-arm budget/reset fields;
- `eligible_count > 0` and health-gated arms selected from the feed;
- specialty assignments grounded in source records for every selected slot;
- frozen task cohort, rubric, environment/tool fingerprints, budget, and manager-policy hashes;
- configured-instance stamps and the applicable per-class / team n targets and significance basis.

The inspected `pool-cadence/v1` file was generated 2026-11-12, reports `eligible_count = 0`, and records the ledger snapshot as unavailable. The inspected `arm-census/v1` file was generated 2026-11-13. The separate endpoint diagnostic ledger dated 2026-11-26 reports one active endpoint generated from the fireable set; this later observation is a separate source epoch; the older pool feed remains stale and the quota snapshot remains unpublished. The current live admission state therefore remains pending fresh evidence.

## Promotion sequence

1. Review and accept the campaign design.
2. Refresh the existing pool census, quota snapshot, and pool feed through their owning lanes.
3. Freeze the cohort, policy versions, rubric, environment, budgets, and randomization seed.
4. Generate the offline plan and validate its pool/identity joins.
5. Execute through the existing Scout → Mesh → dispatch path.
6. Preserve every terminal, failed, skipped, blocked, and censored observation.
7. Verify deterministically, then evaluate integrated outcomes and evidence quality.
8. Compare manager, arm, Scout, and team strata against their own accumulation/significance bars.
9. Record culls and cherry-picked policy changes as a new cohort/version.
10. Run the repository dual gates on the exact candidate SHA before promotion.

## Current disposition

- Source: metadata-only inspiration reference, pinned to an immutable commit.
- Campaign: candidate design under review.
- Runtime adapter: implemented at `scripts/doe/pool_tournament_adapter.py`; 35 focused test cases pass locally; repository CI pending.
- Pool admission: pending fresh census + published ledger snapshot.
- Dispatch: held.
- Tournament results / winner / standings: NOT_ESTABLISHED.
