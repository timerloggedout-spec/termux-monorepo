# CLAUDE.md — Primary collaborator route

This human source pairs with the root Claude instruction surface. `scripts/linguist/agent_document_pairs.py` applies the per-lane contract; this root pair uses the registered Siglary conjunction/disjunction operators.

## Agent-specific source routes
| Role | Human source | Programmatic route |
|---|---|---|
| Claude | `CLAUDE.hum.md` | `CLAUDE.md` |
| Gemini | `GEMINI.hum.md` | `GEMINI.md` |
| Codex | `.codex/AGENTS.hum.md` | `.codex/AGENTS.md` |
| ICM Claude | `docs/icm/CLAUDE.hum.md` | `docs/icm/CLAUDE.md` |
| ICM AGENTS | `docs/icm/AGENTS.hum.md` | `docs/icm/AGENTS.md` |
| ICM maintenance Claude | `docs/icm/maintenance/CLAUDE.hum.md` | `docs/icm/maintenance/CLAUDE.md` |
| ICM maintenance AGENTS | `docs/icm/maintenance/AGENTS.hum.md` | `docs/icm/maintenance/AGENTS.md` |

## Siglary name mapping

The notation system's name of record is **Siglary**, per [the Notation Matrice](docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md) and [the Siglary Standard](docs/proposals/active/notation-sets/SIGLARY-STANDARD.md). Retain `CAVEMAN-MICRO-DENSE-V2.md` as the legacy Matrice path. Treat the superseded working title “Caveman Micro Dense 🧬 v2” and the other repositories’ proper names “Caveman” and “CEDRLang” as prior art.

For each nontrivial change, begin with [context-relationship reconnaissance](docs/icm/processes/context-relationship-reconnaissance.md) and the [context-relationship graph skill](.agents/skills/context-relationship-graph/SKILL.md). Build verified evidence, then label scored **candidates** separately. Route ICM work through [`docs/icm/CLAUDE.md`](docs/icm/CLAUDE.md), its owning ICM card, and cited sources; each machine alias keeps its own sibling human source and byte-identical local content.

## Governance route

1. Read [`docs/proposals/registry.yaml`](docs/proposals/registry.yaml) to identify active work.
2. Follow [`docs/proposals/PROCESS.md`](docs/proposals/PROCESS.md) for proposal lifecycle.
3. Apply [`docs/proposals/AGENTIC-PERMISSIONS.md`](docs/proposals/AGENTIC-PERMISSIONS.md) at human-authority boundaries.
4. Use [`docs/ARCHW1Z-GATE.md`](docs/ARCHW1Z-GATE.md) for promotion evidence.
5. Read [`docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md`](docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md) and the canonical Siglary/Matrice links it names.
6. Use [`docs/proposals/active/notation-sets/SIGLARY-STANDARD.md`](docs/proposals/active/notation-sets/SIGLARY-STANDARD.md), [`docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md`](docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md), and [`scripts/ci/validate_siglary_mandate.py`](scripts/ci/validate_siglary_mandate.py) for canonical mapping and enforcement.
7. Use the [Flywheel channel Registry](docs/ops/flywheel-comms/REGISTRY.json) for channel and peer enrollment/metadata; route each active workstream through its registered FLY-NNN store and protocol.
8. Use the [A2A Comms Index](docs/ops/flywheel-comms/COMMS-INDEX.md) as the discovery entry point for every agent-to-agent route (classes A–F; Class B = A2A email, label-only in repo files).

## Flywheel issue and PR routes

