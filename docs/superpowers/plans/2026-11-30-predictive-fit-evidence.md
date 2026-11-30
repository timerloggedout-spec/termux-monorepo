# Predictive Fit Evidence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a privacy-safe, versioned model-fit evidence lane and validate its incremental value through the existing DoE/MVT/ATES and MoneyBall/3L0 contracts.

**Architecture:** A standalone `3l0.model_fit.v1` event schema and pure reducer produce append-only predictive-fit/calibration observations. Existing EXPERIMENT records link to those observations; existing DoE generators and ATES execute the controlled cohort. A read-only consumer exposes validated evidence to MoneyBall/3L0 without changing existing score contracts or weights.

**Tech Stack:** Python standard library, JSON Schema draft 2020-12, existing DoE/MVT/ATES machinery, JSONL evidence, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-11-30-predictive-fit-evidence-design.md`

## Global Constraints

- Preserve `docs/ops/corpus/EXPERIMENT.schema.json` as the shared DoE/MVT run-record contract.
- Preserve `3l0.moneyball.v1`, `moneyball-plane/v2`, and the separate MoneyBall / 3L0 functional planes.
- Preserve configured-instance identity: provider, model@version, prompt ref/hash, tools ref/hash, role, moniker, context, instance_key.
- Keep raw prompts, completions, corpus text, token strings, tool payloads, credentials, and private traces outside telemetry.
- Record PFE as observational model evidence; randomize the model, prompt, and manager treatment factors independently.
- Preserve unavailable, skipped, censored, and non-comparable observations as explicit states.
- Use task/block as the independent unit for uncertainty; treat repeated runs and tokens as nested measurements.
- Keep existing ATES/WTCV/TCV and promotion gates authoritative.
- Record factor levels, treatment assignment, cohort, source SHA, model/provider version, and scoring protocol before execution.
- Keep the incumbent as a control in every comparative cohort.

## Review Focus

- Different tokenizer or boundary protocol — reject cross-tokenizer token-normalized comparisons; retain byte-normalized values and comparability metadata.
- Missing or partial logprobs — emit unavailable/censored status with coverage and null metric values.
- Duplicate task repetitions — cluster uncertainty at task/block level.
- Prompt/tool/role drift — use configured-instance key and immutable hashes.
- Provider admission/quota failure — classify as admission/capacity evidence and keep separate from model-quality evidence.

---

### Task 1: Add the Model Fit evidence contract

**Files:**
- Create: `docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json`
- Create: `docs/ops/MODEL-FIT-EVIDENCE.md`
- Test: `tests/test_model_fit_evidence_schema.py`

**Interfaces:**
- Consumes: existing `docs/ops/corpus/EXPERIMENT.schema.json` identifiers.
- Produces: strict `3l0.model_fit.v1` record schema and human-readable metric/semantics contract.

- [ ] **Step 1: Write schema fixtures**
  - Valid held-out corpus record.
  - Valid generation-level record.
  - Unavailable/censored record with null numeric metrics.
  - Invalid hash, invalid count, unknown field, raw prompt/completion field, and status/value mismatch.
- [ ] **Step 2: Run schema tests and verify failure**
  - Run: `python3 -m pytest tests/test_model_fit_evidence_schema.py -q`
  - Expected: failing fixtures identify missing schema/validator behavior.
- [ ] **Step 3: Implement the strict schema and contract document**
  - Keep event schema separate from EXPERIMENT schema.
  - Require corpus/tokenizer/model/instance/protocol provenance.
  - Use `mean_nll_nats_per_token`, `nll_nats_per_utf8_byte`, `bits_per_utf8_byte`, and `exp_mean_nll`.
- [ ] **Step 4: Run schema tests**
  - Run: `python3 -m pytest tests/test_model_fit_evidence_schema.py -q`
  - Expected: all valid fixtures pass; invalid fixtures fail closed.
- [ ] **Step 5: Commit**
  - `git add docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json docs/ops/MODEL-FIT-EVIDENCE.md tests/test_model_fit_evidence_schema.py`
  - `git commit -m "feat: add model fit evidence contract"`

### Task 2: Implement pure predictive-fit and calibration reducers

**Files:**
- Create: `she/metrics/model_fit.py`
- Modify: `she/metrics/__init__.py`
- Test: `tests/test_model_fit.py`

**Interfaces:**
- Consumes: validated scalar log probabilities, UTF-8 byte count, labeled confidence/outcome pairs, and comparability metadata.
- Produces:
  - `predictive_fit(logprobs, token_count, utf8_bytes) -> ModelFitMetrics`
  - `block_bootstrap_mean_nll(document_logprobs, resamples, confidence_level, seed) -> ModelFitUncertainty`
  - `brier_score(probabilities, outcomes) -> float | None`
  - `expected_calibration_error(probabilities, outcomes, bins, method) -> float | None`
  - `comparability_group(record) -> str | None`

- [ ] **Step 1: Write hand-calculated unit tests**
  - Verify NLL, mean NLL, exponential transform, byte normalization, bits/byte, Brier, ECE, and empty-input semantics.
  - Verify log probability domain and finite-value handling.
  - Verify deterministic document-block bootstrap, confidence bounds, and invalid block/seed handling.
  - Verify token-normalized comparisons require matching tokenizer/protocol; byte-normalized comparisons require matching corpus bytes and scoring protocol.
- [ ] **Step 2: Run tests and verify failure**
  - Run: `python3 -m pytest tests/test_model_fit.py -q`
  - Expected: reducer imports or expected functions fail.
- [ ] **Step 3: Implement standard-library-only reducers**
  - Keep calculations pure and deterministic.
  - Preserve missingness; return typed unavailable results with explicit status.
  - Keep calibration separate from predictive fit.
- [ ] **Step 4: Run focused tests**
  - Run: `python3 -m pytest tests/test_model_fit.py -q`
  - Expected: all metric and edge-case tests pass.
- [ ] **Step 5: Commit**
  - `git add she/metrics/model_fit.py she/metrics/__init__.py tests/test_model_fit.py`
  - `git commit -m "feat: add model fit metric reducers"`

### Task 3: Connect PFE evidence to the existing DoE/MVT cohort

**Files:**
- Create: `experiments/doe/model-fit-x-manager/DESIGN.md`
- Create: `experiments/doe/model-fit-x-manager/records/README.md`
- Modify: `docs/ops/DOE-FAMILY.md`
- Modify: `docs/ops/DOE-QUESTIONS-MATRIX.md`
- Test: `tests/test_model_fit_doe_contract.py`

**Interfaces:**
- Consumes: `full_factorial`, `mvt_shuffle`, `EXPERIMENT.schema.json`, ATES benchmark invariants, PFE evidence IDs.
- Produces: pre-registered `model-fit-x-manager-v1` campaign with 2×2×2 model-instance × prompt × manager factors.

- [ ] **Step 1: Write tests for design integrity**
  - Assert eight full-factorial arms.
  - Assert deterministic factor hashes and unique arm IDs.
  - Assert assignment reproducibility for a fixed seed.
  - Assert each observation keys cohort × task × arm × repetition.
  - Assert fit is a measured covariate and is excluded from treatment-factor assignment.
- [ ] **Step 2: Run tests and verify failure**
  - Run: `python3 -m pytest tests/test_model_fit_doe_contract.py -q`
  - Expected: campaign contract or helper is absent.
- [ ] **Step 3: Add the pre-registered campaign and source links**
  - Keep benchmark/task/environment/scorer fixed.
  - Block by task family and task instance.
  - Declare `delta_MPE`, alpha, power, multiplicity, and stopping rule before execution.
  - Use pilot data for variance estimation only.
- [ ] **Step 4: Run focused tests**
  - Run: `python3 -m pytest tests/test_model_fit_doe_contract.py -q`
  - Expected: design integrity tests pass.
- [ ] **Step 5: Commit**
  - `git add experiments/doe/model-fit-x-manager docs/ops/DOE-FAMILY.md docs/ops/DOE-QUESTIONS-MATRIX.md tests/test_model_fit_doe_contract.py`
  - `git commit -m "feat: register model fit doe campaign"`

### Task 4: Add a read-only 3L0 diagnostic evidence view

**Files:**
- Create: `she/metrics/model_fit_projection.py`
- Test: `tests/test_model_fit_projection.py`
- Modify: `docs/ops/3L0-PLANE.md`
- Modify: `docs/ops/MONEYBALL-PLANE.md`

**Interfaces:**
- Consumes: validated PFE evidence, EXPERIMENT references, and existing 3L0 outcome/score records for read-only comparison.
- Produces: a read-only 3L0 diagnostic view with fit estimate, comparability, uncertainty, calibration, and evidence lineage; MoneyBall remains downstream of 3L0 score artifacts.

- [ ] **Step 1: Write projection boundary tests**
  - Existing MoneyBall and 3L0 records remain byte-for-byte unchanged.
  - Fit uncertainty, comparability groups, and calibration protocol flow through the view.
  - Missing or incomparable fit remains null/NOT_ESTABLISHED.
  - The projection is read-only; weights, Elo, role score, ballot aggregate, and promotion state retain their existing values.
- [ ] **Step 2: Run tests and verify failure**
  - Run: `python3 -m pytest tests/test_model_fit_projection.py -q`
  - Expected: projection module is absent.
- [ ] **Step 3: Implement read-only projection**
  - Expose PFE as 3L0 diagnostic evidence alongside verified outcomes.
  - Preserve model, tokenizer, corpus, scoring protocol, calculation version, uncertainty, and evidence references.
  - Keep every diagnostic field separately sourced; expose comparability groups, uncertainty, and null states.
- [ ] **Step 4: Run focused tests**
  - Run: `python3 -m pytest tests/test_model_fit_projection.py -q`
  - Expected: all isolation and null-semantics tests pass.
- [ ] **Step 5: Commit**
  - `git add she/metrics/model_fit_projection.py tests/test_model_fit_projection.py docs/ops/3L0-PLANE.md docs/ops/MONEYBALL-PLANE.md`
  - `git commit -m "feat: add 3l0 model fit diagnostic view"`

### Task 5: Wire validation and evidence artifacts

**Files:**
- Modify: `.github/workflows/agent-quality-lane.yml`
- Modify: `scripts/ci/verify_agent_quality.py`
- Modify: proposal `ITEMS.md`
- Test: focused tests plus repository gates

**Interfaces:**
- Consumes: schema, reducers, campaign design, projection.
- Produces: same-SHA CI evidence and an immutable sanitized Model Fit artifact.

- [ ] **Step 1: Add workflow contract checks**
  - Validate schema and focused unit suites.
  - Keep provider calls outside deterministic CI.
  - Use fixture-only scoring in CI.
- [ ] **Step 2: Run the focused workflow and repository gates**
  - Run: `python3 -m pytest tests/test_model_fit_evidence_schema.py tests/test_model_fit.py tests/test_model_fit_doe_contract.py tests/test_model_fit_projection.py -q`
  - Run: `python3 scripts/proposals/validate_registry.py`
  - Run: `python3 scripts/ci/repo_gate.py`
  - Run: `python3 scripts/ci/validate_siglary_mandate.py --base origin/master`
  - Run: `python3 scripts/ci/termux_smoke.py`
  - Expected: all checks pass on the exact candidate SHA.
- [ ] **Step 3: Verify privacy and lineage**
  - Assert the artifact allowlist contains metadata fields only and excludes raw prompts, completions, source text, tokens, credentials, and tool payloads.
  - Assert source SHA, run attempt, corpus hash, instance key, and calculation ID resolve.
- [ ] **Step 4: Commit**
  - `git add .github/workflows/agent-quality-lane.yml scripts/ci/verify_agent_quality.py docs/proposals/active/predictive-fit-evidence/ITEMS.md`
  - `git commit -m "ci: validate model fit evidence lane"`

## Handoff

The implementation is split into independently reviewable units. PFE schema and pure reducers can land before any live provider experiment. The 3L0 diagnostic view remains read-only and follows metric validation; MoneyBall consumes 3L0 score artifacts through its existing seam. Live MVT execution follows only after the pre-registration and deterministic fixture checks pass.
