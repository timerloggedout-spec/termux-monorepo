# Provider Catalogue Gaps — Agentic Gantt Items

**State:** Posted proposal plan on `cue/provider-catalogue-agentic-gantt-20261209`; human review requested. This plan defines dependency ordering; calendar dates and durations await owner input. Existing Project #1 metadata remains attached to the source plan; Project issues and statuses remain unchanged. Provider APIs, inference, and live DoE remain uncalled.

## Ordered items

| Order | ID | Item | Depends on | Delivery gate |
|---:|---|---|---|---|
| 1 | `PCG-000` | Adaptive endpoint harness and live-run safety gate | — | Offline tests prove dynamic endpoint/model resolution and fail-closed dispatch; network, credential, and inference side-effect counters stay at zero. |
| 2 | `PCG-010` | Vultr catalogue freshness | `PCG-000` | Source-by-source provenance/freshness assessment and bounded refresh/reconciliation contract; provider activation stays out of scope. |
| 3 | `PCG-020` | Provider-catalogue fold-in parity | `PCG-000`, `PCG-010` | Offline parity matrix covers source-scoped identity, aliases, duplicates, evidence/provenance, and changing populations. |
| 4 | `PCG-030` | Account-specific quota, limits, RPD, and model evidence | `PCG-000`, `PCG-010` | Exact provider×model×account evidence contract distinguishes public limits from current account entitlement and remaining quota. |
| 5 | `PCG-040` | Dynamic DoE pool participation validation | `PCG-000`, `PCG-010`, `PCG-020`, `PCG-030` | Offline source-pool reconciliation and dry-run checks pass; counts remain source-derived and dynamic. |
| 6 | `PCG-050` | Conditional DoE live firing | `PCG-000`, `PCG-010`, `PCG-020`, `PCG-030`, `PCG-040` | Owner-approved run follows admitted harness and fresh exact account proof of `$0` entitlement **and** positive remaining quota immediately before dispatch. |
| 7 | `PCG-060` | Dynamic allocation and comparative routing adaptation | `PCG-000`, `PCG-020`, `PCG-030`, `PCG-040`, `PCG-050` | Compare routing implementations against current eligibility snapshots; derive allocations from the current eligible provider/model set and evidence; keep incumbent authoritative through separate review. |

## Acceptance criteria and safety gates

### `PCG-000` — Adaptive endpoint harness and live-run safety gate

- Resolve endpoint and model at runtime from reviewed endpoint, extension, protocol, and catalogue sources; record selection provenance with dynamic routing.
- Bind each gate record to exact provider, model, account, evidence source, observation time/freshness, entitlement/cost, quota remaining, and verdict. Classify missing, stale, ambiguous, mismatched, or contradictory evidence as `HOLD`; fail closed.
- Add offline fixture/mock coverage for catalogue variants, endpoint adaptation, model selection, malformed/stale evidence, unknown identity, zero/positive quota, nonzero/unknown cost, retry behavior, and denied dispatch.
- Document a safe offline test command; disable provider-credential reads, network access, and inference invocation in test mode; assert zero side effects.
- Admit live dispatch only after current exact provider×model×account evidence proves `$0` entitlement and remaining quota greater than zero immediately before endpoint invocation.

### `PCG-010` — Vultr catalogue freshness

- Separate checked-in snapshots, historical observations, and current live evidence by source, timestamp, and provenance.
- Define freshness/cache invalidation/reconciliation requirements using local fixtures by default; capture raw payloads under a separately approved source contract.
- Keep catalogue presence distinct from pricing, access, entitlement, quota, readiness, health, and inference outcome; provider activation stays outside this item.

### `PCG-020` — Provider-catalogue fold-in parity

- Build a source-by-source parity matrix by stable source-scoped identity and provider/model pair, including alias and duplicate handling.
- Verify preservation of evidence class, provenance, freshness, modality/capability, and unavailable/unsupported/failed/untested states.
- Report additions/removals, source coverage, overlaps, and distinct denominators from current manifests; derive every population count dynamically from current sources.
- Use deterministic offline artifacts or fixtures; preserve runtime-routing state.

### `PCG-030` — Account-specific quota, limits, RPD, and model evidence

- Define fields for exact provider, model, account, evidence source, timestamp/freshness, units/reset semantics, `$0` entitlement, remaining quota, request/token limits, RPD, and supported models.
- Represent unknown, absent, stale, public-only, and account-specific evidence as distinct states. Use public limits and catalogue presence as context; establish account access and remaining quota from exact account evidence.
- Add offline validation for stale/missing evidence and identity mismatch; exclude generic counters as quota evidence and provider probing from this phase.

### `PCG-040` — Dynamic DoE pool participation validation

