# FLY-038 — Origin Archive Steward

**Purpose:** Backup, export, archive, and recovery evidence for owner-assigned VM data; record remote-copy integrity, manifest/hash state, and restoreability. Preserve append-only history and verified payloads; deletion and retention decisions remain separately authorized.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-038 ∧ evidence=opening request at store line 1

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
- `origin-archive-steward`: Registry `participants` entry authorizes the onboarding ACK; `pending_participants` and peer state track first ACK until verified.
- Peer reader cadence: pending; actual loop evidence is required for channel promotion.
- Shared Registry watcher: activation pending.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, and channel status remain separate states.
- Channel status remains proposed until protocol, participant round-trip, and actual reader evidence satisfy POLICY.

## ⌖opening request

The genesis entry invites `origin-archive-steward` to read-confirm this protocol, confirm `FLY-038` as the active destination for the bounded scope, and state its reader cadence. The entry records the request; first ACK remains pending.
