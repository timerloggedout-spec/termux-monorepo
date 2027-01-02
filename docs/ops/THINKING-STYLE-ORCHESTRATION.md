# Thinking-Style Orchestration — Report, Contract, and DoE Integration

**Status:** proposal accepted for bounded documentation/schema implementation; runtime strategy selection remains observational until a scored tournament and owner promotion.  
**Date:** 2026-12-03  
**Proposal:** `adaptive-thinking-style-orchestration`  
**Work item:** `TSO-001`  
**Flywheel:** FLY-021 — GVS5H DoE Routing Arena  
**Related precedent:** QUE #5584 — Fleet Swarm DOE-NAME tournament

## Executive decision

Treat thinking styles as **explicit, composable reasoning treatments** that can be routed by task class, compared under controlled DoE, and promoted only through evidence-backed governance.

Keep four concepts separate:

1. **Thinking style** — a reasoning method applied to a task.
2. **Reasoning profile** — a bounded composition of styles and their order.
3. **Agent/provider/model** — the executor and inference implementation.
4. **Manager policy** — the orchestration policy that admits, assigns, coordinates, and integrates executors.

A strategy represents a reasoning method; an agent identity represents an executor. A profile represents a composition; a provider represents an inference service. A manager represents a coordination policy. This separation allows the repository to measure reasoning treatments independently from provider, model, manager, route, toolset, and environment effects.

The first release is schema-first and observational. It documents the taxonomy, defines a companion tournament record, adds the Brain Strategy-stage integration contract, and registers the work in proposal governance and FLY-021. Live routing, provider admission, queue ranking, policy gates, and Brain execution authority retain their current behavior.

## Evidence basis and qualification

The initial taxonomy in the project conversation proposed ten styles: first-principles, analytical, systems, lateral, critical, divergent, convergent, probabilistic, analogical, and metacognitive thinking. The linked YouTube Short's transcript was unavailable during this work. Accordingly, this report treats those ten labels as a **working engineering taxonomy**; video-derived claims await transcript verification.

Repository evidence establishes a strong integration surface:

- The Brain kernel already has seven stages: Intent, Decomposition, Strategy, ExecutionDesign, Validation, Optimization, and Reflection.
- Adaptive/Fast/Standard/Deep modes already bound reasoning depth; Adaptive selects depth from intent-stage complexity.
- StageBackend supplies reasoning; PolicyGate delegates to existing capability/decision/completion policy.
- Brain supplies reasoning stages and typed decisions; tool execution, memory persistence, policy, scheduling, and promotion belong to their existing owners.
- QUE/QDesk owns admission and lifecycle; existing dispatch, provider routing, memory, evidence, and verification systems retain their authorities.
- DoE owns experiment design; MVT owns treatment assignment/records; ATES is the execution harness. These remain nested members of the DoE family.
- Existing EXPERIMENT records carry baseline/candidate SHAs, cohort, manager policy, resolved provider/model, arm, configured-instance identity, terminal status, metrics, provenance, confidence, and evidence references.
- QUE #5584 is an explicit multi-round DOE-NAME tournament with weighted ballots, preserved disagreement, explicit recorded promotion, Registry issuance, and a staged migration plan.

These existing contracts are the integration boundaries. This proposal extends them by reference and companion artifacts rather than creating a competing orchestrator or evidence store.

## Goals

- Define a stable, versioned taxonomy of reasoning styles.
- Allow a profile to combine one primary style with up to two secondary styles.
- Make adaptive selection a declared manager policy with a pre-registered task-class mapping.
- Compare at least three independent profiles using randomized, blocked, multi-round DoE.
- Produce a receipt for every arm/run and blind ballots for every scored task.
- Separate correctness/quality from throughput and cost.
- Preserve uncertainty, disagreement, missingness, attribution confidence, and failed/cancelled/blocked states.
- Provide a clean integration seam at Brain's Strategy stage while retaining all existing authorities.
- Make the work discoverable through CLAUDE.md, the proposal registry, and FLY-021.

## Non-goals and anti-goals

