---
id: automata-linq-integration
title: "Automata LINQ Cloud — Research and CELL integration"
author: ChatGPT
posted_at: 2026-12-04
source: source.md
status: draft
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: requested
  - id: ChatGPT
    role: author-executor
    status: executing
related_prs: []
related_branches:
  - docs/automata-linq-research-cell-integration-20261204
related_repos:
  - https://github.com/timerloggedout-spec/termux-monorepo
  - https://github.com/timerloggedout-spec/cell-the-living-machine
  - https://github.com/Research-Astute/molecular-biology-research
  - https://github.com/search-astute-ly
  - https://www.automata.tech/
gates_required:
  - proposal-lifecycle
  - repo-gate
  - termux-smoke
---

# MANIFEST — automata-linq-integration

## Summary

Evaluate Automata LINQ Cloud as an optional laboratory-workflow planning and execution adapter for the Research & Intelligence lane and CELL: THE LIVING MACHINE. The integration centers on a vendor-neutral workflow contract, research provenance, simulated workcell planning, normalized lifecycle evidence, and a human-authorized boundary for physical execution. This proposal covers research, architecture, evaluation criteria, and a bounded proof-of-concept plan.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| timerloggedout-spec | operator-authorizer | requested | 2026-12-04 | Review vendor boundary, CELL scope, and physical execution controls |
| ChatGPT | author-executor | executing | 2026-12-04 | Research and planning artifact author |

## Review log

### 2026-12-04 — ChatGPT

- Disposition: commented
- Notes: Vendor documentation reviewed; proposal remains draft pending operator review and commercial/security diligence.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [ ] At least one non-author review recorded
- [ ] Status → accepted before execution merges
- [ ] PRs cite `Implements: <ITEM-ID>`
- [ ] Gates green on merge
- [ ] Closed + moved to `closed/` when terminal

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
- Integration contract: ./INTEGRATION.md
