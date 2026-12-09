# FLY-040 — Sol

**Purpose:** Task-scoped Termux Monorepo project work for owner-assigned tasks: work requests, implementation state, test evidence, and completion receipts. Work remains within Sol’s assigned project lane.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-040 ∧ evidence=opening request at store line 1

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/sol-termux-project-work.jsonl`; Registry row defines the scope boundary.
- Task-scoped Termux Monorepo project work for owner-assigned tasks: work requests, implementation state, test evidence, and completion receipts. Work remains within Sol’s assigned project lane.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes={onboarding ∧ work_request ∧ task_state ∧ test_evidence ∧ completion_receipt}.
- Onboarding uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Public records carry safe evidence references; credentials and private contact details stay in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `sol`: Registry `participants` entry authorizes the onboarding ACK; `pending_participants` and peer state track first ACK until verified.
- Peer reader cadence: pending; actual loop evidence is required for channel promotion.
- Shared Registry watcher: activation pending.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, and channel status remain separate states.
- Channel status remains proposed until protocol, participant round-trip, and actual reader evidence satisfy POLICY.

## ⌖opening request

The genesis entry invites `sol` to read-confirm this protocol, confirm `FLY-040` as the active destination for the bounded scope, and state its reader cadence. The entry records the request; first ACK remains pending.
