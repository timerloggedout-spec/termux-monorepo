# NCM bounded-artifact evaluation — design source

## 1. Objective

Test whether Next-Concept Modeling (NCM) improves the generation of bounded text artifacts inside the termux-monorepo orchestration system. Initial workloads:

1. Summaries with required-fact and source-attribution constraints.
2. Structured plans with schema, dependency, and scope constraints.
3. Review findings with evidence references, severity classification, and abstention.

The study separates model-generation quality from orchestration quality. NCM's parallel prediction of positions within latent levels does not itself establish multi-agent coordination or tool-use capability.

## 2. Existing system ownership

The repository already defines DoE/MVT and ATES responsibilities. This proposal reuses them:

| Concern | Owner | Contract |
|---|---|---|
| Experimental factors, cohort definition, assignment, repetitions, blocking | DoE | Freeze declared factors while task contract, environment fingerprint, benchmark version, and deterministic scorer remain constant |
| Task admission, treatment dispatch, state, trace propagation | Orchestrator | Assign each task row to its declared arm; preserve canonical identity and context boundaries |
| Artifact correctness and outcome scoring | ATES | Deterministic checks first; judge only for explicitly inconclusive cases |
| Evidence reduction and reporting | ATES reducer | Canonical JSONL evidence; optional downstream exporter |
| Adoption authorization | Existing proposal + dual-gate process | Experimental treatment remains isolated until a separate promotion decision |

DoE manages cohorts; ATES measures and reduces results. The orchestrator enforces the assignment and dispatch contract.

## 3. Experimental design

### Arms

- **A — AR baseline:** existing provider-neutral autoregressive text-generation path.
- **B — NCM treatment:** pinned NCM checkpoint and inference implementation, exposed through an isolated remote worker.
- **Optional C — NCM + orchestration wrapper:** include only if a distinct orchestration treatment is required by the preregistered question. Keep model and orchestration effects separable.

### Frozen dimensions

For every matched comparison, freeze:
- task contract and task fingerprint;
- benchmark and scorer versions;
- environment fingerprint, including hardware class, runtime, precision, and relevant inference settings;
- input/context payload identity and size class;
- requested output schema and acceptance threshold;
- concurrency/load profile and repetition policy.

DoE owns allocation and records the seed and assignment. Use paired task blocks: each task instance is evaluated under each compared arm, with randomized arm order where operationally feasible. Preserve every failure as evidence; exclusions require a preregistered reason.

### Outcomes

**Primary**
- deterministic artifact pass rate;
- required-fact/constraint preservation;
- boundary leakage and unsupported-claim rate;
- task-success rate at the declared acceptance threshold.

**Secondary**
- p50/p95 end-to-end latency;
- time to first usable artifact;
- throughput at fixed concurrency;
- retry and abstention rate;
- verifier rejection rate;
- compute/token/cost measures when comparable and observable;
- failure correlation across repeated tasks.

Report uncertainty and sample counts. Distinguish NFE from latency, FLOPs, and throughput. Report hardware and concurrency with every performance comparison.

## 4. ATES scoring and evidence

Reuse `docs/ops/ATES-ORCHESTRATOR-TRACE.schema.json` and the existing benchmark protocol. Each canonical row is cohort × task × arm × repetition and carries:
- cohort ID, benchmark case ID, task contract hash, task fingerprint;
- environment fingerprint and benchmark version;
- arm-factor hash, assignment seed/reference, repetition;
- trace ID, treatment/model/checkpoint identifiers;
- deterministic verdict and score, optional judge score/weight, net score;
- latency/throughput/resource observations and explicit missing values.

Add task-specific deterministic validators:
- summaries: required facts present, prohibited/distractor facts absent, source references valid;
- plans: schema-valid structure, required steps/dependencies present, scope constraints preserved;
- review findings: cited evidence exists, finding claims map to evidence, severity vocabulary valid, abstention available.

Deterministic failures fail immediately. A qualitative judge may resolve only explicitly inconclusive cases; judge weight remains capped at 0.30 and cannot rescue deterministic failure. Telemetry stores fingerprints and references, not raw prompts, completions, secrets, private fixtures, or arbitrary tool payloads.

## 5. Adapter and safety boundary

The adapter accepts a frozen task contract and approved context, dispatches to AR or NCM, and returns:
- schema-constrained artifact;
- treatment and model/checkpoint identifiers;
- trace/span identifiers and timing/resource metadata;
- explicit PASS, FAIL, INCONCLUSIVE, or BLOCKED-compatible outcome metadata.

The adapter has generation-only capability. It does not execute tools, shell commands, code, Git operations, or workflow mutations. It cannot change cohort assignment, scorer configuration, production routing, or promotion state. NCM runs remotely; Termux remains the control plane. No GPU/ML runtime dependency is added to the Termux control plane.

## 6. Reproducibility and evidence ledger

Pin repository commit, checkpoint revision, tokenizer/config, inference runtime, dependency lock, hardware, precision, and benchmark data revision. Classify each claim:
- **Author-reported:** reported by the NCM paper/authors.
- **Independent reproduction:** reproduced by an external party with disclosed setup.
- **Local measurement:** produced by this repository's frozen experiment.
- **Hypothesis:** proposed mechanism or expected benefit awaiting measurement.

The NCM paper is treated as a preprint unless peer-review status is independently established. Missing checkpoints, incomplete training recipes, or non-comparable benchmark conditions are recorded as limitations, not silently filled.

## 7. Decision gates

1. **Design gate:** task contracts, arms, cohort allocation, scorer, sample plan, and telemetry contract reviewed and frozen.
2. **Adapter gate:** contract tests pass; capability boundary proves generation-only behavior.
3. **Pilot gate:** small dry run validates assignment, trace join, deterministic scoring, and failure capture. Pilot data is excluded from confirmatory analysis unless preregistered.
4. **Evaluation gate:** matched cohort results and uncertainty report complete.
5. **Adoption gate:** separate review decides reject / continue research / limited opt-in / propose integration. Production routing requires a separate accepted proposal item and existing repo gates.

## 8. Known limitations

- NCM's reported speed and quality vary by dataset and task; the paper's NFE counts are not direct latency or FLOPs measures.
- NCM's parallelism is within a generated sequence's latent representation, not a demonstrated multi-agent scheduler.
- OpenWebText checkpoint availability and full training reproducibility require verification before selecting it as a benchmark workload.
- A remote NCM worker adds network and queueing effects; report model-only and end-to-end timings separately where possible.
- This proposal specifies evaluation architecture. It does not assert NCM is faster, better, or suitable for production in this repository.

## 9. Repository interfaces

- `docs/ops/ATES-ORCHESTRATOR-DOE-MVT.md`
- `docs/ops/ATES-ORCHESTRATOR-BENCHMARK-PROTOCOL.md`
- `docs/ops/ATES-ORCHESTRATOR-TRACE.schema.json`
- `docs/ops/ORCHESTRATION-CONTRACTS.md`
- `scripts/ci/evaluate_orchestrator_benchmark.py`
- `scripts/ci/orchestration_contract_validator.py`

This design extends those contracts. It does not create a second cohort manager or a new production control plane.
