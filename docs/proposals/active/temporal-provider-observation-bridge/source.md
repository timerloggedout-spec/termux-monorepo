# Source — temporal-provider-observation-bridge

## Operator authorization

2026-12-04: the repository operator directed continued implementation, with a commit and push at every step.

## Governing task

- [Issue #5632 — QUE: Temporal operationalization](https://github.com/timerloggedout-spec/termux-monorepo/issues/5632)
- Scope: connect fleet producers, Temporal workers/workflows, scheduled lanes, and throughput receipts through an evidence-backed execution path.

## Existing repository contracts

- `docs/ops/UNIFIED-PROVIDER-OBSERVABILITY-INDEX.md` — provider discovery, eligibility, quota, health, invocation, admission, and sanitized provider-observation contract.
- `ops/telemetry/integration-observability-index.json` — machine-readable provider/orchestration/evaluation inventory and `provider-observation/v1` correlation fields.
- `docs/ops/AGENT-THROUGHPUT-METRICS.md` — WTCV, ATES, RPI, parallel yield, quality separation, and null semantics.
- `docs/ops/ATES-ORCHESTRATOR-DOE-MVT.md` — fixed-contract DoE/MVT design and canonical experiment row identity.
- `docs/ops/TEMPORAL-DELPHI-CYCLE.md` — existing Temporal workflow/Activity implementation and engagement receipts.
- `docs/ops/TEMPORAL-MCP.md` — official read-only inspection boundary.
- `docs/proposals/active/temporal-durable-execution-contract-first/ITEMS.md` — schema-first contract generation item; proposal remains in review.

## Scope boundary

The provider catalogue owns discovery and admission. Temporal owns durable workflow execution. DoE owns treatment assignment and experiment identity. ATES/WTCV owns measurement reduction. Provenance/Witness owns attestation. The bridge carries authoritative identifiers and sanitized observations between these existing authorities.

Runtime producer activation, credentials, provider inference admission, quota/spend changes, schedule migration, and host lifecycle changes require their existing owner gates and execution receipts.