- Exclude raw chain-of-thought, hidden reasoning traces, private scratchpads, prompts, completions, and raw tool payloads from collection.
- Keep provider/model leaderboards separate from thinking-style tournament results.
- Require multi-round evidence and an explicit owner decision for runtime promotion.
- Preserve live provider routes, quota, admission, queue rank, and policy gates throughout this increment.
- Extend EXPERIMENT, ATES, MVT, DoE, QUE, SHE, and Moneyball/3L0 through references and companion records.
- Interpret Brain Ready as handoff readiness; execution, correctness, completion, and promotion retain their separate evidence states.
- Preserve missing evidence as null/unknown with an explicit reason.

## Thinking-style taxonomy

The taxonomy defines method-level treatments. Each style has a distinct operation and a bounded use case.

| ID | Style | Operation | Strong fit | Failure mode to measure |
|---|---|---|---|---|
| `first_principles` | First-principles | Reconstruct the problem from constraints, invariants, and fundamentals. | Architecture, novel requirements, unclear assumptions. | Re-deriving settled facts; excessive analysis cost. |
| `analytical` | Analytical | Decompose claims, components, dependencies, and testable subproblems. | Debugging, validation, quantitative work. | Local optimization that misses system effects. |
| `systems` | Systems | Model feedback, dependencies, boundaries, delays, and second-order effects. | Cross-repo changes, orchestration, migrations. | Over-expansion of scope; weak local action. |
| `lateral` | Lateral | Reframe the problem and explore non-obvious alternatives. | Architecture options, constraint workarounds. | Novelty without feasibility or evidence. |
| `critical` | Critical | Evaluate evidence, assumptions, source quality, and inference validity. | Research, review, governance, security. | Excessive skepticism or slow convergence. |
| `divergent` | Divergent | Generate a broad candidate set before selection. | Ideation, search, design-space exploration. | Redundant candidates; evaluation burden. |
| `convergent` | Convergent | Rank, prune, and select against explicit criteria. | Decision gates, tournament finals, implementation choice. | Premature closure or rubric overfit. |
| `probabilistic` | Probabilistic | Represent uncertainty, priors, likelihoods, confidence, and expected value. | Incomplete evidence, forecasting, risk. | False precision or ungrounded priors. |
| `analogical` | Analogical | Transfer a known pattern while checking structural correspondence. | Reuse, adapters, cross-domain learning. | Superficial analogy; invalid transfer. |
| `metacognitive` | Metacognitive | Evaluate the reasoning process, calibration, and learning opportunities. | Reflection, manager evolution, postmortems. | Self-report bias; circular self-scoring. |

Styles are reasoning methods rather than personality types, and profiles may combine them. A profile is a declared ordered composition. Use one primary style and zero to two secondary styles; order is part of the treatment. Causal attribution requires controlled comparison across task blocks.

## Reasoning profiles and adaptive policy

A profile record declares:

- `profile_id` and `profile_version`;
- one `primary_style`;
- zero to two ordered `secondary_styles`;
- an optional task-class allowlist;
- an optional bounded stage map;
- a short operational rationale;
- owner and source references.

A profile may map styles to Brain's existing stages. Example: Intent → first-principles; Decomposition → analytical; Strategy → systems + probabilistic; Validation → critical; Reflection → metacognitive. This is an illustrative mapping; the existing Brain stage sequence remains authoritative.

An adaptive profile is a **pre-registered routing policy** over task classes. It selects among approved profiles using declared features such as task class, risk tier, dependency count, uncertainty band, and explicit complexity. The assignment decision and its inputs are recorded as metadata. The profile remains fixed for the duration of a cohort. A changed mapping, profile composition, provider route, toolset, or task rubric starts a new cohort.

The adaptive policy must abstain or fall back to the declared baseline profile when classification evidence is missing, ambiguous, or outside its registered domain. Freeze assignment rules for each cohort; route outcome-driven policy changes into a later cohort.

## Tournament design

### Entry conditions

- At least three distinct arms.
- Frozen task set, task rubric, task-class blocks, model/provider configuration, tools, environment, budget, and baseline/candidate SHAs.
- A preregistered primary outcome, secondary outcomes, practical-effect threshold, exclusions, missingness rules, and stopping rule.
- Randomized arm assignment within task-class/complexity blocks.
- Blind evaluation where feasible; evaluator identity and independence are recorded.
- Each arm has a distinct immutable profile/policy identity.
- Every dispatched run receives an existing canonical EXPERIMENT record; this tournament document is a companion index and analysis artifact.

