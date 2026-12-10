# Quota counter reconciliation

The quota refresh workflow builds an additive `quota.counter-reconciliation/v1` view inside `ops/quota/swarm-feed.json`. The view compares the OpenRouter daily request counter only when both sides have signed, fresh, exact-scope evidence. It makes no network requests, provider inference calls, or spend.

The historical dual-ledger reconciliation system is established and remains a separate evidence plane. Its `quota_delta` contract is documented in [`QUOTA-USAGE-RECORDS.md`](QUOTA-USAGE-RECORDS.md), and the local consumption ledger is built by `scripts/quota_usage_series.py` into `ops/quota/usage-series.json`; provider readings are projected separately in `docs/ops/generated/quota-status.json`. This additive OpenRouter account-counter view does not replace that system or mark its historical evidence missing.

## Comparison rules

The provider side is read from the optional `ops/quota/provider-quota-proof.json` DSSE envelope. Its signed OpenRouter record must bind one exact model route and account, carry `$0` entitlement, validate to the Registry-mapped read-only `https://openrouter.ai/api/v1/key` origin, and include an actual `free_model_daily_requests` observation with `used`, `limit`, `remaining`, `unit: requests`, and a UTC daily window. The values must be internally consistent (`used + remaining = limit`) and at most 60 minutes old. The actual returned `limit` remains separate from the published tier ceilings in the Registry.

The signed record must also attest `counter_observation.local_ledger` with `coverage: complete`, `account_use_scope: dedicated-key`, and the full source set used by the local counter: `ops/3l0/intake.jsonl`, routed-dispatch records and stamps, and `ops/tracking/nested-family.json`. A local receipt is counted only when it has an explicit `counter_binding` with `key: free_model_daily_requests`, the same opaque `account_ref`, and `model_scope: all-free-models`; records are deduplicated by `dispatch_id`. Incomplete coverage, ambiguous records, unbound calls, stale inputs, or unlike windows produce a non-comparison state instead of a mismatch.

Statuses are `match`, `mismatch`, `missing`, `stale`, and `not_comparable`. `missing` means a required source or value is absent; `stale` means the latest provider observation is outside its validity window; `not_comparable` means evidence exists but trust, identity, scope, units, or windows do not line up. A mismatch is emitted only after all checks pass.

## Privacy and historical evidence

The `quota.counter-reconciliation` view carries status, timestamps, and source links only. It withholds account aliases, signed-proof `used`/`limit`/`remaining`, local request totals, and deltas. The separate quota-readings projection may publish the OpenRouter `free_model_daily_requests` triplet as `requests` over `daily UTC`, labelled `credential-selected-key` with `account_identity_status: unverified`; this public observation does not satisfy the signed account binding or dispatch gate. Monetary signals and account references remain private. The documented OpenRouter snapshot in `OPENROUTER-FREE-COUNTER-PROBE.md` remains dated historical evidence and stale for current decisions; it cannot satisfy current quota or dispatch gates. The remaining OpenRouter-specific evidence gap is a fresh signed `/api/v1/key` counter for the matching account and UTC daily window; that gap does not change the established dual-ledger history.

An absent or unverifiable proof does not become zero usage or a successful comparison. The current production trust-key and live-quota gates remain authoritative and fail closed.
