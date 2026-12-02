# Hy-MT3 Translation and refTemplates Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Establish the typed refTemplates registry and reproducible Hy-MT3 pilot foundation.

**Architecture:** Keep operational experiment records in config/ref_templates/, separate from the root refTemplates/ external reference-input lane. Validate a shared JSON Schema envelope and type-specific required metadata with a standard-library Python validator; expose the contract through the existing Termux smoke gate.

**Tech Stack:** Python 3.9+ standard library, JSON, JSON Schema draft 2020-12, unittest, existing GitHub Actions gates.

**Spec:** docs/superpowers/specs/2026-11-29-hy-mt3-translation-accessibility-design.md

## Global Constraints

- Use Python standard library only for the validator and Termux path.
- Preserve root refTemplates/ as the external reference-input lane.
- Keep raw prompts, completions, credentials, cookies, session data, and private keys outside registry records.
- Keep verified and candidate relationship states distinct.
- Record source and artifact hashes and exact revisions.
- Require proposal lifecycle, repo-gate, Siglary, and Termux smoke evidence on the candidate SHA.

## Review Focus

- Malformed reference IDs and duplicate prefixes: reject with deterministic diagnostics.
- Missing type-specific metadata: reject before record admission.
- Unresolved internal relationship targets: reject; require explicit external or unresolved state.
- Verified relationships without evidence records: reject.
- Sensitive field names: reject and keep secret material outside registry records.

---

### Task 1: Registry contract and schema

**Files:**
- Create: config/ref_templates/registry.json
- Create: docs/schemas/REF-TEMPLATES.schema.json
- Create: config/ref_templates/README.md
- Create: config/ref_templates/records/README.md
- Test: tests/test_ref_templates_registry.py

**Interfaces:**
- Produces: registry schema_version refTemplates/v1; 21 typed templates; shared envelope schema.

- [ ] Write focused unittest cases for registry uniqueness, ID prefix, required metadata, relationship resolution, evidence, and sensitive keys.
- [ ] Run: python3 -B -m unittest discover -s tests -p 'test_ref_templates_registry.py' -v
- [ ] Expected: initial import failure until scripts/ci/validate_ref_templates.py exists.
- [ ] Implement the registry catalogue and schema.
- [ ] Run JSON parsing and schema-shape checks.

### Task 2: Deterministic validator

**Files:**
- Create: scripts/ci/validate_ref_templates.py
- Modify: tests/test_ref_templates_registry.py

**Interfaces:**
- Consumes: config/ref_templates/registry.json and docs/schemas/REF-TEMPLATES.schema.json.
- Produces: validate_registry(registry), validate_record(record, registry, known_refs), validate_records(records, registry), and a CLI exit code.

- [ ] Implement standard-library validation for template uniqueness, typed prefixes, metadata requirements, provenance, relationship targets, evidence records, lifecycle states, and sensitive field keys.
- [ ] Run: python3 -B -m unittest discover -s tests -p 'test_ref_templates_registry.py' -v
- [ ] Expected: 19 focused tests pass.
- [ ] Run: python3 -B scripts/ci/validate_ref_templates.py
- [ ] Expected: OK with 21 templates and zero initial records.

### Task 3: Termux smoke integration

**Files:**
- Modify: scripts/ci/termux_smoke.py

**Interfaces:**
- Consumes: validator CLI and focused unittest suite.
- Produces: required ref-templates-contract smoke result.

- [ ] Add the registry, schema, validator, and focused test file to required repository paths.
- [ ] Invoke the validator and focused unittest suite as a required smoke check.
- [ ] Run: python3 -B -m py_compile scripts/ci/termux_smoke.py scripts/ci/validate_ref_templates.py tests/test_ref_templates_registry.py
- [ ] Expected: exit code 0.
- [ ] Run: python3 scripts/ci/termux_smoke.py --light
- [ ] Expected: all required checks pass.

### Task 4: Proposal and execution records

**Files:**
- Create: docs/proposals/active/hy-mt3-translation-accessibility/MANIFEST.md
- Create: docs/proposals/active/hy-mt3-translation-accessibility/ITEMS.md
- Create: docs/proposals/active/hy-mt3-translation-accessibility/source.md
- Create: docs/superpowers/specs/2026-11-29-hy-mt3-translation-accessibility-design.md
- Create: docs/superpowers/plans/2026-11-29-hy-mt3-translation-accessibility.md
- Modify: docs/proposals/registry.yaml

**Interfaces:**
- Consumes: approved design and registry contract.
- Produces: proposal IDs HYMT3-001..HYMT3-006 and a registered implementation scope.

- [ ] Register the proposal and implementation branch.
- [ ] Record operator acceptance and non-author review requirement.
- [ ] Verify proposal registry consistency through scripts/proposals/validate_registry.py.

### Task 5: Pilot corpus and model execution

**Files:** future proposal items and versioned corpus artifacts.

- [ ] Inventory candidate documentation sources and select target languages.
- [ ] Create source, terminology, and notation records with source hashes.
- [ ] Define baseline, Hy-MT3 default, and Hy-MT3 constrained conditions.
- [ ] Record model/runtime availability and exact version before execution.
- [ ] Execute bounded runs and preserve immutable outputs.

### Task 6: Evaluation and decision

**Files:** future experiment, run, evaluation, evidence, and decision records.

- [ ] Evaluate notation and accessibility independently.
- [ ] Add TransRubric results and human review evidence.
- [ ] Compare raw measures and critical failures.
- [ ] Publish adopt/refine/reject decision with limitations.

## Commit boundaries

- Commit 1: proposal, design, plan, registry, schema, validator, tests, and smoke integration.
- PR body and commit message cite Implements: HYMT3-001, HYMT3-002, HYMT3-003.
