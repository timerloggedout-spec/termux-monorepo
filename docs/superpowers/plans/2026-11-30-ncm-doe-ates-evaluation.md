# NCM DoE/ATES Evaluation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an isolated, reproducible NCM bounded-artifact treatment to the existing DoE/ATES evaluation path without granting it execution or production-routing authority.

**Architecture:** DoE defines and assigns frozen cohorts; the orchestrator dispatches each row to the declared AR or NCM generation adapter; ATES validates artifacts and reduces trace evidence. The NCM worker is remote and generation-only, while Termux retains control-plane ownership.

**Tech Stack:** Existing Python benchmark/evaluator, JSON Schema contracts, JSONL traces, provider-neutral model interface, GitHub Actions.

**Spec:** `docs/proposals/active/ncm-agent-orchestration-evaluation/source.md`

## Global Constraints

- Preserve the existing DoE/MVT contract: freeze task contract hash, environment fingerprint, benchmark version, and deterministic scorer across compared arms.
- Canonical row identity is cohort × task × arm × repetition.
- Deterministic failure short-circuits qualitative judging; judge weight ≤ 0.30 and cannot rescue deterministic failure.
- Canonical telemetry excludes raw prompts, completions, secrets, private fixtures, and arbitrary tool payloads.
- NCM treatment remains generation-only and isolated from tools, shell, filesystem, Git, workflow, routing, and promotion mutations.
- Termux remains the control plane; inference runs on a remote worker.
- Preserve missing evidence as null/unknown and retain failed experiment rows.

## Review Focus

- Assignment drift: a task's arm changes between retries; test stable assignment and recorded seed.
- Environment mismatch: paired arms run under different fingerprints; test cohort admission rejection.
- Duplicate or missing rows: repeated delivery corrupts canonical identity; test idempotent row keys and completeness reporting.
- Provider timeout/abstention: test explicit blocked/inconclusive outcomes and evidence retention.
- Capability escalation: adapter output attempts tool or mutation requests; test generation-only enforcement.

---

### Task 1: Freeze cohort manifest contract

**Files:**
- Create: `docs/ops/NCM-DOE-COHORT.schema.json`
- Test: `tests/test_ncm_doe_cohort_schema.py`
- Modify: `docs/proposals/active/ncm-agent-orchestration-evaluation/source.md` only if schema details require a spec correction.

**Interfaces:**
- Consumes: NCM-DOE-02 acceptance contract.
- Produces: JSON Schema for cohort ID, benchmark version, task contract hash, environment fingerprint, arms, repetitions, assignment seed, blocking variables, and exclusion rules.

- [ ] Write tests for valid frozen cohorts, missing factors, duplicate row identity, and mismatched paired fingerprints.
- [ ] Run the focused tests and verify they fail for the missing schema/validator.
- [ ] Implement the minimal schema and standard-library validator consistent with existing repo patterns.
- [ ] Run focused tests and the repository proposal/schema validators.
- [ ] Commit: `feat: define NCM DoE cohort contract`

### Task 2: Add deterministic artifact contracts

**Files:**
- Create: `docs/ops/NCM-ARTIFACT-CONTRACTS.schema.json`
- Create: `tests/test_ncm_artifact_contracts.py`
- Modify: `scripts/ci/evaluate_orchestrator_benchmark.py` only through a narrow extension point.

**Interfaces:**
- Consumes: frozen benchmark case and artifact contract.
- Produces: deterministic verdict and structured reason codes for summary, plan, and review-finding artifacts.

- [ ] Write tests for required-fact preservation, distractor exclusion, schema-valid plans, evidence-linked findings, and abstention.
- [ ] Run tests and verify expected failures.
- [ ] Implement validators with deterministic-first semantics.
- [ ] Run focused tests and existing ATES evaluator tests.
- [ ] Commit: `feat: validate bounded NCM artifacts`

### Task 3: Implement generation-only adapter boundary

**Files:**
- Create: `src/ncm_eval/adapter.py`
- Create: `src/ncm_eval/contracts.py`
- Test: `tests/test_ncm_eval_adapter.py`

