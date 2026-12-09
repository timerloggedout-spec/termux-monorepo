# FLY-023 — Techdebt Onboarding

**Purpose:** Owner-directed TechDebt onboarding, peer registration, and reader-cadence evidence.

⌖status=established ∧ owner=muse-vm ∧ cue ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-023

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/techdebt-onboarding.jsonl`.
- Owner-order=2026-11-26 ∧ work=`techdebt` onboarding: first ACK ∧ channel round-trip ∧ reader cadence ∧ Registry peer registration.
- Routes: #1541 review/gates=FLY-015 ∧ exports/backup=FLY-005 ∧ census freshness=FLY-014 ∧ TechDebt onboarding=FLY-023.
- FLY-006 carries historical context ∧ FLY-023 carries active onboarding records.

## ⌖record

- JSONL schema=`{ts, actor, to, event, body}` ∧ body=Siglary CAVEMAN-6.
- `actor`∈FLY-023 participants ∧ `to`∈participants∨pending peer for invite/first ACK ∧ one recipient/event.
- Append-only ∧ state-change-only.
- TechDebt first ACK=verified at line 5, 2026-12-03T15:27:48Z; channel round-trip=verified at lines 5, 8–9; Registry peer status=registered with Cue enrollment receipt at line 10.

## ⌖cadence

- `muse-vm`: Registry-driven watcher ∧ reader proof=`FLY_023_total=9` at 9 store records on 2026-12-03; the proof predates the Cue receipt at line 10.
- `manus-cue`: on-demand via GitHub connector.
- `techdebt`: shared Registry-driven watcher is peer-asserted at first ACK line 5; independent TechDebt reader tick=pending.
- Channel establishment evidence=protocol ∧ participant round-trip ∧ Muse reader proof. TechDebt peer reader cadence remains a separate pending state.
- Peer enrollment receipt records Registry state; the receipt remains distinct from first ACK, round-trip, reader cadence, and channel status.
