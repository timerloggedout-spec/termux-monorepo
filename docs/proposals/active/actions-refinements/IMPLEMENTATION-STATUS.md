# Implementation Status — Issue #192 Action Refinements

**Program status:** Consolidated PR #261 merged AR-01 through AR-07 controls and the B1, B2, B3, and B6 advisory set into `master-staging` at `2bc05db92bd20441431ff149749918feef299cee`. Promotion PR #266 reconciled that integration with concurrent `master` work and merged at `ef0f75bd198507373dd45c9943468d2821655fef` without force-updating history. The first default-branch Scorecard dispatch, [run #32332605273](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/32332605273), succeeded. PR #269 subsequently merged the Issue #268 remedy for missing Gemini reusable-workflow input declarations into `master` at `933d65d0e2c49e28079f300f5a516932330c60e7`. B4 remains blocked pending separate writer-authority acceptance; B5 remains deferred because no concrete external capacity/service use case exists.

> **Sequencing rule:** The repository must land AR-01’s baseline repair before any runtime workflow change from this program. No workflow in this document gains write, secret-management, or issue-derived execution authority merely because an item is specified.

## Program Matrix

| Item | Current result | Runtime change now? | Promotion condition |
|---|---|---:|---|
| AR-01 — baseline repair | Implemented in PR #261 and merged into `master-staging`. | Yes, integrated. | Reconciled promotion to `master` without replacing concurrent history. |
| AR-02 — ownership inventory | Completed in this record. | No additional runtime owner. | Review the owner and pinning findings before any wider normalization change. |
| AR-03 — artifact hand-off | B2 provides an allowlisted same-run producer/consumer test-evidence artifact with a SHA-256 manifest. | Yes, integrated through PR #261. | Promotion validation and review of the seven-day retention boundary. |
| AR-04 — issue-to-PR path | Threat model and minimum design are complete. | No. | Separate acceptance of event provenance, branch ownership, write permissions, and test fixtures. |
| AR-05 — changed-file filter | B1 adopts one immutable `dorny/paths-filter` owner that emits booleans only. | Yes, integrated through PR #261. | Promotion validation and review of fixture coverage. |
| AR-06 — native execution controls | B1/B2 preserve native concurrency, markers, checks, summaries, and dispatch owners. | Yes, bounded additions only. | Demonstrated owner and test case for any future primitive. |
| AR-07 — non-adoption controls | Explicitly recorded below. | No. | Separate threat model and approved minimal-permission design per privileged capability. |
| AR-08 — team context alignment | Verified Issue #175 relationship and post-promotion evidence are recorded in the proposal-local status records. | No. | Documentation-only PR review; no workflow, authority, or generated-graph change. |

## AR-02 — First-Party Ownership Inventory

| Capability | Current owner / use | Current integrity and retention behavior | Decision |
|---|---|---|---|
| Checkout | Multiple CI, gate, integrity, and agent workflows. | Both immutable checkout pins and legacy mutable `@v4` references exist. Most narrow workflows use `fetch-depth: 1` and disable submodules. | **No duplicate checkout abstraction.** Record the mutable tags as a later pin-normalization finding, not as an AR-01 side effect. |
| Cache | `model-router` owns daily soft-budget counters; `agent-context-store` owns bounded non-secret agent context; `deepseek-ci` owns its exact-ref session cache. | Model-router uses immutable restore/save pins; context-store currently uses a mutable cache major tag; DeepSeek uses an immutable cache pin. | **No new cache layer.** Future pin normalization must preserve key scope and context-store redaction rules. |
| Artifact upload | `deepseek-ci.yml` produces `deepseek_output.json`. | Artifact name is `deepseek-output`; upload is pinned; missing output is ignored; no download consumer is currently present. | **No generic artifact producer.** A consumer appears only under AR-03’s explicit hand-off contract. |
| Artifact download | No direct workflow use was found. | No current retained artifact crosses a declared `needs` boundary. | **Defer.** Do not add a download action merely because upload exists. |
| GitHub API scripting | Dispatcher, peer-review, review, quota, and proposal workflows own event handling and idempotent comment markers. | Most active uses pin `actions/github-script` to an immutable v7 SHA; a few legacy mutable tags remain in unrelated workflows. | **Reuse existing native API patterns.** Do not add status, wait, dispatch, or duplicate-run wrappers without a demonstrated gap. |
| Agent context store | Local composite action owns non-secret context cache and optional marker bookmarks. | Explicitly strips token, cookie, secret, password, and PoW-shaped fields; 32 KB cap; runner-temp auth state stays ephemeral. | **Reuse, do not fork.** Comment bookmarks remain optional and require the caller’s existing permission. |
| Model router | Local composite action owns per-day, branch-best-effort free-tier model routing counters. | Immutable cache restore/save pins; run-specific save key; no broad cross-branch restore. | **Reuse, do not duplicate.** It is not an artifact or general-purpose state system. |

