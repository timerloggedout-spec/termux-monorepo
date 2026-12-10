---
id: pages-llms-d3rp-storybook-11
title: "GitHub Pages evidence index, d3rp evaluation toggle, and Storybook 11 workflows"
author: Cue
posted_at: 2026-12-10
source: "Cue task request 2026-12-10"
status: executing
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
  - id: Cue
    role: author+executor
    status: executing
  - id: independent-reviewer
    role: reviewer
    status: accepted
related_issues: []
related_prs: [6108]
related_branches:
  - cue/storybook-d3rp-pages-20261210
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — pages-llms-d3rp-storybook-11

## Summary

Publish a repository-owned `apps/project-pages-hub/llms.txt` source to project Pages and the user-site root. Set its literal `d3rp` toggle OFF by default and ON for critical evaluations using current Agent Ready, public-source, Pages, or repository evidence; require timestamped provenance and preserve historical scores as historical. Record live route observations and the deployment-identity gap. Add four focused Storybook 11 skills with dedicated CLI invocation, installed-version checks, and explicit setup/upgrade approval gates.

## Scope and evidence

- Keep `/tribute/` as the canonical public operations dashboard.
- Describe `/help-wanted/` as a duplicate-content compatibility route that points to `/tribute/`; record technical redirect behavior as unverified until response evidence proves it.
- Publish the hand-owned site-root machine index from the repository source; limit orphan pruning to the three owned route subtrees plus the exact root file `llms.txt`.
- Keep Storybook packages, framework configuration, addons, and migration outside this change; add only the four repository skill wrappers and their registry entries.
- Record public API read `2026-12-10T18:43Z`: [publisher run #26049](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/48614388189) returned `completed` / `success`, source SHA `7809ba0dacc965a83c2c9d55d5d73979523a7c05`, `updated_at=2026-12-10T18:40:27Z`.
- Record user-site branch `main-landing-studysprint-link` at [commit `d75e530ff75605133ca992c49970314a73bcedab`](https://github.com/timerloggedout-spec/timerloggedout-spec.github.io/commit/d75e530ff75605133ca992c49970314a73bcedab), committed `2026-12-10T18:40:20Z`; its message binds dashboard source SHA `7809ba0dacc965a83c2c9d55d5d73979523a7c05`.
- Classify exact deployed page revision as PENDING; public content exposes source/feed identities, while the deployed artifact SHA remains unverified.
- Record [Agent Ready CLI scan](https://agent-ready.dev/docs/api) `Ib7Jqo6_bG`, completed `2026-12-10T18:40:31.747Z`: 8/8 discovered pages, Vercel 87 (`good`), llms.txt 100, accessibility 94, percentile 90/3,098. The page set excluded `/help-wanted/`; the new root index source remained unpublished, so classify this as a pre-change public baseline separate from d3rp-instruction validation.
- Apply `d3rp=ON` for this critical evaluation; retain `d3rp=OFF` as the source default.
- Keep the 2026-11-06 repository scores labeled as historical; record repeated markdown `Link`/content-negotiation failures and route-specific findings in the site map.

## Operator authorization

The owner task request authorizes this bounded repository implementation, task-branch commit, and push. Production Pages publication follows the existing workflow after normal integration. Storybook setup, installation, upgrade, automigration, or dependency changes require a separate explicit approval.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|----|-------|
| timerloggedout-spec | operator-authorizer | accepted | 2026-12-10 | Task scope and branch completion authorized. |
| Cue | author+executor | executing | 2026-12-10 | Implementing the registered items. |
| Independent reviewer | reviewer | accepted | 2026-12-10 | Full 16-file task branch reviewed; READY to integrate with 0 blockers. |

## Review log

### 2026-12-10 — Cue

- Disposition: implementation and delivery complete; PDS-001 through PDS-004 done
- Evidence: implementation commit `0fc0727e96545eb843258bf4e592133382d565ce`, PDS-004 completion commit `aba5ea5bd1430a694c0dbe48a7c3a6499f744828`, and prior gate-evidence commit `f856a37d69238ed29eb634ffcbb2e81700521634`; the final task-branch head passed the focused contract, proposal registry, Siglary, repository gate, Termux smoke, whitespace, embedded Python, and four skill validations.
- Delivery receipt: task branch `cue/storybook-d3rp-pages-20261210` was pushed and its remote SHA matched local HEAD; the original worktree's four staged paths retain patch SHA `92d3fcf24a1e5cc94008784493b0f1cd454432b6edb7c797d261105e76b38093`.
- Review: independent review of the full 16-file branch returned READY to integrate with 0 blockers (result relayed in the task handoff); reviewer status accepted. Deployed Pages artifact SHA remains PENDING for the normal publisher workflow.
- Non-blocking follow-ups: extend `tests/test_public_surface_reconciliation.cjs:106–109` to cover the mode/provenance/stale-evidence directives in `apps/project-pages-hub/llms.txt:10–14`; align `.agents/skills/github-pages-operator/SKILL.md:29–31` with Matrix assets staged by `.github/workflows/tribute-dashboard-deploy.yml:126–129`.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [x] At least one independent review recorded
- [x] Status → accepted before integration merges
- [x] PRs cite `Implements: <ITEM-ID>`
- [x] Gates green on the same candidate SHA
- [ ] Closed + moved to `closed/` when terminal

## Sources

- [Public site root](https://timerloggedout-spec.github.io/)
- [Canonical Tribute route](https://timerloggedout-spec.github.io/tribute/)
- [Help-wanted compatibility route](https://timerloggedout-spec.github.io/help-wanted/)
- [Project hub](https://timerloggedout-spec.github.io/termux-monorepo/)
- [Lane matrix](https://timerloggedout-spec.github.io/matrix/)
- [Root machine index](https://timerloggedout-spec.github.io/llms.txt)
- [Storybook 11 announcement](https://storybook.js.org/blog/storybook-11/)
- [Storybook 11 agent connection guide](https://storybook.js.org/docs/11/ai/connect)
- [Component docs](https://storybook.js.org/docs/11/ai/skills/component-docs) · [Write stories](https://storybook.js.org/docs/11/ai/skills/write-stories) · [Test stories](https://storybook.js.org/docs/11/ai/skills/test-stories) · [UI review](https://storybook.js.org/docs/11/ai/skills/ui-review)

## Links

- ITEMS: ./ITEMS.md
- Publisher: `.github/workflows/tribute-dashboard-deploy.yml`
- Route map: `docs/ops/SITE-MAP.md`
- Deployment evidence: `docs/DEPLOYMENT-LANES.md`
- Storybook short index: `SKILLS.md`
- Storybook full inventory: `docs/ops/SKILLS-INVENTORY.md`
