---
id: continuous-capability-evolution-lab
title: "Continuous Capability Evolution Laboratory — event-driven FOSS discovery, DoE comparison, and benefit compounding"
author: ChatGPT
posted_at: 2026-11-11
source: "Operator directive: compare Langfuse, PromptLayer, PostHog, Braintrust, Opik and FOSS alternatives; continuously discover novel capabilities; separate refTemplates metadata from full Smods implementation pins; use GitHub-native event paths; commit detailed implementation."
status: executing
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
related_issues: []
related_prs:
  - 5937
  - 6051
  - 6052
  - 6053
  - 6054
related_branches:
  - feat/ceel-continuous-capability-evolution-20261111
  - feat/sim-memory-crsi-20261127
  - feat/sim-memory-final-20261127
  - docs/opik-foss-evaluation-observability-20261205
  - docs/opik-foss-evaluation-observability-final-20261205
  - docs/opik-foss-evaluation-observability-ci-20261205
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — continuous-capability-evolution-lab

## Summary

CEEL is the continuous capability-discovery and evolution lane inside existing Integration Intelligence and the DoE family. It discovers candidate capabilities from FOSS and commercial projects, maps them to repository-owned consumers, compares alternatives and combinations, and propagates only verified improvements through the existing proposal/PR lifecycle.

The repository event plane, Integration Intelligence registry/event contract, DoE experiment record schema, ATES execution discipline, Delphi Oracle RFP process, and dual gates retain sole authority for orchestration, telemetry, integration registry, scheduling and promotion.

## Operator authorization

Operator directive received 2026-11-11: "Do everything high Detail at once. Get it committed. iDEAL documentation. MAXIMUM EFFORT. CLAUDE.md is entry. /continue". This authorizes the bounded documentation, schema, validator, and event-trigger integration in this branch. This proposal authorizes bounded repository artifacts; external account setup, paid inference, provider writes, deployment, secret creation, model routing changes, and production promotion require separate authorization.

## Scope extension — 2026-12-05

The operator authorized both Opik tracks: metadata in `refTemplates/` and the full customized FOSS implementation under `refTemplates/smods/`. The metadata/index layer records provenance and capability claims; Smods holds full source repositories, customized forks, submodules, symlinks, and reusable implementation/template material. CCEL-009 owns the separate Opik cohort and preserves the original four-factor CEEL design.

## Scope boundaries

- CLAUDE.md is the collaborator entry and links to this proposal's implementation map.
- `refTemplates/` holds metadata and navigation; `refTemplates/smods/` holds full source references, customized forks, submodules, symlinks, and reusable implementation/template material.
- docs/proposals/registry.yaml is the proposal index; this manifest and ITEMS are the work ledger.
- docs/integrations/registry.json remains the canonical integration inventory.
- docs/integrations/schemas/integration-event.schema.json remains the normalized integration event envelope.
- docs/ops/corpus/EXPERIMENT.schema.json remains the family run-record contract; this work reuses the existing experiment receipt.
- docs/ops/DOE-FAMILY.md remains the family structure record; MVT and ATES stay nested members.
- docs/ops/AGENT-EVALUATION-LANE-REGISTRY.md remains the evaluator lane registry; external platforms remain observational.
- GitHub-native events are the primary awareness path. Existing bounded reconciliation jobs remain recovery paths only.
- External provider capabilities are hypotheses until version-pinned documentation, runtime evidence, or reproducible tests verify them.
- Keep raw prompts, completions, credentials, private traces, and restricted customer data outside committed artifacts.
- SIM is optimizer-side improvement history; the existing evidence substrate remains the execution ledger and authority.

## Review and promotion

The operator authorized this scoped execution. Independent review and same-SHA repository gates remain required before merge or production promotion. Commit and PR state remains pending validation until same-SHA gates and review complete.

## Checklist

- [x] Proposal and work ledger created on implementation branch
- [x] Operator authorization recorded
- [x] CCEL-007 registered for the SIM adaptation
- [x] CCEL-008 registered for CoreWeave Forge product-surface comparison and FLY-034
- [x] CCEL-009 registered for Opik FOSS metadata, customized fork, Smods pin, and separate comparison cohort
- [x] W&B Models lineage, W&B Weave compatibility, and Agent Lens successor evidence recorded with the official relationship dispute (≟)
- [x] FLY-034 Registry row, protocol, append-only store, opening announcement, peer enrollment, and Muse watcher snapshot committed; live ticks and participant ACK pending
- [x] LOOPS.md cycle saved and CLAUDE.md adaptive-wait route added
- [x] SIM paper/reference record, schema, stdlib validator, bounded retrieval adapter, focused tests, and Termux smoke fixture committed
- [ ] Focused tests, proposal lifecycle, repo-gate, and Termux smoke pass on the same immutable master SHA
- [ ] Independent review recorded
- [ ] Evidence, limitations, and deferred runtime work reconciled
- [ ] Merge/promotion only under repository policy
- [ ] Runtime proposer/selector integration separately scoped and validated

## Links

- ITEMS.md
- docs/superpowers/specs/2026-11-11-continuous-capability-evolution-lab.md
- docs/superpowers/plans/2026-11-11-continuous-capability-evolution-lab.md
- docs/integrations/capability-opportunity-graph.json
- docs/integrations/PLATFORM-COMPARISON.md
- docs/superpowers/specs/2026-12-05-opik-foss-evaluation-observability.md
- docs/superpowers/plans/2026-12-05-opik-foss-evaluation-observability.md
- docs/superpowers/specs/2026-12-05-wandb-weave-observability-channel-design.md
- docs/superpowers/plans/2026-12-05-coreweave-forge-observability-channel.md
- LOOPS.md
- docs/ops/flywheel-comms/channels/coreweave-forge.md
