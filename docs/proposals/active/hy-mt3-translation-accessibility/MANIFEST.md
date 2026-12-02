---
id: hy-mt3-translation-accessibility
title: "Hy-MT3 controlled translation, accessibility, and notation-preservation pilot"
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
related_prs: [5961]
related_branches:
  - feat/hy-mt3-ref-templates-20261129
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — hy-mt3-translation-accessibility

## Summary

Establish a reproducible Hy-MT3 pilot comparing the existing documentation workflow, Hy-MT3 default translation, and a constrained Hy-MT3 treatment. The pilot prioritizes notation preservation and accessibility while measuring semantic fidelity, terminology consistency, structural integrity, correction effort, and execution provenance. A typed reference registry provides stable links across sources, conditions, runs, artifacts, evaluations, evidence, and decisions.

## Approval and execution boundary

- Operator direction: accepted in the current conversation after review of the full proposal.
- Author/executor: ChatGPT.
- Integration target: master.
- Promotion: require proposal lifecycle, repo gate, Siglary validation, and Termux smoke evidence on the exact candidate SHA.
- Runtime model execution and production documentation publication remain separate, later work items.

## Canonical dependencies

- Root CLAUDE.md and docs/proposals/PROCESS.md.
- docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md.
- docs/ops/AGENT-TEAM-ORCHESTRATION.md.
- docs/architecture/AGENT-EVALUATION-FRAMEWORK.md.
- docs/icm/objects/knowledge/context-relationship-index.md.
- docs/ops/REFTEMPLATES-CONSOLIDATION.md and docs/ops/RESEARCH-INTEGRATION-LANE.md.
- Official Hy-MT3 project: https://github.com/Tencent-Hunyuan/Hy-MT3
- TransRubric project: https://github.com/Tencent-Hunyuan/TransRubric

## Review log

### 2026-11-29 — timerloggedout-spec

- Disposition: accepted
- Notes: Direct execution instruction followed the high-detail proposal and registry design. Implementation proceeds on an isolated feature branch.

## Checklist

- [x] Registered in docs/proposals/registry.yaml
- [x] ITEMS.md itemized
- [ ] Non-author implementation review recorded
- [ ] Required gates green on the exact PR head
- [ ] Pilot corpus and experiment manifest published
- [ ] Pilot execution and evaluation evidence recorded
- [ ] Decision recorded and proposal closed when all items reach terminal state

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
- Design: ../../../superpowers/specs/2026-11-29-hy-mt3-translation-accessibility-design.md
- Plan: ../../../superpowers/plans/2026-11-29-hy-mt3-translation-accessibility.md
- Registry: ../../../../config/ref_templates/registry.json
