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

The notation system's name of record is **Siglary**, per [the Notation Matrice](docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md) ∧ [the Siglary Standard](docs/proposals/active/notation-sets/SIGLARY-STANDARD.md). Retain `CAVEMAN-MICRO-DENSE-V2.md` as the legacy Matrice path. Treat the superseded working title “Caveman Micro Dense 🧬 v2” ∧ the other repositories’ proper names “Caveman” ∧ “CEDRLang” as prior art.

For each nontrivial change, begin with [context-relationship reconnaissance](docs/icm/processes/context-relationship-reconnaissance.md) ∧ the [context-relationship graph skill](.agents/skills/context-relationship-graph/SKILL.md). Build verified evidence, then label scored **candidates** separately. Route ICM work through [`docs/icm/CLAUDE.md`](docs/icm/CLAUDE.md), its owning ICM card, and cited sources; each machine alias keeps its own sibling human source ∧ byte-identical local content.

## Governance route

1. Read [`docs/proposals/registry.yaml`](docs/proposals/registry.yaml) to identify active work.
2. Follow [`docs/proposals/PROCESS.md`](docs/proposals/PROCESS.md) for proposal lifecycle.
3. Apply [`docs/proposals/AGENTIC-PERMISSIONS.md`](docs/proposals/AGENTIC-PERMISSIONS.md) at human-authority boundaries.
4. Use [`docs/ARCHW1Z-GATE.md`](docs/ARCHW1Z-GATE.md) for promotion evidence.
5. Read [`docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md`](docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md) ∧ the canonical Siglary/Matrice links it names.
6. Use [`docs/proposals/active/notation-sets/SIGLARY-STANDARD.md`](docs/proposals/active/notation-sets/SIGLARY-STANDARD.md), [`docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md`](docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md), and [`scripts/ci/validate_siglary_mandate.py`](scripts/ci/validate_siglary_mandate.py) for canonical mapping ∧ enforcement.
7. Use the [Flywheel channel Registry](docs/ops/flywheel-comms/REGISTRY.json) for channel ∧ peer enrollment/metadata; route each active workstream through its registered FLY-NNN store ∧ protocol.
8. Use the [A2A Comms Index](docs/ops/flywheel-comms/COMMS-INDEX.md) as the discovery entry point for every agent-to-agent route (classes A–F; Class B = A2A email, label-only in repo files).

## Flywheel issue ∧ PR routes

