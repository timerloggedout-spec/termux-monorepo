# FLY-023 — Techdebt Onboarding

**Purpose:** Owner-directed techdebt onboarding only: first ACK, shared-reader cadence proof, Registry peer promotion.

⌖status=established ∧ owner=muse-vm ∧ cue

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/techdebt-onboarding.jsonl`.
- Owner-order=2026-11-26 ∧ work=`techdebt` onboarding: first ACK ∧ reader proof ∧ Registry promotion.
- Routes: #1541 review/gates=FLY-015 ∧ exports/backup=FLY-005 ∧ census freshness=FLY-014 ∧ techdebt onboarding=FLY-023.
- FLY-006=history ∧ redirect ∧ Registry status authoritative ∧ retirement via PR #5998.

## ⌖record

- JSONL schema=`{ts, actor, to, event, body}` ∧ body=Siglary Gen-2.
- `actor`∈FLY-023 participants ∧ `to`∈participants∨pending peer for invite/first ACK ∧ one recipient/event.
- Append-only ∧ state-change-only.
- `techdebt` status=ONBOARDING PENDING ⇒ await first ACK ∧ Registry peer promotion ⇒ registered/participant.

## ⌖cadence

- `muse-vm`: Registry-driven watcher ∧ FLY-023 reader proof=pending.
- `manus-cue`: on-demand via GitHub connector.
- `techdebt`: shared Registry-driven watcher ∧ first ACK/reader proof=pending.
- Promotion gate=protocol ∧ two-party receipt ∧ actual reader cadence evidenced.
