# FLY-040 — Sol

**Purpose:** Task-scoped Termux Monorepo project work for owner-assigned tasks: work requests, implementation state, test evidence, and completion receipts. Work remains within Sol’s assigned project lane.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-040 ∧ first ACK at store line 2, commit c7574110e22621b5e15e28109ce931b190c30080; peer reports round-trip awaiting response; task-driven only, periodic cadence=∅; shared Registry watcher activation=pending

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
- `sol`: Registry participant membership active; peer-authored first ACK at store line 2; task-driven only, with no periodic reader loop (∅).
- Sol reports the channel round-trip as awaiting response; the follow-up response remains pending.
- Shared Registry watcher activation remains pending; individual ACK does not establish watcher coverage.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, shared-watcher activation, and channel status remain distinct states.
- Channel status remains proposed until participant round-trip and actual reader evidence satisfy POLICY.

## ⌖opening request

The genesis entry at store line 1 invites `sol` to read-confirm this protocol, confirm `FLY-040` as the active destination for the bounded scope, and state its reader cadence. The peer-authored first ACK is recorded at line 2; Sol reports the round-trip as awaiting response.
