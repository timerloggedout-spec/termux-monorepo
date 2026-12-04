---
name: cognitive-strategy-engine
description: Select, compose, and evaluate explicit reasoning operators for engineering tasks. Use when reframing a problem, diagnosing abstraction-layer constraints, comparing representations, generating competing approaches, falsifying assumptions, or preparing a controlled thinking-style experiment. Keep reasoning strategy separate from agent/provider identity and manager execution policy.
---

# Cognitive Strategy Engine

## Purpose

Apply explicit, observable reasoning methods to engineering work. Treat each method as a strategy treatment, each ordered composition as a profile, and each execution agent/provider as an independent executor identity.

The canonical taxonomy and tournament contract live in:
- `docs/ops/THINKING-STYLE-ORCHESTRATION.md`
- `docs/ops/THINKING-STYLE-TOURNAMENT.schema.json`
- `docs/proposals/active/adaptive-thinking-style-orchestration/ITEMS.md`

## Core operators

| ID | Operator | Operation | Evidence output |
|---|---|---|---|
| THINK-01 | Reframe | Restate the problem as a constraint-bearing system | Problem statement and scope |
| THINK-02 | Decompose | Split the system into independently testable costs or responsibilities | Component/cost map |
| THINK-03 | Descend | Locate the layer that owns the observed constraint | Layer and ownership trace |
| THINK-04 | Substitute | Find a lower-cost representation preserving required semantics | Candidate representation and semantic delta |
| THINK-05 | Relocate | Move a constraint to a layer with better control or capacity | Before/after constraint map |
| THINK-06 | Instrument | Measure hidden resource, latency, or coordination costs | Measurement plan and observed values |
| THINK-07 | Falsify | State observations that would disprove the current model | Falsification test |
| THINK-08 | Generalize | Extract a reusable principle and identify transfer boundaries | Principle plus applicability limits |

These operators extend the ten-style working taxonomy while preserving its stable style identifiers.

## Strategy patterns

### Breakthrough engineering
`RE-FRAME → DECOMPOSE → DESCEND → SUBSTITUTE → INSTRUMENT`

### Assumption testing
`ASSERT → PREDICT → MEASURE → FALSIFY → REVISE`

### Constraint relocation
`IDENTIFY → CLASSIFY → RELOCATE → REDESIGN → VALIDATE`

### Knowledge transfer
`OBSERVE → ABSTRACT → GENERALIZE → TRANSFER → TEST`

## Adaptive selection

1. Classify the task by uncertainty, impact, novelty, reversibility, and evidence availability.
2. Select the smallest profile that addresses the task's dominant uncertainty.
3. Add adversarial/falsification work when impact or irreversibility is high.
4. Add systems/decomposition work when multiple owners or layers interact.
5. Add first-principles/instrumentation work when resource costs are hidden or disputed.
6. Record the selected profile, rationale, expected evidence, and fallback.
7. Reassess when evidence contradicts the initial model.

Selection is a recommendation surface. Existing Brain Strategy, QUE admission, manager policy, provider routing, dispatch, quota, and promotion authorities retain their contracts.

## Evidence discipline

- Separate observed facts, source-derived claims, hypotheses, and recommendations.
- Record uncertainty and missing evidence explicitly.
- Preserve dissenting results and failed approaches.
- Compare strategies on matched tasks and environments.
- Keep provider/model, manager, toolset, route, and environment effects separable.
- Use concise decision summaries, measurements, artifacts, and provenance as tournament evidence; keep hidden reasoning traces private.
- Promote a strategy only through the existing preregistered DoE/MVT/ATES process and explicit owner decision.

## Brain, SIE, CEEL, and adaptive wait boundaries

Treat Brain as the reasoning-stage host and use its existing Strategy-stage contract. Treat SIE and CEEL as separately owned CNS capabilities: connect through their documented observation/discovery interfaces after verifying their owner contracts. This skill grants neither subsystem new authority.

Adaptive wait/loopy controls scheduling and observation cadence; reasoning profiles remain separate. A strategy may request a bounded wait/recheck cadence through its existing interface. Queue admission, priority, quota, dispatch, and provider routing remain with their existing authorities.

## Required output

For a nontrivial task, produce:
1. Problem frame.
2. Selected operator/profile IDs and rationale.
3. Key assumptions and falsification tests.
4. Evidence required and resource/coordination costs.
5. Decision, confidence, and unresolved owner dependencies.
6. Reusable lesson, if supported by results.