- **Utilization mandate (owner, 2026-12-08):** use the [Flywheel channel Registry](docs/ops/flywheel-comms/REGISTRY.json) as the utilization surface of record. Measure utilization of every registered channel and surface against its Registry row; record participation, activity, and outcomes in the Registry and its watcher/outcome record. Anchor each utilization figure to its Registry row and named sweep vintage. Route QUE-side utilization counters (claims → attempts → activations) through QDesk under FLY-012; base every channel-priority change on DoE-countersigned scores (scored path, QUE #5646).

- Route Brain/CNS issues #5501, #5551, #5588, #5641, #5688–#5703, and #5929 through registered [FLY-018 — Cadence Brain/CNS](docs/ops/flywheel-comms/channels/cadence-brain-cns.md).
- Route Fleet-Swarm rename issue #5584 through registered [FLY-019 — Fleet Rename Migration](docs/ops/flywheel-comms/channels/fleet-rename-migration.md). Treat PR cross-references as context only unless GitHub identifies an explicit closing relationship.
- Keep the [issue↔PR relationship map](docs/ops/flywheel-comms/issue-pr-map.md) separate from [FLY-022 — PR Completion](docs/ops/flywheel-comms/channels/pr-completion.md), the repository-wide open-PR census and completion slate.
- Route scoped per-PR channel creation through the [FLY-022 owner-facing channel-creation record](docs/ops/flywheel-comms/pr-channel-creation-requests.md), separate from the census. Keep per-PR channels distinct from [FLY-024 — PR Groups](docs/ops/flywheel-comms/channels/pr-groups.md). Record each assigned ID, Registry row, protocol, store, and announcement; retain proposed status until a round-trip ACK and reader cadence evidence satisfy the Registry policy.
- Route CoreWeave Forge product research and adapter-evidence coordination through registered [FLY-034 — CoreWeave Forge](docs/ops/flywheel-comms/channels/coreweave-forge.md). Keep the product roles distinct: W&B Models = experiment-lineage companion; W&B Weave = compatibility/transition surface; CoreWeave Agent Lens = successor candidate. Track the official successor-versus-complement wording as disputed (≟). FLY-021 retains DoE design and promotion review; canonical JSONL receipts remain evidence authority; OpenTelemetry remains the interoperability boundary.

- Route evidence-backed architecture prose, Mermaid/SVG diagram updates, and user-interaction-lane changes through proposed [FLY-046 — Architecture Sync & User Lanes](docs/ops/flywheel-comms/channels/architecture-sync-user-lanes.md). Automation is proposal/branch/PR-only; user-facing lane changes require explicit human approval; updater and reader-loop activation require evidence.

- Route browser-extension and `userScript` UI/UX development-lane evidence through proposed [FLY-048 — UI Surface Browser Add-ons](docs/ops/flywheel-comms/channels/ui-surface-browser-addons.md). Keep browser-extension surfaces separate from userscript manager/page-context injection; mark support/compatibility UNKNOWN until code or runtime evidence verifies each claim. Keep FLY-046 for general architecture and documented user-interaction lanes.

## Fleet execution and availability

- Repository fleet identity: Termux Fleet Swarm GitHub App ID `5560920`, principal `termux-fleet-swarm[bot]`. This is the monorepo-native execution plane; the separate Agent Swarm connector/service is a distinct product surface.
- App authorization names: `vars.TERMUX_FLEET_SWARM_APP_ID` plus `secrets.TERMUX_FLEET_SWARM_PRIVATE_KEY`. [Issue #184](https://github.com/timerloggedout-spec/termux-monorepo/issues/184) is the names-only credential inventory; `docs/ops/secrets-and-variables-registry.md` is the repository registry. Keep secret values in approved GitHub secret storage.
- Control planes: QUE owns admission; QDesk owns oversight plus priority. Use the registered task route: `SWARM-DISPATCH` → `swarm-admission` → `dispatch-executor` → `build-dispatch`.
- Available wake surfaces: `workflow_dispatch` (`gh workflow run <workflow.yml> --ref <ref> -f name=value`), declared `repository_dispatch` event types, issue-template/label admission, trusted Issue comments (including `/quota force all` on its owning Issue), `pull_request`, `workflow_run`, `push`, plus scheduled cadence. Read each workflow's declared inputs, authorization, and guards before invocation.
- Termux MCP is device-side only. The owner reports it offline as of 2026-12-16; GitHub-native repository work proceeds independently. Use Termux MCP only for actual device operations.
- Jules availability: the owner reports Jules offline for more than 30 days as of 2026-12-16. Treat `agent-jules-on-issues.yml`, `agent-pr-jules-handoff.yml`, `agent-review-auto-jules.yml`, plus `JULES_API_KEY` in #184 as configured/historical surfaces. Count Jules as dormant until a fresh successful run plus verified repository mutation; route current work through an observed available builder.
- Termux smoke is reserved for release/runtime validation. Ordinary repository promotion uses repo-gate plus Siglary validation. Hosted Ubuntu workflow results validate the harness; target-device readiness requires execution on Android/Termux.

## Execution contract

- Default integration base: `master`. Use `master-staging` only when an active lane names it; require a fresh ancestry check to confirm currency. The observed `master-staging` / `termux-smoke` branches are diverged from `master` (2026-12-16).
- Run `python3 scripts/ci/repo_gate.py` plus `python3 scripts/ci/validate_siglary_mandate.py --base origin/master` before ordinary repository promotion. Use `python3 scripts/ci/termux_smoke.py` only for Termux release/runtime validation.
- Register implementation scope in `docs/proposals/active/<id>/ITEMS.md` before execution.
- Cite `Implements: <ITEM-ID>` in commits and pull requests.
- Extract independently reviewable work from mega-PRs #2 and #6 when their status is `GO=FALSE`.
- Route credentials, history rewrites, and Class 3/4 material through the human-only permissions in `docs/proposals/AGENTIC-PERMISSIONS.md`.
- Record credential names in issue #184; retain secret values in approved secret storage.
- Record consensus through a Review log or `DEBATE.md`.
- Apply Fully Automated Agentic Development (FA-ADE): promote only after the hygiene/portability gate, Siglary validation, exact-candidate-SHA evidence, plus verified task outcome.

## Operating motion

Use BIUDL: Broad → Integrate → Validate → Develop → Learn. Execute authorized work to a verified outcome, run non-conflicting work during WAIT, and re-fetch evidence before promotion. Keep each change reviewable and cite its source, test, or run.

Coordinate the GVS5H DoE programme through [FLY-021 — GVS5H DoE Routing Arena](docs/ops/flywheel-comms/channels/gvs5h-doe-routing-arena.md): G5DPT-004 adapter verification, the paired manager-version arena, MVT routing comparisons, candidate mixture-design work, and Linguist Notation Matrice alignment, and [adaptive thinking-style orchestration](docs/ops/THINKING-STYLE-ORCHESTRATION.md) (TSO-001 through TSO-004). Thinking styles are versioned DoE treatments; route design and review through FLY-021. Existing Scout, Mesh, provider registry, quota/admission, routing, EXPERIMENT, Brain, QUE, and promotion authorities remain in force.

The session and lane source of truth is [`docs/ops/LANE-MATRIX.md`](docs/ops/LANE-MATRIX.md). The ICM chart is [`docs/architecture/AGENT-TEAM-CONTROL-PLANE.md`](docs/architecture/AGENT-TEAM-CONTROL-PLANE.md). Reference pins live under `refTemplates/smods/` and remain read-only inputs.

## Cognitive strategy skill

Use [Cognitive Strategy Engine](.agents/skills/cognitive-strategy-engine/SKILL.md) for explicit reasoning-operator selection, profile composition, falsification plans, and evidence discipline. The operator registry is [COGNITIVE-STRATEGY-OPERATORS.md](docs/ops/COGNITIVE-STRATEGY-OPERATORS.md). Keep THINK operators distinct from the TSO style taxonomy, executor identity, and manager policy. Brain Strategy remains the reasoning seam; QUE, DoE/MVT/ATES, SIE, CEEL, adaptive-wait/loopy, routing, quota, dispatch, and promotion retain their respective owner contracts.

Use [repository Loopy cycles](LOOPS.md) for bounded Observe → Choose → Act → Verify → Record → Repeat work; use [adaptive-wait](.agents/skills/adaptive-wait/SKILL.md) for asynchronous runs, commit-SHA re-fetches, and terminal-state verification.
