# Ledger and Provenance Manifest — Provider Fleet, MoneyBall, Wagertome, and Quota

## Purpose and boundary

This is a human-readable crosswalk of the records that already exist in this repository. It is **not** a new ledger, schema, database, execution plane, or authority. The ecosystem has multiple independent records with different owners, grains, units, and retention rules; **there is no implemented unified ledger**. A dashboard, projection, count, or matching label does not merge those records.

The operating rule is: identify the source record first; keep its own key, schema, time, evidence class, and unit; then treat every feed or score derived from it as a projection. Cross-plane joins require explicit, source-backed keys and must preserve unknowns. This map complements the [MoneyBall charter](MONEYBALL-PLANE.md), [MoneyBall v2 comparison](MONEYBALL-V2-COMPARISON.md), [3L0 charter](3L0-PLANE.md), [agentic-gambling lane charter](AGENTIC-GAMBLING-LANE.md), [quota registry contract](QUOTA-REGISTRY.md), [quota usage contract](QUOTA-USAGE-RECORDS.md), and [provider research compounding record](PROVIDER-RESEARCH-COMPOUNDING.md).

## Fast map

| Concern | Record of record / source | Derived surface | Must not be confused with |
|---|---|---|---|
| MoneyBall scoring | `ops/moneyball/plane.json`, pass-specific score records, and the `moneyball-plane/v2` score contract | MoneyBall scorecards and feed projections | Wallet balances, wager positions, quota remaining, or 3L0 records |
| 3L0 routed-dispatch evidence | Append-only `ops/3l0/intake.jsonl` plus the existing routed-dispatch stamps/records | `3l0-feed.json`, Elo/role and other derived views | A wallet/settlement ledger or provider entitlement |
| Paper/site wallet events | Append-only `ops/agentic-gambling/site/wallet-ledger.jsonl` | Folded balances and wallet/pool views | Real money, provider quota, a market CSV ledger, or the challenge wagerbook |
| Challenge wagering book | `ops/agentic-gambling/book/challenges-book.json`, `book-feed.json`, and append-only `book/ledger.jsonl`, each with a distinct role | `ops/moneyball/wagering-book.json` and its dashboard mirror | The site wallet ledger, a MoneyBall score, or a live/external betting venue |
| Quota entitlements and policy | `ops/quota/registry.json` and `ops/quota/allocations.json` | Coverage and planning views | Live account balances or atomic runtime reservations |
| Quota observations and consumption | Explicitly scoped probe/read/usage records and source-attributed snapshots | `ops/quota/usage-series.json`, `swarm-feed.json`, and dashboard feeds | Static registry limits, activity-proxy counts, or a universal “remaining quota” value |
| Provider/model discovery | Pinned source catalogs and research snapshots, including the G4F reference catalog | Full-pool populations and research indexes | Verified live endpoints, provider admission, entitlement, or successful inference |

The product naming ruling is also a boundary: **Wagertome** is the record/book brand; **WagerDome** is the venue/arena mark. They are not interchangeable and neither term creates a schema. The current [surface map](SURFACES-MAP.md) says the WagerDome arena surface is held/not established. The published `wagering-book` view is an internal, observational, paper-settled projection; the lane charter prohibits real money and external wagering.

## Source and projection inventory

### 1. MoneyBall scoring is a decision record, not an account ledger

- [Plane charter](MONEYBALL-PLANE.md) and [`ops/moneyball/plane.json`](../../ops/moneyball/plane.json) define the scoring plane and index relevant passes. Pass records own their own `moneyball_weighted` results; the plane does not rewrite Delphi or 3L0 records.
- [`docs/schemas/moneyball-score.schema.json`](../../docs/schemas/moneyball-score.schema.json) and [`scripts/moneyball/moneyball_v2.py`](../../scripts/moneyball/moneyball_v2.py) describe/validate `moneyball-plane/v2`: an opportunity-specific, evidenced score with named intake-fixed weights, recomputed composite, baseline, separate quantities, a ballot kept beside the score, and point-in-time checks. Legacy v1 pass scores remain historical and are not silently migrated.
- The [podium-dataset plan](MONEYBALL-PODIUM-TEST-PLAN.md) is a pre-registration/specification with explicit run gates; it is not a live score ledger or proof that its tests have run.
- MoneyBall scores can be inputs to wagering/speculation only through the explicitly cited evidence basis. A score does not transfer value, settle a position, prove quota capacity, or authorize a route.

### 2. 3L0 intake and derived scoring are separate from wallets