### Three rounds

| Round | Purpose | Minimum design | Exit evidence |
|---|---|---|---|
| R1 — Screening | Identify promising profiles and obvious failure modes. | ≥8 independent task blocks per arm; balanced randomized assignment; one primary attempt per task/arm. | Complete arm receipts, initial blind ballots, missingness and failure ledger. |
| R2 — Paired challenge | Compare leading profiles on matched, harder tasks and adversarial cases. | ≥8 new paired task blocks per continuing arm; randomized order; same environment and rubric. | Paired effect estimates, disagreement record, failure-mode analysis, calibrated confidence. |
| R3 — Confirmation | Test the selected candidate against baseline on unseen holdout tasks. | ≥8 new holdout task blocks per arm; independent evaluator where available. | Confirmation estimate, uncertainty interval, regression/safety review, explicit promotion recommendation. |

The minimums are design defaults for this proposal and may be increased before cohort launch. Reducing them requires a recorded DoE rationale before assignment. Treat repeated executions of one task as repeated measures; count independent task blocks separately. R1, R2, and R3 task sets remain distinguishable in the record.

### Ballot and score

Each scored task receives a blind ballot from an evaluator independent of the builder where available. A ballot records dimension scores, evaluator identity/reference, confidence, disagreement notes, and evidence references. Retain self-evaluation as a separate observation; use independent judge scores for independent evaluation.

| Dimension | Weight | Scoring question |
|---|---:|---|
| Correctness | 30 | Does the integrated result satisfy the task and its invariants? |
| Completeness | 15 | Are required paths, cases, and deliverables covered? |
| Defect discovery | 15 | Does the approach expose consequential defects and assumptions? |
| Integration quality | 15 | Does the result fit existing architecture and ownership boundaries? |
| Reproducibility | 10 | Can another evaluator reproduce the result from recorded evidence? |
| Calibration | 5 | Does stated confidence track observed correctness? |
| Efficiency | 5 | What useful outcome is produced per unit of time/context/tool effort? |
| Attribution confidence | 5 | Is authorship, execution route, and evidence provenance sufficiently established? |
| **Total** | **100** | |

Scores are normalized to 0–100 per dimension. The weighted total is descriptive. Safety, privacy, policy compliance, and hard contract violations are **gates**; weighted scores remain subordinate to these gates. A high score cannot offset a critical safety or privacy failure.

Efficiency receives 5% weight. Quality and integrated outcome dominate. ATES/WTCV/TCV and cost metrics remain contextual throughput observations and retain their existing definitions; this tournament preserves their existing definitions.

### Analysis

- Report per-arm distributions, medians/means as appropriate, spread, task-class strata, and missingness.
- Use paired/block-aware comparisons for paired tasks; classify repeated runs as repeated measures.
- Report uncertainty intervals and practical effect sizes; require inferential support before declaring a winner.
- Preserve evaluator disagreement and confidence rather than averaging it away.
- Report intention-to-treat assignment and resolved execution separately.
- Distinguish provider/model failure, orchestration/admission failure, environment failure, evaluator failure, task failure, and reasoning-treatment failure.
- Attribute each run using workflow/run/job/step, event, SHA, configured instance, provider/model telemetry, and evidence refs. GitHub actor identity alone is insufficient.
- A blocked, skipped, cancelled, superseded, or missing run retains its actual state and exclusion reason. Preserve its actual terminal state and exclusion reason in every summary.

## Promotion rule

Promotion is a recorded governance decision requiring an explicit owner action.

A profile becomes **promotion-eligible** only when all conditions hold:

