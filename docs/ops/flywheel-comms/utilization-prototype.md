# Flywheel utilization observer (prototype)

`flywheel-utilization/v1` is a read-only shadow observer. It discovers current channels from `REGISTRY.json`, excludes `retired` rows from scoring, and retains those rows in a history list. It performs no network calls, writes no channel stores, applies no thresholds, and takes no action on findings.

## Run

From the repository root:

```sh
python3 scripts/ops/flywheel_utilization.py \
  --observations path/to/observer-snapshot.json \
  --window 2026-12-01/2026-12-07
```

`--observations` is optional. Without it, channel discovery still runs and runtime-dependent checks and metrics are `UNKNOWN`. The report is emitted as deterministic JSON on stdout. Input files remain read-only.

## Observation snapshot

The snapshot is a JSON object with an optional `window` and `channels` object keyed by registry channel id. An observer may provide these fields per channel:

- `source_snapshot.records`: observed record objects; `previous_records` enables an exact append-only prefix check.
- `observed_path`, `protocol_present`, and `round_trip.message/reply` for path, protocol, and registered-participant checks. Each round-trip side includes a `record_index` that must match the source record's `from` and `to` fields.
- `events`: entries with boolean `eligible` and `actioned` fields.
- `cadence`: non-negative `expected_cycles` and `observed_cycles`, each backed by a non-empty `expected_proof_ref` and `observed_proof_ref`.
- `requests`: entries with boolean `due` and `answered` fields.
- `routing_events`: entries with `kind`; confirmation entries include `route_channel`.
- `access_check`: `live: true`, `required`, `observed`, and `proof_ref`. Static registry claims alone never establish a permission gap.
- `semantic_review`: optional human-review candidates; candidate flags become review-only drift items.

The observer hashes the exact registry and snapshot bytes. Each report key contains the channel id, window, and a deterministic source-bundle SHA-256. Evidence citations point to the source JSON paths and carry the corresponding source hash. Message bodies and arbitrary evidence notes are omitted from reports.

## Reading results

Checks use `PASS`, `DRIFT`, `DEFECT`, or `UNKNOWN`. `UNKNOWN` means proof is absent or incomplete. A proven path mismatch is `DRIFT`; objective schema, append-only, routing, round-trip, overdue-request, and live permission violations are `DEFECT`. Ambiguous semantic candidates remain review flags and require human adjudication.

The three ratios are reported separately: actioned eligible events / eligible events observed; observed reader cycles / proven expected cycles; answered / due requests. A zero denominator is `N/A`. A missing proof is `UNKNOWN`. The metric `status` reports input availability/computability; the ratios themselves are unthresholded shadow scores. Raw record, event, and request counts are contextual only.

## Prototype boundary

The registry supplies channel state, participants, format, path, and cadence. Runtime truth must arrive in the supplied observation snapshot; the prototype does not infer successful reads, expected cycles, permissions, or message meaning from static registration text. Reports are candidates for shadow scoring across established channels. Adjudicate labels before setting thresholds; NC-1 thresholds do not transfer.