- [`ops/3l0/intake.jsonl`](../../ops/3l0/intake.jsonl) is the append-only `3l0-intake/v1` dispatch evidence surface described in the [3L0 charter](3L0-PLANE.md). Its grain is one completed dispatch and its fields carry provider/model@version, dispatch/instance/run references, outcome, usage, and quota pool/slice when established.
- The dispatcher’s fan-out code is [`scripts/dispatch/stamp_fanout.py`](../../scripts/dispatch/stamp_fanout.py). A routed-dispatch stamp/record may carry overlapping usage evidence, but it remains a distinct record with its own identifiers; deduplicate only by the documented dispatch identity.
- [`scripts/dashboards/surface_feeds.py`](../../scripts/dashboards/surface_feeds.py) builds 3L0 dashboard data such as [`apps/tribute-dashboard/data/3l0-feed.json`](../../apps/tribute-dashboard/data/3l0-feed.json). These are generated views, not intake history. Scores and weights are derived from eligible, attributed outcomes; intake records are not rewritten when a scoring version changes.
- Neither the 3L0 plane nor its feed is a paper-wallet or settlement ledger. The contract explicitly separates the 3L0 plane from MoneyBall and keeps cross-access to repository artifacts rather than chat relays.

### 3. Wagertome book, WagerDome arena, and wallet records

**Challenge book and its projection.** The live challenge-book inputs are [`ops/agentic-gambling/book/challenges-book.json`](../../ops/agentic-gambling/book/challenges-book.json) (`agentic-gambling-book/v1`), [`book-feed.json`](../../ops/agentic-gambling/book/book-feed.json) (`agentic-gambling-book-feed/v1`), and [`ops/agentic-gambling/book/ledger.jsonl`](../../ops/agentic-gambling/book/ledger.jsonl). The JSONL is the book’s append-only ledger of record; its heterogeneous bookkeeping events are not the site wallet event schema. The book JSON/feed carry the subject, expectation, position, settlement, and calendar-binding context used by the reader.

[`scripts/moneyball/wagering_book_feed.py`](../../scripts/moneyball/wagering_book_feed.py) creates [`ops/moneyball/wagering-book.json`](../../ops/moneyball/wagering-book.json), schema `moneyball.wagering-book/v2`, from the book feed, challenge book, and ledger reference/count. It is a **derived join/public view**, not an alternate ledger: the script recomputes window percentages from anchors; the upstream stamped percentages are shape evidence only. Positions and settlements render from the book/feed values; internal bookkeeping notes do not render. [`apps/tribute-dashboard/data/wagering-book.json`](../../apps/tribute-dashboard/data/wagering-book.json) and the `wagering-book.html` page are presentation mirrors; they do not supersede the source files.

The generator’s publication contract describes the view as observational stakes only, with no external participation surface and no wallet movement. A public projection is not proof of an external venue, real-money wagering, or a completed settlement beyond the cited source event.

**Paper/site wallet event ledger.** [`ops/agentic-gambling/site/wallet-ledger.jsonl`](../../ops/agentic-gambling/site/wallet-ledger.jsonl) is a separate append-only event stream. [`scripts/moneyball/wallet_ledger.py`](../../scripts/moneyball/wallet_ledger.py) verifies sequence, hash-chain links, folded balances versus each `balance_after` claim, and the equal-genesis rule; balances are a fold of events, not independent stored truth. Corrections and new activity append; do not edit prior rows. Historical `soft_quota_token (observational)` unit labels and later `booktally` labels remain exactly as recorded rather than being normalized by rewriting history.

The ledger’s units and `paper|test` classification are internal/observational, not currency and not a provider’s actual quota. Its rows can contain participant/model labels, task or policy references, amounts, timestamps, and other internal details; do not copy raw rows into public summaries. A hash chain establishes file continuity relative to its hashes, not the truth of an upstream claim or an external financial transaction.

**Wallet inventory is not the wallet event log.** [`experiments/speculators/token-strategies/WALLETS.json`](../../experiments/speculators/token-strategies/WALLETS.json) (`speculators-wallets/v1`) is a configured-instance participant/wallet index for that strategy lane. It is not the complete site-wallet population and is not a transaction ledger. Its cull/pool lifecycle instructions do not authorize cross-ledger balance synthesis.

**CSV market ledger gap.** The [agentic-gambling lane charter](AGENTIC-GAMBLING-LANE.md) records the repo-local offers/bids/asks/settlements CSV ledger as an open build item and reports it absent in the market-lane census. Do not call the JSONL wallet ledger, a dashboard export, or an unrelated CSV that missing market ledger. The in-memory `MarketGraph`/`BetEntry` substrate and any CSV that is not explicitly adopted by a new reviewed source contract remain separate.

### 4. Quota records: entitlement, allocation, observation, and consumption