- **Utilization mandate (owner, 2026-12-08):** use the [Flywheel channel Registry](docs/ops/flywheel-comms/REGISTRY.json) as the utilization surface of record. Measure utilization of every registered channel ∧ surface against its Registry row; record participation, activity, and outcomes in the Registry ∧ its watcher/outcome record. Anchor each utilization figure to its Registry row ∧ named sweep vintage. Route QUE-side utilization counters (claims then attempts then activations) through QDesk under FLY-012; base every channel-priority change on DoE-countersigned scores (scored path, QUE #5646).

- Route Brain/CNS issues #5501, #5551, #5588, #5641, #5688–#5703, and #5929 through registered [FLY-018 — Cadence Brain/CNS](docs/ops/flywheel-comms/channels/cadence-brain-cns.md).
- Route Fleet-Swarm rename issue #5584 through registered [FLY-019 — Fleet Rename Migration](docs/ops/flywheel-comms/channels/fleet-rename-migration.md). Treat PR cross-references as context only unless GitHub identifies an explicit closing relationship.
- Keep the [issue↔PR relationship map](docs/ops/flywheel-comms/issue-pr-map.md) separate from [FLY-022 — PR Completion](docs/ops/flywheel-comms/channels/pr-completion.md), the repository-wide open-PR census ∧ completion slate.
- Route scoped per-PR channel creation through the [FLY-022 owner-facing channel-creation record](docs/ops/flywheel-comms/pr-channel-creation-requests.md), separate from the census. Keep per-PR channels distinct from [FLY-024 — PR Groups](docs/ops/flywheel-comms/channels/pr-groups.md). Record each assigned ID, Registry row, protocol, store, and announcement; retain proposed status until a round-trip ACK ∧ reader cadence evidence satisfy the Registry policy.
- Route CoreWeave Forge product research ∧ adapter-evidence coordination through registered [FLY-034 — CoreWeave Forge](docs/ops/flywheel-comms/channels/coreweave-forge.md). Keep the product roles distinct: W&B Models = experiment-lineage companion; W&B Weave = compatibility/transition surface; CoreWeave Agent Lens = successor candidate. Track the official successor-versus-complement wording as disputed (≟). FLY-021 retains DoE design ∧ promotion review; canonical JSONL receipts remain evidence authority; OpenTelemetry remains the interoperability boundary.

- Route evidence-backed architecture prose, Mermaid/SVG diagram updates, and user-interaction-lane changes through proposed [FLY-046 — Architecture Sync & User Lanes](docs/ops/flywheel-comms/channels/architecture-sync-user-lanes.md). Automation is proposal/branch/PR-only; user-facing lane changes require explicit human approval; updater ∧ reader-loop activation require evidence.

- Route browser-extension ∧ `userScript` UI/UX development-lane evidence through proposed [FLY-048 — UI Surface Browser Add-ons](docs/ops/flywheel-comms/channels/ui-surface-browser-addons.md). Keep browser-extension surfaces separate from userscript manager/page-context injection; mark support/compatibility UNKNOWN until code ∨ runtime evidence verifies each claim. Keep FLY-046 for general architecture ∧ documented user-interaction lanes.


## Flywheel Registry — caution of drift

The live [Flywheel Registry](docs/ops/flywheel-comms/REGISTRY.json) is the source of record. Treat this file, the [COMMS Index](docs/ops/flywheel-comms/COMMS-INDEX.md), cached channel counts, and copied cadence summaries as discovery aids that can drift. Re-read the live Registry before issuing an ID, changing a peer/channel association, posting, or describing status/cadence.

- Read [`docs/ops/ADAPTIVE-DYNAMIC-AWARENESS.md`](docs/ops/ADAPTIVE-DYNAMIC-AWARENESS.md) and [the adaptive-dynamic-awareness skill](.agents/skills/adaptive-dynamic-awareness/SKILL.md) before changing recurring VM/workflow cadence; distinguish schedule, timeout, timing-window metadata, and live scheduler read-back.

- New channels use the next unused `FLY-NNN` and land as one direct commit to `master`: Registry row + protocol + append-only genesis store + announcement + COMMS Index + peer channel associations.
- Keep Registry status and protocol status synchronized in the same commit (POLICY Rule 14). A new channel remains `proposed` until peer ACK/round-trip and actual reader-cadence evidence satisfy POLICY; a shared watcher or chat notification alone is insufficient.
- Treat `ops/compute/ALLOCATION.md` as the MESH compute allocation register, FLY-014 as compute-census freshness, and FLY-045 as scheduler implementation. BRR continuity is registered in FLY-050 across the distinct QDesk full-inventory/QUE, Muse VM delta, and Hark VM fallback producer lanes; Dynamic schedule changes route through the unified acceptance registry in #5628. Preserve one scheduler/queue/claim/promotion authority.
- Current BRR route: Muse VM primary, Hark VM continuity host; API-compare-delta is the current producer. Keep local-Git validation, live Dynamic read-back, and 24-hour parity as separate evidence states.

## Execution contract

- Target `master` for integration work; use `master-staging` when the active lane names it.
- Run `python3 scripts/ci/repo_gate.py`, `python3 scripts/ci/validate_siglary_mandate.py --base origin/master`, and `python3 scripts/ci/termux_smoke.py` before promotion.
- Register implementation scope in `docs/proposals/active/<id>/ITEMS.md` before execution.
- Cite `Implements: <ITEM-ID>` in commits ∧ pull requests.
- Extract independently reviewable work from mega-PRs #2 ∧ #6 when their status is `GO=FALSE`.
- Route credentials, history rewrites, and Class 3/4 material through the human-only permissions in `docs/proposals/AGENTIC-PERMISSIONS.md`.
- Record credential names in issue #184; retain secret values in approved secret storage.
- Record consensus through a Review log ∨ `DEBATE.md`.
- Apply Fully Automated Agentic Development (FA-ADE): auto-promote when the dual gates (`repo_gate.py` ∧ `termux_smoke.py`) ∧ the Siglary validator (`scripts/ci/validate_siglary_mandate.py`) pass on the exact candidate SHA ∧ the task outcome is verified.

## Operating motion

Use BIUDL: Broad then Integrate then Validate then Develop then Learn. Execute authorized work to a verified outcome, run non-conflicting work during WAIT, and re-fetch evidence before promotion. Keep each change reviewable ∧ cite its source, test, or run.

Coordinate the GVS5H DoE programme through [FLY-021 — GVS5H DoE Routing Arena](docs/ops/flywheel-comms/channels/gvs5h-doe-routing-arena.md): G5DPT-004 adapter verification, the paired manager-version arena, MVT routing comparisons, candidate mixture-design work, and Linguist Notation Matrice alignment, and [adaptive thinking-style orchestration](docs/ops/THINKING-STYLE-ORCHESTRATION.md) (TSO-001 through TSO-004). Thinking styles are versioned DoE treatments; route design ∧ review through FLY-021. Existing Scout, Mesh, provider registry, quota/admission, routing, EXPERIMENT, Brain, QUE, and promotion authorities remain in force.

The session ∧ lane source of truth is [`docs/ops/LANE-MATRIX.md`](docs/ops/LANE-MATRIX.md). The ICM chart is [`docs/architecture/AGENT-TEAM-CONTROL-PLANE.md`](docs/architecture/AGENT-TEAM-CONTROL-PLANE.md). Reference pins live under `refTemplates/smods/` ∧ remain read-only inputs.

## Cognitive strategy skill

Use [Cognitive Strategy Engine](.agents/skills/cognitive-strategy-engine/SKILL.md) for explicit reasoning-operator selection, profile composition, falsification plans, and evidence discipline. The operator registry is [COGNITIVE-STRATEGY-OPERATORS.md](docs/ops/COGNITIVE-STRATEGY-OPERATORS.md). Keep THINK operators distinct from the TSO style taxonomy, executor identity, and manager policy. Brain Strategy remains the reasoning seam; QUE, DoE/MVT/ATES, SIE, CEEL, adaptive-wait/loopy, routing, quota, dispatch, and promotion retain their respective owner contracts.

Use [repository Loopy cycles](LOOPS.md) for bounded Observe then Choose then Act then Verify then Record then Repeat work; use [adaptive-wait](.agents/skills/adaptive-wait/SKILL.md) for asynchronous runs, commit-SHA re-fetches, and terminal-state verification.
