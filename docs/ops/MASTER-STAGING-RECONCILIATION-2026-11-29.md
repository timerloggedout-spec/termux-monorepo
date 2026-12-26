# Master-staging reconciliation ledger — 2026-11-29

## Canonical refs

| Ref | SHA | Evidence |
|---|---|---|
| `master` | `a42665ee76791d2dbe2f5803acd9763400c6c0f3` | GitHub compare base commit |
| `master-staging` | `23026f13d7ad08ac7703cef0639fd76efa874fe1` | GitHub compare base commit |
| Merge base | `c3ea1e1c24a03b1b199e6c36521f4be9b367c733` | GitHub compare |
| `termux-smoke` | `521fa1a026ea60f92f35c7831816b407352a5018` | GitHub compare base commit |

## Branch comparison

GitHub compare `master-staging...master` reports:

| Measure | Value |
|---|---:|
| Staging-only commits | 56 |
| Master-only commits | 38,289 |
| Status | diverged |

The comparison direction is explicit: `master-staging` is the base and `master` is the head. Preserve both branch histories and use current-master extraction.

The separate `termux-smoke` branch is 6 commits ahead of `master` and 38,658 commits behind it, with merge base `d8cae701b7e62a589cf1303b94fe0435b7e00e36`. Keep Termux source history separate and extract only Termux-owned changes.

## Open PRs targeting master-staging

| PR | Source head | Base SHA | Files | Mergeable | Disposition |
|---|---|---|---:|---|---|
| [#5938](https://github.com/timerloggedout-spec/termux-monorepo/pull/5938) FOSS observability | `f5e6ee97584cec29b90b174c5efaf8ec0963a7e9` | current staging tip | 42 | yes | Extract after current-master overlap and evidence review; retain provider adapter work as its own scope. |
| [#5806](https://github.com/timerloggedout-spec/termux-monorepo/pull/5806) Siglary enforcement | `fe75630d25e4ef01994a7a22021b4e414f30bca6` | `4c77ced71766a464709118dc29718d05ca60759b` | 14 | yes | Extract enforcement and tests after current-master overlap review. |
| [#5683](https://github.com/timerloggedout-spec/termux-monorepo/pull/5683) Accessibility integration | `8eadabd85b14214940ddb05caedb18944240f892` | `1a5af217f3ef9815ce31068d547ad28b69dd8ac7` | 20 | yes | Extract pinned dependency and adapter after current-master and workflow-retirement review. |
| [#1569](https://github.com/timerloggedout-spec/termux-monorepo/pull/1569) MVT/DoE protocol | `ea16165266f7c8833fe5771b9a9c095fb4596e98` | `1a5af217f3ef9815ce31068d547ad28b69dd8ac7` | 5 | yes | Candidate for focused documentation extraction after source and scope verification. |
| [#1514](https://github.com/timerloggedout-spec/termux-monorepo/pull/1514) Antigravity operational pilot | `13f795adadcd41e020876196dfb4b30bc9e35c7d` | `1a5af217f3ef9815ce31068d547ad28b69dd8ac7` | 45 | yes | Keep isolated; preserve explicit device/runtime limitations and operator acceptance. |
| [#1498](https://github.com/timerloggedout-spec/termux-monorepo/pull/1498) Antigravity provisioning | `0a81e9b01c65c6fa550b837bd82ccdaf9c8cff2e` | `1a5af217f3ef9815ce31068d547ad28b69dd8ac7` | 14 | yes | Review with #1514 while retaining separate proposal items and acceptance. |
| [#48](https://github.com/timerloggedout-spec/termux-monorepo/pull/48) LLM API hub | `7839eeb7da8040ee22217f907867fabf62d6f160` | `e07568aeeca782bd711ca9b8fce381fc746abf96` | 73 | `false` | Split by component; inspect conflicts and current-master representation before extraction. |
| [#286](https://github.com/timerloggedout-spec/termux-monorepo/pull/286) Autonomous staging | `ec9fc82c61d2324656c931640f0facc7ba55a351` | `21ac9e3f0a68cfadad80196f6aa98f4da1460370` | 8 | `false` | Re-evaluate workflow and queue contracts; extract only after conflict resolution and exact-SHA validation. |

All eight PRs remain open. Their source heads remain available. Seven use older staging base SHAs; #5938 uses the current staging tip.

## Prior reconciliation PR #5844

- PR: https://github.com/timerloggedout-spec/termux-monorepo/pull/5844
- Head: `f64dada2de7fc1075f9e7ca627534d75dbc227c2`
- Original base SHA: `4ffbb5092a086bb67d33a440bebcda848e55d7ff`
- Scope: 69 files; 797 additions; 407 deletions; 4 commits.
- State: open, non-mergeable, stale against current master.
- Current review: 11 Devin findings; 9 inline threads remain unresolved in the review surface.

### Verified review findings to address

1. `she/learn.py`: evidence planning references undefined `ledger` rather than verification plan metadata.
2. `scripts/ci/engineering_health.py`: Markdown snapshot references removed `dg`.
3. `.github/workflows/termux-smoke.yml`: promotion queue and merge steward still require Termux smoke for general PRs.
4. `CLAUDE.md`: orchestration regression guard expects literal `dual gates`.
5. `.github/workflows/termux-smoke.yml`: Android submodule and connector-only changes escape smoke triggers.
6. `ml/pipelines/eval_lanes/native.py`: evaluation registry drops Termux smoke from the public contract.
7. `.github/workflows/repo-gate.yml`: test expectation uses `repo gate` while planner errors use `repo-gate`.
8. `scripts/dashboards/surface_feeds.py`: MoneyBall scoring fails to award applicable repo-gate credit without a Termux run.
9. `she/verify.py`: legacy verification mappings without scope metadata fail validation.
10. `docs/proposals/PROCESS.md`: branch target guidance conflicts with `CONTRIBUTING.md`.
11. `docs/proposals/active/continuous-capability-evolution-lab/MANIFEST.md`: proposal checklists retain a Termux requirement after gate scope changes.

Treat each finding as a verified review observation; validate against current master before porting a fix.

## Reconciliation policy

1. Keep `master` canonical.
2. Preserve `master-staging`, `termux-smoke`, and all source PR heads.
3. Extract coherent, validated changes onto fresh current-master branches.
4. Record source SHA, destination SHA, overlap, conflicts, and validation evidence.
5. Apply Termux smoke to Termux runtime, Android device, and Termux operational changes.
6. Keep quota, provider, general CI, and repository governance tests in their owning workflows.
7. Promote only after applicable gates pass on the exact candidate SHA.

## Current state

- Ref inventory: COMPLETE — refreshed 2026-11-29.
- Staging extraction: PENDING.
- Termux gate scope correction: PENDING.
- Bucket-headroom workflow separation: PENDING.
- Source branch preservation: VERIFIED by read-only branch and PR queries.
- Promotion: PENDING per-workstream validation.
