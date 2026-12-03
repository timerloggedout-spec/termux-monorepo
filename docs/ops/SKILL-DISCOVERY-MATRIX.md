# Skill Discovery Matrix — adaptive wait + evidence-led repo ops

**Discovery basis:** recursive Git tree of `master` at SHA `2327859f0b2432631177346e93492e67cdc7b3d2`, plus the session-scoped `.skill` attachments and supplied skill/loop references.

## Repository-native related skills

| Cluster | Skill | Path | Role |
|---|---|---|---|
| Wait/control | adaptive-wait | `.agents/skills/adaptive-wait/SKILL.md` | asynchronous cadence, stall detection, disjoint work, promotion boundary |
| Feedback | adaptive-feedback-cycle | `.agents/skills/adaptive-feedback-cycle/SKILL.md` | continuous observation, historical evaluation, feed-forward learning |
| Evidence/admin | evidence-led-monorepo-ops | `.agents/skills/evidence-led-monorepo-ops/SKILL.md` | current-state reconstruction, provenance, admin closeout |
| Review | review-loop | `.agents/skills/review-loop/SKILL.md` | review ingestion, repeated validation, attribution |
| Review UX | plan-canvas | `.agents/skills/plan-canvas/SKILL.md` | local annotated plan review; approval mirrored to Desk/Issue HITL |
| Relationships | context-relationship-graph | `.agents/skills/context-relationship-graph/SKILL.md` | verified/candidate relationship evidence |
| Reconciliation | production-reconciliation | `.github/skills/production-reconciliation/SKILL.md` | ref alignment and WAIT/VALIDATE/RE-FETCH |
| Measurement | action-effectiveness-ledger | `.github/skills/action-effectiveness-ledger/SKILL.md` | action-to-outcome measurement |
| Provenance | evidence-envelope | `.github/skills/evidence-envelope/SKILL.md` | normalized observation contract |
| Provenance | evidence-provenance | `.github/skills/evidence-provenance/SKILL.md` | shared evidence vocabulary |
| Orchestration | workflow-orchestration | `.github/skills/workflow-orchestration/SKILL.md` | modular Actions and retry discipline |
| Replay | evolutionary-replay | `.agents/skills/evolutionary-replay/SKILL.md` | bounded policy replay with preserved history |
| Evaluation | pr-evidence-evaluation | `.github/skills/pr-evidence-evaluation/SKILL.md` | current-SHA evidence quality |
| Evaluation | mvt-experiment | `.github/skills/mvt-experiment/SKILL.md` | controlled experiment lane |
| Discovery | find-skills | `.agents/skills/find-skills/SKILL.md` | external skill discovery/install guidance |

## Other repository-native skill files

The recursive tree contains 27 paths matching `**/SKILL.md` or `*.skill`: 25 `SKILL.md` files and 2 documentation mirrors. The repository tree currently contains **no tracked `.skill` archive**.

Agent-loadable paths also include: approxination-lane, blind-agent-evaluation, gemini-performance-psychology, github-pages-operator, tribute-lane, multivariate-doe, termux-monorepo, termux-monorepo-agentic-governance, and the Claude companion skill.

CI/production paths also include: github-pages-operator, forensic-recovery, pr-evidence-evaluation, and the evidence/provenance/action-effectiveness lanes listed above.

## Session-scoped `.skill` discoveries

Three uploaded `.skill` packages were inspected in this session:

- `termux-mcp-project-steward.skill` — constrained Termux/GitHub stewardship; read-only by default, isolated worktree discipline, explicit apply mode, and device-resource preflight.
- `context-relationship-graph.skill` — metadata-only evidence graph; exact-root querying, verified/candidate separation, and bounded historical collection.
- `context-relationship-graph_2.skill` — a second package with the same skill name and a newer-looking contract that adds timeline events, direct review/comment permalink resolution, and bounded file-review timelines.

Treat uploaded packages as provenance-bearing session evidence. Promote each package through the repository's source, version, scope, permission, overlap, maintenance, and owner-decision review.

## External candidate references supplied with this session

- **Loopy API / Loop Library Skill** — source export describes bounded Observe -> Choose -> Act -> Verify -> Record -> Repeat workflows, explicit terminal states, routes, and run receipts. Its lifecycle semantics map to adaptive-wait and production-reconciliation; API/catalog integrations remain separate candidates.
- **Google Jules skill/workflow references** — the supplied PDF describes directory-based skills, issue automation, PR review, test-driven development, subagent development, and VM setup. Preserve its reusable patterns as historical ecosystem research. Google's October 29, 2026 notice moved Jules to read-only after November 11 and scheduled wind-down for December 31, 2026; keep Jules-specific execution workflows historical. [Official Jules notice](https://jules.google/docs/changelog/2026-10-29).

