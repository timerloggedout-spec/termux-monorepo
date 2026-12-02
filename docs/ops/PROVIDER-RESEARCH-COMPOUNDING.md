# Provider research that compounds into tested changes

Agent **Q** extends the existing model-selection-market package, not a second orchestrator. The first slice turns the two requested upstreams into pinned, testable research data and an automatically proposed refresh. It also supplies a working offline advisory planner. It does **not** autonomously write arbitrary software, activate every free provider, or guarantee continuous improvement.

## What runs

```text
Existing daily OpenRouter catalog workflow completes on master
  → provider-recon-compound.yml validates local contracts
  → Scout fetches fixed upstream GitHub sources at full commit SHAs
  → deterministic research snapshot + Cadence plan become run-attempt artifacts
  → publisher changes exactly one research-data path on a new branch
  → refresh PR opens; repo-gate + termux-smoke are explicitly dispatched
  → established promotion lane evaluates current-head checks and outcome
```

There is no additional cron. A manual dispatch starts one cycle. A PR event runs tests only: it cannot enter the collection/publication jobs. A privileged `workflow_run` job checks out the trusted default branch, never its triggering revision or artifacts. Publication downloads only the normalized artifact generated in the same run. Its write-capable token exists only during publication. The collect step may use its separate read-only job token solely for the two fixed GitHub commit-metadata URLs; raw-source downloads receive no token.

The existing `openrouter-free-catalog-sync.yml` remains read-only and never creates PRs. The separately named research workflow owns the narrowly authorized write. It does not change the catalog workflow's contract.

## What is implemented

**MSM-006 — discovery and refresh.** `provider_recon.py` resolves full GitHub commit IDs, downloads fixed raw files at those commits, records file SHA-256 hashes and pinned URLs, and extracts directory metadata and static provider references. It follows no redirects and never queries an imported endpoint. Malformed inputs fail the entire refresh; atomic writes preserve the previous snapshot. Stable JSON has no changing observation timestamp, so an unchanged source snapshot does not generate daily churn. The Actions run ID/attempt supplies observation time and provenance outside the content.

All imported candidates are `THIRD_PARTY_CLAIM`, `runtime_eligible: false`, and `quota_remaining: null`. The importer records upstream license designation as unverified, even where research identifies a likely license. Provider class references are not verified model endpoints. Aggregated directory entries are labeled synthetic aggregate IDs, not individually invocable models. Disappeared entries remain recoverable from previous Git commits and immutable run artifacts.

