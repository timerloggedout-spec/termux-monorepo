# Contributing

This monorepo is developed with **humans and agents** on Termux and CI.

## Start here

| Audience | Entry |
|----------|--------|
| Agents | [`AGENTS.md`](AGENTS.md) |
| Claude-family | [`CLAUDE.md`](CLAUDE.md) |
| Everyone | [`docs/proposals/PROCESS.md`](docs/proposals/PROCESS.md) |
| Permissions | [`docs/proposals/AGENTIC-PERMISSIONS.md`](docs/proposals/AGENTIC-PERMISSIONS.md) |
| Operator checklist | [`docs/ARCHW1Z-OPERATOR-CHECKLIST.md`](docs/ARCHW1Z-OPERATOR-CHECKLIST.md) |

## Branch & merge

1. Branch from current **`master`**. Use a lane branch only when its owner contract names it and a fresh ancestry check confirms it is current.
2. Keep changes small and cite proposal items: `Implements: CE-09`.
3. Run the repository promotion checks on the exact candidate SHA:
   ```bash
   python3 scripts/ci/repo_gate.py
   python3 scripts/ci/validate_siglary_mandate.py --base origin/master
   ```
4. Open PR **into `master`**.
5. Promote after repository checks, task acceptance, and review disposition are verified. Run `termux_smoke.py` for Termux release/runtime work only.

## Proposals

- Register under `docs/proposals/active/<id>/` with `MANIFEST.md` + `ITEMS.md`.
- Update `docs/proposals/registry.yaml`.
- Debate in MANIFEST Review log and optional `DEBATE.md` (chat alone is not consensus).
- Closing rules: `docs/proposals/PROCESS.md` (all items terminal, outcome recorded, move to `closed/`).

## Security

- Never commit session stores, browser profiles, cookies, or API keys.
- See `SECURITY.md`, `docs/SECURITY-REMEDIATION.md`, and repo-gate HARD checks.

## Code review

- Critical unresolved threads block merge.
- P0 security / history work needs Operator acknowledgment.
- Prefer disposition comments on PRs that reference Critical-Eval item IDs.

## Recovery / navigation

Root `README.md` remains the recovery cockpit. Prefer ArchWiz indices for day-to-day tool maps (`archwiz/TOOL_INDEX.md`, etc.).
