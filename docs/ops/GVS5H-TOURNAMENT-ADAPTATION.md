# GVS5H Tournament Adaptation Specification

**Status:** proposed design; ready for owner review  
**Version:** 1.0  
**Scope:** adapt the GVS5H manager-version arena to the repository's DoE/MVT/ATES contracts and make it reusable by QUE #5584-class rename and format tournaments.

## 1. Decision and boundaries

GVS5H is treated here as the independent manager-version arena coordinated by FLY-021. The current arena names two comparison versions, `incumbent-native` and `gvs5h-ledger-v1`. This adaptation adds a third, independently specified challenger arm so every scored tournament has at least three parallel arms.

The tournament is an evaluation protocol. It does not itself admit providers, dispatch production traffic, alter routing policy, issue registry identities, or promote a winner. Existing DoE, Scout/Mesh, provider registry, routing SSOT, MVT/ATES record contracts, and Linguist Matrice approval retain their authority.

Keep four effects separate in the design and analysis:

1. **Manager-version effect:** incumbent-native vs GVS5H ledger vs challenger.
2. **Routing-policy effect:** the routing treatment selected by a manager.
3. **Configured-instance effect:** the resolved provider/model/prompt/tools/role/context instance.
4. **Mixture effect:** route-share vector and observed mix.

A manager comparison freezes routing policy, task, roster, environment, rubric, tools, and budget. A routing-policy or route-share change starts a new cohort. Never attribute a routing or instance change to a manager-version effect.

## 2. Tournament unit and arm contract

The tournament unit is one designed comparison identified by a stable `experiment_id`. An arm is one manager-policy treatment evaluated on the same task suite and constraints.

Minimum arm set:

| Arm ID | Manager policy | Role |
|---|---|---|
| `incumbent-native` | Current native manager policy, pinned by revision | Baseline |
| `gvs5h-ledger-v1` | GVS5H ledger manager policy, pinned by revision | Target treatment |
| `challenger-v1` | Independently authored alternative manager policy, pinned by revision | Third comparator |

A tournament may add arms. It keeps at least three eligible arms in every scored round. The challenger has a distinct policy artifact and hash; a renamed copy of either other arm does not qualify.

All arms receive the same task fingerprint, task inputs, roster eligibility, tool contract, environment, budget ceiling, evaluation rubric, and evidence requirements. Randomize or rotate execution order within each round. Record manager policy version independently from provider/model and configured-instance identity.

## 3. Rounds

Run three required rounds. Each round uses a versioned suite and produces arm-level experiment records.

### Round 1 — controlled baseline

Purpose: establish comparable baseline performance under the frozen contract.

- Run all eligible arms on the same representative task set.
- Verify task and environment fingerprints before scoring.
- Capture routing decisions and resolved routes after dispatch.
- Validate receipt completeness and evaluator independence.
- Establish per-arm outcome, correctness, integration, regression, and resource baselines.

### Round 2 — challenge and perturbation

Purpose: expose robustness and manager-policy differences.

- Use a preregistered challenge suite: ambiguous tasks, constrained tool availability, competing priorities, and recoverable execution faults.
- Apply the same challenge instances to every arm.
- Preserve the original budget and rubric; record any explicitly designed factor as a separate factor.
- Record abstentions, blocked/skipped work, retries, and partial outcomes as observed states.

### Round 3 — replication and validation

Purpose: replicate the apparent leader and test the promotion case.

- Repeat the decisive Round 1/2 task slices with fresh repetitions.
- Include at least one holdout task slice selected before inspecting Round 3 outcomes.
- Verify that the apparent gain survives the same frozen contract.
- Produce the final per-arm score, uncertainty, dissent, and promotion recommendation.

A round is complete only when every dispatched arm has a terminal record or an explicit blocked/skipped/superseded record with evidence and reason. An in-flight `running` record is not a scored observation.

## 4. Dispatch cadence and cohort sizing

Use the existing MVT/ATES scoring-intake desk-dispatch pattern:

- Dispatch a three-arm set per trigger.
- Stop when the preregistered decision condition is conclusive.
- On a split or unresolved decision, add one further three-arm set.
- Cap a desk-dispatch sequence at `n = 12` observations.
- Represent successive sets as cohorts under one `experiment_id`; score each cohort, then aggregate across cohorts.
- Group configured instances by `treatment.instance.instance_key`, never by model name alone.

