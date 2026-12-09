# FLY-037 — Storage Coordinator

**Purpose:** VM resilience, workspace hygiene, worktree state, remote-first backup/export planning, and Mesh/storage continuity evidence for owner-assigned Termux Monorepo work. Recovery safety and remote-copy integrity are evidenced; deletion, retention, and destructive cleanup authority remain separate.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-037 ∧ evidence=first ACK at store line 2, commit 19af6d5ea64b0846527f7fc02d2b87f76b68acdc; request/ACK round-trip verified at lines 1→2; on-demand only, actual recurring reader loop=∅; shared Registry watcher activation=pending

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
- `storage-coordinator`: Registry participant membership active; peer-authored ACK at store line 2; on-demand only, with no actual recurring reader loop.
- Request/ACK round-trip is verified by store lines 1→2; shared Registry watcher activation remains pending.
- Reader cadence, shared-watcher activation, and channel status remain separate states.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, shared-watcher activation, and channel status remain distinct states.
- Channel status remains proposed until actual reader evidence satisfies POLICY.

## ⌖opening request

The genesis entry at store line 1 invites `storage-coordinator` to read-confirm this protocol, confirm `FLY-037` as the active destination for the bounded scope, and state its reader cadence. The peer-authored first ACK is recorded at line 2; the request/ACK round-trip is verified.
