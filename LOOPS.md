# Project Loopy cycles

## CoreWeave Forge evidence loop

A bounded loop for advancing CoreWeave Forge product research and adapter evidence through FLY-034; it stops when evidence is complete or the next action requires an external owner.

**Prompt:**

> Observe the live FLY-034 Registry row, protocol, append-only store, source SHAs, and official CoreWeave/W&B docs. Reconcile the disputed Weave-successor versus Agent-Lens-complement claims and verify trace continuity. Choose the highest-value open evidence gap. Act with one metadata-first, reversible change. Verify schema, peer/channel parity, provenance, and same-SHA CI. Record the result and remaining owner. Repeat with adaptive-wait; stop at success, clean no-op, blocked, approval-required, exhausted, or stagnated.

**Cycle:** Observe → Choose → Act → Verify → Record → Repeat or stop.

**Terminal states:** `success` · `clean no-op` · `blocked` · `approval-required` · `exhausted` · `stagnated`.

**Async companion:** [adaptive-wait skill](.agents/skills/adaptive-wait/SKILL.md). Bind each wait to the exact commit SHA and workflow/run identity; re-fetch before consequential actions.

**Saved:** 2026-12-05  
**Source:** project-provided Loopy Skill Documentation; adapted for FLY-034 on 2026-12-05.
