# Endpoint Pool Inventory — Design

**Date:** 2026-12-03
**Status:** accepted under the project’s Auto Approve && Continue instruction
**Parent:** [Endpoint Pool Virtualization](../../ops/ENDPOINT-POOL-VIRTUALIZATION.md)

## Intent

Create an offline, read-only census that makes logical provider endpoints, normalized HTTP origins, G4F provider/model pairs, and observed runtime transports/sockets independently visible. This supplies the measurement gate between the metadata-only logical endpoint pool and any later provider-router or dispatch integration.

## Goals

- Read the existing provider declarations from `.github/connectors/llm_providers.yaml`.
- Read the effective static endpoint maps from `scripts.provider_model_catalog` and `llm_api_hub.server.research_providers`, including their imported protocol/extension maps.
- Normalize origins as scheme + host + non-default port; count unique origins separately from logical endpoint declarations.
- Read `data/g4f-working/working-endpoints.json` as a dated provider/model-pair snapshot, keeping its pair counts separate from HTTP endpoint counts.
- Accept an optional `runtime-transport-observation/v1` JSON snapshot with explicit active transport/socket counts. Report runtime values as unobserved when the input is absent.
- Emit deterministic JSON apart from the generation timestamp, with source timestamps and provenance retained.

## Non-goals

- Change provider routing, dispatch, quota admission, or connection lifecycle.
- Make network requests, probe provider URLs, or infer active sockets from declarations.
- Merge provider registries or designate a new canonical configuration source.
- Export credentials, secret environment variable names, URL paths, model IDs, or account-specific data.

## Constraints

- Python standard library for inventory logic and tests.
- Import endpoint maps as data only; call no provider poller, admission, or network function.
- Reject malformed endpoint URLs and malformed runtime snapshots with explicit validation errors.
- Preserve source-specific counts and expose aggregate counts without double-counting G4F model pairs as HTTP endpoints.
- Runtime transport/socket counts remain `null` with status `unobserved` until a separately produced observer snapshot is supplied.

## Approaches

1. **Offline aggregation over current registries (selected).** Parse the constrained provider YAML shape, import the repository’s already-composed Python endpoint maps, and read the dated G4F JSON snapshot. This follows existing authorities, requires no runtime behavior change, and makes source overlap visible.
2. **Create a consolidated endpoint registry first.** This would simplify future consumers but changes ownership and migration scope before the inventory can show the actual overlap.
3. **Count only the model catalog maps.** This is smaller, but omits configured provider operations and the native admission endpoint map, producing an incomplete census.

Approach 1 is selected because it measures the present system without changing routing or duplicating registry authority.

## Output contract

Top-level schema: `endpoint-pool-inventory/v1`.

- `generated_at`: UTC generation timestamp.
- `summary`: declared logical endpoint count, unique normalized origin count, source counts, and runtime observation status.
- `sources.provider_config`: configured provider-operation endpoints and enabled-state counts.
- `sources.model_catalog`: catalog endpoint declarations.
- `sources.native_admission`: native inference endpoint declarations.
- `sources.g4f_snapshot`: source probe timestamp and provider/model-pair counts, with URL-origin coverage explicitly unavailable.
- `origin_distribution`: normalized origin and number of declarations referencing it.
- `runtime_observation`: source timestamp and active transport/socket counts, or null counts with `unobserved`.

## Builder decisions

- Treat every provider-operation declaration as a logical endpoint identity, even when several operations share one origin.
- Treat catalog and native-admission declarations as separate operation classes; overlapping origins are expected and remain visible.
- The runtime snapshot is a separate evidence input. Static URL declarations never imply a live transport or socket.
- Public origins may appear in the inventory; paths and credentials are excluded.
