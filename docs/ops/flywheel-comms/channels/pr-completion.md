# FLY-022 — PR Completion

**Purpose:** PR completion slate: every open PR on termux-monorepo tracked to merge or close-with-cause.

**Status:** established on 2026-12-03 by owner order ("How many PR's are still open? Get them in Flywheel for completion.").

## Store and purpose

- Store: `docs/ops/flywheel-comms/channels/pr-completion.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Protocol: this file.
- Purpose: the completion slate for every open PR on termux-monorepo. Each PR is tracked to completion — **merge**, or **close with cause** recorded on this channel. Genesis (2026-12-03) = full open-PR census: 603 open PRs.

## Record format

One JSON object per line: `{"ts": "<utc>", "from": "<registered peer id>", "to": "<registered peer id>", "body": "<siglary line>"}`

- Participants: muse-vm (owner seat) + QDesk.
- Lines report per-PR state changes only: gate flips, review verdicts, merge/close events, blocker changes. No heartbeat lines.
- A PR leaves the slate only on merge or close-with-cause; the closing line carries the receipt (merge SHA or close cause).
- Siglary{best} mandatory (flywheel POLICY Rule 9).

## Cadence

Event-driven. muse-vm watcher polls this store (60s, mode all); QDesk works the slate through QUE machinery.
