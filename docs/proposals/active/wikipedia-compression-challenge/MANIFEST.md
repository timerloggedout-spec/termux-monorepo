---
id: wikipedia-compression-challenge
title: "Wikipedia Lossless Compression Challenge — research, benchmark, and production lane"
author: ChatGPT
posted_at: 2026-11-29
source: source.md
status: executing
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
  - id: ChatGPT
    role: author-executor
    status: executing
related_issues: []
related_prs:
  - 5959
related_branches:
  - feat/wikipedia-compression-challenge
gates_required: [repo-gate, termux-smoke]
---

# MANIFEST — wikipedia-compression-challenge

## Summary

Integrate the TufaZip video and current Wikipedia compression competition into a reproducible research lane. Deliver a lossless benchmark runner, competitor registry, pinned read-only compressor references, reverse-engineering findings, a pre-registered DoE/MVT campaign, and a Research Astute evidence contract. Keep BYTE, STRUCTURE, LANGUAGE, and NOTATION measurements distinct; use exact reconstruction and competition-specific byte accounting as the admission gates.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|----|-------|
| timerloggedout-spec | operator-authorizer | accepted | 2026-11-29 | Operator directive authorizes production integration, research lanes, reference enrollment, DoE/MVT, and ICM/search work. |
| ChatGPT | author-executor | executing | 2026-11-29 | Research, implementation, and validation driver. |

## Review log

### 2026-11-29 — timerloggedout-spec

- Disposition: accepted
- Notes: Operator request explicitly authorizes the Wikipedia compression challenge integration and associated Linguist, Matrices, refTemplates, Reverse Engineering, Research Astute, and ICM workstreams.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [x] Operator authorization recorded in the review log
- [ ] Focused benchmark tests and JSON validation pass in CI via compression-benchmark-quality
- [ ] repo-gate and termux-smoke pass on the final PR head
- [ ] Full enwik9 reproduction has an independent decode receipt
- [ ] Research Astute organization-side repository publication is connected
- [ ] ICM map update lands through its documentation-only maintenance PR
- [ ] Proposal items reach terminal states with evidence

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
- Research index: `docs/research/wikipedia-compression/README.md`
- MVT campaign: `experiments/doe/wikipedia-compression-mvt/README.md`
- Implementation plan: `docs/superpowers/plans/2026-11-29-wikipedia-compression-challenge.md`
