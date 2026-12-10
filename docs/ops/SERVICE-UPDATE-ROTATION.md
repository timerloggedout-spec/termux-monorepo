# Service-Update Rotation

## What the planner does

The service-update planner creates a deterministic, read-only proposal for a rolling service update. It computes from local evidence only; host connections, Temporal exports, port creation, workflow scheduling, and service mutations remain outside its action boundary. Its output is `READY_FOR_REVIEW` or `BLOCKED`; a ready result marks review readiness while execution stays disabled.

The planner orders targets as **Environment → Hark → other named services → Temporal**. It permits one update at a time. The next step waits for the prior update to finish, pass its health check, and pass a fresh Temporal-continuity revalidation. A failed health check stops progression. The policy is in [`service-update-rotation-policy.json`](../../ops/maintenance/service-update-rotation-policy.json), and the implementation is [`service_update_rotation.py`](../../scripts/ops/service_update_rotation.py).

## Quota-aware compute continuity

The planner reads the provider roster dynamically from [`build-arms.json`](../../ops/dispatch/build-arms.json) and filters the current [`pool-cadence/v1` feed](../../ops/que/feeds/pool-cadence.json). It considers selectable free-tier arms when their route, Actions census, quota snapshot, headroom, reset window/time zone, and source digests agree. Each named arms, census, registry, and snapshot path is resolved inside the repository and hashed against its feed digest; the arms digest also matches the loaded roster. Missing files, paths, or digest agreement block candidate selection. Census evidence carries its own timestamp and a 48-hour maximum age. Public entitlement limits remain context rather than account-specific quota proof; credit-funded capacity stays outside the free-tier candidate set.

The planner blocks the entire rotation when quota evidence is missing, stale, future-dated, unavailable, or contradictory. The current repository feed is stale (`generated_at` 2026-11-12T15:47:46Z), reports `ledger_read.status=unavailable`, and supplies zero eligible arms. The roster remains dynamic; the empty pool reflects absent current quota proof rather than a fixed roster-size cap.

## Secure management route

Each target needs fresh route evidence (at most 15 minutes old) for an authenticated, encrypted, policy-controlled private route, including a verified management port and proof reference. The allowed transports are Tailscale SSH and authenticated Cloudflare Access SSH. A public or unverified route blocks its target. Cloudflare Quick Tunnels and random public hostnames stay outside the approved administration transport set.

The `service-route-evidence/v2` record binds `target_id`, `observed_at_utc`, and route details. Each `service-route-proof/v1` record carries a unique `proof_id`, SHA-256 `proof_sha256`, `proof_ref`, and matching target, transport, management port, timestamp, and route facts. Cloudflare Access route facts also bind active-zone and active-tunnel state. Evidence producers perform live route probes; the planner validates the supplied schema, freshness, identity, and field bindings.

Cloudflare Workers connector authorization completed. Read-only account inspection on 2026-12-10 found two Workers (`admin-graph-live`, `tmx-device-queue`), zero KV namespaces, and three D1 databases with zero tables each. R2 listing returned HTTP 403 / error 10042 and requests dashboard enablement; Access returned a feature-disabled response. The account inspection found zero active zones and zero Cloudflare Tunnels, leaving the Access SSH route and remote storage path unverified. Cloudflare resources remained unchanged during this audit. Cloudflare’s [SSH guidance](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/use-cases/ssh/ssh-cloudflared-authentication/) calls for a configured tunnel and recommends an Access application. Its [Quick Tunnel guidance](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) describes a testing/development option for non-administrative work.

Hark’s [`resiliency-node/v1` descriptor](../../ops/vm-backup/hark-sandbox-node.json) lists GitHub API-only transport and records `sshd` and Tailscale as unavailable. Hark remains a priority target; its step requires fresh proof of an approved secure route. The same route-evidence gate applies to Environment. Route readiness comes from proof, with target priority serving as ordering only.

## Preserve Temporal data across rotations

Before each step, the `temporal-continuity-evidence/v2` record describes a Temporal export into a private, append-only GitHub repository contents store, encrypted with age and identified by SHA-256. A separate GitHub API read-back records the same repo, path, and digest plus the export proof ID; an isolated restore records the source repo, path, digest, export proof ID, and isolated environment identity. Export, read-back, and restore each carry a unique proof ID, proof digest, proof reference, and fresh timestamp. The planner enforces `export < read-back < restore ≤ generated_at_utc`. Read-back uses a method independent of export; the evidence record preserves the full export/read-back/restore chain.

The planner’s validation scope is structure, freshness, and identity/digest binding. It checks payload-digest equality across export/read-back/restore, 64-hex proof-digest syntax, and identifier/reference bindings. Evidence producers verify proof hashes against their referenced records and verify the underlying Temporal host export, repository retrieval, and isolated restore; the planner checks that the supplied records bind consistently.

GitHub documents that [workflow artifacts](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts) attach to workflow runs and that deleting a run deletes its artifacts; the [artifact REST API](https://docs.github.com/en/rest/actions/artifacts) also returns a temporary download redirect. Workflow artifacts can support transfer or inspection; private repository contents, independent API read-back, and isolated restore provide the durable continuity proof.

The public [issue #2028](https://github.com/timerloggedout-spec/termux-monorepo/issues/2028) reports Temporal services and backups. The issue records reported status; a direct VM probe and independent export/read-back/restore evidence remain unverified. The planner requires fresh continuity proofs before any rotation can proceed.

## Current boundary and validation

This change delivers advisory planning only. Cloudflare resources, ports, scheduled workflows, and service updates remain unchanged. Execution stays disabled until fresh quota, secure-route, and Temporal recovery evidence exists and a separately reviewed operational execution path is available.

Run the focused tests with:

```sh
python3 -m pytest scripts/ops/test_service_update_rotation.py
```

The current-input plan remains `BLOCKED` while quota, route, and continuity evidence awaits fresh verification.
