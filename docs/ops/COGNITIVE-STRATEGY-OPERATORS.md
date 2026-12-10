# Cognitive Strategy Operators

**Status:** proposed companion to TSO-001; strategy guidance only.
**Date:** 2026-12-03
**Related work:** TSO-001; FLY-021.

## Scope

This document defines eight reusable cognitive operators for engineering problem solving. They complement the ten-style working taxonomy in [Thinking-Style Orchestration](THINKING-STYLE-ORCHESTRATION.md). Operators describe concrete reasoning actions; styles describe broader reasoning approaches; profiles compose styles and operators; agents/providers execute; managers coordinate.

## Operator registry

| ID | Name | Operation | Required artifact |
|---|---|---|---|
| THINK-01 | Reframe | Recast the problem with explicit constraints and success conditions | Problem frame |
| THINK-02 | Decompose | Partition responsibilities, costs, and dependencies | Component/cost map |
| THINK-03 | Descend | Find the abstraction layer that owns the constraint | Layer/ownership trace |
| THINK-04 | Substitute | Replace an expensive representation while preserving semantics | Candidate and semantic delta |
| THINK-05 | Relocate | Move a constraint to a better-controlled layer | Constraint migration map |
| THINK-06 | Instrument | Measure hidden resource and coordination costs | Measurement plan/results |
| THINK-07 | Falsify | Define evidence that would disprove the current model | Falsification test |
| THINK-08 | Generalize | Extract a transferable principle with explicit boundaries | Principle/applicability statement |

## Reusable compositions

| Pattern | Composition | Use |
|---|---|---|
| Breakthrough engineering | REFRAME → DECOMPOSE → DESCEND → SUBSTITUTE → INSTRUMENT | Suspected abstraction-layer mismatch |
| Assumption testing | ASSERT → PREDICT → MEASURE → FALSIFY → REVISE | Weak or disputed assumptions |
| Constraint relocation | IDENTIFY → CLASSIFY → RELOCATE → REDESIGN → VALIDATE | Resource or interface bottlenecks |
| Knowledge transfer | OBSERVE → ABSTRACT → GENERALIZE → TRANSFER → TEST | Reuse across subsystems |

## Adaptive selection inputs

Select profiles using task uncertainty, impact, novelty, reversibility, evidence availability, and cross-system coupling. Choose the smallest adequate profile; increase adversarial and systems analysis as impact and coupling rise. Record rationale, expected evidence, and fallback.

## Separation of concerns

- Brain owns reasoning stages and typed strategy-stage decisions.
- SIE and CEEL retain their separately documented CNS ownership and interfaces.
- The requested `S.I.E. → CEEL → CNS → brain.*` sequence is an integration hierarchy, not evidence of an end-to-end runtime route; see [adaptive validated-coverage design](ADAPTIVE-VALIDATED-COVERAGE-DESIGN.md).
- QUE/QDesk retains admission and lifecycle.
- DoE owns experimental design and analysis.
- MVT owns treatment assignment and canonical EXPERIMENT records.
- ATES remains the execution harness.
- Existing manager, routing, quota, dispatch, memory, and promotion authorities remain unchanged.
- Adaptive wait/loopy controls bounded wait/recheck cadence; reasoning profiles and admission/priority authorities remain separate.

## Evaluation boundary

Adaptive coverage can prioritize unresolved cases during exploration. A fixed full-cohort regression audit and the existing DoE/MVT/ATES and owner gates remain mandatory before a consequential integration or promotion.

## Evaluation

Evaluate cognitive strategy separately across diversity, depth, accuracy, adaptability, calibration, cost, reproducibility, and downstream task quality. Use matched tasks, preregistered outcomes, complete receipts, blind review where applicable, uncertainty intervals, preserved dissent, and explicit owner promotion under the existing TSO tournament contract.

## Source qualification

The Better Stack video transcript supplied in the project conversation motivates abstraction-layer reasoning, representation substitution, hidden-cost measurement, and experimental falsification. This eight-operator registry is a proposed engineering abstraction derived from that lesson.