The repository contains **172 service entries** in [`ops/quota/registry.json`](../../ops/quota/registry.json), schema `quota.registry.v2`. Each row describes a service/resource with provider, lane, metric, limit, unit, window, reset/zone, documentation source, live-reader information, and planned use. The count is services, not distinct providers or model endpoints. A `limit: null` means no supported numeric limit was established; it is not zero and is not proof of an unlimited allowance.

Keep these layers separate:

1. **Entitlement/source index:** [`ops/quota/registry.json`](../../ops/quota/registry.json) preserves source-backed documented terms. A plan entry is not an account reading.
2. **Allocation policy:** [`ops/quota/allocations.json`](../../ops/quota/allocations.json), [`allocation-plan.json`](../../ops/quota/allocation-plan.json), and related verification files express planned pools/slices and constraints. They do not reserve provider-side capacity or report actual consumption.
3. **Reader/normalizer coverage:** [`ops/quota/provider-managers.json`](../../ops/quota/provider-managers.json) describes provider-family source/parser/unsupported states. Static mappings and parser contracts are not live authenticated reads.
4. **Probe/read evidence:** [`ops/quota/quota-probe-ledger.jsonl`](../../ops/quota/quota-probe-ledger.jsonl) holds separately scoped probe events (`quota-probe-event/v1`) with event identity, source, provider/model/route/bucket dimension, outcome, scoped headroom, time-validity fields, and hash-chain fields. A probe is evidence for its stated bucket and observation window—not an entitlement, a permanent balance, or an atomic reservation. Treat `account_or_project_ref`, `instance_key`, private headroom, reset details, and private notes as sensitive.
5. **Consumption and coverage:** [`docs/ops/QUOTA-USAGE-RECORDS.md`](QUOTA-USAGE-RECORDS.md) defines the consumed-usage contract. [`ops/quota/quota-usage.json`](../../ops/quota/quota-usage.json), [`ops/quota/usage-series.json`](../../ops/quota/usage-series.json), and [`ops/quota/swarm-feed.json`](../../ops/quota/swarm-feed.json) are compiled/derived snapshots and feeds with their own generation times and source references. `generated_at` is not the provider observation time.
6. **Coverage projection:** [`apps/tribute-dashboard/data/provider-quota-coverage.json`](../../apps/tribute-dashboard/data/provider-quota-coverage.json) reports provider-family mapping/coverage. It is not an account balance feed.

The usage contract keeps `activity-proxy`, provider-measured readings, locally reconstructed/estimated consumption, and usage-stamped per-call consumption distinct. Usage points retain their stated units and model@version; do not sum unlike units, infer unknown models, or convert an unstamped/missing value to zero. `quota_delta` is only lawful after an exact provider/service and pool/slice join, window interpretation, and unit check. A unit/window mismatch stays explicit and produces no subtraction. A reset boundary passing does not prove the provider reset; a fresh observation is needed.

The [quota registry guide](QUOTA-REGISTRY.md) documents the public/private output boundary: public artifacts carry coarse status and freshness/coverage state, not private account balances, reset values, routing weights, or hashes of private records. The optional quota evaluator and neutral 3L0 multiplier are not runtime admission or distributed reservations. The separate [`ledger-snapshot/v1` contract](LEDGER-SNAPSHOT-CONTRACT.md) remains explicitly unpublished when the snapshot is absent; absence means unknown/defer, never zero. It is not a substitute for a quota ledger or reader.

### 5. Provider/model discovery and provenance

The provider/model population is wider than runtime admission. The [provider catalog population contract](PROVIDER-CATALOG-POPULATION.md) reconciles the quota/service registry, dispatch model bench, G4F catalog/endpoint universe, and optional observation snapshots while preserving separate denominators for catalog enumeration, tested/working reports, live catalog observations, and runtime eligibility.

[`data/g4f-working/providers.json`](../../data/g4f-working/providers.json) is a commit-pinned G4F catalog snapshot. Its source block records repository/ref/source SHA and input lists; provider rows are labeled `evidence_class: REFERENCE_ONLY` and `runtime_eligible: false`. The file summary lists 60 provider rows and 4,242 raw catalog model entries. The population compiler’s distinct provider×model-pair count and the [provider compounding document](PROVIDER-RESEARCH-COMPOUNDING.md) count are different denominators; preserve each artifact’s definition rather than reconciling them by deletion.

**`REFERENCE_ONLY` is a source-evidence class, not an exclusion.** Keep G4F and other reference-only candidates in the research/pool population and eligible for bounded, provenance-aware harvesting. Preserve the exact source pin, file/hash, provider/model identity, and `REFERENCE_ONLY` designation. Do not silently omit, downgrade, or prune a candidate because it lacks a native adapter or runtime route. Conversely, reference-only evidence is not a verified endpoint, free entitlement, account balance, legal approval, runtime admission, or successful inference.

