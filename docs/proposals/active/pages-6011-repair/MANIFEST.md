# Pages 6011 Repair

**Status:** executing · Pages PR #56 open · monorepo evidence PR pending  
**Priority:** P1  
**Owner:** ChatGPT author/executor · timerloggedout-spec operator-authorizer

## Objective

Repair the existing GitHub Pages consumers identified by QUE #6011: root traffic loading, FLY-020 structured activity rendering, and stale Free-Tier session freshness presentation.

## Scope

- Pages source repository: timerloggedout-spec/timerloggedout-spec.github.io, branch chatgpt/pages-6011-repair.
- Canonical evidence repository: timerloggedout-spec/termux-monorepo.
- Related issues: #6011, #1588, #1592.
- Pages code PR: https://github.com/timerloggedout-spec/timerloggedout-spec.github.io/pull/56.

## Boundaries

- Preserve the Pages source repository as the deployment source; termux-monorepo gh-pages is not the served home.
- Preserve FLY-020 append-only JSONL history; repair the consumer.
- Preserve Free-Tier unknown/stale semantics; publish rows only after canonical Basksweep/EPS gates.
- Reuse existing HTTP LLM invocation, Moneyball and EPS evidence; add no telemetry source, poller or scheduler.
- Keep actual code validation, Actions execution, publication and promotion as separate states.

## Acceptance

1. Traffic requests use a root-relative URL, no-store, bounded timeout and explicit terminal error state.
2. Flywheel renderer supports canonical and legacy event shapes and safely renders object bodies.
3. Stale or unknown Free-Tier snapshots contribute no current headline totals and remain visibly stale/unknown.
4. Regression tests cover successful traffic load, timeout, structured/legacy activity, HTML escaping and stale/fresh empty feed states.
5. Free-Tier publication remains blocked until source identity, Basksweep, validation, public-safety, pricing and billing evidence are complete.
