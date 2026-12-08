# QUE #5646 — Nine-method Flywheel Registry priority comparison

**DRAFT ARM** · **QDesk / DoE countersign pending** · Scored cohort: **33 channels, FLY-001–FLY-033** · **FLY-034: UNSCORED-NEW** (enrolled 2026-12-05; outside cohort)  
**Decision state:** M1 remains binding · M2 remains shadow · M3–M5 remain comparative arms · M6 remains control · M7–M9 remain evidence-gated  
**Registry writes:** 0/34 priority objects · **Promotion:** ⏸

## ⌖ Executive determination

⊢ **M4 (#5646 amendment) is the leading DRAFT ARM candidate** on the comparable QUE-linked cohort. Tie-aware ordinal agreement: Spearman ρ=0.644; Kendall τᵦ=0.540; n=10. M1/M2/M3/M5: ρ=0.529; τᵦ=0.386; n=10. M6: ρ=0.000; τᵦ=0.000; n=5.

⊗ **The full 33-channel comparison remains coverage-limited.** M1–M5 rank 10/33 channels (30.3%); three are partial-linkage rows. M6 ranks 5/33 (15.2%). M7–M9 have 0/33 fully rankable channels.

⊢ **The full-cohort outcome leaders sit outside the QUE-linked scoring cohort:** FLY-003 export receipts, FLY-006 retirement merge, FLY-021 TSO-001 merge, FLY-015 implementation push, FLY-017 fix-contract push, FLY-020 verified registration, FLY-023 ACK/read proof. Their method state is UNSCORED / QUE linkage=∅; value remains outside this queue-scoring view.

⊬ **M4 remains a countersign candidate; DoE selection is pending.** Its B/U/E numeric terms have evidence coverage=∅ in the examined queue records; its current rank delta comes from the required-upgrade class for #5587. That class elevates FLY-013 and FLY-014 together; FLY-014 is a frozen census channel whose #5587 relationship is a fix-spec reference.

⊗ **The channel aggregate is incomplete.** POLICY defines highest-ranked open QUE item + blocker flags + open-item count. The current dispatch feed exposes item rank and state, while blocker flags/dependency edges are absent. Tables below therefore show the best-item ordering, linkage coverage, and open-count context; blocker tie-breaks remain UNOBSERVED.

⤵ **Recommended countersign posture:** retain M1 as binding; keep M2 as a v1-only shadow generation; use M4 as the leading review candidate after relation typing, blocker evidence, lease-state reconciliation, and DoE approval. Keep M3/M5 shadow, M6 control, and M7–M9 evidence-gated.

## 1. Scope, cohort, and source integrity

### Cohort lock — explicit accounting

| Cohort class | Channels | Count | Treatment |
|---|---|---:|---|
| Scored comparison cohort | FLY-001–FLY-033 | **33** | Full cohort denominator for each of M1–M9; method eligibility and rank coverage shown separately |
| Historical member | FLY-006 | 1 of 33 | Retired channel retained as historical ground-truth outcome; included in cohort denominator, method rankability depends on QUE linkage |
| Unscored-new | FLY-034 | **1** | Enrolled 2026-12-05; outside the scored cohort; shown for accounting only |

- Cohort basis is **33 scored channels (FLY-001–FLY-033), including retired FLY-006 as historical**. The phrase “scored cohort” defines the evaluation denominator; it does not imply every method can produce a numeric rank for every channel.
- FLY-034 is **UNSCORED-NEW**, enrolled 2026-12-05, and excluded from every method denominator and agreement statistic.
- Watcher stopped at **2026-12-03 23:02Z**. Registry snapshot watermark is **2026-12-03T18:44:55Z**. Both precede FLY-034 enrollment; the snapshot cannot establish post-enrollment watcher coverage for FLY-034.
- Current master Registry: 34 rows; FLY-034 is outside this 33-channel comparison. Current master Registry blob: f2015d29f5b1f2793276af339c30cf8d4c50348b.
- 33-row mirror snapshot: d4be673b564f81e45a43f7943733ff3336deba03. The 33 channel row objects in the mirror snapshot deep-match current master rows FLY-001–FLY-033: **33/33 equal**.
- The request's blob prefix 8cb1d1a1 resolves as a blob identifier; direct ref lookup returns 404. Cohort identity is cross-checked through the mirror snapshot and current master row equality.
- Current Registry updated remains 2026-12-03T18:44:55Z although FLY-034 was registered on 2026-12-05. Treat updated as a stale watermark; use row-level comparison and source commits.

### Current evidence watermarks

| Artifact | Observed | SHA / scope |
|---|---|---|
| Registry.json | 34 rows; updated 2026-12-03T18:44:55Z | f2015d29… |
| Flywheel feed.json | generated 2026-12-08T18:24:25Z | ec56d532… |
| QUE dispatch-state-feed.json | generated 2026-12-08T20:36:59Z; 110 items | 946a6b07… |
| issue-groups.jsonl | 22 lines; 19 groups; G-001 has 175 project-task members | 80b2efbf… |
| backup-relays.jsonl | 1,706 lines; 1,648 export records; six exports dated 2026-12-08 | 18ad1429… |
| QUE task_ranking.py | METHOD=que-task-rank/v1 | 27c7aa7e… |
| Flywheel POLICY.md | priority extension; optional priority object | 36a8b1b1… |
| QUE amendment #5646 | B/U/E and claim-order amendment | 514a4cdb… |

### Freshness and seals

- Dispatch feed: 110 rows = 66 escalated + 44 claimed; queued=0.
- Live claim census: ∅; the 35-item stale-label set remains recorded. The feed's 44 claimed states therefore require lease-stamp reconciliation.
- #6006 has a clean claim→conversion receipt and remains open; the current dispatch feed still classifies it as claimed.
- Watcher state: last native tick 2026-12-03T23:02Z. The 2026-12-08 stewardship sweep independently verified live channel totals.
- 33-channel cohort: 30 sealed files in the saved HASHES snapshot. The 2026-12-08 stewardship note reports 31 seals after FLY-034 enrollment; the additional seal aligns with the excluded FLY-034 row. Current HASHES mirror count remains 30.
- Privacy gate: zero email-pattern hits; two lines dropped by the feed sanitizer.
- Current Registry priority objects: 0/34. This document is an analytical shadow; QDesk remains the score publisher under POLICY.

## 2. Ground-truth rubric

This is a **provisional ordinal outcome benchmark**, derived from observed movement, state changes, seals, delivered outcomes, and blocker history. It is a countersign proposal; pre-existing Flywheel scalar=∅.

| Tier | Meaning | Evidence rule |
|---|---|---|
| T4 | Durable delivery / terminal state change | merged artifact, verified export stream, or completed retirement |
| T3 | Verified partial delivery / material movement | execution conversion, activation, ACK/read proof, branch fix push, or verified recovery artifact |
| T2 | Active work with material blocker / incomplete delivery | routed requests, failed conversion, stale census, zero-round tournament, or offline executor |
| T1 | Census / design / grouping output | verified inventory or design artifact without execution outcome |
| T0 | Genesis / reserved | initial registration only, or reserved channel with traffic=∅ |

### Ground truth across all 33 channels

| Tier | Channel | Observed record |
|---|---|---|
| T4 | FLY-003 · backup-relays-feed | 1,706-line export log; 1,648 export records; six 2026-12-08 exports carry publish commits and state hashes |
| T4 | FLY-006 · cue-work-comms | retired; 27-line archive preserved; retirement PR #5998 merged |
| T4 | FLY-021 · gvs5h-doe-routing-arena | TSO-001 PR #6033 merged; 12 in-scope lines after one watcher-repair cross-post |
| T3 | FLY-001 · que-dispatch | first clean claim→conversion receipt on #6006; 35 stale-label items; live_claims=∅; 147 release events across #5584/#5614; #5220 carries 571-cycle history |
| T3 | FLY-004 · mesh-probe-state | three probe-cycle exports; availability/probe evidence |
| T3 | FLY-005 · cue-comms | 36 lines; 14 in-scope export/backup-coordination lines; 16 off-scope + 6 borderline lines retained as historical scope evidence |
| T3 | FLY-009 · chatgpt-comms | nine lines; two T1 requests; PR #6017 draft open; physical-device evidence pending |
| T3 | FLY-011 · grok-comms | four lines; peer ACK and registration established; RFP #5918 routed to recon |
| T3 | FLY-013 · doe-stress-test | 18/89 fired; one activation; 71 unfired; verdict ledger remains frozen |
| T3 | FLY-015 · thub017-msm005-comparison | round-2 fix push: 15 files, head 42fa18f0; PR #1541 OPEN / UNMERGED |
| T3 | FLY-016 · backup-export-recovery | two verified export artifacts with manifests/hashes; three Cue staging failures; re-archive loop identified as root cause |
| T3 | FLY-017 · provider-catalogue-review | F1/F2 fix contracts applied to PR #5759; PR OPEN / UNMERGED |
| T3 | FLY-020 · devpost-mcp-connector | registration #3500275 verified; credit review pending |
| T3 | FLY-023 · techdebt-onboarding | first ACK + reader proof; Registry status established |
| T2 | FLY-002 · mesh-requests | three routed requests (#5554/#5714/#5715); only #5554 has a current dispatch rank |
| T2 | FLY-008 · swarms-doe-issue-trace | evidence-only; rename-tournament posts belong to FLY-019; admission/dispatch=∅ |
| T2 | FLY-010 · hark-comms | 68 lines; Hark runner offline; Hark-authored census=∅; executor blocked at both ends |
| T2 | FLY-012 · que-efficacy | baseline 0-for-1 conversion; Leg-4 sweep effectiveness unproven |
| T2 | FLY-014 · compute-census | 9,588 pool figure; 67 providers; 160 probes; source dated 2026-11-01; census frozen |
| T2 | FLY-019 · fleet-rename-migration | zero tournament rounds; 73 lease releases on #5584 |
| T1 | FLY-018 · cadence-brain-cns | one design line; EEG source=∅ |
| T1 | FLY-022 · pr-completion | eight lines; census of 603 open PRs; completion receipts=∅ |
| T1 | FLY-024 · pr-groups | 15 lines; 14 PR groups; completion receipts=∅ |
| T1 | FLY-033 · issue-groups | 22 lines; 801 true open issues; 19 groups; census/grouping only |
| T0 | FLY-007 · mistralai-comms | reserved; traffic=∅; #5905 feed rank=∅ |
| T0 | FLY-025 · pr-5503 | one genesis line; first cadence/ACK pending |
| T0 | FLY-026 · pr-5531 | one genesis line; first cadence/ACK pending |
| T0 | FLY-027 · pr-5709 | one genesis line; first cadence/ACK pending |
| T0 | FLY-028 · pr-5713 | one genesis line; first cadence/ACK pending |
| T0 | FLY-029 · pr-5741 | one genesis line; first cadence/ACK pending |
| T0 | FLY-030 · pr-5742 | one genesis line; first cadence/ACK pending |
| T0 | FLY-031 · pr-5801 | one genesis line; first cadence/ACK pending; one direct QUE link (#5588) |
| T0 | FLY-032 · pr-5986 | one genesis line; first cadence/ACK pending; one direct QUE link (#5641) |

## 3. QUE linkage and 33-channel coverage

M1–M5 use direct QUE issue references with current dispatch-feed rank evidence. Partial rows retain their unranked references in the denominator.

| Channel | QUE refs | Ranked / linked | M1–M5 | M6 | Ground-truth tier | Linkage note |
|---|---|---:|---|---|---|---|
| FLY-001 | 110 current dispatch rows | 110/110 | RANKED | RANKED | T3 | queue-native execution channel |
| FLY-002 | #5554, #5714, #5715 | 1/3 | PARTIAL | RANKED | T2 | #5714/#5715 absent from dispatch feed |
| FLY-003 | ∅ | 0/0 | UNSCORED | UNSCORED | T4 | export lane |
| FLY-004 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | probe lane |
| FLY-005 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | comms/export coordination |
| FLY-006 | ∅ | 0/0 | UNSCORED | UNSCORED | T4 | retired archive |
| FLY-007 | #5905 | 0/1 | UNSCORED | UNSCORED | T0 | reserved; feed rank=∅ |
| FLY-008 | ∅ | 0/0 | UNSCORED | UNSCORED | T2 | evidence-only cross-references |
| FLY-009 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | T1 requests / PR refs; PR queue feed=∅ |
| FLY-010 | ∅ | 0/0 | UNSCORED | UNSCORED | T2 | comms coordination; #5587 is cross-post context |
| FLY-011 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | ACK/RFP channel |
| FLY-012 | #5646, #5614 | 2/2 | RANKED | RANKED | T2 | efficacy program + acceptance instance |
| FLY-013 | #5587 | 1/1 | RANKED | CLAIMED-EXCLUDED | T3 | required-upgrade task |
| FLY-014 | #5587 | 1/1 | RANKED | CLAIMED-EXCLUDED | T2 | #5587 is a fix-spec reference |
| FLY-015 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | PR #1541; PR queue feed=∅ |
| FLY-016 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | recovery evidence channel |
| FLY-017 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | PR #5759; PR queue feed=∅ |
| FLY-018 | #5929, #5641 | 1/2 | PARTIAL | CLAIMED-EXCLUDED | T1 | #5929 lacks dispatch rank; #5641 ranked |
| FLY-019 | #5584 | 1/1 | RANKED | RANKED | T2 | rename-tournament queue item |
| FLY-020 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | #1729 is target-brief context |
| FLY-021 | ∅ | 0/0 | UNSCORED | UNSCORED | T4 | merged DoE PR; QUE linkage=∅ |
| FLY-022 | ∅ | 0/0 | UNSCORED | UNSCORED | T1 | PR census; PR queue feed=∅ |
| FLY-023 | ∅ | 0/0 | UNSCORED | UNSCORED | T3 | onboarding/reader proof |
| FLY-024 | ∅ | 0/0 | UNSCORED | UNSCORED | T1 | PR grouping; PR queue feed=∅ |
| FLY-025 | ∅ | 0/0 | UNSCORED | UNSCORED | T0 | PR-only genesis; PR queue feed=∅ |
| FLY-026 | ∅ | 0/0 | UNSCORED | UNSCORED | T0 | PR-only genesis; PR queue feed=∅ |
| FLY-027 | ∅ | 0/0 | UNSCORED | UNSCORED | T0 | PR-only genesis; PR queue feed=∅ |
| FLY-028 | ∅ | 0/0 | UNSCORED | UNSCORED | T0 | PR-only genesis; PR queue feed=∅ |
| FLY-029 | ∅ | 0/0 | UNSCORED | UNSCORED | T0 | PR-only genesis; PR queue feed=∅ |
| FLY-030 | ∅ | 0/0 | UNSCORED | UNSCORED | T0 | PR-only genesis; PR queue feed=∅ |
| FLY-031 | #5588 | 1/1 | RANKED | CLAIMED-EXCLUDED | T0 | one direct QUE issue among PR context refs |
| FLY-032 | #5641 | 1/1 | RANKED | CLAIMED-EXCLUDED | T0 | one direct QUE issue among PR context refs |
| FLY-033 | G-001 project-task group: 175 refs | 101/175 | PARTIAL | RANKED | T1 | census membership; FLY-001 retains execution |

**Coverage:** M1–M5 = 10/33 ranked; 3 partial; 23 QUE-linkage unscored. M6 = 5/33 ranked; five additional linked channels are excluded by the published claimed-state filter. M7–M9 = 0/33 fully rankable.

## 4. Method definitions and ranked tables

### M1 — v1 binding

**Method:** que-task-rank/v1. The implementation scores tier, wall proximity, capped age, and dispatch state. Current feed scores are used as published.

| Rank | Channel | Best QUE item | P_v1 | Global item rank | Open refs | Coverage |
|---:|---|---|---:|---:|---:|---:|
| 1= | FLY-001 | #5001 | 2023.133 | 1 | 110 | 110/110 |
| 1= | FLY-033 | #5001 | 2023.133 | 1 | 175 | 101/175 |
| 3 | FLY-002 | #5554 | 75.271 | 44 | 3 | 1/3 |
| 4 | FLY-019 | #5584 | 75.247 | 47 | 1 | 1/1 |
| 5 | FLY-012 | #5614 | 74.033 | 54 | 2 | 2/2 |
| 6= | FLY-013 | #5587 | 35.211 | 95 | 1 | 1/1 |
| 6= | FLY-014 | #5587 | 35.211 | 95 | 1 | 1/1 |
| 8 | FLY-031 | #5588 | 35.202 | 96 | 1 | 1/1 |
| 9= | FLY-018 | #5641 | 23.564 | 101 | 2 | 1/2 |
| 9= | FLY-032 | #5641 | 23.564 | 101 | 1 | 1/1 |

rank_basis: best open item rank + blocker flags + open count. blocker_flags=UNOBSERVED; ties remain unresolved pending blocker evidence. FLY-033's 175 census members make it inherit the same top item as FLY-001.

### M2 — v2 DoE-countersigned shadow

**Formula:** S_v2 = 0.75P_v1 + 0.15D + 0.10A. D=dependency-phase evidence; A=AST snapshot evidence.

Current D/A coverage is 0 for the scored cohort. The shadow therefore records a v1-only generation at 75% nominal weight; D/A remain UNAVAILABLE, with zero-imputation=∅.

| Rank | Channel | S_v2 v1-only shadow | D coverage | A coverage | Result |
|---:|---|---:|---:|---:|---|
| 1= | FLY-001 | 1517.34975 | 0 | 0 | v1-only |
| 1= | FLY-033 | 1517.34975 | 0 | 0 | v1-only |
| 3 | FLY-002 | 56.45325 | 0 | 0 | v1-only |
| 4 | FLY-019 | 56.43525 | 0 | 0 | v1-only |
| 5 | FLY-012 | 55.52475 | 0 | 0 | v1-only |
| 6= | FLY-013 | 26.40825 | 0 | 0 | v1-only |
| 6= | FLY-014 | 26.40825 | 0 | 0 | v1-only |
| 8 | FLY-031 | 26.40150 | 0 | 0 | v1-only |
| 9= | FLY-018 | 17.67300 | 0 | 0 | v1-only |
| 9= | FLY-032 | 17.67300 | 0 | 0 | v1-only |

**Agreement:** exact M1 order. M2 contributes zero independent rank signal until D/A artifacts arrive.

### M3 — v1 + leverage L shadow

**L dimensions:** bucket relief · items unblocked · lanes restored. The #5309 calibration ruling stamps the Actions-clog fix as the leverage head while its breach remains live. L has an owner-stamped class; a numeric L weight is still unspecified.

| Rank | Channel | M3 head item | L class | M1 base channel rank | Result |
|---:|---|---|---|---:|---|
| 1= | FLY-001 | #5309 | L-HEAD | 1= | channel rank unchanged |
| 1= | FLY-033 | #5309 | L-HEAD | 1= | census-linked duplicate |
| 3 | FLY-002 | #5554 | UNSTAMPED | 3 | M1 order |
| 4 | FLY-019 | #5584 | UNSTAMPED | 4 | M1 order |
| 5 | FLY-012 | #5614 | UNSTAMPED | 5 | M1 order |
| 6= | FLY-013 | #5587 | UNSTAMPED | 6= | M1 order |
| 6= | FLY-014 | #5587 | UNSTAMPED | 6= | M1 order |
| 8 | FLY-031 | #5588 | UNSTAMPED | 8 | M1 order |
| 9= | FLY-018 | #5641 | UNSTAMPED | 9= | M1 order |
| 9= | FLY-032 | #5641 | UNSTAMPED | 9= | M1 order |

M3 changes the selected item inside FLY-001/033 from #5001 to #5309; the channel order remains unchanged because both channels already occupy rank 1. L remains shadow-only.

### M4 — #5646 amendment

**Additive terms:** B=+250 (stalled item blocks a queued item/live breach); U=+150 (completion clears a stamped blocker for head-of-order/wall-bound work); E=+100 (completion opens/enables a capability). Combined B/U/E cap: +400. Evidence gates: stamped blocks/dependency edge; direct blocker-clear edge; explicit opens/enables scope line.

**Claim order:** L-head → required-upgrade → imminent-wall class (≥1000) → escalated band → v1 score. Required-upgrade includes endpoint enrollment/activation work under #5587. Lease control: third release cycle escalates; zero-execution claim is void; builder dispatch receipt or explicit HOLD-cause is required; heartbeat maintains the lease.

| Rank | Channel | Governing item | Class | B/U/E uplift | Result |
|---:|---|---|---|---:|---|
| 1= | FLY-001 | #5309 | L-HEAD | UNPROVEN / +0 applied | top |
| 1= | FLY-033 | #5309 | L-HEAD | UNPROVEN / +0 applied | census-linked duplicate |
| 3= | FLY-013 | #5587 | REQUIRED-UPGRADE | UNPROVEN / +0 applied | promoted |
| 3= | FLY-014 | #5587 | REQUIRED-UPGRADE | UNPROVEN / +0 applied | promoted via fix-spec link |
| 5 | FLY-002 | #5554 | ESCALATED | UNPROVEN / +0 applied | next band |
| 6 | FLY-019 | #5584 | ESCALATED | UNPROVEN / +0 applied | next band |
| 7 | FLY-012 | #5614 | ESCALATED | UNPROVEN / +0 applied | next band |
| 8 | FLY-031 | #5588 | V1 FALLBACK | UNPROVEN / +0 applied | v1 order |
| 9= | FLY-018 | #5641 | V1 FALLBACK | UNPROVEN / +0 applied | v1 order |
| 9= | FLY-032 | #5641 | V1 FALLBACK | UNPROVEN / +0 applied | v1 order |

**B/U/E evidence status:** the examined linked issue scopes (#5309, #5554, #5584, #5587, #5614, #5641, #5646, #5588, #5929) explicit blocks/opens/enables stamps=∅. Gantt dependency-edge field=∅. Treat B/U/E as UNPROVEN; applied uplift=0. The current code remains que-task-rank/v1; M4 is a policy-order simulation; method-version materialization=∅.

**Divergence:** FLY-014 rises with FLY-013 because both reference #5587. The FLY-014 relationship is a fix-spec reference; direct task ownership and dependency links require distinct relation types.

### M5 — Leg-4 claim-order

**Per-pass order:** L-head → escalated band → DoE v1 score. Required-upgrade is absent from this earlier Leg-4 ordering.

| Rank | Channel | Governing item | Band | Result |
|---:|---|---|---|---|
| 1= | FLY-001 | #5309 | L-HEAD | top |
| 1= | FLY-033 | #5309 | L-HEAD | census-linked duplicate |
| 3 | FLY-002 | #5554 | ESCALATED | v1 within band |
| 4 | FLY-019 | #5584 | ESCALATED | v1 within band |
| 5 | FLY-012 | #5614 | ESCALATED | v1 within band |
| 6= | FLY-013 | #5587 | V1 FALLBACK | post-escalated |
| 6= | FLY-014 | #5587 | V1 FALLBACK | post-escalated |
| 8 | FLY-031 | #5588 | V1 FALLBACK | v1 order |
| 9= | FLY-018 | #5641 | V1 FALLBACK | v1 order |
| 9= | FLY-032 | #5641 | V1 FALLBACK | v1 order |

The published v1 state component already adds +40 for escalated items, so M5 preserves the M1 channel order on this cohort. The record carries Leg-4 effectiveness as unproven; the 0-for-1 efficacy baseline and missing per-pass conversion counters keep this arm counterfactual.

### M6 — age-only control

The code's age-only comparator sorts **unclaimed rows only** by age_min descending. Current feed state: 66 escalated / 44 claimed. The live claim census is ∅, so the claimed-state filter excludes stale lease rows from this control.

| Rank | Channel | Oldest eligible item | Age (min) | Global age rank |
|---:|---|---|---:|---:|
| 1= | FLY-001 | #4077 | 51,315.8 | 1 |
| 1= | FLY-033 | #4077 | 51,315.8 | 1 |
| 3 | FLY-002 | #5554 | 30,473.9 | 38 |
| 4 | FLY-019 | #5584 | 30,453.1 | 41 |
| 5 | FLY-012 | #5614 | 29,404.5 | 48 |

**M6 eligible cohort:** 5/10 QUE-linked channels. FLY-013 (#5587), FLY-014 (#5587), FLY-018 (#5641), FLY-031 (#5588), and FLY-032 (#5641) are CLAIMED-EXCLUDED under the published feed state. Lease-stamp reconciliation is a prerequisite for a fair age-only control.

### M7 — v3 compounding

**Candidate model:** six-dimensional benefit vector with weights 20/20/20/15/15/10; seven normalized cost dimensions; confidence-adjusted realization; FCE observation required.

| Cohort | Eligible | Result |
|---|---:|---|
| FLY-001–FLY-033 | 0/33 | FCE observation set=∅; combined M7 rank=∅ |

PR #5616 remains OPEN / UNMERGED. Repository search surfaced FCE observation identifiers=0. Keep v1 fallback rows in a separate cohort; M1 fallback order remains the fallback reference; combined M7 ranking=∅.

### M8 — #5641 System1 / System2

**Composition:** System1 classifies claim-class, HOLD-cause, and admission completeness; high-F1 classifiers act on clear cases; low-F1/uncertain cases route to System2 scored audit.

| Evidence | Observed signal | Coverage state |
|---|---|---|
| #5641 | claim-class=executor | manual/stamped class; classifier provenance absent |
| #5929 | intake-incomplete | admission signal; classifier provenance absent |
| #5587 | placement_failed; claim-class=∅ | System2 audit candidate |
| Classifier F1 register | live-2 0.985; tier1 0.962; nc-1 0.753; bf-1 0.330 | model-to-item mapping absent |

**Eligible full ranking:** 0/33. The current evidence contains useful class labels, while classifier ID/confidence/F1 provenance and full-cohort System1 outputs remain unavailable. M8 is a composition contract; independent scalar ranker=∅ in this evidence state.

### M9 — value-recognition proposed

| Proposed term | Current evidence | Coverage |
|---|---|---|
| Unblocking count | #6006 clean conversion; #5587 one activation | partial event evidence; causal attribution absent |
| Stall-hours prevented vs failure-class baseline | baseline=∅ | unavailable |
| Intake-latency delta | comparable timestamp series=∅ | unavailable |
| Pre-score coverage | complete System1→System2 consumption map=∅ | unavailable |

**Eligible full ranking:** 0/33. Formula weights and DoE ruling remain pending; retain M9 as a proposal arm.


## 4A. Full 33-channel × 9-method disposition matrix

**Reading rule:** every one of the 33 channels is represented under every method. Numeric rank = method produced a rank from available inputs; **U** = unscored with the method-specific reason shown in the status column. M1–M5 rank 10/33 (with three partial-linkage cases among those ten); M6 ranks 5/33; M7–M9 rank 0/33. FLY-034 appears separately below and is outside the denominator.

| Channel | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | M9 | Ground truth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| FLY-001 | 1= | 1= | 1= | 1= | 1= | 1= | U | U | U | T3 |
| FLY-002 | 3 | 3 | 3 | 5 | 3 | 3 | U | U | U | T2 |
| FLY-003 | U | U | U | U | U | U | U | U | U | T4 |
| FLY-004 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-005 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-006 | U | U | U | U | U | U | U | U | U | T4 |
| FLY-007 | U | U | U | U | U | U | U | U | U | T0 |
| FLY-008 | U | U | U | U | U | U | U | U | U | T2 |
| FLY-009 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-010 | U | U | U | U | U | U | U | U | U | T2 |
| FLY-011 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-012 | 5 | 5 | 5 | 7 | 5 | 5 | U | U | U | T2 |
| FLY-013 | 6= | 6= | 6= | 3= | 6= | U | U | U | U | T3 |
| FLY-014 | 6= | 6= | 6= | 3= | 6= | U | U | U | U | T2 |
| FLY-015 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-016 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-017 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-018 | 9= | 9= | 9= | 9= | 9= | U | U | U | U | T1 |
| FLY-019 | 4 | 4 | 4 | 6 | 4 | 4 | U | U | U | T2 |
| FLY-020 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-021 | U | U | U | U | U | U | U | U | U | T4 |
| FLY-022 | U | U | U | U | U | U | U | U | U | T1 |
| FLY-023 | U | U | U | U | U | U | U | U | U | T3 |
| FLY-024 | U | U | U | U | U | U | U | U | U | T1 |
| FLY-025 | U | U | U | U | U | U | U | U | U | T0 |
| FLY-026 | U | U | U | U | U | U | U | U | U | T0 |
| FLY-027 | U | U | U | U | U | U | U | U | U | T0 |
| FLY-028 | U | U | U | U | U | U | U | U | U | T0 |
| FLY-029 | U | U | U | U | U | U | U | U | U | T0 |
| FLY-030 | U | U | U | U | U | U | U | U | U | T0 |
| FLY-031 | 8 | 8 | 8 | 8 | 8 | U | U | U | U | T0 |
| FLY-032 | 9= | 9= | 9= | 9= | 9= | U | U | U | U | T0 |
| FLY-033 | 1= | 1= | 1= | 1= | 1= | 1= | U | U | U | T1 |

**U reason by method:** M1–M5: no direct QUE-ranked item in the dispatch feed (including partial references without a dispatch rank); M6: no eligible unclaimed ranked item or claimed-state exclusion; M7: FCE observation set empty; M8: full-cohort System1/System2 classifier outputs and provenance unavailable; M9: pre-registered weights and complete value-recognition measures unavailable. For M1–M5, FLY-002, FLY-018, and FLY-033 have partial linkage; ranks derive from the ranked subset, not the unranked references. FLY-007 has a QUE reference (#5905) with no current dispatch rank and remains U.

| Outside-cohort row | Enrollment | M1–M9 disposition | Reason |
|---|---|---|---|
| FLY-034 | 2026-12-05 | **UNSCORED-NEW** | Outside FLY-001–FLY-033; enrollment postdates watcher stop and Registry snapshot watermark |


## 5. Agreement and divergence

### Ground-truth tiers on the 10-channel scored cohort

| Tier | Channels |
|---|---|
| T3 | FLY-001, FLY-013 |
| T2 | FLY-002, FLY-012, FLY-014, FLY-019 |
| T1 | FLY-018, FLY-033 |
| T0 | FLY-031, FLY-032 |

Tie-aware agreement uses average ranks; higher ground-truth tier is better, lower method rank is better.

| Method | Spearman ρ | Kendall τᵦ | n | Interpretation |
|---|---:|---:|---:|---|
| M1 | 0.529 | 0.386 | 10 | binding baseline |
| M2 | 0.529 | 0.386 | 10 | identical to M1; D/A coverage=0 |
| M3 | 0.529 | 0.386 | 10 | L-head changes item selection; channel order unchanged |
| M4 | **0.644** | **0.540** | 10 | leading comparable arm; required-upgrade class improves alignment |
| M5 | 0.529 | 0.386 | 10 | identical channel order to M1 on current feed |
| M6 | 0.000 | 0.000 | 5 | age-only control; claimed-state exclusion dominates |
| M7 | ∅ | ∅ | 0 | FCE coverage=0 |
| M8 | ∅ | ∅ | 0 | classifier cohort incomplete |
| M9 | ∅ | ∅ | 0 | proposal terms lack full measurements/weights |

### Sensitivity: FLY-033 census-membership exclusion

FLY-033 is explicitly census/grouping-only; FLY-001 and QUE retain execution. If G-001 group membership is treated as census membership rather than direct task ownership, FLY-033 leaves the direct-work cohort.

| Method | Spearman ρ, n=9 | Kendall τᵦ, n=9 |
|---|---:|---:|
| M1/M2/M3/M5 | 0.731 | 0.583 |
| M4 | **0.890** | **0.778** |

This sensitivity confirms that relation typing is material to the comparison. The current POLICY queue_refs[] shape carries issue IDs without an ownership/dependency/census relation field.

### Convergence

- M1/M2/M3/M5 produce the same channel order on the scored cohort.
- M2 contributes a scalar v1-only shadow while D/A coverage=0.
- M3 elevates #5309 to L-head inside FLY-001/033; channel ranks remain tied at 1.
- M5's escalated band is already represented in M1's +40 escalated-state component; current channel order remains stable.
- M4 adds the required-upgrade class and moves FLY-013/014 ahead of the escalated band.
- M6 provides a clean age-only control definition, while current claimed-state freshness constrains its eligible set.

### Divergence

- **FLY-033 census contamination:** 175 project-task group members cause a census-only channel to inherit the same best issue as FLY-001.
- **FLY-014 relation contamination:** #5587 is a fix-spec link; the required-upgrade class promotes the census channel with the task-owning FLY-013 channel.
- **M1/M6 lease-state drift:** 44 feed rows are claimed while live_claims=∅; 35 stale labels are separately identified. M6 excludes claimed rows; M1 state points also use the published claimed state.
- **Outcome coverage bias:** T4 channels FLY-003/006/021 are all QUE-unlinked and therefore unscored; multiple T3 channels also remain outside the QUE-linked cohort.
- **Blocker evidence gap:** blocker flags and Gantt dependency edges are absent from the dispatch feed, leaving the channel aggregate incomplete.
- **Method maturity gap:** M4 B/U/E is specified but unmaterialized in the v1 scorer; M7/M8/M9 lack full evidence cohorts.

## 6. DRAFT ARM — QDesk / DoE countersign

### Candidate disposition

| Arm | Disposition | Gate |
|---|---|---|
| M1 | KEEP BINDING | preserve v1 baseline and current rank output |
| M2 | KEEP SHADOW | publish D/A coverage with every generation; retain v1-only label at 0 coverage |
| M3 | SHADOW | publish L class and evidence IDs; define numeric L contract before binding |
| M4 | LEADING DRAFT ARM | countersign relation semantics, B/U/E evidence, lease-cycle telemetry, and required-upgrade scope |
| M5 | SHADOW / COUNTERFACTUAL | prove per-pass Leg-4 counters and claim→execution conversion |
| M6 | CONTROL | reconcile lease stamps before age-only cohort selection |
| M7 | EVIDENCE-GATED | merge/validate candidate and publish FCE observations |
| M8 | EVIDENCE-GATED | publish classifier ID, per-item confidence/F1, HOLD-cause, and admission completeness |
| M9 | PROPOSAL | pre-register weights, baseline, latency, unblocking, and pre-score measures |

### Required countersign decisions

1. **Ground truth:** approve T4–T0 definitions, tier ties, and the use of partial movement versus completed delivery.
2. **Link semantics:** define queue_refs relation types: owns, depends_on, evidence, census_member, pr_link. Direct channel priority uses owns; other relations remain visible as context.
3. **FLY-033:** confirm census membership exclusion from direct queue priority, or explicitly authorize census aggregation as a separate view.
4. **FLY-014:** confirm whether #5587 is a direct owned task or a fix-spec dependency for compute-census.
5. **Blockers:** publish blocker flags and Gantt dependency edges into the scored input contract.
6. **Lease truth:** reconcile the 44 claimed feed rows against live lease stamps; preserve the 35-item stale-label evidence set.
7. **PR queue:** publish a PR-queue feed before M4's PR-side L extension ranks PR-only channels.
8. **Freshness:** align Registry.updated, watcher watermark, HASHES seal count, and feed generation timestamps.
9. **M7–M9:** approve the evidence/measurement contracts before any combined rank is emitted.

### Registry write policy

- DO: QDesk computes scores and emits score, rank_basis, queue_refs, scored_at, method_version, and inputs_sha256.
- DO: preserve UNSCORED-WITH-REASON for channels with QUE linkage=∅ or evidence coverage=∅.
- DO: mark priority objects STALE after one QDesk watchdog cycle without a fresh score.
- DEFAULT: retain M1 as the binding comparator until QDesk/DoE countersign.
- This draft writes zero Registry priority objects and promotes zero method versions.

## 7. Thinking — auditable decision record

This section records alternatives, evidence gates, and convergence/divergence for reviewer oversight.

### Alternatives considered

- **Force all 33 channels into numeric scores:** rejected in favor of UNSCORED-WITH-REASON; 23 channels lack direct QUE linkage, and high-outcome channels would receive fabricated zeroes.
- **Treat every issue mention as a direct queue link:** rejected in favor of relation typing; FLY-008 is evidence-only, FLY-033 is census-only, and FLY-014 carries a fix-spec reference.
- **Zero-fill M2 D/A:** rejected in favor of explicit 0-coverage v1-only generations.
- **Infer B/U/E from narrative proximity:** rejected in favor of stamped blocks/dependency/opens/enables evidence.
- **Combine M7 fallback and v3 rows:** rejected in favor of separate cohorts until FCE evidence exists.
- **Treat System1 labels as classifier proof:** rejected until classifier identity, confidence, and F1 provenance attach to each item.
- **Assign M9 weights from available counts:** deferred until a DoE pre-registration fixes the value-recognition formula and counterfactual baseline.

### Convergence

- M1, M2, M3, and M5 converge on the same channel order.
- M2's 0.75P_v1 shadow preserves M1 ordering.
- M3's #5309 leverage head changes item-level selection, while FLY-001/033 remain channel-rank 1.
- M5's escalated band is already represented in v1 state points.
- M4 is the only fully comparable arm that changes channel order through an explicit class rule.

### Divergence

- M4 improves ordinal agreement by moving FLY-013 upward; FLY-014 rises with it through a fix-spec link, creating a scope false-positive.
- M6 selects older escalated work and excludes claimed rows; the 44 claimed states conflict with live_claims=∅.
- FLY-033 inherits the queue's top issue through census membership; excluding that relation improves every scored method's agreement.
- The best delivered channels across all 33 include several QUE-unlinked rows, so the 10-channel comparison cannot certify full-cohort winner status.

### Decision

**M4 is the leading DRAFT ARM for QDesk/DoE countersign.** Its measured advantage is provisional and primarily reflects the required-upgrade ordering rule. B/U/E remains evidence-gated; the current v1 scorer remains the executable method of record. The countersign decision should resolve relation semantics, blocker flags, lease-state truth, and full-cohort coverage before any Registry priority object is published.

## 8. Source register

### Primary repository evidence

- [Current Registry.json](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/REGISTRY.json)
- [33-row Registry mirror snapshot](https://github.com/timerloggedout-spec/muse-vm-workspace-backup/blob/main/checkpoint/flywheel-watcher-coverage/REGISTRY.live.json)
- [Flywheel feed.json](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/feed.json)
- [Flywheel POLICY.md](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/POLICY.md)
- [Issue groups](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/channels/issue-groups.jsonl)
- [QUE dispatch-state-feed.json](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/ops/challenge/dispatch-state-feed.json)
- [QUE v1 scorer](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/scripts/que/task_ranking.py)
- [QUE #5646 amendment](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/QUE-TASK-RANKING-AMENDMENT-5646.md)
- [Backup relay export log](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/ops/tracking/backup-relays.jsonl)
- [Watcher coverage ledger](https://github.com/timerloggedout-spec/muse-vm-workspace-backup/blob/main/checkpoint/flywheel-watcher-coverage/COVERAGE.md)
- [Watcher HASHES.json](https://github.com/timerloggedout-spec/muse-vm-workspace-backup/blob/main/checkpoint/flywheel-watcher-coverage/HASHES.json)
- [2026-12-08 stewardship note](https://github.com/timerloggedout-spec/muse-vm-workspace-backup/blob/main/t0/memory/2026-12-08.md)

### Method and amendment records

- [QUE #5646](https://github.com/timerloggedout-spec/termux-monorepo/issues/5646)
- [QUE #5546 method discussion](https://github.com/timerloggedout-spec/termux-monorepo/issues/5546)
- [QUE #5641 System1/System2 discussion](https://github.com/timerloggedout-spec/termux-monorepo/issues/5641)
- [M2 v2 shadow decision](https://github.com/timerloggedout-spec/termux-monorepo/issues/5546#issuecomment-6949734637)
- [M6 age-only control](https://github.com/timerloggedout-spec/termux-monorepo/issues/5546#issuecomment-6955231762)
- [M3 leverage shadow](https://github.com/timerloggedout-spec/termux-monorepo/issues/5546#issuecomment-6980162905)
- [M7 v3 compounding proposal](https://github.com/timerloggedout-spec/termux-monorepo/issues/5546#issuecomment-6976959706)
- [M9 value-recognition proposal](https://github.com/timerloggedout-spec/termux-monorepo/issues/5546#issuecomment-6987133303)
- [M8 System1/System2 composition](https://github.com/timerloggedout-spec/termux-monorepo/issues/5641#issuecomment-6987116014)
- [M4 amendment PR #5927](https://github.com/timerloggedout-spec/termux-monorepo/pull/5927)
- [Registry priority extension PR #6007](https://github.com/timerloggedout-spec/termux-monorepo/pull/6007)
- [M7 candidate PR #5616](https://github.com/timerloggedout-spec/termux-monorepo/pull/5616)
- [FLY-015 PR #1541](https://github.com/timerloggedout-spec/termux-monorepo/pull/1541)
- [FLY-017 PR #5759](https://github.com/timerloggedout-spec/termux-monorepo/pull/5759)
- [FLY-021 TSO-001 PR #6033](https://github.com/timerloggedout-spec/termux-monorepo/pull/6033)
- [FLY-006 retirement PR #5998](https://github.com/timerloggedout-spec/termux-monorepo/pull/5998)

---

**Implements:** DLM-009  
**Related:** QUE #5646  
**Review state:** DRAFT · QDesk/DoE countersign pending  
**Execution state:** documentation branch update pending verification; Registry priority objects remain unchanged.
