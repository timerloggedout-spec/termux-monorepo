# Endpoint Pool Inventory

**Status:** implemented; offline and read-only  
**Code:** [`scripts/ops/endpoint_pool_inventory.py`](../../scripts/ops/endpoint_pool_inventory.py)  
**Tests:** [`tests/test_endpoint_pool_inventory.py`](../../tests/test_endpoint_pool_inventory.py)  
**Design:** [Endpoint Pool Inventory design](../superpowers/specs/2026-12-03-endpoint-pool-inventory-design.md)

## Purpose

Measure endpoint declarations and resource cardinalities before connecting the logical endpoint pool to provider routing or dispatch. The inventory keeps four different units distinct:

1. Provider-operation declarations from `.github/connectors/llm_providers.yaml`.
2. Model-catalog endpoints from `scripts.provider_model_catalog.ENDPOINTS`.
3. Native-admission endpoints from `llm_api_hub.server.research_providers.ENDPOINTS`.
4. Provider/model-pair counts from the dated G4F snapshot.

The first three contain HTTP URLs and contribute to declared logical endpoint and normalized-origin counts. The G4F snapshot contributes provider/model-pair metrics only; its rows do not contain HTTP target URLs and therefore do not contribute to origin counts.

## Run

From the repository root:

```bash
python scripts/ops/endpoint_pool_inventory.py
python scripts/ops/endpoint_pool_inventory.py --output /tmp/endpoint-pool-inventory.json
```

The utility reads local files and imports static endpoint maps. It performs zero network requests, provider probes, inference calls, quota reads, or routing changes. Output is JSON; writing to a file uses an atomic replacement.

## Count semantics

| Field | Meaning |
|---|---|
| `declared_logical_endpoint_count` | Sum of provider-operation, model-catalog, and native-admission declarations |
| `unique_origin_count` | Distinct normalized scheme/host/non-default-port tuples across those declarations |
| `logical_endpoint_source_counts` | Per-source declaration counts, preserving overlap |
| `g4f_snapshot.distinct_provider_model_pairs` | Dated source snapshot's distinct fork-catalog provider/model pairs |
| `g4f_snapshot.upstream_provider_model_pairs` | Dated source snapshot's upstream provider/model pairs |
| `g4f_snapshot.total_provider_model_pairs` | Dated source snapshot's combined provider/model pairs |
| `g4f_snapshot.inference_ok_endpoint_rows` | Number of inference-success rows in the snapshot's `endpoints` array |
| `runtime_observation.active_transport_count` | Explicit runtime observer value, or null |
| `runtime_observation.active_socket_count` | Explicit runtime observer value, or null |

A provider with multiple configured operations contributes one logical declaration per operation. Catalog and native-admission maps contribute one declaration per provider entry. Identical origins across source maps remain separate declarations and collapse only in `unique_origin_count`.

Origins are normalized to lowercase scheme and host, with default HTTP/HTTPS ports removed. Non-default ports remain. Output includes origins but omits URL paths, credentials, query strings, fragments, secret environment variable names, and model IDs.

The provider-config parser accepts the repository's current indented mapping shape and fails closed on unsupported provider fields, malformed endpoint indentation, inline endpoint mappings, duplicate operations, or invalid routes. The G4F input must use `g4f-working-endpoints/v1`; its timestamp, non-negative counters, provider counts, and provider/model row shapes are validated before any values are reported.

## Runtime observation contract

Static declarations provide no evidence of active sockets or transports. Supply a separate observer-generated JSON document with this exact schema to attach live counts:

```json
{
  "schema": "runtime-transport-observation/v1",
  "observed_at": "2026-12-03T23:00:00Z",
  "source": "provider-transport-observer",
  "active_transport_count": 18,
  "active_socket_count": 24
}
```

Run with:

```bash
python scripts/ops/endpoint_pool_inventory.py \\
  --runtime-snapshot /path/to/runtime-observation.json \\
  --output /tmp/endpoint-pool-inventory.json
```

The observer must measure actual active resources from the runtime it names. It must provide a timezone-qualified ISO-8601 timestamp, a short source label, and non-negative integer counts. The inventory validates and reports those values as supplied. When the file is absent, status is `unobserved` and both counts are null.

## Source and freshness boundaries

- Provider configuration is read from the current checked-out branch.
- Python endpoint maps are imported as static data; import paths invoke no polling or admission functions.
- G4F metrics retain the source snapshot's own `probed_at` timestamp. They are historical source data, not a current runtime observation.
- Runtime counts are only as fresh as the observer timestamp and are never inferred from static URLs.
- Provider/model pairs, logical endpoints, origins, transports, and sockets remain different cardinalities.

## Validation

```bash
python -m unittest tests.test_endpoint_pool_inventory tests.test_logical_endpoint_pool -v
```

Tests cover YAML operation extraction and fail-closed parsing, URL normalization and rejection, source-separated counts, origin deduplication, string/tuple endpoint maps, G4F schema/count/row validation, runtime snapshot validation, and output redaction.

## Integration boundary

This utility is a measurement gate. It does not register production endpoints, allocate transports, open sockets, or alter dispatch. Next, add a read-only runtime observer and a shadow comparison at provider resolution. Keep the existing router authoritative until endpoint/origin/transport/socket measurements reconcile and protocol-specific sharing is proven.