## Adoption rule

Use the smallest repository-native skill that fills the evidence gap. If an external skill is considered, record source, version/commit, scope, permissions, overlap, maintenance evidence, and the smallest safe adaptation before adoption.

## Adopted session skills and Wingman

- `termux-mcp-project-steward.skill` → adopted as `.agents/skills/termux-mcp-project-steward/SKILL.md`; its two companion templates are restored under `.agents/skills/termux-mcp-project-steward/templates/`.
- `context-relationship-graph_2.skill` → adopted baseline for the repository relationship-graph contract; the tracked repository skill includes subsequent repository-specific extensions.
- The older `context-relationship-graph.skill` remains an earlier reference edition.
- Loopy bounded Observe → Choose → Act → Verify → Record → Repeat semantics are adapted into the repository-native WAIT loop.
- `timerloggedout-spec/Wingman_fork` is pinned at `a6d5cea2d48009b5555e138c8d6b8f620388fb1b` as a reference/customization/template resource.

## Current operating chain

adaptive-wait -> adaptive-feedback-cycle -> evidence-led-monorepo-ops -> review-loop -> context-relationship-graph -> production-reconciliation -> evidence envelope/provenance -> workflow/effectiveness measurement

Promotion remains downstream of current-SHA task-outcome verification and the repository's dual gates.

**Discovery note:** `SKILLS-INVENTORY.md` remains the repository navigator; this matrix is the focused discovery/audit companion for wait/evidence operations.

## Native orchestration treatment layer

| Cluster | Skill | Path | Role |
|---|---|---|---|
| Orchestration | orchestration-treatment-registry | `.agents/skills/orchestration-treatment-registry/SKILL.md` | normalize orchestration treatments and lifecycle receipts without parallel state machines |
| Orchestration contract | treatment schema | `docs/ops/ORCHESTRATION-TREATMENT.schema.json` | source/strategy/wait/retry/evidence/validation contract |
| Orchestration contract | receipt schema | `docs/ops/ORCHESTRATION-RECEIPT.schema.json` | shared execution-state/outcome/promotion projection |

External loop/framework material remains candidate pattern evidence until explicit schema mapping, bounded implementation, deterministic validation, evidence capture, and promotion.


## Recovered collaborative source inventory

The following uploads were inspected directly. SHA-256 values identify the supplied source artifacts and support later provenance checks.

| Source artifact | SHA-256 | Disposition |
|---|---|---|
| `termux-mcp-project-steward.skill` | `f17a523e0769582c8a142cb94491b978483a399a38873ad745a63aa29ebe7cf2` | Adopted; companion templates restored |
| `context-relationship-graph.skill` | `93ce1437c0c0eaa7684ae354f10c3713e68337c500f75b583a50b8d0b65f1c27` | Earlier reference edition |
| `context-relationship-graph_2.skill` | `6a22393e62d46febc87767a99caf537e93fc0c585420256988dd92aeae7340f0` | Adopted baseline; repository copy carries later extensions |
| `skill-loopy-api-loop-library-skill.json` | `72347107e69427a55f0ec21e2dffcad02bc67e09ea931331d3025128e8ca75b6` | Pattern source mapped to native wait/reconciliation contracts |
| `Awesome Jules Skills Actions and Workflows for GitHub Development.` | `52635bbcdf130f66ba0a63108817920cdad4e380b92f2927036147bc2d185049` | Historical ecosystem reference; service lifecycle supersedes runnable Jules examples |
| `Diagnose Routing Architecture.txt` | `6505bcef7d0c40525a763e66c3874e7f6d05ffd1a6ad203064f207405e87188a` | Team orchestration, agent attribution, and integrated-outcome measurement source |
| `Implement GitLab Sync Diagnosis.txt` | `bece5c5075b9c08f8e066ba818141a2715a9e6cd5e023a9d2fd3a0a84c9e1e2d` | Historical credential topology, synchronization-pair, and single-writer review diagnosis |
| `Notation Registry Proposal.txt` | `577fc56b5d7702b24579c8586dc9726687822976c8c2eaa057522335e7d08f8e` | WAIT/WATCH/RE-FETCH, watcher, and evidence-progression source |

The steward archive's embedded `SKILL.md` SHA-256 is `89d1946ee73155ab5569848ebe2100731e7d7a17e9b189b69dd8e380bd36d72b`, identical to the separately uploaded `termux-mcp-project-steward.SKILL.md`. The archive also supplied the two restored template files.
