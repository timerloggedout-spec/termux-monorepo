# CoreWeave Forge Observability & Experimentation — Design

**Status:** accepted for bounded documentation, registry, and channel work under CCEL-008; product adapters remain P1 candidates.
**Date:** 2026-12-05
**Proposal:** `continuous-capability-evolution-lab` · `CCEL-008`
**Flywheel:** `FLY-034` — CoreWeave Forge

## Intent

Register the current CoreWeave Forge product surfaces as distinct P1 candidates for repository systems:

- **Weights & Biases Models:** experiment tracking, sweeps, artifacts, model/dataset lineage, and model management.
- **Weights & Biases Weave:** agent tracing, evaluations, datasets, and framework instrumentation.
- **CoreWeave Agent Lens:** production agent observability, failure clustering, monitoring, and evaluation-case creation.

Weights & Biases remains a named product within CoreWeave Forge. Agent Lens is a separate product that complements W&B Weave. FLY-034 coordinates evidence mapping and evaluation across these distinct surfaces.

## Goals

- Record all three product surfaces in Integration Intelligence and the capability opportunity graph.
- Add Weave and Agent Lens to the agent-evaluation/observability registries; retain W&B Models as the experiment-lineage companion.
- Define a bounded comparison over sanitized metadata and a frozen task cohort.
- Create FLY-034 with a Registry row, protocol, append-only store, and opening announcements.
- Route the channel through root `CLAUDE.md` and its human source pair.
- Save a reusable Loopy cycle and bind asynchronous execution to the repository's adaptive-wait skill.
- Preserve source provenance, version identity, privacy constraints, and evidence status.

## Non-goals

- W&B/CoreWeave account provisioning, credential creation, paid API calls, dataset uploads, or external account mutations.
- Runtime instrumentation, production routing, deployment, or provider admission.
- Replacing canonical JSONL receipts, OpenTelemetry, Langfuse, or Phoenix.
- Changing the existing four-factor CEEL 2^4 cohort. CoreWeave Forge receives a separately preregistered comparison lane.

## Constraints

- Canonical JSONL receipts remain the repository evidence authority.
- OpenTelemetry remains the interoperability boundary.
- Weave traces, Agent Lens insights, and W&B Models experiment metadata remain observational outputs.
- Persist allowlisted metadata, hashes, source SHA, version, cohort, scorer, and outcome references. Keep raw prompts, completions, credentials, private traces, and customer data outside repository artifacts.
- Registry and protocol status begin as `proposed`; promotion to `established` requires a participant round-trip ACK and reader-cadence evidence.
- New-channel registration follows Flywheel POLICY: registry row, protocol, store, and opening announcement; direct commits to `master` under the owner-authorized channel workflow.
- The existing four-factor CEEL design remains stable. CoreWeave Forge receives a separate comparator cohort against the native baseline and existing observability adapters.

## Approaches

1. **Extend the existing four-factor cohort immediately.** This would silently change its frozen design and interaction interpretation. Rejected.
2. **Make CoreWeave Forge the canonical observability system.** This would transfer evidence authority to a vendor surface and duplicate existing contracts. Rejected.
3. **Register W&B Models, W&B Weave, and Agent Lens as distinct candidates under one CoreWeave Forge workstream.** Selected. This preserves product identity, keeps the canonical evidence path stable, and gives the complementary observability surfaces a focused evaluation route.

## Architecture

```text
Agent execution
     |
     +--> canonical JSONL receipts (authority)
     |
     +--> OpenTelemetry events (interoperability)
               |
               +--> W&B Weave (agent traces + evaluations)
               +--> CoreWeave Agent Lens (production trace analysis + failure clusters)
               +--> W&B Models (experiment tracking + artifact/model lineage)
               +--> Langfuse / Phoenix (existing observational comparators)
                         |
                         v
              same sanitized cohort + rubric
                         |
                         v
               CEEL / DoE comparison evidence

FLY-034: CoreWeave Forge product research, mapping, validation receipts, and ACKs
FLY-021: DoE design, treatment assignment, analysis, and promotion review
```

The Weave adapter maps canonical run/session/turn/step identity, trace/span lineage, model/provider versions, dataset/scorer versions, latency/cost signals, and redacted behavioral observations. Agent Lens is evaluated for production-trace analysis, failure clustering, monitors, custom evaluation judges, and conversion of detected failures into test cases. W&B Models is evaluated for run tracking, sweeps, artifact lineage, and reproducibility.

Online signals may nominate offline evaluation cases after privacy review and provenance capture. Missing or unsupported fields remain explicitly unknown.

## FLY-034 contract

- **ID/name:** FLY-034 · `coreweave-forge`
- **Store:** `docs/ops/flywheel-comms/channels/coreweave-forge.jsonl`
- **Protocol:** `docs/ops/flywheel-comms/channels/coreweave-forge.md`
- **Owner seat:** muse-vm (Flywheel Comms owner); DoE retains evaluation-design authority through FLY-021
- **Participants:** `muse-vm`, `chatgpt-github`, `QDesk`, `manus-cue`
- **Cadence:** Muse VM 60-second watcher (FLY-034 leg committed to the backup snapshot; live apply and two ticks pending); ChatGPT task-driven through the GitHub connector; QDesk event-driven through a linked QUE item; Manus Cue on-demand review. Reader-cadence proof remains pending.
- **Status:** `proposed` until round-trip ACK and reader-cadence evidence satisfy POLICY.

FLY-034 carries product research findings, adapter state, evaluation receipts, coordination, and ACKs. FLY-021 retains DoE campaign design and promotion review. Existing provider, quota, dispatch, evidence, and promotion owners retain their authority.

## Acceptance

- W&B Models, W&B Weave, and CoreWeave Agent Lens have distinct `discovered` / `repo_adapter_planned` entries with official-source provenance and accurate runtime status.
- Integration registry and human catalog names match; capability graph schema and reference validation pass.
- Evaluation lane registry, observability matrix, evidence substrate, and platform comparison describe each product surface accurately as observational.
- FLY-034 has a unique ID, proposed status, protocol, store, opening announcements, and explicit post-class response expectations.
- Root `CLAUDE.md` and `CLAUDE.hum.md` remain a valid Linguist pair.
- `LOOPS.md` defines the bounded Loopy cycle; adaptive-wait governs asynchronous checks.
- Proposal lifecycle, Flywheel registry validation, integration portfolio validation, Siglary pair validation, repo gate, and Termux smoke are checked on the same resulting SHA.

## Sources

- CoreWeave / Weights & Biases status: https://www.coreweave.com/companies/weights-and-biases
- CoreWeave Forge: https://www.coreweave.com/products/coreweave-forge
- CoreWeave Agent Lens: https://coreweave.com/products/coreweave-forge/agent-lens
- W&B Weave documentation: https://weave-docs.wandb.ai/
- W&B Weave source repository: https://github.com/wandb/weave
- W&B Models: https://www.coreweave.com/products/coreweave-forge/weights-and-biases-models
- Repository evidence contracts: `docs/ops/AGENT-EVIDENCE-SUBSTRATE.md`, `docs/ops/AGENT-OBSERVABILITY-RESEARCH-MATRIX.md`, and `docs/ops/AGENT-EVALUATION-LANE-REGISTRY.md`.
