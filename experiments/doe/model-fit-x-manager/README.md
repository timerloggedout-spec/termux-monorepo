# model-fit-x-manager-v1

**State:** DESIGN_ONLY · design frame pre-registered 2026-11-30 · treatment-level pins pending  
**Design:** blocked 2×2×2 full factorial  
**Factors:** model route × prompt policy × manager policy  
**Measurement:** held-out Model Fit evidence as an observational covariate  
**Records:** `records/` using the canonical DOE/MVT EXPERIMENT schema

## Design

Each task block receives all eight factorial arms once. A seeded permutation randomizes arm order without replacement within each block. Each dispatched task-arm execution emits one EXPERIMENT record. The corresponding PFE observation uses `3l0.model_fit.v1` and links by stable evidence ID.

Provider and model@version remain separate identity fields. The first slice prefers two eligible models under one provider. Cross-provider levels are reported as provider-model package effects.

## Pilot and power

The feasibility pilot plans 12 independent task blocks × 8 arms = 96 run records. Pilot results establish instrumentation quality, evaluator agreement, and paired-discordance variance. The pilot supports descriptive analysis.

The confirmatory primary effect is an absolute paired task-success-rate difference with a 5 percentage-point minimum practically important effect, alpha 0.05, and 80% target power. Seven confirmatory contrasts receive conservative Bonferroni sample-size planning and Holm analysis correction. Estimate paired discordance from the pilot, calculate the confirmatory block count, and lock it before assignment.

## Admission gate

Pin the task suite, target SHAs, configured instances, model-fit corpus, tokenizer/scoring protocols, evaluator, reviewer blinding, randomization seeds, and analysis code. Verify the seven ATES MVT invariants and provider admission/capacity evidence before dispatch.

## Outcome hierarchy

Record execution status → task outcome → correctness → integration → regression → resource cost. Keep capacity, latency, confidence calibration, and predictive fit as separate response/evidence dimensions.

## Promotion

The incumbent remains the default until an arm passes the pre-registered effect, uncertainty, invariant, resource, independent-validation, and repository-gate conditions. 3L0 receives a read-only PFE diagnostic view during the initial study; MoneyBall continues to consume 3L0 score artifacts through its existing in-repo seam.
