# Endpoint Pool Virtualization — first implementation slice

**Status:** reference implementation; metadata-only; no production routing integration.  
**Parent design:** [VIDEO-16M-INTERPRETATION.md](VIDEO-16M-INTERPRETATION.md)  
**Code:** `scripts/ops/logical_endpoint_pool.py`  
**Tests:** `tests/test_logical_endpoint_pool.py`

## Decision

Implement the highest-leverage P0 boundary first: logical endpoint identity is independently registered and bounded; transport leases are acquired lazily and shared by normalized origin.

The implementation is deliberately metadata-only. It creates no sockets, processes, network requests, threads beyond a local lock, or background workers. This makes the ownership contract testable before any provider router or network transport is changed.

## Contract

- `register(endpoint_id, target, quota_class)` creates one logical endpoint record and allocates zero transports.
- Endpoint IDs are unique. Re-registering identical identity attributes is idempotent, including after transport acquisition.
- Targets must be absolute HTTP(S) URLs. Credentials, query strings, fragments, and malformed ports are rejected so endpoint snapshots cannot expose URL-borne secrets.
- `acquire_transport(endpoint_id)` lazily creates or reuses one transport lease keyed by normalized origin.
- Each endpoint holds at most one lease. Repeated acquisition by the same endpoint is idempotent.
- `release_transport(endpoint_id)` releases that endpoint's reference; the shared transport record disappears when its final reference is released.
- `unregister(endpoint_id)` removes the logical endpoint and releases its transport reference.
- Logical endpoint capacity and transport capacity are independent bounds.
- `snapshot()` exposes separate logical endpoint and transport counts plus sanitized metadata.

## Invariants

```text
logical_endpoint_count <= max_endpoints
transport_count <= max_transports
transport_count <= logical_endpoint_count
endpoint.transport_id is null until explicit acquisition
transport.endpoint_refs == number of endpoints bound to that transport
one normalized origin => at most one transport record in this pool
```

This reference pool models a shared transport *lease*, not an actual HTTP connection pool. A future adapter must own real connection lifecycle, TLS identity, protocol multiplexing, timeouts, retries, cancellation, and per-origin limits. Sharing a transport is valid only where the protocol and security boundary permit it.

## Test coverage

The unit tests cover lazy allocation, same-origin sharing, independent capacity limits, final-reference cleanup, unregister cleanup, idempotent registration/acquisition, malformed and credential-bearing URL rejection, unknown IDs, and snapshot counts.

Run from repository root:

```bash
python -m unittest tests.test_logical_endpoint_pool -v
```

## Next step

Integrate this registry behind the existing provider/endpoint resolution boundary without changing production routing behavior. Then add a dry-run inventory that compares logical endpoint count, unique origin count, and observed active transport/socket count. Only after that evidence exists should the pool be wired into dispatch.
