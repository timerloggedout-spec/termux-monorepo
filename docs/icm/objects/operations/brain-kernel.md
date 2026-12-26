---
type: object
cluster: operations
universe: live
status: initiated
entity: brain.rs
verified_at: 2026-11-16
---

# Monorepo Brain Kernel

The shared, provider-neutral reasoning kernel. It produces typed stage records, an optional bounded execution plan when ExecutionDesign produces one, and an injected policy decision. Fast and Simple Adaptive runs return stage records and a decision without an execution plan or plan-validation report. It does not execute tools, persist memory, own policy, schedule work, or promote changes.

## Source

- Kernel: [`brain.rs`](../../../../brain.rs)
- Cargo facade: [`brain/`](../../../../brain/)
- Specialist contract: [`brain/src/extensions.rs`](../../../../brain/src/extensions.rs)
- MOSAIC specialist: [`mosaic-brain.md`](mosaic-brain.md)
- Integration design: [MOSAIC ↔ root Brain proposal](../../../proposals/active/continuous-capability-evolution-lab/MOSAIC-BRAIN-ROOT-INTEGRATION-PROPOSAL.md)

## Kernel contract

- Seven stages: Intent, Decomposition, Strategy, ExecutionDesign, Validation, Optimization and Reflection.
- Adaptive/Fast/Standard/Deep modes bound reasoning depth.
- Context selection uses source provenance, sensitivity, relevance and token budgets.
- Execution plans are typed DAGs with bounded dependency validation.
- StageBackend supplies reasoning; PolicyGate delegates to existing policy owners.
- Reflection produces learning candidates; canonical memory owners decide persistence.
- `BrainExtension` provides a statically typed seam for specialist domain crates.

## Ownership boundaries

The root Brain is a shared cognitive kernel, not a policy or orchestration authority. QUE/QDesk owns admission and lifecycle; hub_mcp owns capability policy; existing dispatch, provider routing, memory, evidence and verification systems remain canonical.

## Validation boundary

A Brain run marked Completed means required reasoning stages completed. A decision marked Ready means ready for handoff only. Neither means the task executed, passed its outcome checks, or was promoted.

## Reasoning-style profiles

The pure Strategy-stage resolver is implemented in [`brain/src/strategy_profiles.rs`](../../../../brain/src/strategy_profiles.rs) and exposed by the `termux-brain` crate. It resolves exact registered profile versions, validates task-class scope and bounded composition, and returns typed Strategy-stage metadata with deterministic baseline fallback. See [TSO-002](../../../ops/TSO-002-BRAIN-STRATEGY-ADAPTER.md) and [independent execution gates](../../../ops/TSO-EXECUTION-GATES.md).

The Strategy stage is the integration seam for versioned reasoning-style profiles and adaptive task-class selection. See [Thinking-Style Orchestration](../../../ops/THINKING-STYLE-ORCHESTRATION.md) and its [companion tournament schema](../../../ops/THINKING-STYLE-TOURNAMENT.schema.json). Profiles represent DoE treatments; provider/model identities and manager policies remain distinct. Any runtime adapter must preserve the seven-stage contract, StageBackend/PolicyGate boundaries, QUE admission ownership, metadata-only evidence, and explicit owner promotion. The current increment defines the contract; runtime selection remains a separately reviewed implementation item.

## If you change this

Run the standalone `termux-brain` format/check/test/Clippy workflow and preserve the extension contract and run/cycle/attempt identity semantics. See [Change and Validate](../../processes/change-and-validate.md).

The companion [Cognitive Strategy Engine skill](../../../../.agents/skills/cognitive-strategy-engine/SKILL.md) defines explicit reasoning operators and reusable strategy patterns. The [operator registry](../../../ops/COGNITIVE-STRATEGY-OPERATORS.md) complements the TSO style taxonomy. The skill remains advisory: Brain's Strategy-stage contract and existing subsystem authorities govern runtime behavior.
