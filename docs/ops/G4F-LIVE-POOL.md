# G4F live endpoint pool

## Data contract

`scripts/ops/g4f_live_pool.py` rebuilds the endpoint universe from the installed
G4F runtime and the reference-only fork catalog, joins the current
`ops/quota/endpoints-db.csv`, and applies per-endpoint probe observations.
The output is `data/g4f-working/live-pool.json` (`g4f-live-pool/v1`).

A candidate requires all three inputs: a fresh runtime universe, a matching
endpoints-db row, and a fresh successful probe. The CSV's historical
`probe_ok` value remains diagnostic metadata; current probe state comes only
from sanitized `g4f-inference-smoke/v1` receipts. Database-only rows and
unmatched universe rows remain visible in the counts and pool records.

The fingerprint hashes canonical universe data, the endpoints-db file digest,
probe state, and the freshness policy. Identical inputs reproduce the same
fingerprint; a changed DB row, runtime pair, or probe result changes it.
Generation timestamps remain outside the fingerprint.

Candidate status is diagnostic. `admission` remains
`requires_existing_gates`; this generator does not change routing,
entitlements, quota policy, or production admission.

## Keepalive integration

Run `scripts/ops/g4f_live_pool_refresh.sh` immediately after the VM-side
`vm-endpoints-db-rebuild` step in the existing `vm-pool-refresh` keepalive
cycle. The wrapper refreshes the runtime universe, probes a rotating bounded
slice, merges the receipt, and regenerates the pool. Defaults: 100 probes per
cycle, 6 workers, 45-second call timeout, 1500-second wall deadline, and
24-hour observation freshness. Override through the `G4F_*` environment
variables when the deployed cadence requires different bounds.

The wrapper uses persistent `data/g4f-working/probe-state.json` to carry
`next_offset` across cycles. Keep this state and generated pool in the VM's
runtime/persistent artifact area. Treat the probe receipt as ephemeral and
retain only sanitized receipts according to the existing operations policy.

## Local regression check

Run:

`python3 -m pytest -q tests/test_g4f_live_pool.py`

The tests cover deterministic fingerprints, two-run input change detection,
universe growth, fresh probe failure, stale observations, unmatched joins,
database-only rows, and missing universe timestamps.

The tracked repository contains the generator and wrapper. The actual
`vm-pool-refresh` scheduler is VM-side; install the wrapper invocation in that
existing job after the database rebuild so both inputs represent the same
keepalive cycle.
