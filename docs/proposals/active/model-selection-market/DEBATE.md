# MSM-006 / MSM-007 implementation record

## Driver proposal: Q

Implement the user's prioritized free-provider research inside the existing model-selection-market package. MSM-006 ingests pinned public source metadata and proposes only research snapshot updates. MSM-007 computes offline advisory posteriors, signed-review summaries, observed transitions and dependency-aware Cadence plans. No production weights, provider eligibility, secrets, account balances, or merge authority are inferred from research or synthetic DSPy examples.

The workflow reuses the existing daily catalog completion event rather than adding another cron. Publication is restricted to one generated JSON path and explicitly requests the existing dual gates. The importer never executes upstream code or contacts imported endpoints. Full design and reproducible commands: [Provider research compounding](../../../ops/PROVIDER-RESEARCH-COMPOUNDING.md). Research sources and licensing: [provider brief](../../../ops/FREE-LLM-PROVIDER-RECON.md).

## Validation and disposition

Local module and workflow contract tests, repo-gate and termux-smoke are required. Live source ingestion is separate evidence from live inference, which is not part of this slice. Independent implementation review is requested before promotion. A green local test does not mean a deployed workflow or merged PR; remote run/commit evidence belongs in the implementation PR.

No proposal-wide acceptance or closure is claimed. Existing routing/promotion policy remains authoritative. Further provider adapters, causal DOE, DSPy optimization, authentic reviewer identity and real-outcome ingestion require separate scoped items and evidence.

## Independent implementation review

A separate read-only reviewer ran the focused suite (43 passed at the reviewed revision) and found no workflow-run trust-boundary issue. It identified a medium retry-state ambiguity for closed, unmerged refresh PRs. Resolution: a closed proposal whose snapshot is absent from master now raises an explicit terminal error; automatic reopening is deliberately unsupported so the loop cannot override a deliberate rejection. A regression test asserts no writes occur. This is an item-scoped technical review, not proposal-wide acceptance or an authenticated Delphi vote.

## MSM-008 — complete resource coverage and offline aggregate search

Q extends the existing package and workflow with a reviewed resource registry covering all 20 supplied link occurrences (19 canonical references), the five named service surfaces and the optional prior gpt4free reference. Native implementation paths and next actions are explicit. General directories, search queries, discussions, templates and provider pages retain distinct kinds; none becomes runtime authority. Hex remains one optional analytics projection alongside independent storage and compute surfaces.

The stdlib index joins registry references with existing commit-pinned provider claims, preserves source and input attribution, and supports deterministic offline AND-token search plus role/kind filters. The existing research collection job builds the combined index from its freshly collected provider snapshot and retains it as a same-run artifact. No new cron, provider account, secret scope, recursive crawler, routing mutation or publisher write path is added. Larger source ingestion and actual multi-provider runtime/failover require separate tested adapters and admission evidence.

Issue #184 and all 80 returned comments were consulted as a names-only authorization inventory. No service credential value was recovered or needed for this implementation. Repository Actions secret-name listing returned HTTP 403; service secret presence therefore remains unknown. No secret or permission was changed. The matrix links official product/pricing sources while explicitly avoiding a general free-tier or account-entitlement claim.

Promotion requires focused contracts, exact supplied-input coverage, CLI reproduction, independent review, local dual gates and SHA-bound remote dual gates. Run evidence and final disposition belong to the implementation PR; a local build alone is not deployment evidence.

### MSM-008 independent review and resolution

A separate read-only reviewer confirmed all supplied-link counts, same-run index construction, literal-false runtime eligibility, null candidate quota, offline stdlib behavior and unchanged workflow/publication trust boundaries. Its 15 focused resource tests passed. It found one P2 completeness issue: snapshot-level integration references and original blocking reasons were omitted from the aggregate. Resolution: preserve both as `provider_integration_references` and `provider_blocked_reasons`, with a regression using the real checked-in snapshot. No release-blocking security issue was found. Final local validation after the fix: 60 focused contracts plus nine legacy market tests; repo gate, Termux smoke and workflow-run contract pass. SHA-bound remote gate and deployment receipts remain recorded in the PR rather than inferred from these local results.

## MSM-009 — production GitHub anonymous-rate-limit recovery

MSM-008 merged as PR #1297 after current-head repo gate, Termux smoke and contracts passed on `515c47b620a64f5cc3574e2ba9a30b283a0aadb7`. Deployed run [39376417124](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39376417124) then passed contracts but failed collection with `HTTP Error 403: rate limit exceeded` during GitHub commit metadata resolution, before any snapshot/index output. Publication was skipped and no artifact existed. This negative outcome is retained; it is not reported as a successful deployed refresh.

The focused recovery uses the collect job's already read-only `contents: read` token, supplied explicitly through `PROVIDER_RECON_GITHUB_TOKEN` only to the collection step. Authorization is attached only when the entire URL exactly equals one of the two fixed upstream commit-metadata endpoints. Raw source downloads, arbitrary GitHub API paths, alternate ports and query variants receive no token; redirects remain prohibited. Malformed header credentials fail without echoing them. Local public collection remains possible without the optional token. No retry loop, permission grant, service activation, publisher path or production routing changes. Transport regressions exercise the exact allowlist and no-forwarding boundaries.