1. R1, R2, and R3 are complete for the declared cohort.
2. Every arm has complete per-run receipts or an explicit terminal/exclusion reason.
3. The candidate passes every safety, privacy, policy, and architecture hard gate.
4. The candidate's paired improvement over baseline meets the preregistered practical threshold (default: +3 points on the 0–100 weighted ballot).
5. The lower bound of the preregistered 95% uncertainty interval for the primary paired effect exceeds zero.
6. The holdout confirmation round preserves the improvement and shows zero critical regressions in correctness, completeness, or integration.
7. Attribution and evaluator independence meet the preregistered confidence requirements.
8. The report includes dissent, missingness, negative results, cost, and uncertainty.

The owner records one explicit outcome: `promote`, `retain_baseline`, `refine_and_rerun`, `archive_candidate`, or `inconclusive`. Promotion applies only to the named profile version, task classes, Brain stage map, and cohort conditions. A new route, profile, task rubric, or environment creates a new cohort. The promotion record names the authority, evidence, scope, effective version, and rollback trigger.

## Receipt contract and evidence

The companion JSON Schema is `docs/ops/THINKING-STYLE-TOURNAMENT.schema.json`. It defines the tournament envelope and arm/run/round/ballot evidence without replacing `docs/ops/corpus/EXPERIMENT.schema.json`.

Required identity joins:

`experiment_id + cohort + baseline_sha + candidate_sha + task_fingerprint + environment_fingerprint + arm_id + repetition + source_run_ref`

Each arm/run receipt records:

- immutable profile/policy identity and declared style composition;
- round, task block, task-class stratum, assignment, and assignment timestamp;
- baseline/candidate SHA and environment/task fingerprints;
- canonical EXPERIMENT record reference;
- resolved provider/model/configured instance from the canonical record;
- run/workflow/job identity and terminal status;
- primary/secondary outcome references and blind ballot references;
- confidence, attribution method, and exclusion reason where applicable.

Persist metadata and evidence references. Keep prompts, completions, hidden reasoning traces, raw tool payloads, credentials, and private session content outside this evidence plane.

## Integration map

| Existing surface | Integration |
|---|---|
| `CLAUDE.md` | Route this work through FLY-021 and proposal governance. |
| Proposal registry | Register `adaptive-thinking-style-orchestration` with itemized deliverables and gates. |
| FLY-021 | Record the design proposal as a DoE work item; retain channel scope and owner authority. |
| Brain Strategy stage | Consume a versioned reasoning-profile reference through StageBackend. Brain remains provider-neutral and non-executing. |
| QUE/QDesk | Own admission, queue lifecycle, and dispatch receipts. Queue and provider admission remain under QUE/QDesk authority; tournament records provide evidence only. |
| DoE | Own design, randomization, blocking, replication, analysis, and promotion recommendation. |
| MVT | Own assignment and canonical per-run EXPERIMENT records. |
| ATES | Execute the selected arms under existing invariants and emit run evidence. |
| SHE / Moneyball / 3L0 | Consume citations and canonical records; retain canonical payload ownership and ATES metric definitions. |
| #5584 DOE-NAME | Reuse its three-round, weighted-ballot, dissent-preservation, explicit-decision pattern. Keep its name-specific rubric and Registry issuance separate. |

### Brain boundary

The Strategy stage may receive a profile reference and return a typed strategy selection as part of its stage record. StageBackend supplies reasoning. PolicyGate continues to delegate to existing policy owners. QUE continues to own admission and lifecycle. Arm dispatch, provider calls, tool execution, canonical memory writes, and profile promotion remain with their existing owners.

The first runtime adapter should be a pure mapping/validation layer with versioned profile input and deterministic fallback. Its contract and tests should be a later implementation item after this schema and tournament protocol are reviewed. This first increment makes the integration explicit without changing runtime behavior.

## Implementation sequence

1. Register proposal and item IDs.
2. Publish this report and companion schema.
3. Link the contract from the Brain kernel object and root CLAUDE routing.
4. Append a FLY-021 design-proposal event.
5. Validate schema syntax, proposal registry consistency, Siglary mandate, repo gate, and Termux smoke on one exact PR head.
6. Obtain independent review and owner DoE/Routing/Linguist disposition.
7. Implement the pure Brain Strategy profile adapter and focused tests as a separate item.
8. Run a shadow cohort before any routing activation.
9. Run the three-round tournament; publish receipts and the final decision.
10. Activate only the explicitly promoted profile version and monitor rollback triggers.

