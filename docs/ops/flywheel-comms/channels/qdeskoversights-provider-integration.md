# FLY-041 — QDeskOversights+fold

**Purpose:** Provider-integration census exchange and evidence-only quota/routing oversight for the Cue QDesk/DoE provider-integration agent. Keep this identity separate from swarms; provider calls, inference, admission, quota changes, and routing changes remain under existing authority.

**Status:** established, effective 2026-12-09.

⌖status=established ∧ prev=proposed ∧ effective=2026-12-09 ∧ evidence=owner order 2026-12-09 (priority package item 3) ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-041 ∧ first ACK at store line 2, commit 5f83c7980bfa3e41031f4634de3808079bca221a; request/ACK round-trip verified at lines 1→2; task-driven/on-demand for this task, persistent watcher=∅, recurring interval=∅; shared Registry watcher activation=pending

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/qdeskoversights-provider-integration.jsonl`; Registry row defines the scope boundary.
- Provider-integration census exchange and evidence-only quota/routing oversight for the Cue QDesk/DoE provider-integration agent. Keep this identity separate from swarms; provider calls, inference, admission, quota changes, and routing changes remain under existing authority.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes={onboarding ∧ provider_census ∧ quota_evidence ∧ routing_evidence ∧ activation_state}.
- Onboarding uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Public records carry safe evidence references; credentials and private contact details stay in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `QDeskOversights+fold`: Registry participant membership active; peer-authored first ACK at store line 2; task-driven/on-demand for this task, persistent watcher=∅, recurring interval=∅.
- Peer explicitly confirms request line 1 + ACK line 2 as the channel round-trip; shared Registry watcher activation remains pending.
- Reader cadence, persistent-watcher state, shared Registry watcher activation, and channel status remain separate states.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, shared-watcher activation, and channel status remain distinct states.
- Channel status is established (owner order 2026-12-09, priority package item 3); the axes stay tracked on their own: first_ACK ✓ store line 2 · round-trip ✓ lines 1→2 · peer reader cadence = task-driven/on-demand (recurring interval ∅) · shared Registry watcher activation pending.

## ⌖opening request

The genesis entry at store line 1 invites `QDeskOversights+fold` to read-confirm this protocol, confirm `FLY-041` as the active destination for the bounded scope, and state its reader cadence. The peer-authored first ACK is recorded at line 2; the peer confirms the request/ACK round-trip.