## AR-03 — Bounded Artifact Hand-Off Contract

B2 implements the required producer/consumer relationship for a real, deterministic policy-test evidence report. The contract and tests are documented in [B2 workflow-surface evidence](B2-WORKFLOW-SURFACE-EVIDENCE.md).

| Contract element | Required control |
|---|---|
| Producer | One named report or evidence file from an allowlisted workspace path; producer job declares an immutable artifact name containing the run identity. |
| Consumer | Explicit `needs: producer`; named first-party download limited to the producer artifact. |
| Content | Deterministic, non-secret report or test evidence only. Browser profiles, session data, tokens, context caches, raw prompts, and device data are prohibited. |
| Integrity | Producer records a SHA-256 digest in the job summary or manifest; consumer verifies the digest before use. |
| Retention | A documented finite retention period and `include-hidden-files: false`; failure behavior must be explicit. |
| Validation | Tests cover missing report, unexpected path, digest mismatch, duplicate artifact name, and excluded sensitive path. |

The existing `deepseek_output.json` producer is not automatically enrolled because it has no declared dependent consumer or matching integrity contract.

## AR-04 — Controlled Issue-to-PR Design

CodeRabbit’s workflow-file limitation does not justify a broad write token or a direct issue-body-to-shell bridge. The smallest acceptable future path is a **single-purpose generated-artifact PR** with a fixed branch owner and a human merge gate.

| Design surface | Required boundary |
|---|---|
| Trigger | Same-repository, allowlisted event only. A label or approved comment command must be resolved server-side; fork and untrusted issue events are rejected. |
| Input | Event payload is treated as untrusted data. It may select a fixed generator mode but never becomes a shell command, workflow expression, path, or free-form commit message. |
| Output | One fixed generated artifact under an approved allowlist. Workflow files, action metadata, proposal registry state, secrets, and arbitrary source paths are excluded. |
| Branch | One bot-owned branch name. Existing PR is updated idempotently; duplicate event delivery must not create a second PR. |
| Permission | `contents: write` and `pull-requests: write` only in the isolated writer job, not at workflow scope. A GitHub App is considered only if repository `GITHUB_TOKEN` event semantics are proven insufficient. |
| Review | The generated PR is never auto-merged. Required checks and human review remain the merge gate. |
| Test matrix | No change; repeat event; existing generated PR; fork event; untrusted issue content; invalid path; workflow-file attempt; permission denial; and stale branch. |

This design is **not implementation authorization**. It requires a separate accepted item and a dedicated threat-model review.

## AR-05 — Changed-File and Path Filtering Decision

B1 adds one narrow `dorny/paths-filter` owner in `workflow-surface-policy.yml`, pinned to an immutable v4.0.3 commit. It emits boolean route signals only and never interpolates changed filenames into shell. The deterministic classifier and fixture suite cover documentation-only, automation, source/test, mixed, traversal, and path-normalization cases. The control is documented in [B1 workflow-surface policy](B1-WORKFLOW-SURFACE-POLICY.md).

## AR-06 — Native Execution-Control Decision

