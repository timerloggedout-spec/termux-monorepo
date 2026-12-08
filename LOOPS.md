# Project Loopy cycles

## CoreWeave Forge evidence loop

A bounded loop for advancing CoreWeave Forge product research and adapter evidence through FLY-034; it stops when evidence is complete or the next action requires an external owner.

**Prompt:**

> Observe the live FLY-034 Registry row, protocol, append-only store, source SHAs, and official CoreWeave/W&B docs. Reconcile the disputed Weave-successor versus Agent-Lens-complement claims and verify trace continuity. Choose the highest-value open evidence gap. Act with one metadata-first, reversible change. Verify schema, peer/channel parity, provenance, and same-SHA CI. Record the result and remaining owner. Repeat with adaptive-wait; stop at success, idempotent, blocked, approval-required, exhausted, or stagnated.

**Cycle:** Observe → Choose → Act → Verify → Record → Repeat or stop.

**Terminal states:** `success` · `idempotent` · `blocked` · `approval-required` · `exhausted` · `stagnated`.

**Async companion:** [adaptive-wait skill](.agents/skills/adaptive-wait/SKILL.md). Bind each wait to the exact commit SHA and workflow/run identity; re-fetch before consequential actions.

**Saved:** 2026-12-05  
**Source:** project-provided Loopy Skill Documentation; adapted for FLY-034 on 2026-12-05.


## Opik FOSS source and pin loop

A bounded loop for admitting the full Opik source into the repository's metadata and implementation layers. It stops when the customized fork is pinned and validated, or when an external prerequisite owns the next action.

**Prompt:**

> Observe CCEL-009, PR #6054, the exact Opik upstream revision, the customized fork, Smods Gitlink, and current-head validation. Choose the highest-value open evidence gap. Make one reversible metadata, provenance, security, or compatibility change. Verify source/license preservation, graph and portfolio schemas, submodule URL/Gitlink parity, authenticated deployment boundary, and same-SHA CI. Record the result and remaining owner. Repeat with adaptive-wait; stop at success, idempotent, blocked, approval-required, exhausted, or stagnated.

**Cycle:** Observe → Choose → Act → Verify → Record → Repeat or stop.

**Terminal states:** `success` · `idempotent` · `blocked` · `approval-required` · `exhausted` · `stagnated`.

**Async companion:** [adaptive-wait skill](.agents/skills/adaptive-wait/SKILL.md). Bind each wait to PR #6051's immutable head SHA and workflow/run identity; re-fetch before consequential actions.

**Security boundary:** OSS self-hosted Opik defaults to `AUTH_ENABLED=false`; require a trusted network boundary or independent authentication proxy. Full-stack Termux support remains unverified.

**Saved:** 2026-12-05  
**Source:** operator-authorized Opik FOSS admission; CCEL-009.