Apply the cap to each defined desk-dispatch sequence. A larger confirmatory campaign requires a new design record and explicit cap. A route or design change creates a new cohort. Preserve the original rows and represent culls, cherry-picks, and propagations as design events.

The three required rounds are evaluation strata, not permission to blend unlike tasks. Each round declares its suite, cohort, repetitions, stopping rule, and holdout policy before dispatch.

## 5. Ballots and independent review

Ballots are evaluation artifacts separate from canonical EXPERIMENT run records. A ballot references the run receipts it evaluates; it does not replace or duplicate them.

Each arm receives at least three independent evaluator ballots per round. Evaluators use a frozen rubric and have a distinct configured-instance identity from the builder for any judge score. A builder's self-assessment is not a judge score.

Required ballot fields:

| Field | Meaning |
|---|---|
| `tournament_id`, `experiment_id` | Stable tournament and DoE campaign identity |
| `round_id`, `cohort`, `suite` | Evaluation stratum |
| `arm_id`, `manager_policy_id` | Evaluated treatment |
| `evaluator_instance_key` | Configured evaluator identity |
| `run_record_refs` | Canonical EXPERIMENT record references |
| `criterion_scores` | 0–5 ratings for each preregistered criterion |
| `weighted_score` | Derived 0–100 score |
| `confidence` | high / medium / low |
| `rationale` | Evidence-linked reason for ratings |
| `dissent` | Disagreement, alternative interpretation, or empty |
| `evidence_refs` | URI references to workflow, session, or artifact evidence |
| `ballot_version` | Rubric and ballot schema revision |

Ballot validation rejects unknown arms, missing run references, duplicate evaluator submissions for the same arm/round/repetition, incomplete criteria, and scores outside 0–5. Preserve minority views and evaluator disagreement in the final summary.

## 6. Scoring

### 6.1 Evidence-first gates

Apply the repository outcome hierarchy in this order:

1. Execution status and evidence validity.
2. Task outcome.
3. Deterministic correctness.
4. Integration.
5. Regression.
6. Resource cost.

Execution status is a gate, not a quality bonus. Failed, blocked, skipped, superseded, or unscored records remain visible. Do not convert missing metrics into zero or infer usage from activity. A missing scoring field leaves that metric unscored.

### 6.2 GVS5H manager rubric

Use the following proposed weights for the manager-version tournament. The rubric is versioned and must be approved before the first scored dispatch.

| Criterion | Weight | Rating question |
|---|---:|---|
| Task outcome | 20 | Did the manager deliver the requested task result? |
| Deterministic correctness | 30 | Does the result satisfy executable checks and ground-truth requirements? |
| Integration quality | 20 | Does the result integrate cleanly with repository contracts and consumers? |
| Regression safety | 15 | Does it preserve required behavior and avoid regressions? |
| Routing fidelity | 10 | Did the manager follow the declared routing and selection policy? |
| Resource efficiency | 5 | What measured resource cost was incurred for equivalent valid work? |
| **Total** | **100** | |

Rate each criterion from 0 to 5. Compute each ballot score as:

`weighted_score = Σ(weight × criterion_rating / 5)`

The arm score is the mean of valid independent ballots for the round, accompanied by ballot count, dispersion, confidence, and dissent. The tournament summary reports round-level results and a cross-round summary; it retains the underlying per-run records and per-ballot scores.

Resource cost is compared only for equivalent valid work. Latency, token use, or quota availability alone do not establish correctness or quality. Missing usage remains unestablished and is excluded from cost comparisons.

### 6.3 ATES trace metrics

Where the arm is executed through ATES, carry the trace contract's exact fields in EXPERIMENT `metrics`: `ates_outcome`, `deterministic_score`, `judge_score`, `judge_weight`, `net_score`, `wrong_commit_penalty`, `trace_id`, `task_fingerprint`, and `environment_fingerprint`.

A judge score is present only when the evaluator has a distinct `instance_key` and provider from the builder. The existing ATES invariants and deterministic verdicts remain authoritative; this tournament rubric does not override them.

## 7. Per-arm receipts and canonical records

Emit exactly one canonical EXPERIMENT record per dispatched arm run (cohort × task × arm × repetition), conforming to `docs/ops/corpus/EXPERIMENT.schema.json` version `1.0`. Commit records under:

`experiments/doe/<campaign>/records/`

The intake contract requires, at minimum:

- `experiment_id`, `observed_at`, `baseline_sha`, `candidate_sha`, `suite`, `cohort`.
- `treatment.manager_policy_id`, `treatment.arm`, and resolved `treatment.provider` / `treatment.model`.
- Full `treatment.instance` stamp: provider, verbatim model@version, system-prompt ref and SHA-256, tools ref and SHA-256, role, moniker, context, and SHA-256 `instance_key`.
- Terminal or in-flight `status`, `outcome`, `provenance`, `confidence`, and URI `evidence_refs`.
- `metrics` with the exact scoring and trace keys supported by the selected evaluator contract.
- Optional `session_id`, `window`, and `usage` slots when established.

Use the resolved post-dispatch route in the record. Dispatch filters and requested labels are inputs, not proof of the route that actually ran. Keep prompts, completions, secrets, and raw provider payloads outside the FLY-021 coordination store.

A receipt is accepted when its schema validates, its task/environment fingerprints join to the designed comparison, its arm and cohort match the dispatch plan, and its evidence references resolve. The scorer consumes committed records only; chat summaries and workflow run counts alone do not establish scoring population.

## 8. Promotion rule

Promotion is an explicit governance decision, never an automatic score threshold.

An arm is eligible for promotion only when all gates pass:

1. **Design gate:** three or more arms, frozen design, declared factors/levels, suite, rubric, stopping rule, and cohort identity.
2. **Population gate:** every dispatched arm has committed terminal records and required scoring metrics; missing evidence is reported as a gap.
3. **Quality gate:** the candidate meets correctness and integration validity requirements and introduces no disqualifying regression.
4. **Comparative gate:** the candidate demonstrates a repeatable advantage across the required rounds and holdout slice; report uncertainty and dissent.
5. **Governance gate:** an authorized owner records the decision, rationale, scope, and effective version.

Where a formal title claim relies on the standing DoE significance gate, apply the established condition `n ≥ 30 ∧ minority ≥ 10 ∧ p < .05` to eligible population-routed evidence. The desk-dispatch cap of 12 is a screening/decision sequence, not evidence that this formal title gate has been met. Label smaller results descriptive or provisional.

Allowed per-arm outcomes:

- `RETAIN`: keep the policy/version as a supported option.
- `REFINE`: revise it and register the revision as a new treatment.
- `MERGE`: combine compatible behavior under a new version and evaluate it as a new arm.
- `ARCHIVE`: preserve the evidence and retire the candidate from active comparison.

Promotion produces a signed/recorded decision artifact and, where identity or public surfaces change, proceeds through the Registry authority before migration. Scouts propose; managers select; telemetry records; reviewers challenge. A candidate or its author does not self-promote.

## 9. Plug-in to QUE #5584-class rename tournaments

QUE #5584 is a downstream candidate-selection use case, not a reason to blend naming quality with manager-version performance.

### 9.1 Candidate layer

Register each name as a candidate seed with immutable candidate ID, spelling, definition, rationale, and provenance. The #5584 seed set includes Convoy, Quartermaster, Manifest, Caravan, Freightline, Marshaller, and Consignment, plus tournament-admitted additions.

The candidate-name tournament uses the same three-round structure, ballots, per-candidate receipts, dissent preservation, and explicit promotion gate. Each candidate is evaluated under the same round prompts, context, and evaluator policy. Keep the manager arm and candidate name as separate factors so manager performance does not masquerade as naming preference.

### 9.2 #5584 scoring profile

For the rename ballot, retain the issue's weighted criteria and weights:

| Criterion | Weight |
|---|---:|
| Semantic clarity | 20 |
| Capability separation | 15 |
| Operational usability | 15 |
| Extensibility | 10 |
| Machine/API fit | 10 |
| Repository consistency | 10 |
| Discoverability | 5 |
| 1337 quality | 5 |
| Governance fit | 5 |
| Migration cost | 5 |
| **Total** | **100** |

Use the same 0–5 ballot scale and weighted-score formula. A format tournament supplies its own versioned criteria; it reuses rename criteria only where the meaning is unchanged.

### 9.3 Candidate outcomes and migration

Record one of `RETAIN`, `REFINE`, `MERGE`, or `ARCHIVE` for each seed. Preserve disagreements and minority ballots. Promotion requires an explicit owner decision and Registry issuance before surface changes.

For #5584, the migration plan enumerates each affected surface, owner, dependency, cost, and order, including GitHub App display name, app slug and bot identity, `TERMUX_FLEET_SWARM_*` secrets/variables, `swarm-*` workflow names, registry, and documentation. The tournament decision precedes the staged migration plan and implementation.