| Candidate concern | Existing mechanism | Decision |
|---|---|---|
| Duplicate-run suppression | Workflow concurrency groups, `cancel-in-progress`, per-SHA markers, and explicit throttles. | Retain native controls; do not add a skip-duplicate wrapper. |
| Retry | Targeted `curl --retry` in the local HTTP invocation action, with explicit timeout bounds. | Retain targeted retry; do not wrap every step in a generic retry action. |
| Check waiting | Peer-review orchestrator polls the specific expected review/check evidence with a bounded timeout. | Retain purpose-built wait logic; no generic wait-on-check action. |
| Status reporting | Checks, step summaries, and idempotent marker comments. | No separate github-status wrapper. |
| Dispatch | Existing `workflow_dispatch` use and GitHub Script event handling. No `repository_dispatch` consumer exists. | No dispatch wrapper or repository dispatch endpoint until AR-05/AR-04 evidence requires it. |
| Cache maintenance | Local owners have scoped keys and read/write behavior. | No delete-artifact or cache-maintenance action without retention-pressure evidence. |

## AR-07 — Explicit Non-Adoption and Security Controls

| Candidate | Decision | Required before reconsideration |
|---|---|---|
| `set-action-secret` | **Not adopted.** | Operator-only credential-management procedure, non-git secret source, audit trail, and explicit repository-setting review. |
| `replace-tokens` | **Not adopted.** | A fixed, non-secret templating contract with path allowlist and tests proving no credential or workflow mutation. |
| `git-commit-and-push` | **Not adopted.** | A separate generated-artifact branch ownership design; current AR-04 conditions still apply. |
| `create-pull-request` | **Deferred.** | AR-04 acceptance, narrow writer job, fixed branch/path controls, idempotency, and human merge review. |
| `github-app-token` | **Deferred.** | A demonstrated same-repository `GITHUB_TOKEN` insufficiency and an approved App permission minimization review. |
| `issue-ai-agent` | **Not adopted.** | Prompt-injection threat model, tool allowlist, credit cap, redacted output contract, and read-only pilot review. |
| Direct issue/comment-to-shell | **Prohibited.** | No current exception path. Event text remains data and cannot become a command. |

## AR-08 — Team Context Alignment

Issue #175 is the Grok-authored OPERATOR priority matrix and is a verified GitHub-native cross-reference on Issue #192. Its status text is operational context rather than implementation authority. The current program state is therefore maintained in the proposal-local records: `MANIFEST.md` records acceptance and provenance, `ITEMS.md` owns the work-item boundary, this file owns live implementation/promotion status, and `source.md` records relationship evidence.

| Verified relationship | Current interpretation | Evidence boundary |
|---|---|---|
| Issue #175 → Issue #192 | The matrix identifies actions and gate health as operational priorities; it does not authorize a change to Issue #192 scope. | Native cross-reference on the Issue #192 timeline. |
| PR #261 → PR #266 → PR #267 | The approved controls moved from staging integration to master promotion and then a verification record. | Implementation and promotion history only; B4/B5 gates remain intact. |
| Issue #268 → PR #269 | Missing reusable-workflow input declarations were corrected and the PR was merged to `master`. | A corrective workflow change, not a new capability grant. |

A search of root `README.md`, `AGENTS.md`, and `CLAUDE.md` found no direct Grok/Issue #175 association. This proposal-local record is the appropriate team-facing location. The historic relationship graph was used as a bounded discovery aid; because its last collection predates the latest master promotion, the current GitHub timeline is the controlling evidence. No graph artifact was regenerated or edited.

## B3 — Read-Only Agentic Operations Pilot

B3 is a scheduled/manual, metadata-only operations report with read-only agent permissions, a 40-AI-Credit per-run ceiling, an 80-credit daily ceiling, four turns, an explicit prompt-injection corpus, and a single isolated `create_issue` safe-output type. The generated lock workflow is reviewed alongside the Markdown source. See [B3 agentic operations pilot](B3-AGENTIC-OPERATIONS-PILOT.md).

## B6 — Advisory Workflow Lint

