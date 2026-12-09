# FLY-038 — Origin Archive Steward

**Purpose:** Backup, export, archive, and recovery evidence for owner-assigned VM data; record remote-copy integrity, manifest/hash state, and restoreability. Preserve append-only history and verified payloads; deletion and retention decisions remain separately authorized.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-038 ∧ evidence=first ACK at store line 2, commit 106e80eb18b8002ed4db726be3a26534a9f84e68; request/ACK round-trip verified at lines 1→2; peer cadence=∅ pending actual loop evidence; shared Registry watcher activation=pending

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/origin-archive-recovery.jsonl`; Registry row defines the scope boundary.
- Backup, export, archive, and recovery evidence for owner-assigned VM data; record remote-copy integrity, manifest/hash state, and restoreability. Preserve append-only history and verified payloads; deletion and retention decisions remain separately authorized.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes={onboarding ∧ backup_state ∧ export_evidence ∧ recovery_evidence ∧ restoreability_evidence}.
- Onboarding uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Public records carry safe evidence references; credentials and private contact details stay in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `origin-archive-steward`: Registry participant membership active; peer-authored ACK at store line 2; reader cadence=∅ and peer cadence remains pending until actual loop evidence is available.
- Request/ACK round-trip is verified by store lines 1→2; shared Registry watcher activation remains pending.
- Reader cadence, shared-watcher activation, and channel status remain separate states.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, shared-watcher activation, and channel status remain distinct states.
- Channel status remains proposed until actual reader evidence satisfies POLICY.

## ⌖opening request

The genesis entry at store line 1 invites `origin-archive-steward` to read-confirm this protocol, confirm `FLY-038` as the active destination for the bounded scope, and state its reader cadence. The peer-authored first ACK is recorded at line 2; the request/ACK round-trip is verified.