### 9.4 Format-tournament extension

For format/schema/serialization proposals, add format-specific test dimensions before Round 1:

- Parser and validator acceptance.
- Serialization/deserialization and round-trip fidelity.
- Schema and version compatibility.
- Consumer compatibility and migration behavior.
- Deterministic fixture coverage.
- Human-readable and machine-readable parity.

Each format candidate is pinned to a revision/hash. A changed format is a new candidate version and, where it changes the design, a new cohort.

## 10. Repository placement and artifacts

Keep record ownership aligned with existing surfaces:

| Artifact | Suggested home | Purpose |
|---|---|---|
| This specification | `docs/ops/GVS5H-TOURNAMENT-ADAPTATION.md` | Tournament protocol |
| Campaign design | `experiments/doe/gvs5h-tournament/design.json` | Arms, factors, rounds, rubric, stopping rules |
| Run receipts | `experiments/doe/gvs5h-tournament/records/` | Canonical EXPERIMENT records |
| Ballots | `experiments/doe/gvs5h-tournament/ballots/` | Independent evaluation artifacts |
| Summary | `experiments/doe/gvs5h-tournament/SUMMARY.md` | Scores, uncertainty, dissent, gaps |
| Decision | `experiments/doe/gvs5h-tournament/DECISION.md` | Explicit promotion/cull decision |
| Coordination | FLY-021 JSONL channel | Events and evidence references only |

The campaign design and ballot schema are proposals until separately admitted. The canonical EXPERIMENT schema remains the run-record contract; this adaptation does not fork it or add undocumented fields.

## 11. Implementation sequence

1. **Design admission:** owner approves arms, factor isolation, rubric weights, suites, and stopping rules.
2. **Offline adapter:** validate tournament design, ballot shape, receipt references, and scoring calculations without dispatching providers.
3. **Fixture tests:** cover missing receipts, duplicate ballots, invalid scores, route drift, instance-key mismatch, unresolved disagreement, and promotion-gate failures.
4. **Pilot:** execute the three-arm protocol through existing Scout/Mesh and ATES/MVT machinery; commit one EXPERIMENT record per run.
5. **Review and decision:** publish summary and dissent, record explicit owner decision, then issue any Registry identity and stage migration.

## 12. Invariants and acceptance

- At least three comparable arms run in parallel in every scored round.
- Every dispatched arm run has one schema-valid, committed EXPERIMENT receipt.
- Manager version, routing policy, configured instance, and route mixture remain separately identifiable.
- The same task/environment contract and rubric apply across arms within a round.
- Every ballot is independent, evidence-linked, versioned, and reproducible.
- Missing data stays missing; failed, skipped, blocked, and superseded observations remain visible.
- Scoring consumes committed records, not chat claims or workflow counts.
- Promotion is explicit and owner-authorized.
- Candidate status, execution state, outcome validation, and promotion remain distinct.
- Cross-surface references are citations; each record has one primary home.

**Acceptance result:** a reviewer can reconstruct each arm's treatment, task, resolved instance, execution receipt, ballot, score, dissent, and promotion decision from committed artifacts. Until a pilot is run and a decision is recorded, this document specifies a tournament; it does not report tournament results.

## Worked example

See [GVS5H Round 1 Worked Example](examples/GVS5H-ROUND-1-WORKED-EXAMPLE.md) for a synthetic three-arm round with schema-shaped receipts, nine independent ballots, weighted score calculations, preserved dissent, and an explicit no-promotion decision. The fixture is illustrative and does not represent live dispatch or validated provider evidence.

## References

- [QUE #5584 — Fleet Swarm rename / DOE-NAME tournament](https://github.com/timerloggedout-spec/termux-monorepo/issues/5584)
- [FLY-021 — GVS5H DoE Routing Arena](flywheel-comms/channels/gvs5h-doe-routing-arena.md)
- [DoE Family](DOE-FAMILY.md)
- [MVT / DoE / ATES Surface Separation](MVT-DOE-ATES-SEPARATION.md)
- [MVT / ATES Scoring Intake](MVT-ATES-SCORING-INTAKE.md)
- [Canonical EXPERIMENT schema](corpus/EXPERIMENT.schema.json)
- [Multivariate DoE skill](../../.agents/skills/multivariate-doe/SKILL.md)
