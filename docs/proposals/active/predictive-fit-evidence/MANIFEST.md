---
id: predictive-fit-evidence
title: "Predictive Fit Evidence — model-fit measurements and controlled DoE/MVT integration"
author: ChatGPT
posted_at: 2026-11-30
source: "Operator directive: research OpenAI predictive-fit measurements; avoid Perplexity service naming collision; design a compared DoE/MVT and MoneyBall/3L0 evidence layer."
status: accepted
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
related_prs: []
related_branches:
  - feat/predictive-fit-evidence-20261130
related_proposals:
  - continuous-capability-evolution-lab
  - provider-family-doe-observatory
  - model-selection-market
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — predictive-fit-evidence

## Summary

Add a privacy-safe Model Fit evidence family under the existing DoE/MVT/ATES and MoneyBall/3L0 architecture. The human-facing name is Predictive Fit Evidence (PFE); the machine event family is `model_fit`; the contract is `3l0.model_fit.v1`.

PFE measures held-out next-token predictive fit and separately records generation-level likelihood and outcome calibration. A pre-registered factorial campaign tests whether the measurements add decision value across configured model instances, prompts, and manager policies.

## Operator authorization

Operator directive received 2026-11-30: "Do it All". Scope covers the design, implementation plan, strict evidence contract, pure metric reducers, DoE/MVT campaign registration, read-only 3L0 diagnostic view, and deterministic validation. Live paid inference, credential changes, production routing-weight changes, and production promotion remain outside this authorization.

## Scope boundaries

- Reuse the existing DoE family, MVT experiment record, ATES execution harness, configured-instance identity, and evidence/provenance contracts.
- Keep `docs/ops/corpus/EXPERIMENT.schema.json` unchanged; link PFE evidence by stable ID.
- Keep `3l0.moneyball.v1` and `moneyball-plane/v2` unchanged in the first release.
- Keep MoneyBall and 3L0 separate functional planes and records.
- Record predictive fit as a measured model attribute; assign randomized treatments to model, prompt, and manager factors, and verify correctness independently.
- Keep the first 3L0 diagnostic projection read-only; preserve existing score records, MoneyBall weights, and routing behavior.
- Preserve corpus/tokenizer/protocol comparability, uncertainty, nulls, and unavailable/censored states.
- Keep raw prompts, completions, corpus text, token strings, tool payloads, credentials, and private traces outside telemetry.
- Use the repository dual gates and same-SHA validation before promotion.

## Checklist

- [x] Existing DoE/MVT/ATES/MoneyBall/3L0 contracts inspected
- [x] Naming collision resolved
- [x] Design and measurement equations documented
- [x] Wolfram symbolic checks performed for core identities
- [x] Implementation plan prepared
- [x] PFE schema and reducers implemented (CI validation pending)
- [x] DoE/MVT factorial design, seeded block assignment, and contract tests implemented (treatment-level pins and CI validation pending)
- [x] Read-only 3L0 diagnostic view implemented (CI validation pending)
- [ ] Same-SHA CI, repo-gate, Siglary validator, and Termux smoke pass
- [ ] Independent review recorded
- [ ] Live cohort and outcome evidence recorded
- [ ] Any score/weight change separately authorized and empirically validated

## Links

- Design: `docs/superpowers/specs/2026-11-30-predictive-fit-evidence-design.md`
- Campaign: `experiments/doe/model-fit-x-manager/DESIGN.json`
- Execution ledger: `EXECUTION-LEDGER.md`
- Plan: `docs/superpowers/plans/2026-11-30-predictive-fit-evidence.md`
- Items: `ITEMS.md`
