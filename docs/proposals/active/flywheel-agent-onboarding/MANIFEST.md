---
id: flywheel-agent-onboarding
title: "Registry-driven Flywheel Agent onboarding and first-ACK reconciliation"
author: Cue
posted_at: 2026-12-09
source: source.md
status: executing
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
related_issues: []
related_prs: []
related_branches:
  - master
gates_required:
  - proposal-lifecycle
  - repo-gate
  - termux-smoke
---

# MANIFEST — flywheel-agent-onboarding

## Summary

Reconcile the owner-authorized Agent replies through the canonical Flywheel Registry, route confirmed scopes to exact channels, preserve pending state until channel evidence verifies, and operate one Registry-driven shared first-ACK watcher with fast event wakeups plus polling.

## Operator authorization

Operator direction received 2026-12-09: onboard every owned Agent; run one shared Registry-driven watcher; evolve tag/request filters; pair fast wakeups with polling; follow up individually for peers whose response remains pending; route confirmed scopes to exact matching lanes; create proposed channels for confirmed active unmatched scopes; retain uncertain roles as pending/unassigned; keep private contact details on approved private routes.

## Scope boundaries

- `docs/ops/flywheel-comms/REGISTRY.json` remains the channel and peer source of record.
- Existing exact channels remain authoritative; new channels start proposed and require protocol + participant round-trip under policy; peer reader cadence remains a separate evidence state.
- Peer first ACK, peer round-trip, reader-cadence proof, and channel establishment remain separate evidence states.
- Participant routing intent and first-ACK verification remain distinct; a pending participant may appear in the channel participant roster while the ACK request remains pending.
- One shared Registry-driven watcher serves every eligible channel; per-Agent runner count=0.
- FLY-005 JSONL carries Muse export/comms; repository documentation records registered routes and active surfaces.
- Public Registry, channel, and plan artifacts carry public peer names and evidence references only; private contact details stay on private A2A routes.
- Append-only stores, unrelated user changes, and separate Agent lanes remain preserved.

## Review and promotion

The operator authorized this bounded execution. Channel creation and joins follow the direct-commit rule in Flywheel POLICY. Watcher code follows the repository review, focused test, and same-SHA gate path.

## Work item

See [ITEMS.md](./ITEMS.md) for FWA-001 and its verification criteria.
