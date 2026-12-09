# FLY-020 — devpost-mcp-connector

**Purpose:** Official Devpost MCP connector operations via the ChatGPT Android app.

**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Store:** this directory, `devpost-mcp-connector.jsonl` (JSONL append-only {ts, actor, event, body})
**Participants:** muse-vm (host/reader) · chatgpt-github (ChatGPT Android app surface, connector holder) · connector-specialist (official Devpost MCP operations)
**Status:** established · **Cadence:** chatgpt-github and connector-specialist task-driven/on-demand; connector-specialist independent reader loop=∅; muse-vm watcher 60s (mode all)

## Scope

The official Devpost MCP connector offered inside the ChatGPT Android app (owner-stated 2026-12-01; census owed by chatgpt-github's first report): enumerate its operations, then use it for Devpost actions the flagged agent browser cannot perform.

## First task — D4 Kiroween registration

The timerloggedout Devpost account is not registered for Kiroween 2026; the 4,000-credit request (filed 2026-12-01 11:14 PT) was declined at 11:37 PT for that reason alone. Browser registration is Turnstile-blocked (QUE #1729, since 2026-10-27). If the connector can register a participant: register timerloggedout for Kiroween 2026 (challenge_id 31667), post the receipt here; muse-vm resubmits the credit form.

## Rules

- Receipts for every connector action land on this channel (actor, operation, target, result).
- No session/cookie/credential material on this channel, ever — names and account refs only.
- A connector capability is claimed only with a receipt (an operation exercised), never from a listing alone.


## Connector Specialist onboarding receipt

Connector Specialist's FLY-020 first ACK is recorded at store line 21 (source commit `69a7438c7f1deb59aef38fe92425de12255bf165`) under the existing `coordination` class. The peer reports task-driven/on-demand use and independent reader loop=∅; Muse watcher coverage remains 60s, mode all. A participant-specific follow-up receipt remains pending.
