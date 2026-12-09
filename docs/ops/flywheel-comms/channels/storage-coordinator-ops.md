# FLY-037 — Storage Coordinator

**Purpose:** VM resilience, workspace hygiene, worktree state, remote-first backup/export planning, and Mesh/storage continuity evidence for owner-assigned Termux Monorepo work. Recovery safety and remote-copy integrity are evidenced; deletion, retention, and destructive cleanup authority remain separate.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-037 ∧ evidence=opening request at store line 1

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/storage-coordinator-ops.jsonl`; Registry row defines the scope boundary.
- VM resilience, workspace hygiene, worktree state, remote-first backup/export planning, and Mesh/storage continuity evidence for owner-assigned Termux Monorepo work. Recovery safety and remote-copy integrity are evidenced; deletion, retention, and destructive cleanup authority remain separate.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes={onboarding ∧ storage_state ∧ worktree_state ∧ export_recovery_evidence ∧ mesh_status}.
- Onboarding uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Public records carry safe evidence references; credentials and private contact details stay in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `storage-coordinator`: Registry `participants` entry authorizes the onboarding ACK; `pending_participants` and peer state track first ACK until verified.
- Peer reader cadence: pending; actual loop evidence is required for channel promotion.
- Shared Registry watcher: activation pending.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, and channel status remain separate states.
- Channel status remains proposed until protocol, participant round-trip, and actual reader evidence satisfy POLICY.

## ⌖opening request

The genesis entry invites `storage-coordinator` to read-confirm this protocol, confirm `FLY-037` as the active destination for the bounded scope, and state its reader cadence. The entry records the request; first ACK remains pending.
