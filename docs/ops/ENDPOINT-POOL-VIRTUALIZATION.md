# Endpoint Pool Virtualization — first implementation slice

**Status:** metadata-only reference implementation plus offline inventory; no production routing integration.  
**Parent design:** [VIDEO-16M-INTERPRETATION.md](VIDEO-16M-INTERPRETATION.md)  
**Pool code:** \`scripts/ops/logical_endpoint_pool.py\`  
**Pool tests:** \`tests/test_logical_endpoint_pool.py\`  
**Inventory code:** \`scripts/ops/endpoint_pool_inventory.py\`  
**Inventory docs:** [ENDPOINT-POOL-INVENTORY.md](ENDPOINT-POOL-INVENTORY.md)

## Decision

Implement the highest-leverage P0 boundary first: logical endpoint identity is independently registered and bounded; transport leases are acquired lazily and shared by normalized origin.

The pool implementation is deliberately metadata-only. It creates no sockets, processes, network requests, threads beyond a local lock, or background workers. This makes the ownership contract testable before any provider router or network transport is changed.

## Contract

- \`register(endpoint_id, target, quota_class)\` creates one logical endpoint record and allocates zero transports.
- Endpoint IDs are unique. Re-registering identical identity attributes is idempotent, including after transport acquisition.
- Targets must be absolute HTTP(S) URLs. Credentials, query strings, fragments, and malformed ports are rejected so endpoint snapshots cannot expose URL-borne secrets.
- \`acquire_transport(endpoint_id)\` lazily creates or reuses one transport lease keyed by normalized origin.
- Each endpoint holds at most one lease. Repeated acquisition by the same endpoint is idempotent.
- \`release_transport(endpoint_id)\` releases that endpoint's reference; the shared transport record disappears when its final reference is released.
- \`unregister(endpoint_id)\` removes the logical endpoint and releases its transport reference.
- Logical endpoint capacity and transport capacity are independent bounds.
- \`snapshot()\` exposes separate logical endpoint and transport counts plus sanitized metadata.

## Invariants

\`\`\`text
logical_endpoint_count <= max_endpoints
transport_count <= max_transports
transport_count <= logical_endpoint_count
endpoint.transport_id is null until explicit acquisition
transport.endpoint_refs == number of endpoints bound to that transport
one normalized origin => at most one transport record in this pool
\`\`\`

This reference pool models a shared transport *lease*, not an actual HTTP connection pool. A future adapter must own real connection lifecycle, TLS identity, protocol multiplexing, timeouts, retries, cancellation, and per-origin limits. Sharing a transport is valid only where the protocol and security boundary permit it.

## Tests

Pool lifecycle and identity:

\`\`\`bash
python -m unittest tests.test_logical_endpoint_pool -v
\`\`\`

Offline declaration inventory and source separation:

\`\`\`bash
python -m unittest tests.test_endpoint_pool_inventory tests.test_logical_endpoint_pool -v
\`\`\`

## Measurement gate

The offline inventory counts provider-operation declarations, catalog endpoints, native-admission endpoints, and unique normalized origins. It keeps G4F provider/model-pair counts separate. Runtime transport and socket counts remain \`unobserved\` until a runtime observer supplies a timestamped \`runtime-transport-observation/v1\` document.

## Next step

1. Add a read-only runtime observer for active transport and socket counts from the current provider execution path.
2. Add a shadow inventory at provider resolution and compare logical endpoint, unique origin, active transport, and active socket cardinalities.
3. Reconcile source overlap, per-origin protocol/security boundaries, and quota attribution while preserving the existing router as the authority.
4. Wire the logical endpoint pool into dispatch only after the shadow measurements and protocol correctness tests pass.
