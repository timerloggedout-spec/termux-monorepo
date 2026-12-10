# Adaptive Validated Coverage — Paper-to-Code Design

**Status:** bounded data-only adaptation; no runtime orchestrator or promotion authority
**Owner/lane:** S.I.E. / CEEL evaluation; existing DoE, MVT, ATES and evidence owners
**Canonical for:** the repository adaptation of adaptive validated-coverage search described in the linked paper

## Decision

Transfer the paper's *adaptive validated-coverage* method into the evolutionary-replay lane as a pure scorer over evidence produced elsewhere. Keep S.I.E. → CEEL → CNS → `brain.*` as the requested integration hierarchy, while treating each edge as a contract/design path until its owner-controlled runtime adapter is implemented and verified. This change provides the scorer, tests, design and navigation; it does not wire a service or Brain specialist host.

CEEL remains a DoE-family member and Integration Intelligence consumer. It reuses the existing proposal, experiment, execution and evidence authorities; it does not become a control plane. `brain.*` remains a typed reasoning kernel, not a tool executor, memory store, scheduler, policy owner or promoter. CNS interfaces and the production Brain specialist-host route remain separately owned; this design does not claim either is fully wired.

## What transfers from the paper

A candidate is evaluated against a fixed cohort and a fixed, versioned task-specific validator. Each case is classified exactly once and carries an evidence reference. Only a `validated` result retires that case from the *exploratory* frontier; failed, skipped, unavailable and censored cases remain unresolved. Candidate evaluation failures fail closed and cannot produce partial coverage.

Let `C` be the original cohort, `Vₖ` the set of cases with retained validation receipts before iteration `k`, and `Fₖ = C \ Vₖ` the current frontier. A completed adaptive evaluation must classify every member of `Fₖ` exactly once. After the evaluation, `Vₖ₊₁` adds only newly validated receipts. Cumulative coverage always uses the original denominator:

- `coverageₖ₊₁ = |Vₖ₊₁| / |C|`
- `adaptive_scoreₖ₊₁ = coverageₖ₊₁` when the candidate adds at least one validated case; otherwise `0`

The reported score and cumulative coverage are separate fields. This prevents a no-progress candidate's score of zero from being mistaken for zero historical coverage.

Adaptive exclusion can hide regressions. Therefore, every candidate considered for a consequential integration or promotion must also receive a separate full-cohort audit under the same validator and cohort identity. The audit re-evaluates every case, reports coverage, and flags any previously validated case that no longer passes. The audit is evidence only: existing DoE/CI/review/owner gates retain acceptance and promotion authority.

Changing the cohort, validator identity or validator version starts a fresh state. Receipts from different test contracts are never merged.

## Placement and ownership

| Layer | Role in this adaptation | Authority retained |
|---|---|---|
| S.I.E. / QUE lifecycle | Owns improvement objective, candidate lifecycle and the bounded handoff into CEEL. | Existing admission, review and promotion lifecycle. |
| CEEL | Discovers capability or workflow candidates and frames comparative experiments. | DoE-family discovery function; no parallel registry, scheduler or control plane. |
| CNS | Preserves its separately documented composition and integration interfaces. | Its existing owner contracts; this design adds no CNS API. |
| `brain.*` | Offers typed reasoning/strategy contracts where an approved integration calls for them. | Brain stage, extension and host boundaries; no execution or promotion authority. |
| DoE / MVT / ATES | Design treatments, execute attributable evaluations, and retain/analyze experiment evidence through their existing lanes. | Canonical experiment and execution evidence. |
| `adaptive_frontier.py` | Computes frontier, cumulative coverage and audit metrics from supplied outcomes. | No network, provider calls, code execution, persistence, task scheduling or candidate selection. |
| Existing review and owner gates | Assess complete evidence, regressions, risk and requested outcome. | Final hold/accept/promote decision. |

The module's state object is in-memory, immutable and non-authoritative. Persist run receipts and metrics only through existing evidence owners; do not turn this helper into a second ledger.

## Implementation contract

`AdaptiveCoverageState` binds `cohort_id`, ordered case IDs, `validator_id`, `validator_version` and case-level validation receipts. `evaluate()` accepts a candidate/run identity plus one `CaseOutcome` for each current frontier case. Every case outcome requires an evidence reference. The helper returns a new immutable state and an `AdaptiveEvaluation`; it never mutates the input state. A failed run produces an evaluation-level failure record, no case-level claims and no coverage-state change.

`audit_full_cohort()` accepts one result for every original case and returns a `StaticCoverageAudit` with the full denominator, newly validated cases and regression IDs. It does not update adaptive state or authorize promotion. If execution fails, the audit is inconclusive: coverage and regression status remain unknown, no case-level claims are fabricated, and partial results are rejected.

The helper checks structural completeness and identity consistency, not the truth or contents of an evidence URI. The configured external validator and existing reviewer must establish that a receipt actually proves the required outcome. Callers must retain the referenced artifacts, code SHA, candidate identity and run identity through the canonical evidence path.

## Paper results and transfer boundary

The paper, [“Evolving transition-state search with agentic large language models”](https://doi.org/10.1038/s41524-026-02301-9), reports strict two-endpoint validation on 5,322/10,073 cases (52.83%) for the Sella baseline and 8,147/10,073 (80.88%) after adaptive evolution. Its separate Hessian-only first-order-saddle result is 10,072/10,073 (99.99%); that looser metric is not endpoint-validated success. These are source-reported chemistry results, not repository results or an expected local benchmark.

The transferred idea is unresolved-case prioritization under an invariant validator, not the paper's chemistry stack, model, force-field, search operators, or numerical outcomes. The paper's adaptive mode does not replace a static/full-cohort regression pass; the repository adaptation makes that safeguard explicit.

## Evidence and navigation

- Published article: https://www.nature.com/articles/s41524-026-02301-9
- Published PDF: https://www.nature.com/articles/s41524-026-02301-9.pdf
- Citation record: [`refTemplates/17_Papers/citations/evolving-transition-state-search-agentic-llm.json`](../../refTemplates/17_Papers/citations/evolving-transition-state-search-agentic-llm.json)
- Editable flow: [`adaptive-validated-coverage.mmd`](diagrams/adaptive-validated-coverage.mmd)
- Implementation: [`scripts/agent_evolution/adaptive_frontier.py`](../../scripts/agent_evolution/adaptive_frontier.py)
- Focused tests: [`tests/agent_evolution/test_adaptive_frontier.py`](../../tests/agent_evolution/test_adaptive_frontier.py)
- Existing replay context: [`EVOLUTIONARY-REPLAY.md`](EVOLUTIONARY-REPLAY.md)
- Paper-to-agent process: [`PAPER2AGENT.md`](PAPER2AGENT.md)

Validate with `python3 -m unittest tests.agent_evolution.test_adaptive_frontier -v`; run the repository gate and Termux smoke before delivery.
