# Service-Update Rotation

## What the planner does

The service-update planner creates a deterministic, read-only proposal for a rolling service update. It computes from local evidence only; host connections, Temporal exports, port creation, workflow scheduling, and service mutations remain outside its action boundary. Its output is `READY_FOR_REVIEW` or `BLOCKED`; a ready result marks review readiness while execution stays disabled.

The planner orders targets as **Environment → Hark → other named services → Temporal**. It permits one update at a time. The next step waits for the prior update to finish, pass its health check, and pass a fresh Temporal-continuity revalidation. A failed health check stops progression. The policy is in [`service-update-rotation-policy.json`](../../ops/maintenance/service-update-rotation-policy.json), and the implementation is [`service_update_rotation.py`](../../scripts/ops/service_update_rotation.py).

## Quota-aware compute continuity

The planner reads the provider roster dynamically from [`build-arms.json`](../../ops/dispatch/build-arms.json) and filters the [`pool-cadence/v1` feed](../../ops/que/feeds/pool-cadence.json). A provider candidate is a build arm that survives the free-tier, selectability, current Actions census, quota ledger/snapshot, headroom, reset-window/time-zone, route, and source-digest gates. The reported `provider_candidates` count therefore measures **eligible, evidence-verified build arms**. It is not a count of Compute Mesh nodes, providers, services, or routes, and zero candidates means only that zero build arms are currently selectable from the planner's inputs.

The current roster and feed each contain 7 arm records; the feed says `eligible_count=0` and lists all 7 as deferred. This is a dynamic roster, not a fixed candidate cap. Credit-funded arms are excluded from the free-tier candidate set even when present in the roster.

The latest deterministic plan check (2026-12-10T18:17:00Z) is `BLOCKED`, with `execution_enabled=false`, `provider_candidates=[]`, and `temporal_continuity=BLOCKED`. Its inputs are not fresh or bound: the feed is dated 2026-11-12T15:47:46Z; the census is dated 2026-11-11T15:19:11Z and exceeds its 48-hour maximum age; the quota ledger is unavailable; the snapshot source and digest are absent; and the declared arms, census, and registry hashes differ from their current files. Route evidence is missing for Environment, Hark, and Temporal, and no Temporal continuity evidence is supplied. The planner correctly fails closed on those defects.

## Compute Mesh mapping and planner boundary

The Compute Mesh is established, but QAC-010 currently does not ingest it. [`compute-mesh.md`](../architecture/flows/compute-mesh.md), whose read-back freshness is 2026-11-23, identifies Hark request stores and VM ledgers as mesh sources and the Muse VM as the recorded Temporal host. The planner implementation reads the local build-arm roster, quota feed, and the feed's declared source files only; it has no Compute Mesh reader or mesh-to-arm mapping. The mesh map does not provide the planner with current per-account/model free-tier entitlement, reset, or headroom proofs, nor the required fresh route and Temporal continuity records.

No mesh nodes were added to the build-arm roster and no candidate wiring was changed. Keep the planner advisory-only and QAC-010 in its existing `executing` proposal state until an authoritative adapter binds the mesh sources to fresh, account/model-specific quota and route evidence. Mesh existence and quota-arm eligibility remain separate facts.

## Secure management route

Each target needs fresh route evidence (at most 15 minutes old) for an authenticated, encrypted, policy-controlled private route, including a verified management port and proof reference. The allowed transports are Tailscale SSH and authenticated Cloudflare Access SSH. A public or unverified route blocks its target. Cloudflare Quick Tunnels and random public hostnames stay outside the approved administration transport set.

The `service-route-evidence/v2` record binds `target_id`, `observed_at_utc`, and route details. Each `service-route-proof/v1` record carries a unique `proof_id`, SHA-256 `proof_sha256`, `proof_ref`, and matching target, transport, management port, timestamp, and route facts. Cloudflare Access route facts also bind active-zone and active-tunnel state. Evidence producers perform live route probes; the planner validates the supplied schema, freshness, identity, and field bindings.

Cloudflare Workers connector authorization completed. Read-only account inspection on 2026-12-10 found two Workers (`admin-graph-live`, `tmx-device-queue`), zero KV namespaces, and three D1 databases with zero tables each. R2 listing returned HTTP 403 / error 10042 and requests dashboard enablement; Access returned a feature-disabled response. The account inspection found zero active zones and zero Cloudflare Tunnels, leaving the Access SSH route and remote storage path unverified. Cloudflare resources remained unchanged during this audit. Cloudflare’s [SSH guidance](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/use-cases/ssh/ssh-cloudflared-authentication/) calls for a configured tunnel and recommends an Access application. Its [Quick Tunnel guidance](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) describes a testing/development option for non-administrative work.