MSM-009 independent read-only review found no blockers: authentication was confined to the two exact metadata URLs; raw, other-repository, query-modified and alternate-port requests carried no authorization; malformed credentials were not echoed, and redirects remained blocked. Its ten collector tests passed before the additional workflow step-scope assertion. Final scoped regression suite contains 65 tests, plus nine legacy market unittests. Production success still requires a new successful deployed run; the original anonymous-rate-limit failure remains part of the evidence.

## MSM-010 / MSM-011 — native provider batch and review provenance

Q implements the user's follow-through request as official Groq, Mistral and Gemini catalog adapters plus native hub routes, gated by exact-model expiring account admission. All 160 research claims receive a source-preserving reconciliation disposition; unsupported families remain unimplemented, not claimed enabled. Existing evaluation defaults, production weights, publisher path and provider research eligibility remain unchanged. No upstream proxy is executed and no live inference or free account entitlement is asserted from directory labels. Design and primary API references: [provider batch](../../../ops/PROVIDER-BATCH-IMPLEMENTATION.md).

Production tests use the active native catalog and hub HTTP entry points, the real checked-in candidate identities, and actual GitHub API response structures. Initial live review reconciliation exposed two realistic gaps missed by synthetic fixtures: commit URLs use `/commit/<sha>` and PR commit objects have a SHA rather than a numeric ID. These are corrected with real-shape regressions before promotion. Native adapter review also checks qualified Groq IDs (`openai/gpt-oss-120b`), so a generic model-name test cannot hide a rejected harvested identity.

PR #1297's complete retrieved event population contains zero submitted formal reviews, 21 conversation comments and zero inline comments. Q/independent-review/Grok moniker narratives are recorded claims, not authenticated human authorship or formal consensus. MSM-011 adds an offline normalizer and a trusted read-only production collection lane, with separate event counts and null commit attribution preserved. No fabricated reviewer scores or observations enter Cadence or Moneyball.

A new manual default-branch observation uses Actions credentials only in the catalog step and the read-only job token only in the GitHub review step. No new cron, inference, external provisioning, secrets extraction, permission grants or routing activation occurs. Fresh research run 39377722728 passed all three jobs and its downloaded artifact contains 160 candidates and 185 aggregate records, confirming #1298 recovery independently of the still-denied secret-name API. Promotion still requires final exact-head dual gates, focused contracts and verified artifacts; receipts belong to the implementation PR.

### Independent batch review and resolution

A separate read-only technical reviewer passed 35 reconciliation/workflow tests and found two P2 provenance gaps: head pagination was not race-checked and retrieval time was missing. Resolution: the production collector records UTC collection start, re-fetches the PR head after all pages, and refuses changed heads or a commit list missing that head. The normalizer preserves each review commit ID and explicitly labels counts as PR-history counts, not current-head approvals; normalization time and collection time are distinct. New atomic-failure regressions cover both race and missing-head states. This local technical review is not counted as a submitted GitHub formal review.

### MSM-010 production credential-name reconciliation

PR #1299 merged after exact-head dual gates and batch contracts passed. Production run 39378596101 then passed contracts and observation; its artifact contains 578 live catalog rows (470 OpenRouter, 45 Felo, 63 Gemini) and 160 reconciled claims (22 observed matches, five catalog misses, 15 unavailable, 116 unimplemented, two aggregate labels). No runtime admission was activated. Groq, Mistral, Omni and the three previously accepted Hugging Face token names were missing in this Actions context. Saved-secret searches for these four services returned no matches. Inventory review found one remaining authorized alias, HF_TOKEN, already recognized by the native availability probe. The narrow follow-up accepts that alias as last precedence in the batch collector and local catalog only; it changes neither permission scopes nor token values. A new production observation determines whether that alias actually exists; naming support alone is not evidence of configured access.

## MSM-019 — provider quota manager continuation

The user's direct continuation request authorizes extending the existing quota surfaces to every canonical provider family while keeping inference, paid fallback and production admission unchanged. The work reuses the service registry, provider contracts, public quota dashboard and existing publication workflow; it does not install a scheduler, grant an app scope, change a persistent collaborator profile, or replace the router integration in open PR #1441. Official-source passive parsers, public-documentation-only mappings and unsupported signals remain distinct. An implemented parser does not establish an account entitlement, fresh observation, authenticated scope or shared reservation.

The previously merged MSM-018 dashboard is now published through [run 39576915984](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39576915984), source `09d59cc767e522e1f70a0c4a9aeb594027389699` (quota assets unchanged from merge `7c5e0c2b`). The UI, evidence helper and coverage JSON returned HTTP 200 and matched source bytes; the latter still honestly reported 20 families, two model-service mappings and 26 service resources. This is publication evidence for that revision, not for the unmerged MSM-019 additions. Vercel was not requested and its job was skipped.

