# QUE #5587 offline validation

This validator builds an **offline evidence decision**, not a dispatch. It keeps universe eligibility separate from dispatch qualification, requires an exact provider × model × account binding, and returns `HOLD` whenever evidence is missing, mismatched, stale, unbound, exhausted, or not explicitly zero-cost. It never calls a provider, performs inference or probes, changes quotas, or admits a production dispatch.

## Current source reconciliation

The checked-in sources do not currently identify the authoritative 172-row provider × model × account universe:

- `data/g4f-working/universe.json` is a 9,588-row provider/model pair catalogue with no account binding. `data/g4f-working/providers.json` is a reference catalogue; its `REFERENCE_ONLY` entries remain eligible members of a supplied universe, but the catalogue does not establish runtime availability or quota.
- `ops/quota/registry.json` currently contains 173 service records. `docs/ops/GITHUB-QUOTA-CAPACITY-MAP.md` says 172 services in its 2026-11-22 snapshot, but it does not provide a machine-readable roster. The one-record difference is not silently reconciled or dropped.
- `ops/quota/endpoints-db.csv` currently contains 9,588 provider/model rows and no `account_id` field.
- The dispatch registry and `ops/que/feeds/arm-census.json` cover seven named arms, not the full universe; the checked-in arm census is dated 2026-11-13.
- `ops/quota/swarm-feed.json` and `ops/quota/usage-series.json` were generated at 2026-12-03T00:20:30Z. They are useful fresh provider/family aggregates, but do not bind all evidence to the exact model and account. They cannot qualify an endpoint. The GitHub bucket-headroom feed is a separate quota surface.

The historical diagnosis in `ops/compute/diagnostic/LEDGER.md` remains historical evidence. This validator does not label it a current transacting defect. FLY-014 remains a **mandatory obligation / proposed lifecycle** until its required protocol and participant round-trip receipt are present.

## Input contract

Supply three local JSON documents with explicit paths. The universe document must use `que5587.universe/v1`, identify issue 5587, declare `expected_entries: 172`, carry a pinned `source_revision`, and contain exactly 172 rows with unique `id`, `provider`, `model`, and `account_id` values. The validator does not filter rows by `runtime_eligible` or `evidence_class`; every row remains `universe_eligible: true`, including `REFERENCE_ONLY`.

The census document uses `que5587.census/v1` and provides one exact row per universe ID. Each row must be `status: observed`, set `endpoint_verification: verified`, bind the same provider/model/account, include a `source_ref`, and have a timezone-aware `observed_at`. The account evidence document uses `que5587.account-evidence/v1`, with one row per target ID, and carries the same exact binding on every entitlement and quota observation.

All three documents must name the same `source_revision` as the universe document. The top-level census and account-evidence snapshots must also be timezone-aware and fresh; row-level observations are checked independently. Duplicate target IDs, incomplete bindings, a mismatched revision, or unmatched extra rows hold the join rather than allowing a partial census to pass.

Entitlement must be explicitly `verified`, `currency: USD`, and `price_usd: 0`. Public catalogue pricing or a “free” label alone is not account-bound entitlement. The quota document must explicitly classify all four dimensions:

- `request_caps` with a current remaining request balance or explicitly evidenced `not_applicable`;
- `token_caps` with a current remaining token balance or explicitly evidenced `not_applicable`;
- `member_community_pools` with a bound pool ID, `member`/`community` scope, and remaining balance, or explicitly evidenced `not_applicable`;
- `dollar_credit_refill_cycle` with a USD balance, a bound refill policy (including an explicit no-refill finding where applicable), and a current cycle allotment (or explicit, evidenced non-applicability).

A numeric limit is not a remaining balance. Missing, unbound, malformed, future-dated, stale (>900 seconds by default), expired, or conflicting observations remain `quota_unknown`/`HOLD`. A known zero balance is `quota_exhausted`/`HOLD`. Explicit `not_applicable` requires the same exact binding, current timestamp, and a source reference; it is never inferred from a blank field.

## Run it

Source-discovery mode only inventories checked-in local candidates and emits a blocked bundle when no authoritative roster is found:

Candidate snapshots expose `fresh`, `stale`, `future`, or `unknown` freshness from their own timestamps. This is descriptive only; fresh provider-level aggregates still cannot qualify an exact endpoint/account.

```bash
python3 scripts/ops/que5587_offline_validator.py \
  --repo-root . \
  --out-dir ops/compute/diagnostic/generated/que5587-offline
```

When the upgraded BRR source and current evidence files are available, pass all three explicitly:

```bash
python3 scripts/ops/que5587_offline_validator.py \
  --repo-root . \
  --universe /path/to/exact-172-universe.json \
  --census /path/to/current-census.json \
  --account-evidence /path/to/current-account-evidence.json \
  --out-dir ops/compute/diagnostic/generated/que5587-offline
```

No HTTP, provider SDK, secret-store, or shell-process path is imported. A `QUALIFIED` endpoint receipt means only that the supplied local evidence met this offline contract. The generated metadata always sets `dispatch_admissible: false`, `live_execution_observed: false`, and `execution_performed: false`.

## Artifacts and privacy

The output bundle contains `source-discovery.json`, `census.json`, `failure-ledger.json`, `doe-stamp.json`, `validation-summary.json` (explicit-input mode), and `receipts.jsonl`. When source discovery is blocked, the census records `NOT_ESTABLISHED`, leaves observed membership and eligible-row count null, sets `no_membership_synthesized: true`, and emits only a run-level HOLD receipt; it does **not** invent 172 endpoint receipts. Once exact files are supplied, endpoint receipts preserve every input row and report explicit category states.

Receipts expose only safe provider/model labels, hashed target/account identifiers, input SHA-256 digests, bounded reason codes, and status fields. They omit raw account IDs, source references, URLs, headers, payloads, credentials, and raw exception messages. DoE artifacts bind the repository revision, validator SHA-256, and input digests, keep the 100% participation target visible, and leave score and observed participation `NOT_ESTABLISHED` because offline validation is not a trial or execution receipt.

## Offline regression tests

The synthetic fixture specification is `tests/fixtures/que5587/universe-172.synthetic-spec.json`; it is test data, not a production roster or evidence. The test-only plan in `tests/fixtures/que5587/stress-plan-89.synthetic-spec.json` materializes 89 synthetic arm IDs that reference synthetic target IDs only—no provider/account membership. Tests verify one receipt per arm and HOLD behavior for missing, stale, or unbound account/quota evidence. It is not a provider roster or a live run. The separate `tests/test_doe_lab.py` plan remains a synthetic 64-run DoE experiment, not an 89-endpoint dispatch.

Run the suites separately:

```bash
PYTHONPATH=. pytest -q tests/test_que5587_offline_validator.py
PYTHONPATH=. pytest -q tests/test_doe_lab.py
```