- Identify authoritative pool sources, identity keys, inclusion/exclusion rules, and reconciliation treatment for discovered, eligible, unavailable, duplicated, and stale entries.
- Add offline dry-run checks for membership drift and missing evidence; record counts from current source manifests and explain changes.
- Preserve provider/model/account identity, provenance, execution state, and quota/resource observations separately. Record skipped and unavailable candidates explicitly.
- **Count rule:** `89` is an owner-reported observation. Derive counts from the current source and record provenance/time; treat the population as dynamic.

### `PCG-050` — Conditional DoE live firing

- Map prepare/assignment, exact pre-dispatch gate, dispatch path, and immutable run receipt; distinguish a plan from an actual provider invocation.
- Require a fresh preflight receipt for the exact provider×model×account that independently establishes `$0` entitlement and positive remaining quota, plus harness `ADMITTED` evidence for the intended authority and owner approval.
- Route missing, stale, ambiguous, unknown, or mismatched proof to `HOLD`; enforce fail-closed dispatch, disable automatic retries, and exclude catalogue visibility, key presence, historical runs, free-tier claims, and local counters as proof.
- Preserve design/revision, assignment, task/run identity, gate evidence references, dispatch status, and outcome. Score blocked or skipped attempts separately from model responses.
- **Current state:** Reviewed local evidence records `EXACT_ACCOUNT_PROOF=UNESTABLISHED` for `$0` entitlement plus positive remaining quota and `HARNESS_ADMISSION=UNLOCATED`. Set `LIVE_DISPATCH=HOLD` and `LIVE_RUNS_PERFORMED=0`; execute prerequisite phases first. Keep this phase human-only. Cite a fresh run-specific preflight receipt and admitted-harness record in owner-approval evidence. Enforce the provider gate immediately before dispatch.

### `PCG-060` — Dynamic allocation and comparative routing adaptation

- Derive eligible provider/model candidates dynamically for each task from task requirements and current capability, account access, remaining quota, and availability evidence; record candidate identity, eligibility reason, provenance, and freshness.
- Preserve `89` as a descriptive population observation; recalculate the eligible-set size and allocation denominator from current evidence for each evaluation.
- Compare incumbent and candidate routing implementations on matched workloads and the same timestamped eligibility snapshot; record task outcomes, candidate coverage, reliability, latency, cost, and quota use across implementation versions.
- Adapt versioned allocation weights across the current eligible provider/model set from replicated comparison evidence; normalize weights over current eligible candidates and enforce task, capability, account-quota, capacity, and policy constraints.
- Record proposed and active allocations separately with source evidence, eligibility snapshot, implementation version, rationale, weights, fallback, and observed outcomes. Keep the incumbent authoritative until separate review and promotion gates pass.

## Evidence references

The draft-time evidence checkout is the separate [`feat/catalogue-competition-master-20261122` source snapshot at `9e99b6684a66d0ea43c8da5dadb8180c16018414`](https://github.com/timerloggedout-spec/termux-monorepo/tree/9e99b6684a66d0ea43c8da5dadb8180c16018414). The paths below refer to that immutable snapshot; revalidate them against `origin/master` and recheck all account-specific evidence before implementation or dispatch.

- Catalogue competition design: `docs/superpowers/specs/2026-11-22-provider-catalog-competition-design.md`.
- Catalogue population contract and adapters: `docs/ops/PROVIDER-CATALOG-POPULATION.md`, `scripts/provider_catalog_population.py`, `scripts/provider_model_catalog.py`, `scripts/provider_model_catalog_vultr_inspired.py`.
- Vultr freshness references: `docs/ops/VULTR-INFERENCE-CATALOG-REFERENCE-RECON.md`, `ops/quota/vultr-usage.json`, `ops/quota/allocation-verification.json`.
- Account quota coverage/runtime gate: `apps/tribute-dashboard/data/provider-quota-coverage.json`, `scripts/provider_quota_coverage.py`, `scripts/ops/provider_pool_runtime_gate.py`, `docs/ops/QUOTA-REGISTRY.md`.
- DoE execution and admission: `docs/proposals/active/doe-live-method-competition/PROPOSAL.md`, `experiments/doe/live-3-phrases-deepseek/DESIGN.json`, `scripts/doe/live3_dispatcher.py`, `docs/security/AGENT-HARNESS-ADMISSION.md`.
- Agentic phase conventions on this proposal branch: `docs/agentic/README.md`, `docs/agentic/dependency-phases.schema.json`, and `docs/agentic/dependency-phases.example.yaml`.

## Ordering note

The harness comes first. Catalogue freshness, fold-in parity, and account-bound evidence then establish the source and evidence foundations. Dynamic DoE membership validation follows those checks. Actual firing remains a separate conditional phase with an immediate fail-closed preflight; comparative routing adaptation follows analyzed results. Derive endpoint/provider counts from current evidence.