B6 adds four advisory controls: actionlint for changed automation surfaces, dependency review for declared dependency deltas, CodeQL for Python, JavaScript/TypeScript, and GitHub Actions sources, and Scorecard for repository posture. Actionlint and dependency review have `contents: read` only. CodeQL isolates `security-events: write` to its SARIF-uploading analysis job. Scorecard isolates `security-events: write` and `id-token: write` to its publisher job and permits the upstream Docker tag only after a read-only preflight verifies its reviewed registry digest. No control gains repository-content, PR, issue, comment, action, secret, or direct-push authority; all remain non-required in this batch. Their baselines and promotion decisions are recorded in [B6 actionlint advisory](B6-ACTIONLINT-ADVISORY.md), [B6 dependency-review advisory](B6-DEPENDENCY-REVIEW-ADVISORY.md), [B6 CodeQL advisory](B6-CODEQL-ADVISORY.md), and [B6 Scorecard advisory](B6-SCORECARD-ADVISORY.md).

## Promotion and Document Inventory

| Record | Purpose | Current promotion status |
|---|---|---|
| [Decision ledger](ACTION-DECISION-LEDGER.md) | Governing B0–B6 decisions and implementation checklist. | Updated for B1/B2/B3/B6 completion; B4/B5 boundaries retained. |
| [Proposal manifest](MANIFEST.md) | Acceptance, provenance, review log, and completion checklist. | Updated with PR #261 staging integration, PR #266 master promotion, and the verified Scorecard dispatch. |
| `ITEMS.md` | AR-01 through AR-08 work-item boundaries. | Remains the item-level authority; B4 remains blocked and AR-08 is documentation-only pending review. |
| [B1 policy](B1-WORKFLOW-SURFACE-POLICY.md) and [B2 evidence](B2-WORKFLOW-SURFACE-EVIDENCE.md) | Deterministic routing and artifact contracts. | Implemented and carried forward by promotion. |
| [B3 pilot](B3-AGENTIC-OPERATIONS-PILOT.md) | Read-only agentic workflow, lock file, and bounded output contract. | Implemented and carried forward by promotion. |
| B6 evidence records | Actionlint, dependency review, CodeQL, and Scorecard advisory controls. | Implemented and verified; Scorecard default-branch run #32332605273 passed its digest preflight and publisher jobs. |

## References

[1]: [GitHub Actions artifact guidance](https://docs.github.com/en/actions/tutorials/store-and-share-data#passing-data-between-jobs-in-a-workflow)
[2]: [Issue #192 decision ledger](ACTION-DECISION-LEDGER.md)
[3]: [Issue #192 source evidence](source.md)


## AR-32 — Three-plane runner census and Blacksmith free-trial benchmark

**Status:** executing; benchmark design/template committed in PR #5798; implementation PR #6060 opened; live census workflow queued; organization deployment and matched runs pending access receipt.

- Source authority: Issue #5882 and the accepted actions-refinements proposal item AR-32.
- Plane 1 — GitHub-hosted: incumbent compute control for standard Actions jobs.
- Plane 2 — Blacksmith: organization-managed 4-vCPU candidate, matched by measured hardware.
- Plane 3 — Fleet self-host: owner-defined service surfaces reachable through GitHub Workflows and owner accounts. Gravitee selfhost is the reference, with successful runs #40757552515 and #47713658606. Fresh repeat #47713658606 completed on ubuntu-latest with a 393s job queue, 154s job duration, image and mesh-state cache hits, dual-gateway verification, and a 2,894-byte state export.
- Compute cohorts: cold-cache and warm-cache, with lane-isolated source Git caches and one immutable source SHA.
- Compute workload: scripts/ci/termux_smoke.py after a full-history checkout.
- Evidence: runner image/hardware, source SHA/history count, cache hit/restore duration, checkout duration, smoke duration, job duration, workflow run ID/attempt, queue latency from the Actions run record, and account-level free-credit usage.
- Schedule verdict: executor 416155269 (15m cron) has median observed schedule gap 8.38h and job queue p50/p90 8/77s (job duration 19/24s); watchdog 405572638 (15m cron) has 8.51h gap, queue 7/178s (duration 238/276s). The 15-minute que-drain-drive remains the mechanism of record until schedule delivery meets its declared cadence.
- Access gate: Research-Astute/glowing-rotary-phone is the designated staging target. The connected GitHub integration currently returns 403 for branch creation; approved Contents: write access and a current Blacksmith app repository-selection receipt are required for deployment.
- Decision: keep Blacksmith active through optimization and matched runs; source DoE adjudication determines the final keep/adopt/retire disposition.
