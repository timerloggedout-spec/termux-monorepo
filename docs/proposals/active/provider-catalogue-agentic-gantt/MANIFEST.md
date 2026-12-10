---
id: provider-catalogue-agentic-gantt
title: "Provider catalogue gaps and evidence-gated DoE Agentic Gantt"
author: Cue
posted_at: 2026-12-09
source: source.md
status: posted
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: requested
  - id: Cue
    role: author+executor
    status: posted
related_prs: []
related_branches:
  - cue/provider-catalogue-agentic-gantt-20261209
related_proposals:
  - gantt-dependency-phases
  - provider-family-doe-observatory
  - free-llm-provider-prioritization
  - doe-live-method-competition
gates_required:
  - proposal-lifecycle
  - repo-gate
  - termux-smoke
---

# MANIFEST — provider-catalogue-agentic-gantt

## Summary

Post a dependency-ordered plan for provider-catalogue freshness and parity, account-specific quota/model evidence, dynamic DoE-pool validation, and evidence-bounded routing comparisons with adaptive allocation over the current eligible provider/model set. Make the adaptive endpoint harness the first prerequisite. Derive counts from current sources and preserve `89` as an owner-reported observation. Keep live DoE firing human-only and conditional on an admitted harness, fresh exact provider×model×account proof of `$0` entitlement and positive remaining quota, and explicit owner approval immediately before dispatch.

## Authorization boundary

The owner authorized synchronizing, committing, and pushing this proposal branch. Proposal acceptance, live-run approval, and GitHub Project reconciliation require separate decisions.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| Cue | author+executor | posted | 2026-12-09 | Posted on the authorized feature branch. |
| timerloggedout-spec | operator-authorizer | requested | | Human review requested; acceptance evidence pending. |

## Posting note

Keep this phase plan separate from the repository's default canonical dependency plan. Carry Project #1 metadata as a possible future reconciliation input; preserve Project issues and statuses unchanged during this sync. Hold live firing until its explicit evidence gates pass.

## Checklist (process)

- [x] Register in `docs/proposals/registry.yaml`
- [x] Itemize phases in `ITEMS.md`
- [ ] Record at least one non-author review
- [ ] Record proposal status as accepted before execution merges
- [ ] Cite `Implements: <ITEM-ID>` in each PR
- [ ] Pass required gates on merge
- [ ] Move the closed proposal to `closed/` at terminal state

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
- Separate plan: ../../../agentic/provider-catalogue-gap-gantt/dependency-phases.json
- Dependency graph: ../../../agentic/provider-catalogue-gap-gantt/dependency-phases.mmd
