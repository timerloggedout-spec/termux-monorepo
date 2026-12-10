# Evolutionary replay and adaptive coverage → corpus projection

The agent-evolution lane has two read-only paths into the canonical DOE/MVT experiment contract:

```text
DiscoveryHistory → ReplaySimulator → to_experiment_record() ──────────┐
Fixed case cohort → AdaptiveCoverageState → to_adaptive_coverage_record() ├→ EXPERIMENT.schema.json
```

## Adaptive coverage contract

`AdaptiveCoverageState` holds the immutable original cohort and the IDs already validated as solved. A candidate is evaluated only on the remaining frontier. Completed runs classify every frontier case as `success`, `failure`, `skipped`, `unavailable`, or `censored`; only externally validated successes leave the frontier. A failed candidate evaluation classifies the active batch as failed, consistent with the paper's scoring rule.

Adaptive score is cumulative validated coverage divided by the original cohort size. A candidate that solves no new case receives score `0`; its no-progress or evaluation-failed outcome remains separately visible. `static_coverage_score()` provides the full-cohort success fraction for a static control arm. The helper does not choose a metric after results are seen, execute candidate code, or decide promotion.

The projection records the candidate/policy ID, original cohort size, prior and new solved counts, current-frontier size, per-status counts, execution status, cohort, provider/model when present, SHA anchors, and evidence links. Raw experiment observations remain available to downstream ATES/WTCV/TCV/Action Effectiveness reducers.

## Boundary

Both adapters are projection only:
- no provider calls, generated-code execution, or repository mutation;
- no Action→Effect causality inference;
- immutable baseline/candidate SHA anchors and explicit treatment arm;
- replay and adaptive coverage scores remain experiment observations, not correctness or intelligence rankings;
- online correctness, integration, and promotion remain behind existing gates.

The adaptive scorer accepts outcomes from a fixed external validator; scientific validators and resource budgets remain domain-specific. The cited study reports its code/data via Zenodo, but its short link did not resolve in this environment; this repository records the DOI and the separately named OpenEvolve framework without claiming reproduction of the study.
