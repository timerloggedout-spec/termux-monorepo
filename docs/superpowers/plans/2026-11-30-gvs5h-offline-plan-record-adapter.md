# GVS5H Offline Plan/Record Adapter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a deterministic, offline-only adapter that validates the GVS5H manager-version arena inputs, emits Scout selection requests, and converts supplied invocation outcomes into existing DoE EXPERIMENT records.

**Architecture:** Add one focused Python CLI under `scripts/doe/`. Planning validates the campaign design, fresh pool-cadence feed, source digests, published quota snapshot, record-stated specialty evidence, cohort tasks, and configured-instance stamps before writing a plan. Recording resolves manager/worker instance stamps from the frozen cohort and validates each output row against the existing EXPERIMENT schema. The adapter emits requests and evidence only; Scout, Mesh, and existing dispatch systems retain execution authority.

**Tech Stack:** Python 3.11+, standard library, existing `deepcli.observatory.doe.mvt_shuffle`, existing `scripts/doe/instance_key.py`, pytest, jsonschema.

**Spec:** `experiments/doe/gvs5h-manager-version-arena/DESIGN.json`; `docs/ops/GVS5H-DOE-POOL-TOURNAMENT-INTEGRATION.md`; `docs/research/MANAGER-TOURNAMENT-CONTRACT.md`; `docs/research/AGENT-EVIDENCE-CONTRACT.md`; `docs/ops/corpus/EXPERIMENT.schema.json`.

## Global Constraints

- Managers request capability class + task; Scout owns participant selection from the live DoE pool feed.
- The existing pool/quota feed and published ledger snapshot remain the admission authority.
- Unknown, stale, incomplete, or mismatched admission evidence fails closed.
- Configured instance identity uses the full provider/model/prompt/tools/role/moniker/context tuple and `scripts/doe/instance_key.py`.
- One executed invocation = one EXPERIMENT record.
- Canonical evidence stores allowlisted metadata, identities, timestamps, status, hashes, and artifact references.
- Provider execution remains on Mesh and existing dispatch workflows.
- GVS5H benchmark outcomes carry zero prior weight in local standings.
- Repository statements and documentation use positive-form directives.

## Review Focus

- Future-dated, malformed, stale, or timezone-naive feed/snapshot timestamps.
- Duplicate, unknown, deselected, or stale eligible-arm entries and inconsistent counts.
- Specialty rows with missing/changed source text or an arm absent from the recorded specialty set.
- Instance stamps whose tuple hash, nested SHA-256, manager version, or arm identity disagrees with the frozen cohort.
- Duplicate, orphaned, incomplete, or schema-invalid result rows, including failed/blocked worker invocations.

---

### Task 1: Specify the offline adapter input and output contract

**Files:**
- Create: `experiments/doe/gvs5h-manager-version-arena/COHORT.schema.json`
- Create: `experiments/doe/gvs5h-manager-version-arena/COHORT.template.json`
- Modify: `experiments/doe/gvs5h-manager-version-arena/README.md`
- Modify: `experiments/doe/gvs5h-manager-version-arena/DESIGN.json`

**Interfaces:**
- Consumes: campaign design; pool-cadence/v1 feed; source files referenced by feed; published ledger-snapshot/v1; record-stated specialty section in `ops/compute/diagnostic/LEDGER.md`; frozen cohort manifest.
- Produces: a versioned cohort manifest contract with task references/hashes, manager version stamps, worker instance stamps, baseline/candidate SHAs, randomization seed, and repetition count.

- [x] Define JSON Schema for required cohort fields and configured-instance stamp shape.
- [x] Add an empty template with placeholders and explicit admission state.
- [x] Document CLI modes and positive execution boundary.
- [x] Validate schema JSON syntax and template shape.

### Task 2: Test deterministic planning and fail-closed admission

**Files:**
- Create: `tests/test_gvs5h_pool_tournament_adapter.py`
- Create: `scripts/doe/pool_tournament_adapter.py`

**Interfaces:**
- Consumes: Task 1 cohort contract; `deepcli.observatory.doe.mvt_shuffle`; `scripts/doe/instance_key.py`.
- Produces: `build_plan(repo_root, design_path, feed_path, snapshot_path, cohort_path, now)` returning a deterministic `gvs5h-manager-plan/v1` object; CLI `plan` writes that object to the requested output path.

- [x] Test fresh-feed admission, digest checks, specialty extraction, stamp validation, stable pair IDs, and randomized two-order pair assignment.
- [x] Test stale/future feeds, zero/duplicate eligibility, incomplete snapshot, source digest mismatch, unknown specialty, invalid instance keys, and manager provider/model/tools confounds.
- [x] Run each new test and confirm the expected failure before implementation.
- [x] Implement the smallest adapter functions to satisfy the tests.
- [x] Run focused tests: 35 passed locally; repository DoE test module remains pending repository CI.

### Task 3: Test schema-valid EXPERIMENT record generation

**Files:**
- Modify: `tests/test_gvs5h_pool_tournament_adapter.py`
- Modify: `scripts/doe/pool_tournament_adapter.py`

**Interfaces:**
- Consumes: validated plan, frozen cohort manifest, results JSONL, `EXPERIMENT.schema.json`.
- Produces: one schema-valid EXPERIMENT record per manager or worker invocation plus a descriptive pair-coverage summary; winner and promotion verdicts remain with the pre-registered significance gate.

- [x] Test manager and worker instance resolution, one-record-per-invocation, paired joins, blocked/failed state preservation, duplicate/orphan results, roster/order integrity, sample-ratio mismatch, and schema validation.
- [x] Run the new record tests and confirm expected failures before implementation.
- [x] Implement record conversion and schema validation.
- [x] Run focused tests: 26 passed locally; repository DoE tests remain pending repository CI.

### Task 4: Integrate campaign documentation and proposal tracking

**Files:**
- Modify: `experiments/doe/gvs5h-manager-version-arena/README.md`
- Modify: `docs/proposals/active/gvs5h-doe-pool-tournaments/ITEMS.md`
- Modify: `docs/proposals/active/gvs5h-doe-pool-tournaments/MANIFEST.md`

**Interfaces:**
- Consumes: CLI contract and test evidence from Tasks 1–3.
- Produces: runnable offline usage examples, acceptance criteria, and accurate task status.

- [x] Document plan and record commands with fixture paths and explicit offline-only behavior.
- [x] Update G5DPT-004 status only after test evidence exists.
- [x] Validate JSON documents, run the focused suite, and inspect the complete diff.

## Verification

- `pytest -q tests/test_gvs5h_pool_tournament_adapter.py` — 26 passed locally
- `pytest -q tests/test_doe_family.py` — pending repository CI / full checkout
- JSON parse and cohort template/schema validation — passed
- Repository `repo-gate`, `termux-smoke`, and Siglary gates — pending exact PR-head CI.

## Review boundary

The adapter emits offline Scout requests and records supplied outcomes. Provider execution, queue ownership, pool refresh, quota evidence, specialty authority, and manager promotion remain with their owning lanes. Current pool admission remains held until fresh source evidence is published.