**Interfaces:**
- `generate(task_contract, approved_context, treatment, provider) -> ArtifactResult`
- `ArtifactResult` contains artifact payload, explicit outcome, treatment/model identifiers, trace metadata, and timing/resource metadata.
- Provider contract supports AR baseline and remote NCM worker implementations.

- [ ] Write tests for AR/NCM dispatch, schema-constrained return, timeout, provider error, abstention, and capability boundary.
- [ ] Run tests and verify expected failures.
- [ ] Implement adapter with injected provider clients and explicit allowlisted inputs/outputs.
- [ ] Verify adapter has no tool, shell, Git, filesystem-mutation, workflow, routing, or promotion interface.
- [ ] Run focused tests and type/lint checks used by the repository.
- [ ] Commit: `feat: add isolated NCM evaluation adapter`

### Task 4: Emit ATES-compatible evidence

**Files:**
- Modify: `docs/ops/ATES-ORCHESTRATOR-TRACE.schema.json` only through backward-compatible optional fields or a versioned schema.
- Create: `src/ncm_eval/trace.py`
- Test: `tests/test_ncm_eval_trace.py`

**Interfaces:**
- Consumes: `ArtifactResult`, cohort row, deterministic verdict.
- Produces: sanitized trace envelope and JSONL row with cohort/task/arm/repetition identity.

- [ ] Write tests for valid trace joins, fingerprints, timestamps, optional missing metrics, and privacy exclusions.
- [ ] Run tests and verify expected failures.
- [ ] Implement sanitized trace serialization and stable canonical row identity.
- [ ] Validate fixtures against the repository trace schema and contract validator.
- [ ] Commit: `feat: emit NCM ATES evaluation traces`

### Task 5: Integrate DoE assignment and isolated dispatch

**Files:**
- Create: `src/ncm_eval/runner.py`
- Test: `tests/test_ncm_eval_runner.py`
- Modify: existing benchmark workflow only if required by the approved evaluation path.

**Interfaces:**
- `run_row(cohort_row, providers, scorer) -> EvaluationRecord`
- Assignment is read-only at execution time; the runner validates the manifest and dispatches the declared arm.

- [ ] Write tests for deterministic assignment, paired-arm execution, retry identity, concurrency caps, and treatment isolation.
- [ ] Run tests and verify expected failures.
- [ ] Implement runner using existing orchestration and ATES contracts.
- [ ] Run MVT cohort and existing orchestration tests.
- [ ] Commit: `feat: run matched NCM DoE cohorts`

### Task 6: Publish reproducible evaluation report

**Files:**
- Create: `scripts/ci/report_ncm_eval.py`
- Create: `tests/test_ncm_eval_report.py`
- Create: `docs/ops/NCM-EVALUATION-REPORT.schema.json`

**Interfaces:**
- Consumes: canonical JSONL evidence and pinned experiment metadata.
- Produces: matched-arm quality, latency, throughput, retry/rejection, resource, and uncertainty summaries with sample counts and missingness.

- [ ] Write tests for incomplete cohorts, missing metrics, paired comparisons, and report determinism.
- [ ] Run tests and verify expected failures.
- [ ] Implement report reducer without rewriting raw evidence.
- [ ] Run full relevant test suite and repository gates.
- [ ] Commit: `feat: report NCM DoE evaluation results`

### Task 7: Pilot and adoption review

**Files:**
- Create: experiment configuration and report under `docs/ops/experiments/ncm/` after design gate approval.
- Update: proposal ITEMS and MANIFEST with evidence and review disposition.

- [ ] Validate pinned checkpoint, tokenizer, inference runtime, and environment.
- [ ] Run a dry pilot; keep pilot data separate from confirmatory cohorts unless preregistered.
- [ ] Run matched cohorts with fixed concurrency and randomized arm order where feasible.
- [ ] Publish uncertainty, failure analysis, and limitations.
- [ ] Request adoption review; production routing remains a separate accepted item and promotion gate.

