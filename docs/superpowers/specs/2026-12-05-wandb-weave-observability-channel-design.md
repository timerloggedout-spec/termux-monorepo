# W&B Weave Observability Channel — Design

**Status:** accepted for bounded documentation, registry, and channel work under CCEL-008; runtime adapter remains a P1 candidate.
**Date:** 2026-12-05
**Proposal:** `continuous-capability-evolution-lab` · `CCEL-008`
**Flywheel:** `FLY-034` — W&B Weave Observability

## Intent

Register Weights & Biases (W&B) Weave as a P1 observational agent-tracing and evaluation candidate. Give its research, evidence mapping, and adapter comparison a dedicated Flywheel channel. Preserve the repository's canonical JSONL receipts and OpenTelemetry boundary while measuring whether Weave adds decision-relevant evidence beside Langfuse and Phoenix.

W&B remains the product name within the CoreWeave Forge portfolio; Weave is the agent-tracing and evaluation product surface.

## Goals

- Record W&B Weave in Integration Intelligence, the capability opportunity graph, and the evaluation/observability registries.
- Define a bounded Weave adapter evaluation over sanitized metadata and a frozen task cohort.
- Create FLY-034 with a Registry row, protocol, append-only store, and opening announcements.
- Route the channel through root `CLAUDE.md` and its human source pair.
- Save a reusable Loopy cycle and bind asynchronous execution to the repository's adaptive-wait skill.
- Preserve source provenance, version identity, privacy constraints, and evidence status.

## Non-goals

- W&B account provisioning, credential creation, paid API calls, dataset uploads, or external account mutations.
- Runtime instrumentation, production routing, deployment, or provider admission.
- Replacing canonical JSONL receipts, OpenTelemetry, Langfuse, or Phoenix.
- Changing the existing four-factor CEEL 2^4 cohort. Weave receives a separately preregistered comparison lane.

## Constraints

- Canonical JSONL receipts remain the repository evidence authority.
- OpenTelemetry remains the interoperability boundary.
- Weave traces, evaluations, behavioral signals, and datasets remain observational outputs.
- Persist allowlisted metadata, hashes, source SHA, version, cohort, scorer, and outcome references. Keep raw prompts, completions, credentials, private traces, and customer data outside repository artifacts.
- Registry and protocol status begin as `proposed`; promotion to `established` requires a participant round-trip ACK and reader-cadence evidence.
- New-channel registration follows Flywheel POLICY: registry row, protocol, store, and opening announcement; direct commits to `master` under the owner-authorized channel workflow.
- The existing four-factor CEEL design remains stable. A separate Weave/Langfuse/Phoenix/native comparison receives its own cohort and preregistration.

## Approaches

1. **Extend the existing four-factor cohort immediately.** This would silently change its frozen design and interaction interpretation. Rejected.
2. **Make Weave the canonical observability system.** This would transfer evidence authority to a vendor surface and duplicate existing contracts. Rejected.
3. **Register Weave as a fifth observational candidate with a dedicated channel and separate comparison cohort.** Selected. This preserves the existing CEEL study, keeps the canonical evidence path stable, and creates a focused route for version-pinned adapter research.

## Architecture

```text
Agent execution
     |
     +--> canonical JSONL receipts (authority)
     |
     +--> OpenTelemetry events (interoperability)
               |
               +--> W&B Weave adapter (P1 observational)
               +--> Langfuse adapter (P1 observational)
               +--> Phoenix adapter (P1 observational)
                         |
                         v
              same sanitized cohort + rubric
                         |
                         v
               CEEL / DoE comparison evidence

FLY-034: Weave-specific research, mapping, validation receipts, and ACKs
FLY-021: DoE design, treatment assignment, analysis, and promotion review
```

The Weave adapter maps canonical run/session/turn/step identity, trace/span lineage, model/provider versions, dataset/scorer versions, latency/cost signals, and redacted behavioral observations. Missing or unsupported fields remain explicitly unknown. Online signals may nominate offline evaluation cases after privacy review and provenance capture.

## FLY-034 contract

- **ID/name:** FLY-034 · `wandb-weave-observability`
- **Store:** `docs/ops/flywheel-comms/channels/wandb-weave-observability.jsonl`
- **Protocol:** `docs/ops/flywheel-comms/channels/wandb-weave-observability.md`
- **Owner seat:** DoE (evaluation design) + Integration Intelligence (adapter evidence)
- **Participants:** `chatgpt-github`, `QDesk`, `manus-cue`
- **Cadence:** ChatGPT task-driven through the GitHub connector; QDesk event-driven through QUE; Manus Cue on-demand review. Reader-cadence proof remains pending.
- **Status:** `proposed` until round-trip ACK and reader-cadence evidence satisfy POLICY.

FLY-034 carries Weave-specific research findings, adapter state, evaluation receipts, coordination, and ACKs. FLY-021 retains DoE campaign design and promotion review. Existing provider, quota, dispatch, evidence, and promotion owners retain their authority.

## Acceptance

- W&B Weave is represented as `discovered` / `repo_adapter_planned`, with official-source provenance and runtime status accurately qualified.
- Integration registry and human catalog names match; capability graph schema and reference validation pass.
- Evaluation lane registry, observability matrix, evidence substrate, and platform comparison describe Weave as P1 observational.
- FLY-034 has a unique ID, proposed status, protocol, store, opening announcements, and explicit post-class response expectations.
- Root `CLAUDE.md` and `CLAUDE.hum.md` remain a valid Linguist pair.
- `LOOPS.md` defines the bounded Loopy cycle; adaptive-wait governs asynchronous checks.
- Proposal lifecycle, Flywheel registry validation, integration portfolio validation, Siglary pair validation, repo gate, and Termux smoke are checked on the same resulting SHA.

## Sources

- W&B Weave documentation: https://weave-docs.wandb.ai/
- W&B Weave source repository: https://github.com/wandb/weave
- CoreWeave acquisition announcement: https://www.coreweave.com/news/coreweave-to-acquire-weights-biases
- Repository evidence contracts: `docs/ops/AGENT-EVIDENCE-SUBSTRATE.md`, `docs/ops/AGENT-OBSERVABILITY-RESEARCH-MATRIX.md`, and `docs/ops/AGENT-EVALUATION-LANE-REGISTRY.md`.
