# Adaptive Validated Coverage — Paper-to-Code Design

**Status:** bounded data-only adaptation; exploration scoring only; promotion authority stays with existing gates
**Owner/lane:** S.I.E. / CEEL evaluation; existing DoE, MVT, ATES and evidence owners
**Canonical for:** the repository adaptation of adaptive validated-coverage search described in the linked paper

## Decision

Transfer the paper's *adaptive validated-coverage* method into the evolutionary-replay lane as a pure scorer over evidence produced elsewhere. Keep S.I.E. → CEEL → CNS → `brain.*` as the requested integration hierarchy, while treating each edge as a contract/design path until its owner-controlled runtime adapter is implemented and verified. This change provides the scorer, tests, design and navigation; runtime orchestration and Brain specialist-host wiring remain separate owner-controlled implementation work.

CEEL remains a DoE-family member and Integration Intelligence consumer. It reuses the existing proposal, experiment, execution and evidence authorities while retaining its discovery-and-evaluation role within Integration Intelligence. `brain.*` remains a typed reasoning kernel; execution, memory, scheduling, policy ownership and promotion stay with their existing authorities. CNS interfaces and the production Brain specialist-host route retain separate owners; full wiring awaits verified implementations.

## What transfers from the paper

A candidate is evaluated against a fixed cohort and a fixed, versioned task-specific validator. Each case is classified exactly once and carries an evidence reference. Only a `validated` result retires that case from the *exploratory* frontier; failed, skipped, unavailable and censored cases remain unresolved. Candidate evaluation failures fail closed and cannot produce partial coverage.

Let `C` be the original cohort, `Vₖ` the set of cases with retained validation receipts before iteration `k`, and `Fₖ = C \ Vₖ` the current frontier. A completed adaptive evaluation must classify every member of `Fₖ` exactly once. After the evaluation, `Vₖ₊₁` adds only newly validated receipts. Cumulative coverage always uses the original denominator:

- `coverageₖ₊₁ = |Vₖ₊₁| / |C|`
- `adaptive_scoreₖ₊₁ = coverageₖ₊₁` when the candidate adds at least one validated case; otherwise `0`

The reported score and cumulative coverage are separate fields. A candidate with zero newly validated cases receives a zero adaptive score while historical coverage stays intact.

Adaptive exclusion can hide regressions. Therefore, every candidate considered for a consequential integration or promotion must also receive a separate full-cohort audit under the same validator and cohort identity. The audit re-evaluates every case, reports coverage, and identifies every previously validated case whose audit result falls below pass. The audit supplies evidence; existing DoE/CI/review/owner gates retain acceptance and promotion authority.

Changing the cohort, validator identity or validator version starts a fresh state. Merge receipts only within matching test contracts.

## Placement and ownership

| Layer | Role in this adaptation | Authority retained |
|---|---|---|
| S.I.E. / QUE lifecycle | Owns improvement objective, candidate lifecycle and the bounded handoff into CEEL. | Existing admission, review and promotion lifecycle. |
| CEEL | Discovers capability or workflow candidates and frames comparative experiments. | DoE-family discovery function; shared registry, scheduler and control-plane authorities remain canonical. |
| CNS | Preserves its separately documented composition and integration interfaces. | Existing owner contracts; this design records zero CNS API additions. |
| `brain.*` | Offers typed reasoning/strategy contracts where an approved integration calls for them. | Brain stage, extension and host boundaries; execution and promotion authority stay with existing owners. |
| DoE / MVT / ATES | Design treatments, execute attributable evaluations, and retain/analyze experiment evidence through their existing lanes. | Canonical experiment and execution evidence. |
| `adaptive_frontier.py` | Computes frontier, cumulative coverage and audit metrics from supplied outcomes. | The module computes from supplied outcomes; provider, execution, persistence, scheduling and candidate-selection responsibilities stay external. |
| Existing review and owner gates | Assess complete evidence, regressions, risk and requested outcome. | Final hold/accept/promote decision. |

The module's state object is in-memory, immutable and non-authoritative. Persist run receipts and metrics through existing evidence owners; route this helper's state through canonical evidence, preserving one ledger of record.

## Implementation contract

`AdaptiveCoverageState` binds `cohort_id`, ordered case IDs, `validator_id`, `validator_version` and case-level validation receipts. `evaluate()` accepts a candidate/run identity plus one `CaseOutcome` for each current frontier case. Every case outcome requires an evidence reference. The helper returns a new immutable state and an `AdaptiveEvaluation` while preserving the input state. A failed run produces an evaluation-level failure record, zero case-level claims and an unchanged coverage state.

`audit_full_cohort()` accepts one result for every original case and returns a `StaticCoverageAudit` with the full denominator, newly validated cases and regression IDs. It preserves adaptive state and promotion authority. Execution failure yields an inconclusive audit: report coverage and regression status as unknown, publish zero case-level claims, and reject partial results.

The helper checks structural completeness and identity consistency; the configured external validator and existing reviewer establish evidence-URI truth and required outcome proof. Callers retain the referenced artifacts, code SHA, candidate identity and run identity through the canonical evidence path.

## Paper results and transfer boundary

The paper, [“Evolving transition-state search with agentic large language models”](https://doi.org/10.1038/s41524-026-02301-9), reports strict two-endpoint validation on 5,322/10,073 cases (52.83%) for the Sella baseline and 8,147/10,073 (80.88%) after adaptive evolution. Its separate Hessian-only first-order-saddle result is 10,072/10,073 (99.99%); this looser metric differs from endpoint-validated success. These are source-reported chemistry results, separate from repository results and local benchmark expectations.

The transferred idea is unresolved-case prioritization under an invariant validator; the paper's chemistry stack, model, force-field, search operators and numerical outcomes remain outside this transfer. The paper's adaptive mode complements a static/full-cohort regression pass; the repository adaptation makes that safeguard explicit.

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