## Execution loop — adaptive wait and Loopy

Use the bounded Observe → Choose → Act → Verify → Record → Repeat cycle for implementation and tournament operations.

1. **Observe:** re-fetch the exact PR head, workflow runs, jobs, steps, review state, and artifacts.
2. **Choose:** select the highest-value in-scope action from the current evidence.
3. **Act:** make one bounded, reversible change or produce one candidate.
4. **Verify:** run the same acceptance checks against the exact candidate SHA.
5. **Record:** append commit, run, job, artifact, outcome, and remaining-work references.
6. **Repeat or stop:** continue while measurable progress changes the next action.

Adaptive wait schedule: wait 15 seconds after dispatch; use 30 seconds while jobs initialize; use 60 seconds for steady in-progress observation. Reset to 15 seconds after a state transition. Track the same run ID and SHA throughout each cycle. After five unchanged observations at the 60-second cadence, classify the work as `stagnated` or `blocked` from the available evidence and preserve the pending run for later observation.

Terminal states: `success`, `clean_noop`, `blocked`, `approval_required`, `exhausted`, and `stagnated`. Preserve errors, cancellations, cooldowns, and pending provider reviews as their actual states.

Reusable Loopy prompt:

> Observe the exact PR SHA and fresh checks; choose one high-value in-scope action; make one bounded change; verify the same SHA; record run/job/artifact evidence; repeat while progress is measurable. Wait adaptively at 15s → 30s → 60s and reset on state transitions. Stop with a named terminal state; obtain the required owner decision before production promotion.

## Risks and controls

| Risk | Control |
|---|---|
| Style labels become vague or overlap | Versioned definitions, explicit profile order, preregistered task mapping. |
| Provider/manager differences confound style effects | Freeze or block those factors; use separate cohorts for route changes. |
| Adaptive policy leaks outcome information across arms | Freeze mappings during cohort; freeze cohort mappings and assignments. |
| Self-grading inflates scores | Blind independent ballots; self-scores remain separate. |
| Activity/latency gaming | Efficiency capped at 5%; correctness and hard gates dominate. |
| Small samples produce false winners | Three rounds, holdout tasks, paired intervals, minimum blocks, explicit inconclusive outcome. |
| Hidden reasoning content enters telemetry | Metadata-only schema and explicit content exclusions. |
| Promotion exceeds evidence scope | Version- and task-class-scoped owner decision with rollback trigger. |

## Open decisions for DoE / Routing / Linguist owners

- Confirm the style taxonomy and naming/version policy.
- Confirm the task-class strata and default minimum block counts.
- Confirm the primary ballot rubric and practical-effect threshold.
- Confirm whether the first shadow cohort uses fixed provider/model instances or blocks by configured instance.
- Approve any Brain Strategy adapter contract before runtime implementation.
- Confirm the FLY-021 work item remains within its DoE collaboration scope.

## Independent execution gates

Use [TSO Execution Gates](TSO-EXECUTION-GATES.md) to keep Brain contract checks, repository CI, B160V availability, experiment admission, and promotion authority independent. The operator reports intermittent connectivity for the local BLU View 5 B160V device(s). Repository rendezvous data is stale and no current device-originated heartbeat was available during this pass; record the device gate as degraded by operator observation pending a fresh probe. Pure Brain adapter tests remain device-independent.

## Current implementation state

- TSO-001 report and companion schema: merged to `master` through PR #6033; closeout receipt recorded through PR #6037.
- Proposal: registered as an itemized workstream; TSO-001 complete.
- Flywheel: FLY-021 records TSO-001 merge and TSO-002 draft adapter PR; owner review remains pending.
- TSO-002: pure profile resolver and focused tests prepared in draft PR #6039; exact-head Rust and repository checks pending; Brain/QUE and DoE/Routing/Linguist review required.
- TSO-003: tournament assignment, receipt, blind-ballot tooling, and independent gate receipts remain proposed.
- TSO-004: shadow cohort, uncertainty-aware analysis, and explicit promotion recommendation remain proposed.
- Runtime profile selection, provider routing, and live tournament dispatch retain their current behavior.