The provider-research importer’s stronger candidate restrictions are documented in [Provider research that compounds](PROVIDER-RESEARCH-COMPOUNDING.md): upstream claims are labeled `THIRD_PARTY_CLAIM`, `runtime_eligible: false`, and `quota_remaining: null`; licenses are unverified unless independently sourced; aggregate directory records are synthetic aggregates rather than invocable model IDs. Research attempts project sanitized evidence into existing routed-dispatch, 3L0, DoE, and usage surfaces with references; they do not create a second telemetry ledger. The current branch documentation reports the full **172-service registry** and expanding model pool, including `REFERENCE_ONLY` candidates; those are inventory facts, not a cap or a reason to narrow future harvesting.

## Provenance and reconciliation rules

1. **Name the source and grain.** State whether a row is a score, dispatch, wallet event, book event, quota service, quota observation, provider/model candidate, or a derived aggregate. Similar field names do not imply identical records.
2. **Keep immutable input identity.** For imported research, retain the source URL, immutable full source commit/ref, source file path, SHA-256, retrieval/observation time, and an explicit evidence class. For runs, retain the repository full commit SHA and workflow run **attempt** as well as run ID; reruns can reuse a run ID.
3. **Preserve point-in-time meaning.** A decision may consume only evidence available by its decision time. Keep event time, publication time, ingestion time, `as_of`, `valid_until`, and `generated_at` distinct where the contract supplies them. Missing provenance stays unknown; do not backdate or infer.
4. **Keep history append-only.** Wallet, 3L0 intake, book, and probe event histories are not to be edited to fix mistakes. Corrections are new, linked events where that ledger’s contract permits them. Re-derived scores and feeds identify their input version rather than overwriting source events.
5. **Label every projection.** A generated report should name its schema, generator, source paths/refs, input content hashes or commit, filtering/join rules, units, generation time, and source-observation times. A public mirror is a projection even when byte-identical; it does not become a new source of truth.
6. **Join narrowly.** Use exact provider/model@version, dispatch/attempt IDs, wallet IDs, book subject/position IDs, or explicit mapping records as required by the source contract. Do not join by a display label, collapse providers into families without a recorded mapping, or pool across units, scopes, time windows, or evidence classes.
7. **Do not infer authority from integrity.** A valid checksum/hash chain, green local test, catalog listing, or successful public catalog GET supports only its stated claim. It does not prove an upstream event’s truth, quota entitlement, runtime eligibility, or deployment.

## Privacy and publication boundary

- Never publish provider credentials, API headers, prompts/completions, arbitrary provider payloads/errors, private account/project identifiers, detailed private quota balances/resets, or private notes. Use bounded classifications, source references, and coarse statuses only where the existing contract permits.
- Do not expose raw wallet/book event rows or participant-linked amounts by default. Keep public book surfaces limited to the approved projection and its cited fields; internal bookkeeping notes remain internal.
- Keep the probe ledger and private poller outputs out of public artifacts. A hash of private records can still leak linkage and is not an acceptable substitute for redaction.
- Model/provider names and public-source URLs may be included only at the specificity allowed by their source license and evidence class. A public catalog claim does not automatically permit execution or redistribution of upstream code.

## Known limits — do not bridge by assumption

- No single cross-domain ledger, universal account balance, or automatic all-ledger reconciliation is implemented here.
- A durable CSV ledger for market offers/bids/asks/settlements is an open item in the market-lane charter; no evidence in the cited source set establishes it as implemented.
- WagerDome is the arena/venue brand, not the book record; the current surface map says the arena surface is held/not established.
- Quota registry, allocation, provider-manager, probe, consumption, and public coverage artifacts remain separate. Static terms and derived feed counts do not establish live remaining quota or atomic reservation.
- `REFERENCE_ONLY` G4F evidence remains harvestable research input, not executable provider admission. Adapter gaps do not justify losing the source candidates.
- The podium test plan is spec/pre-registration, not a run receipt. `ledger-snapshot/v1` is an unpublished input contract, not an available snapshot.

## Useful checks

Run only read-only validation against the relevant source records:

```bash
python3 scripts/moneyball/wallet_ledger.py verify ops/agentic-gambling/site/wallet-ledger.jsonl
python3 -m pytest -q tests/test_moneyball_compare.py tests/test_wallet_ledger_ante.py tests/test_wallet_ledger_sweep.py
python3 scripts/provider_quota_coverage.py --check apps/tribute-dashboard/data/provider-quota-coverage.json
```

These checks validate their own contracts only. A passing wallet verifier does not validate the wagering-book feed; a passing coverage check does not authenticate an account balance; and none establishes that a provider route is admitted or has been invoked.
