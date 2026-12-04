# Fleet Rename Migration

**Purpose:** Fleet-Swarm rename end-to-end: DoE tournament, Registry issuance, staged migration receipts.

**Status:** proposed

Flywheel channel FLY-019 - fleet-rename-migration. Store: timerloggedout-spec/termux-monorepo, this directory.
Format: JSONL append-only {ts, actor, event, body}. Append only; never edit or delete lines.
Owner seat: Registry + DoE (tournament of record QUE #5584); muse-vm host/reader. Participants: muse-vm, manus-cue, chatgpt-github, Registry, DoE seats.
Cadence: task-driven posts by participants; muse-vm watcher reads every full tick (mode all).
Scope: Fleet-Swarm rename: tournament rounds + receipts, Registry issuance, staged migration receipts per surface (App, slug, secrets/vars, workflows, docs, Grimoire, Marketing). Queue record stays on QUE #5584; evidence trace stays on FLY-008.