Hark’s [`resiliency-node/v1` descriptor](../../ops/vm-backup/hark-sandbox-node.json) lists GitHub API-only transport and records `sshd` and Tailscale as unavailable. Hark remains a priority target; its step requires fresh proof of an approved secure route. The same route-evidence gate applies to Environment. Route readiness comes from proof, with target priority serving as ordering only.

## Preserve Temporal data across rotations

Before each step, the `temporal-continuity-evidence/v2` record describes a Temporal export into a private, append-only GitHub repository contents store, encrypted with age and identified by SHA-256. A separate GitHub API read-back records the same repo, path, and digest plus the export proof ID; an isolated restore records the source repo, path, digest, export proof ID, and isolated environment identity. Export, read-back, and restore each carry a unique proof ID, proof digest, proof reference, and fresh timestamp. The planner enforces `export < read-back < restore ≤ generated_at_utc`. Read-back uses a method independent of export; the evidence record preserves the full export/read-back/restore chain.

The planner’s validation scope is structure, freshness, and identity/digest binding. It checks payload-digest equality across export/read-back/restore, 64-hex proof-digest syntax, and identifier/reference bindings. Evidence producers verify proof hashes against their referenced records and verify the underlying Temporal host export, repository retrieval, and isolated restore; the planner checks that the supplied records bind consistently.

The prepared [`continuity_store.py`](../../scripts/temporal/continuity_store.py) and manual [`temporal-continuity-export.yml`](../../.github/workflows/temporal-continuity-export.yml) use a configured self-hosted runner only for a SQLite online backup and age encryption. The workflow writes 8 MiB ciphertext chunks under a unique path using Git Data API parent commits and `force=false`; a separate GitHub-hosted runner independently reads the chunks through the Contents API, decrypts to a temporary copy, checks SQLite integrity, and starts the pinned Temporal CLI 1.9.1 dev server against that copy before it publishes v2 proofs/evidence. The private destination is [`temporal-continuity-store`](https://github.com/timerloggedout-spec/temporal-continuity-store). It currently contains only its policy README; no Temporal payload has been exported, and no export workflow has been dispatched.

After a future successful manual run, the evidence JSON is persisted under the unique export prefix in the private repository and attached as a 30-day Actions artifact. Copy/download that file into the planner workspace and pass its path with `--continuity-evidence`; there is no automatic planner ingestion or wiring change in this PR. Quota and secure-route checks remain independent blockers, and a verified continuity file does not enable execution.

The private-repository rulesets and classic branch-protection APIs returned HTTP 403 because the current GitHub plan does not provide them for this private repository. Append-only is therefore enforced by the writer protocol (unique paths, verified parent commits, fast-forward-only ref updates, and no update/delete operation), not by a server-side lock; a repository administrator can still rewrite history. The workflow verifies that export commits remain on the default-branch ancestry and must fail closed if that binding breaks. Treat the store as application-enforced append-only, not admin-tamper-proof.

GitHub documents that [workflow artifacts](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts) attach to workflow runs and that deleting a run deletes its artifacts; the [artifact REST API](https://docs.github.com/en/rest/actions/artifacts) also returns a temporary download redirect. Workflow artifacts can support transfer or inspection; private repository contents, independent API read-back, and isolated restore provide the durable continuity proof.

The public [issue #2028](https://github.com/timerloggedout-spec/termux-monorepo/issues/2028) reports Temporal services and backups. The issue records reported status; a direct VM probe and independent export/read-back/restore evidence remain unverified. The planner requires fresh continuity proofs before any rotation can proceed.

## Current boundary and validation

This change delivers advisory planning only. Cloudflare resources, ports, scheduled workflows, and service updates remain unchanged. Execution stays disabled until fresh quota, secure-route, and Temporal recovery evidence exists and a separately reviewed operational execution path is available.

Run the focused tests with:

```sh
python3 -m pytest scripts/ops/test_service_update_rotation.py
```

The current-input plan remains `BLOCKED` while quota, route, and continuity evidence awaits fresh verification.