The [collaborator capability map](../../../ops/PROVIDER-COLLABORATOR-CAPABILITY-MAP.md) links role/moniker declarations, concrete workflow/tool/context bindings and bounded GitHub provenance. Shared account commits do not identify an underlying model. Rubric Delphi outputs remain rubric-only, not independent provider ballots. No proposal-wide acceptance, formal review or human consensus is claimed by this implementation record. Current-head gates, technical review and deployment outcomes belong in the implementation PR and [status](../../../ops/PROVIDER-QUOTA-UPGRADE-STATUS.md).


## MSM-025 — initial v5/v1 prototype history

The owner clarified the architecture: Vultr's Python and TypeScript repositories are equivalent references used to inform our schemas, normalization, cache and capability design. Their parity guides one native adaptation; their source revisions remain pinned as design provenance.

The competing catalogue variants are repository-owned: **Incumbent v5.0.0** at `scripts/provider_model_catalog.py`, and **VultrInspired v1.0.0** at `scripts/provider_model_catalog_vultr_inspired.py`. The native projection consumes incumbent v5 documents and emits a versioned richer projection. It uses the existing Python runtime and offline fixtures, with zero network requests, credential lookups or inference calls. Live catalog refresh and inference remain separate provider integrations; Vultr compute and promotional capacity are outside scope.

DoE `DOE-VULTR-CATALOG-001` is versioned at v2.0.0. Its two variants are Incumbent and VultrInspired; Vultr Python and TypeScript commits are separate source references. The initial projection preserves incumbent records and access evidence, structures limits/modalities/capabilities/lifecycle/provenance, retains unknown fields, isolates malformed rows and diagnoses binary-float pricing. It cannot reconstruct decimal text already lost by incumbent float conversion. Source-native exact-price capture and broader modality fixtures remain follow-on work.

Runtime activation, provider admission, routing weights, credentials, quota policy, live inference and schedules remain unchanged. Promotion requires separate review and same-head validation.


## MSM-025 — full-pool scope correction (DoE v3.0.0)

The v2 prototype used the v5 live catalog collector as its only input. That collector is one observation adapter; the v3 population compiler defines the full provider/model universe.

The full incumbent pool includes 172 quota/service records across 118 provider keys, 91 model-lane records across 89 providers, a 60-provider g4f working catalog with 4,241 distinct provider/model pairs, and a 160-provider g4f universe with 9,588 enumerated pairs (5,347 upstream-only, 1,156 fork-only, 3,085 overlap). The repository also records a separate historical 7,341 Actions-verified endpoint floor dated 2026-11-01. These denominators remain distinct and evidence-qualified.

DoE v3.0.0 compares Incumbent v6.0.0 with VultrInspired v2.0.0 over a single source-hash-bound full-pool population. Every enumerated pair enters the tournament candidate population with provenance; runtime eligibility and inference admission remain separate gates. The existing v5 collector remains a live observation source within the larger pool.


## MSM-025 — review and validation update (2026-12-01)

Implementation scope is registered as MSM-025 and PR #5759 is Ready for Review at `d95dc45b0ec1368f57b28eadc3372837ddf1a471`. The current full-pool comparison is Incumbent v6.0.0 versus VultrInspired v2.0.0, with the incumbent v5 collector retained as one observation layer.

Four CodeRabbit findings were addressed and all four inline review threads were resolved. A failure-injection run then exposed direct pre-bundle writes in the population-input mode. The runner now routes both v5-input and full-pool modes through the staged bundle publisher; a fresh focused catalogue workflow is queued against the updated head.

The PR registers FLY-017, Provider Catalogue Review. The review request targets the current PR head and asks muse-vm for an independent implementation review, focused reproduction, paired artifacts and evidence-backed findings. FLY-006 carries the broadcast announcement. FLY-017 remains proposed pending a second-party ACK and reader-cadence evidence.

Current exact-head repository gate, Siglary validation, Termux smoke and RefTemplates evaluation are running or queued. The previous Termux smoke receipt passed on the earlier implementation head. An earlier note reported 83 dangling-reference findings (70 new, 13 known), but no audit receipt bound to that count and head is recorded here. The checked-in `scripts/ci/dangle_baseline.json` stores a 64-finding census for the narrower `.github/` and `apps/` scope at baseline ref `30cc86388b8679ec52cb63a90bd6a981d307dfde`; its stored `new`/`known` values describe that capture, not a current run. Reproducing the workflow census on this checkout returns 81 findings (68 new, 13 known) in that scope, but this local result is not an exact-head CI receipt or repository-wide census. Treat the earlier 83-count as unverified; the findings still require ownership triage.

DoE v3.0.0 remains planned pending reproducible paired artifacts and task-level receipts through the existing Mesh manager/router/admission/evaluator path. Candidate population and catalogue comparison remain separate from runtime admission, provider routing and inference outcomes.
