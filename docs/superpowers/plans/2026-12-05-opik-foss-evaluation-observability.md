# Opik FOSS Evaluation & Observability Integration Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Register Opik as metadata in `refTemplates/` and preserve its complete customized FOSS implementation as a pinned submodule under `refTemplates/smods/`.

**Architecture:** Keep source metadata and navigation under the numbered `refTemplates/` categories and `00_Index/`; keep full upstream source in the user-owned `opik_fork` repository and its `smods/` Gitlink. Register Opik as a separate observational evaluation lane over canonical JSONL/OpenTelemetry, with its own cohort and security boundary.

**Tech Stack:** GitHub Git Data/Contents APIs, Git submodules, Markdown, JSON, Python standard-library validators, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-05-opik-foss-evaluation-observability.md`

## Global Constraints

- `refTemplates/` is the metadata and navigation layer.
- `refTemplates/smods/` contains full source references, customized forks, submodules, symlinks, and reusable implementation/template material.
- Reviewed upstream baseline: `comet-ml/opik@316de6f5b3a04e883048a944ba6e1d31b1401e50`; version `2.4.8`.
- Preserve Apache-2.0 license files, copyright notices, and source provenance.
- Open-source self-hosted Opik defaults to `AUTH_ENABLED=false`; require a trusted network boundary, VPN, or independently authenticated reverse proxy.
- Canonical JSON/JSONL receipts and OpenTelemetry remain the evidence and interoperability authorities.
- Keep Opik observational; retain the existing four-factor CEEL factorial unchanged.
- Keep raw prompts, completions, credentials, private traces, and restricted customer data outside committed artifacts.
- Treat full-stack Android/Termux compatibility as unproven; use a supported host/container for full-platform execution.
- Run repository gates on the same immutable PR head SHA.

## Current execution state

- Draft PR: https://github.com/timerloggedout-spec/termux-monorepo/pull/6054.
- Metadata relocation, Opik source metadata, integration inventory, capability graph, evaluation registries, comparison cohort, adaptive-wait loop, and CCEL-009 are committed to the clean branch.
- Existing Smods entries remain mode-160000 Gitlinks; the Opik Gitlink awaits creation of the customized fork.
- Fork creation is blocked by the TinyFish wallet balance of -$0.328; the browser operation awaits wallet funding. Checkout links were supplied in the chat.
- Draft PRs #6051, #6052, and #6053 are superseded by #6054. The final-head integration run passed portfolio and graph validation, then exposed a legacy unit assertion that limited documented capabilities to hypothesis/unknown states. The assertion now requires partial/verified evidence for documented capabilities; final-head rerun is pending.
- The context-relationship manifest is stale (last collection 2026-10-26, partial history) and its scope registry excludes `refTemplates/**`; current Opik/PR relationships were checked through GitHub repository data.
- Device-info and local-shell validation await a Termux MCP route; GitHub Actions supplies the executable validation path.

## Review Focus

- License scope: root and component license files remain present in the fork and dependency redistribution receives a separate inventory.
- Security exposure: every self-hosted deployment enforces an authenticated network boundary around the OSS default.
- Platform fit: the full Java/React/database/cache/Docker/Kubernetes stack remains outside Termux smoke.
- Provenance drift: metadata points to the reviewed upstream SHA and the exact customized fork Gitlink.
- Candidate authority: Opik remains discovered/observational until reproducible runtime evidence exists.

---

### Task 1: Separate metadata from the Smods implementation lane

**Files:**
- Create: `refTemplates/00_Index/INSPIRATION-SOURCES.md`
- Create: `refTemplates/11_Evaluation_Quality/OPIK.md`
- Modify: `refTemplates/00_Index/README.md`
- Modify: `refTemplates/00_Index/SOURCE-MAP.md`
- Modify: `refTemplates/11_Evaluation_Quality/README.md`
- Delete: `refTemplates/smods/INSPIRATION-SOURCES.md`

**Interfaces:**
- Produces the canonical metadata links used by the integration and fork records.
- Keeps `refTemplates/smods/` reserved for implementation references.

- [x] Copy the existing source register into `00_Index/INSPIRATION-SOURCES.md`; update its lane and review date; add the Opik source record and evidence boundary.
- [x] Add `11_Evaluation_Quality/OPIK.md` with source SHA, version, license, capabilities, security defaults, runtime boundary, and intended consumers.
- [x] Update the index, source map, and evaluation-category links; remove the metadata-only register from `smods/`.
- [ ] Verify links and inventory with `python3 scripts/ci/refTemplates_inventory.py --strict`.
- [x] Commit as `docs(refTemplates): separate source metadata from implementation pins`.

### Task 2: Register Opik as a distinct observational candidate

**Files:**
- Modify: `docs/integrations/registry.json`
- Modify: `docs/integrations/INTEGRATION-REGISTRY.md`
- Modify: `docs/integrations/INTEGRATION-PORTFOLIO.md`
- Modify: `docs/integrations/capability-opportunity-graph.json`
- Modify: `tests/test_capability_opportunity_graph.py`

**Interfaces:**
- Consumes the source revision and capabilities in the Task 1 metadata record.
- Produces the machine/human registry entry and graph node `opik`.

- [x] Add `test_opik_is_discovered_and_observational`; assert the graph contains `opik`, lifecycle `discovered`, and capability states `hypothesis`.
- [ ] Run `python3 -m unittest discover -s tests -p 'test_capability_opportunity_graph.py' -v`; the first PR workflow was cancelled before the test job executed, so the red result remains unobserved.
- [x] Add the `opik` registry entry with `discovery_state=discovered`, `repo_adapter_state=repo_adapter_planned`, and observational authority.
- [x] Add the graph node and relationships to the DoE family, Langfuse, and Phoenix; keep claims hypothesis/partial.
- [x] Update the human catalog and portfolio count/date to match the machine registry.
- [ ] Run `python3 scripts/integrations/validate_capability_graph.py`, the focused unittest suite, and `python3 scripts/integrations/validate_portfolio.py`.
- [x] Commit as `feat(integrations): register Opik as FOSS evaluation candidate`.

### Task 3: Extend evaluation and comparison records

**Files:**
- Modify: `docs/ops/AGENT-EVALUATION-LANE-REGISTRY.md`
- Modify: `docs/ops/AGENT-OBSERVABILITY-RESEARCH-MATRIX.md`
- Modify: `docs/integrations/PLATFORM-COMPARISON.md`
- Modify: `docs/proposals/active/continuous-capability-evolution-lab/ITEMS.md`
- Modify: `docs/proposals/active/continuous-capability-evolution-lab/MANIFEST.md`

**Interfaces:**
- Consumes the `opik` registry/graph identity from Task 2.
- Produces work item `CCEL-009` and a separate Opik comparison cohort.

- [x] Add Opik as a P1 open/self-hosted tracing and evaluation candidate.
- [x] Define a separate native/Opik/Phoenix/Langfuse cohort; preserve the original CEEL 2^4 factorial.
- [x] Record security, deployment, portability, redaction, export, resource, and maintenance dimensions.
- [x] Register `CCEL-009` with acceptance criteria for source, license, fork, pin, and validation evidence.
- [ ] Run the integration portfolio and graph validators; commit as `docs(evaluation): add Opik FOSS comparison lane` (final-head CI pending).

### Task 4: Create and pin the customized full-source fork

**Files:**
- Create in fork: `TERMUX-MONOREPO-ADAPTATION.md`
- Modify in monorepo: `.gitmodules`
- Modify in monorepo: `scripts/ci/submodule_integrity.py`
- Add Gitlink: `refTemplates/smods/opik_fork`

**Interfaces:**
- Upstream base: `comet-ml/opik@316de6f5b3a04e883048a944ba6e1d31b1401e50`.
- Fork remote: `https://github.com/timerloggedout-spec/opik_fork.git`.
- Submodule path: `refTemplates/smods/opik_fork`.
- Fork branch: `termux-monorepo`; pin the exact customized commit SHA.

- [ ] Create the public fork while preserving upstream history and Apache-2.0 files.
- [ ] Create `termux-monorepo` from the reviewed upstream commit and add the adaptation note.
- [ ] Add the shallow submodule declaration and the exact mode-160000 Gitlink.
- [ ] Add the exact URL/path to `scripts/ci/submodule_integrity.py::REQUIRED`.
- [ ] Run `python3 scripts/ci/submodule_integrity.py`; verify the fork URL, Gitlink, and cached submodule status.
- [ ] Commit as `feat(refTemplates): pin customized Opik FOSS fork`.

### Task 5: Validate and deliver

**Files:** all files in Tasks 1–4.

- [ ] Run `python3 scripts/ci/refTemplates_inventory.py --strict`.
- [ ] Run `python3 scripts/integrations/validate_capability_graph.py`.
- [ ] Run `python3 -m unittest discover -s tests -p 'test_capability_opportunity_graph.py' -v`.
- [ ] Run `python3 scripts/integrations/validate_portfolio.py`.
- [ ] Run `python3 scripts/ci/submodule_integrity.py`.
- [ ] Run `python3 scripts/proposals/validate_registry.py`.
- [ ] Run `python3 scripts/ci/repo_gate.py` and `python3 scripts/ci/termux_smoke.py`.
- [ ] Open a draft PR to `master`; inspect `integration-portfolio`, `refTemplates-eval`, `submodule-integrity`, `repo-gate`, and `termux-smoke` results.
- [ ] Re-fetch all required checks against the same PR head SHA; record validation state in `CCEL-009`.
- [ ] Commit the final evidence and request independent review; hold merge until required gates and review pass.
