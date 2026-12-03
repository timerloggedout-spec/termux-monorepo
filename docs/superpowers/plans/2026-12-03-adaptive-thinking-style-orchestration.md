# Adaptive Thinking-Style Orchestration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish a governed, versioned thinking-style taxonomy and tournament contract integrated with the existing Brain/DoE/QUE/Flywheel architecture.

**Architecture:** Treat thinking styles as composable treatments and keep profiles, executor identities, and manager policies separate. Publish a metadata-only companion schema while canonical EXPERIMENT, ATES, MVT, DoE, QUE, and Brain ownership remain intact.

**Tech Stack:** Markdown, JSON Schema Draft 2020-12, GitHub proposal/Flywheel registries, existing repository CI gates.

**Spec:** `docs/superpowers/specs/2026-12-03-adaptive-thinking-style-orchestration-design.md`

## Global Constraints

- Brain remains provider-neutral and non-executing.
- QUE/QDesk owns admission and lifecycle.
- Existing EXPERIMENT records remain canonical per-run evidence.
- MVT is nested under DoE; ATES is the execution harness within the DoE family.
- FLY-021 retains its existing owner, participants, cadence, and post-class rules.
- Tournament evidence is metadata-only; raw prompts, completions, hidden reasoning traces, tool payloads, and secrets remain excluded.
- Promotion is an explicit owner decision.
- Validate the exact PR head with repo gate, Siglary validator, and Termux smoke.

## Review Focus

- Duplicate or colliding proposal IDs and inconsistent registry paths.
- Schema accepts unknown fields or permits style profiles beyond one primary plus two secondary styles.
- Round/arm/receipt references become ambiguous or omit blocked/cancelled outcomes.
- Adaptive assignment changes mid-cohort or learns from outcomes.
- Brain/QUE/DoE/ATES authority boundaries become conflated.

---

### Task 1: Publish the report and companion schema

**Files:**
- Create: `docs/ops/THINKING-STYLE-ORCHESTRATION.md`
- Create: `docs/ops/THINKING-STYLE-TOURNAMENT.schema.json`

**Interfaces:**
- Consumes: existing `docs/ops/corpus/EXPERIMENT.schema.json`, DoE taxonomy, MVT/DoE/ATES separation, Brain kernel contract.
- Produces: stable style IDs and `thinking-style-tournament/v1` companion envelope.

- [ ] Confirm schema parses as JSON and uses `additionalProperties: false` at governed object boundaries.
- [ ] Confirm all ten style IDs are stable and profile composition is bounded.
- [ ] Confirm the schema references canonical EXPERIMENT records instead of replacing them.

### Task 2: Register proposal and execution scope

**Files:**
- Create: `docs/proposals/active/adaptive-thinking-style-orchestration/MANIFEST.md`
- Create: `docs/proposals/active/adaptive-thinking-style-orchestration/ITEMS.md`
- Create: `docs/proposals/active/adaptive-thinking-style-orchestration/source.md`
- Modify: `docs/proposals/registry.yaml`

**Interfaces:**
- Consumes: proposal lifecycle rules and existing FLY-021 DoE channel.
- Produces: proposal ID `adaptive-thinking-style-orchestration`, work item IDs `TSO-001` through `TSO-004`.

- [ ] Confirm registry ID/path uniqueness.
- [ ] Ensure all items carry explicit acceptance evidence and gates.
- [ ] Keep runtime adapter and live tournament dispatch as follow-on owner-reviewed items.

### Task 3: Connect Brain and repository entrypoint

**Files:**
- Modify: `docs/icm/objects/operations/brain-kernel.md`
- Modify: `CLAUDE.md`

**Interfaces:**
- Consumes: Brain Strategy-stage boundary and proposal registration.
- Produces: discoverable link from the Brain kernel and routing instruction from root CLAUDE.

- [ ] Keep StageBackend, PolicyGate, and QUE ownership unchanged.
- [ ] Route the DoE work item through FLY-021.
- [ ] Preserve all existing CLAUDE instructions and routes.

### Task 4: Register the FLY-021 work item

**Files:**
- Modify: `docs/ops/flywheel-comms/channels/gvs5h-doe-routing-arena.jsonl`

**Interfaces:**
- Consumes: FLY-021 schema `gvs5h-doe-routing-arena/v1` and `design_proposal` post class.
- Produces: append-only event for `TSO-001` with evidence refs and unresolved owner decisions.

- [ ] Append one state-change event.
- [ ] Preserve existing lines byte-for-byte.
- [ ] Keep FLY-021 lifecycle status and Registry authority unchanged.

### Task 5: Validate and prepare promotion

**Files:**
- Validate all changed files and exact-head CI.

**Interfaces:**
- Consumes: all previous tasks.
- Produces: exact-head validation receipt and PR review record.

- [ ] Run repo gate.
- [ ] Run Siglary mandate validator against origin/master.
- [ ] Run Termux smoke.
- [ ] Review proposal registry and schema.
- [ ] Observe all required Actions checks on the exact candidate SHA.
- [ ] Promote only after required gates and owner authority are satisfied.
