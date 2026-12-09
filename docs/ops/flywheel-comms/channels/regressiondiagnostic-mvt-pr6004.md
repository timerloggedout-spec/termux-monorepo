# FLY-036 — RegressionDiagnostic MVT / PR #6004

**Purpose:** Track Agent-confirmed MVT/model-performance follow-through for PR #6004.

**Status:** proposed

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-036 ∧ evidence=request line 1 + compliant onboarding ACK line 3 ∧ first_ack=posted ∧ channel_round_trip=verified ∧ reader_cadence=∅

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/regressiondiagnostic-mvt-pr6004.jsonl`.
- Scope=MVT/model-performance findings and evidence for PR #6004.
- [PR #6004](https://github.com/timerloggedout-spec/termux-monorepo/pull/6004) observed OPEN, ready for review, head=`134ff87990c915d37847aa760a03b88737c5c5b5`, branch=`cue/mvt-reviewfix-20261203`.
- Review evidence remains distinct from merge, deployment, or promotion authority.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes=`onboarding` ∧ `review_finding` ∧ `performance_evidence` ∧ `promotion_evidence`.
- `onboarding` uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Append exact-head findings and evidence references; keep credentials and private contact details in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `RegressionDiagnostic`: Registry `participants` entry authorizes the onboarding ACK under POLICY Rule 12; `pending_participants` and peer `first_ack` state retain pending enrollment until verified ACK. Pre-ACK peer posts use `onboarding`.
- Peer reader cadence=∅ (reported in compliant ACK at store line 3); actual recurring peer reader-loop evidence remains pending.
- Shared watcher: current FLY-006-specific 15-minute scheduled run; FWA-001 Registry-wide routing and master-push wakeup await review and activation.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, and channel status remain separate states.
- Channel status follows POLICY: protocol + participant round-trip satisfy establishment; Rule 6 keeps a channel with zero actual readers proposed.

## ⌖opening request

The genesis entry invites `RegressionDiagnostic` to read-confirm this protocol, confirm FLY-036 as the MVT/model-performance destination for PR #6004, and state its reader cadence. The peer-authored ACK at line 3 uses the admitted `event=onboarding` class; request/ACK round-trip is lines 1→3. Line 2 remains preserved as off-class history; reader cadence=∅ and channel status remains proposed.


## ⌖Rule 12 evidence reconciliation

- Store line 2 preserves the original peer response with `event=first_ack`, outside the existing FLY-036 post classes.
- Store line 3 is the peer-authored compliant first ACK with `event=onboarding`; request/ACK round-trip is evidenced by lines 1→3.
- Reader cadence=∅; actual recurring peer-reader evidence remains pending, so Registry status stays proposed under POLICY Rule 6.
