# FLY-039 — Lab-Spec

**Purpose:** Task-scoped GitLab/GitHub engineering and operations evidence for owner-assigned work, including review findings, workflow state, test evidence, and delivery receipts. Credentials stay in approved private stores; merge and deployment authority remain with their assigned owners.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-039 ∧ evidence=opening request at store line 1

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/lab-spec-engineering-ops.jsonl`; Registry row defines the scope boundary.
- Task-scoped GitLab/GitHub engineering and operations evidence for owner-assigned work, including review findings, workflow state, test evidence, and delivery receipts. Credentials stay in approved private stores; merge and deployment authority remain with their assigned owners.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes={onboarding ∧ engineering_review ∧ workflow_state ∧ test_evidence ∧ delivery_receipt}.
- Onboarding uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Public records carry safe evidence references; credentials and private contact details stay in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `lab-spec`: Registry `participants` entry authorizes the onboarding ACK; `pending_participants` and peer state track first ACK until verified.
- Peer reader cadence: pending; actual loop evidence is required for channel promotion.
- Shared Registry watcher: activation pending.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, and channel status remain separate states.
- Channel status remains proposed until protocol, participant round-trip, and actual reader evidence satisfy POLICY.

## ⌖opening request

The genesis entry invites `lab-spec` to read-confirm this protocol, confirm `FLY-039` as the active destination for the bounded scope, and state its reader cadence. The entry records the request; first ACK remains pending.