`publish_recon.py` permits only `data/model-selection-market/provider-recon.json` to change. Content-derived branches make retry publication idempotent. Existing branch contents must match; there is no overwrite, force push, arbitrary patch, approval, or merge API. An unchanged snapshot performs no write. A previously closed proposal whose snapshot is absent from master explicitly blocks publication rather than silently succeeding or reopening a rejected proposal. The publisher explicitly dispatches the two existing gate workflows, because PRs created using `GITHUB_TOKEN` do not trigger ordinary PR workflows ([GitHub event behavior](https://docs.github.com/en/actions/how-tos/writing-workflows/choosing-when-your-workflow-runs/triggering-a-workflow)). Repository policy can still prevent token-created PRs; such a failure is a real blocker, not a successful refresh. No permissions or secrets are silently changed.

**MSM-007 — offline advisory analytics.** `cadence.py` accepts tasks and attributed observations. Verified boolean task outcomes update Beta(1,1) summaries by role/provider/model/task type. Unknown, skipped, and unverified attempts do not become successes. Signed reviewer scores are equal-weight Delphi-style summaries; duplicate votes are rejected, disagreement remains visible, and neither authentication nor consensus is inferred from a `signed` flag. Observed state transitions produce empirical Markov frequencies, not proven predictive performance. Task dependencies and exclusive role lanes produce deterministic start/finish minute offsets, with independent roles running in parallel. The generated Gantt is a plan, not live telemetry.

The checked-in seed has **no observations**. Its durations are planning assumptions, not measured completion-time forecasts. The prior is not an agent ranking, and no fabricated historical observations are supplied. DSPy remains the existing consideration/demo lane; its synthetic outputs must never enter verified performance evidence. This slice does not claim DSPy optimization, causal DOE results, or improvements to actual SWE success rates.

## Roles and handoffs

| Role / moniker | Responsibility | Cannot authorize |
|---|---|---|
| Scout | Discover and attribute candidate data | Provider activation or account entitlement |
| Manager | Review task suitability, policy, and uncertainty | Free status from a directory label alone |
| ChronoMancer | Dependency plan, state transitions, freshness and quota-window semantics | Predictive certainty from sparse history |
| SWE | Implement a scoped item and regression tests | Change the acceptance criteria to make a test pass |
| Reviewer | Independent findings and attributed advisory scores | Treat a declared identity as authenticated |
| Orchestrator / Q | Integrate scoped work, collect evidence, request gates | Bypass required checks, secrets permissions, or production policy |

Use the existing [BIUDL control plane](../architecture/AGENT-TEAM-CONTROL-PLANE.md), [Moneyball contract](HEX-MONEYBALL-INTEGRATION.md), and [model-selection proposal](../proposals/active/model-selection-market/MANIFEST.md). The new advisory report is **not** a `3l0.moneyball.v1` export: use the existing [sanitizer/exporter](../../scripts/hex_moneyball_export.py) for that contract rather than relabeling an incompatible report. Production routing weights remain unchanged; existing observe-cycle and promotion requirements still apply.

## Reproduce on Termux or CI

The runtime uses Python standard library only. Tests additionally use pytest.

```bash
python3 -m scripts.model_selection_market.provider_recon --output /tmp/provider-recon.json
python3 -m scripts.model_selection_market.cadence \
  --input data/model-selection-market/cadence-seed.json --output /tmp/cadence-plan.json
python3 -m pytest -q tests/test_provider_recon.py tests/test_market_cadence.py tests/test_publish_provider_recon.py
python3 -m unittest scripts.model_selection_market.test_msm
python3 scripts/ci/repo_gate.py
python3 scripts/ci/termux_smoke.py
```

Publication uses `GH_TOKEN` from the Actions job, never a committed token. A local planner run is not deployment evidence. The first remote run and subsequent refresh PR are the operational proof points.

## Integrations: enabled is not verified

The session configuration exposed GitHub, Google Workspace, Gmail, OpenAI, Google Gemini, Grok, OpenRouter API, Hugging Face, Hex, Linear, Atlassian, Notion, Airtable, monday.com, Taskade, Todoist, Make, Sentry, LaunchDarkly, Vercel, Cloudflare, Cloudflare Worker Bindings, Neon, Supabase, MotherDuck, Dropbox, GitBook, GitHits, Falconer, Otter.ai, Consensus, Dice, Canva, Lucid, Mermaid Chart, Miro, Mobbin, Webflow, Anchor Browser, Playwright, Tailscale, QuiverAI, Picsart, Higgsfield, Wireflow, Synthesize Bio, and Serena as enabled. This is an inventory, **not** proof that each tool/account is callable, deployed, or appropriate for this task.

| Surface | Actual use or disposition |
|---|---|
| GitHub | Authenticated repository/PR/run inspection; code publication, checks and promotion evidence are recorded in the resulting PR/run |
| Public web / GitHub source fetch | Read the two prioritized repositories and cited provider documentation; public pinned-source discovery exercised without inference |
| Hex | Read-only search for existing `3L0` projects attempted; tool access rejected in this session. No analytics project was modified and no live feed was established |
| Local parallel collaborators | Separate Scout research, implementation and test-review lanes with disjoint file ownership; these are current-task workers, not persistent configured agents |
| Remaining integrations | Not invoked: no task-specific need or verified destination. No unrelated accounts, boards, databases, paid inference, or deployments were changed |

## Research and next validated slices

The [cited provider brief](FREE-LLM-PROVIDER-RECON.md) distinguishes the [CC0 directory](https://github.com/mnfst/awesome-free-llm-apis), [MIT FreeLLMAPI proxy](https://github.com/tashfeenahmed/freellmapi), and [GPL-3.0 gpt4free](https://github.com/xtekky/gpt4free). No upstream code was vendored or executed. Public model counts and quota totals are publisher claims, not our verified account capacity.

Next scoped implementations need their own item and evidence: official provider/account capability admission; source-to-native-provider identity mapping; task-outcome ingestion with real run/attempt IDs and authenticated reviewer provenance; controlled baseline/candidate DOE; quota-aware recovery tests; then a reviewed adapter using the existing runtime contracts. Do not turn research refresh into provider activation, multi-account quota evasion, self-modifying unreviewed executable code, or an unbounded retry loop.

For the source-vs-projection boundaries across provider discovery, quota evidence, MoneyBall/3L0, paper wallets, and the wagering book, see the [ledger and provenance manifest](LEDGER-PROVENANCE-MANIFEST.md). It is a crosswalk only; it does not introduce a unified ledger or runtime authority.

## Verified production outcome

The [implementation PR #1294](https://github.com/timerloggedout-spec/termux-monorepo/pull/1294) merged as `b64792e66ade106393d3a69c99ba71238272245a` after current-head dual gates and the new contract job passed. Local validation included 63 focused/workflow pytest tests and nine legacy market tests. An independent review finding about closed refresh PRs was corrected before merge.

The [first deployed run 39373733705](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39373733705) passed all three jobs: contracts, collect, publish. Its artifact contains two commit-pinned sources, 160 research candidates, zero runtime-eligible candidates, and a six-task advisory plan with no fabricated performance observations. Source commits: mnfst `cf97c32fec1b2e96e9936746e2731a81bd5ea33f`; FreeLLMAPI `5540efac9dc9c2a26f13c56da5b271e20081d29e`. Snapshot SHA-256: `173315cd8259933f51ae2826a221bc7d83db56665d0ba6b1809073554a142254`.

That run automatically opened [research refresh PR #1295](https://github.com/timerloggedout-spec/termux-monorepo/pull/1295). The one changed JSON file byte-matched the validated run artifact. Its head `59a085036b83016bfd3fd0557b1044e374638e0c` passed the explicitly dispatched [repo gate](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39373819163) and [Termux smoke](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39373821050). Direct commit check-runs supplied the evidence; the PR rollup did not initially display those dispatch checks. Ordinary PR-triggered runs requested approval, and were not approved or bypassed. After SHA-bound gate and outcome verification, Q merged the refresh as `8832d2add59e3a8ec0b2be31e100949ca71212bb`. This proves this bounded research-data loop, not unattended arbitrary code generation or future merge success.

The [second deployed run 39374086422](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39374086422) also passed contracts, collection and publication. Its downloaded snapshot was byte-identical to the first run and to the version already on master; no open duplicate refresh PR existed for that content-addressed branch. This exercises the unchanged/no-write path in production rather than assuming idempotency from unit tests alone.

## MSM-008 — complete resource matrix and aggregate implementation search

The [resource implementation matrix](RESOURCE-IMPLEMENTATION-MATRIX.md) documents every supplied link, plus Hex, Neon, Supabase, GitHub Codespaces and DigitalOcean as distinct mesh surfaces. Its reviewed registry is `data/model-selection-market/resource-registry.json`; `resource_index.py` combines it with commit-pinned provider candidates into a deterministic offline search index. New provider snapshot entries are included at each successful research collection; broader directory content is registered for reviewed follow-up, not recursively fetched or executed.

The existing collection job now also emits `resource-index.json` in the same run-attempt artifact. No scheduler or publication authority expands: `publish_recon.py` still writes only the original provider research snapshot. Local search and reproducible tests are documented in the matrix. Provider entitlements, real database replication, deployment and runtime failover remain separate work, not implied by the registry or a green search test.

## MSM-010 / MSM-011 — native provider adapters and review reconciliation

The [provider batch implementation](PROVIDER-BATCH-IMPLEMENTATION.md) extends the existing native catalog and local hub with official Groq, Mistral and Gemini adapters. Exact, expiring model/account admission is required before new native inference routes can run; no enabled policy or live inference entitlement is supplied. A separate all-candidate report reconciles the pinned research against observed native catalogs without activating anything. The dispatch-only production observation path reuses Actions secret names in place, preserves sanitized run-attempt evidence, and grants no write permission.

The [matrix review evidence](RESOURCE-IMPLEMENTATION-MATRIX.md#review-evidence-and-actual-collaborator-attribution) distinguishes actual submitted reviews from comments, bot activity, role claims and unknown commit identities. Production-shaped regressions exercise that distinction alongside the actual hub HTTP and catalog contracts. Research run [39377722728](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39377722728) confirms the #1298 metadata-auth recovery: all three jobs passed; its artifact holds 160 candidate claims and 185 aggregate records. This does not imply that the provider batch was already deployed or that any free inference succeeded.

## MSM-012 — bounded provider research contributions (PR #5759)

`scripts/ops/provider_research_contribution.py` adds a one-unit controller on top of the existing `research_providers.complete` admission and invocation path. A reviewed manifest must live under `docs/ops/provider-research/tasks/`, classify its inputs as public, and bind each source to a local file under `docs/` with a SHA-256 and a public HTTPS citation URL. Planning is offline; execution is opt-in and requires the exact 40-character SHA of the checked-out Git `HEAD`.

The planner selects one exact-policy author and one independently admitted verifier from a different provider. It makes at most two sequential calls, has no automatic retry, fallback, or fan-out, and skips previously attempted provider/model pairs for the same task and source bundle. A task/source advisory lock prevents concurrent duplicate execution and admission is re-planned after lock acquisition. The author must return strict structured claims citing only supplied source IDs; the verifier must independently review every claim. Only fully supported cross-provider results receive a contribution ID. This is a useful second-provider review, not a cryptographic attestation or proof that a claim is true. Public-source text and structured claims are bounded and scrubbed; raw prompts, completions, arbitrary provider errors, and private account quota balances are not retained. A reported positive usage cost stops the author/verifier chain immediately.

Each attempt is emitted through the existing canonical `experiments/doe/routed-dispatch/stamps/` surface. Its allowlisted per-provider/model observation is projected into the existing 3L0 intake, routed-dispatch MoneyBall records, DoE experiment record, and desk-feed provider-usage row; no second research or telemetry ledger is introduced. Measured latency, returned token counts, provider-reported cost, HTTP/failure class, retry count, and documented `Retry-After` are retained when present. An explicitly provider-reported zero remains zero; a missing or invalid cost remains unknown and is not projected as free. Account quota remaining and reset stay `unknown`/null unless a safe, authoritative observation is actually available. The canonical stamp retains only redacted structured evidence, and the other surfaces carry compact research references.

The field-level [`provider-observation/v1` and contribution schema, ID provenance, projection map, privacy rules, and validation/live-evidence boundary](PROVIDER-RESEARCH-TELEMETRY-CONTRACT.md) are documented separately. The strict EXPERIMENT schema now explicitly accepts the routed-dispatch fields emitted by this fan-out; the code path remains unchanged.

This is a fail-closed path, not a live pilot: the current pool still retains all 172 service records and 13,829 model candidates, including 4,241 `REFERENCE_ONLY` candidates, while exact-policy admission has zero candidates and the release-receipt provenance gate is not trusted. Therefore current planning blocks and no provider call is available. Before any pilot, complete the T15/T12/T16 quota-correctness fixes and finish #1470 before #1541. The proposed 124-task route fan-out remains unstarted and still requires explicit owner approval. Offline regression tests exercise planner, redaction, stop conditions, telemetry projection, and idempotency without provider calls; green tests do not imply an admitted route or a production result.
