# Provider setup: remaining human inputs

This checklist covers decisions automation cannot establish safely. No provider was signed up for, no terms accepted, and no credential or route was activated in this task. A catalog listing, key name, or green contract test is not account-entitlement evidence.

## What is already implemented

The completed transport batch covers all **117 exact directory model claims across 16 provider families**: 101 through explicit native admission and 16 through the pre-existing OpenRouter transport. It does not prove that all models are currently offered or usable. Catalog adapters now cover **15/16** families: 14 published contracts plus ModelScope's current, explicitly runtime-observed public route. Only Z.ai's model-list contract remains unverified (3 claims). FreeLLMAPI's 37 static provider references contain no extracted exact models; three class identities (Cloudflare, Cohere and ModelScope) map to implemented transports, not 37 completed endpoint integrations. Additional SambaNova and public-research service code are tracked separately in [continued expansion](PROVIDER-SERVICE-EXPANSION.md), without inflating the pinned-model denominator.

[Production run 39396483576](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39396483576) verified 702 catalog entries, 30 exact pinned matches, operator-authenticated feedback with repository-admin permissions and a successful **keyless Firecrawl public-source scrape**. That research path requires no signup/contact and is not a remaining human blocker. It used no credentials or paid fallback. Provider inference and the live Origin/DeepAgent worker remain separate and unestablished.

## Account, signup, terms, and no-cost admission

The user authorized account setup and use of the existing issue #184 credentials. Routine setup may proceed on official provider surfaces when an appropriate Agent-owned contact and sufficient account information are available. This session has no usable signup credential or Agent-owned contact; the user's identification-only profile email must not be substituted. Email/phone verification, real-name checks, first-time OAuth permission grants, or missing account facts are human handoff points, not reasons to fabricate an account. Confirm owner/organization, region, exact model and endpoint, current price/credit status, quota limits, and permitted public-data use. Record applicable terms and data-use/retention/training conditions rather than inferring acceptance from a key. Trial, promotional credit, evaluation-only, or uncertain billing is not permanent no-cost admission. If spending cannot be technically prevented, leave the route disabled.

Agent-profile/contact discovery is unavailable in this execution session. The remaining account inputs are:

| Needed input | Why it is needed | What happens next |
|---|---|---|
| Appropriate Agent-owned email and access to its verification | Provider signups cannot use the identification-only profile email | Complete routine official setup, then pause only for actual verification or missing facts |
| Missing provider credentials, especially a current HF token | Current names-only inventory and runtime alias checks did not find them | Bind on the authorized secret surface; rerun catalogs without exposing values |
| SambaNova key and confirmed no-payment-method account | Its separate native adapter is implemented, but a public free-tier table is not account verification | Establish the actual free account, then test only its admitted exact production model |
| ModelScope owner/identity decision | Official API documentation requires Alibaba account binding and real-name verification | Authorized owner completes identity-dependent steps; do not invent an Agent identity |
| Provider/model account evidence | Catalog visibility does not establish no-cost status, accepted terms, quota or permitted data use | Record bounded exact-model admission, then separately test public/synthetic inference |

Before proposing runtime admission, provide an auditable, redacted record of provider/model, verification date, account class (never account secrets), exact terms/source links, data classification, no-cost constraint and its scope, capability evidence, applicable quotas, and expiry/recheck date. Do not include keys, personal data, raw account screenshots, or confidential prompts in Git. Use only public/synthetic inputs unless a separate data review permits more. The existing `research-provider-admission/v1` fields are operator assertions, not a provider-verification mechanism; see [provider batch](PROVIDER-BATCH-IMPLEMENTATION.md#explicit-account-admission) and [research safety boundaries](FREE-LLM-PROVIDER-RECON.md#security-privacy-and-terms-risks).

## Hugging Face secret alias parity

The batch, catalog, native chat, and availability paths support `HUGGINGFACE_TOKEN`, `HUGGING_FACE_HUB_TOKEN`, `HF_API_TOKEN`, and `HF_TOKEN`. An older names-only comment on [issue #184](https://github.com/timerloggedout-spec/termux-monorepo/issues/184) identified canonical `HF_TOKEN`; current evidence supersedes that historical assumption. [Production run 39381048664](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39381048664), on merged implementation `194f5678108befc4ab759523a5889cc511028d97`, successfully listed **30 repository Actions secret names** using existing authorization. None was a supported HF alias or an identifiable misnamed HF token. The running job also reported all four HF aliases unavailable. [Expanded run 39391543058](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39391543058) repeats the missing runtime aliases while successfully observing 645 catalog models and 26 exact pinned matches. This is a missing current credential on the tested surface, not an unfixed alias. Groq, Mistral, Cerebras, NVIDIA and Omni credentials were also unavailable. Environment- or organization-scoped stores outside this repository-name inventory are not declared absent. Saved-secret search found no entries. Supply/rebind a valid HF credential on an authorized surface or complete account setup with an Agent-owned contact and verification. Never expose values. Sources: [batch](../../.github/workflows/provider-batch.yml), [availability](../../.github/workflows/provider-availability.yml), [catalog](../../scripts/provider_model_catalog.py), [probe](../../scripts/provider_availability_probe.py).

## Origin-device tunnel and access

Any action involving an origin-device tunnel or private access path requires its authorized operator to confirm device identity and purpose, the intended endpoint/port, least-privilege scope, exposure (private tailnet/tunnel versus public), duration, and revocation path before access is granted. Current device inventory shows only a Sandbox entry; no Origin phone/Termux is available, so Pinggy, ADB, and tailnet access cannot be asserted. Do not publish tunnel URLs, device identifiers, tokens, or private service details in proposal text or logs. Verify connectivity only through the approved access mechanism; a successful tunnel does not grant provider-account authority or permission to expose an inference endpoint. Record only redacted authorization/evidence and remove temporary access when the task ends. Existing origin-device controls include [`device-identity.sh`](../../scripts/termux/devices/device-identity.sh) and the [`NODE-ROLE-SCHEMA`](NODE-ROLE-SCHEMA.md) operational context.

The production inventory does confirm the three existing SSH secret names are configured. It does not prove their values are valid or that the tunnel is reachable. The repository's approved `ops/termux-bridge/current.json` still has `status: unknown`, no expiry and no active manifest. [Bridge run 39380914072](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39380914072) succeeded by explicitly **skipping** SSH identity installation, payload synchronization and task dispatch. A green skip is not a working Origin administrator. Publish an authorized, current device/host identity and bridge manifest before remote administrative execution; do not bypass that admission because SSH secret names exist.

[Fresh remote canary 39381490398](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39381490398) returned `health -> 000`, `curl_rc=6`: the configured agent endpoint failed DNS resolution. Its green operational-lag classification is not health success. Restore the active Origin tunnel endpoint and publish a current approved bridge manifest; then the existing remote task path can be tested without bypassing its controls.

## DeepAgent administration

DeepAgent task dispatch, role/transport changes, worker claims, and origin-device synchronization are administrative controls, not ordinary provider research. The authorized administrator must verify target worker/device, task scope, transport, least privilege, expected side effects, and stop/recovery path before dispatch; ensure task output contains no provider secrets or personal data. Do not claim a live worker or successful dispatch without attributable execution evidence. This document does not request or perform a DeepAgent dispatch, modify worker configuration, or authorize credentials. See [`run-deepagent-task.sh`](../../scripts/termux/run-deepagent-task.sh) and the [DeepAgent bridge workflow](../../.github/workflows/deepcli-agent-bridge.yml).

`DeepAgent.py --help`, `--doctor`, role validation and mocked `release_steward` execution now pass, as do the existing agent execution tests. No `admin` permission tier was invented. This checkout lacks the optional `src.gh_broker`; GitHub tool use fails closed rather than silently executing an unrestricted shell. A real provider-backed task and Origin worker remain unverified. These are remaining operational acceptance criteria, not completed capabilities.

## Current disposition

Direct code repairs, tests, deployment, existing-credential use, and routine signup steps within the user's authorization are executable work, not blanket human-only gates. Remaining human inputs are a usable Agent-owned signup contact/verification where required, any genuinely missing credentials or first-time permission grants, and an authorized reachable Origin device. Exact-model no-cost admission still requires account evidence; catalog success alone does not activate inference. The voting record separately awaits real independent ballots, never synthetic votes or inferred consent.

## 2026-12-03 live activation evidence and blockers

Provider inventories are continuously harvested and growing, including G4F, Puter, and other sources. The current `ops/quota/registry.json` snapshot has **173 service rows**, meeting the owner's **172-row minimum floor**, but it is not the full provider/model catalog or route universe. Its G4F family currently has **61 children**; **60** are explicitly `REFERENCE_ONLY` with `runtime_eligible=false`. `g4f.puter` is one such reference record, not a callable route. Preserve all existing reference rows and keep harvested metadata distinct from runtime eligibility. Service rows, provider/model pairs, wired endpoints, selectable arms, dispatches, invocation verdicts, task-completion proofs, agent-loop arms, and qualified provider × model × account routes are different counts.

The latest checked-in `ops/quota/swarm-feed.json` snapshot was generated at **2026-12-03T14:30:36Z**. Its projection reports 97 provider labels and 99 provider/model records (2 populated records, 95 provider gaps); across those 99 records, positive remaining-quota readings: **0**. Population labels are not current entitlement or route qualification. The feed contains no exact account-scope plus USD-zero input/output price proof. No exact provider × model × account route is currently established by this proof surface; the actual possible/qualified route count remains **NOT_ESTABLISHED**. This is not a fleet-wide absence claim: the Nov 17 owner amendment requires cross-channel receipts before any fleet-wide gap claim. Live inference, quota probes, deployments, stress tests, quota mutations, signups, and new terms acceptance performed in this task: **0**.

The separate availability ledger remains historical: `ops/inference/availability-ledger.json` was generated at **2026-11-18T09:10:44Z** and records 0 providers with recent success and 0 measured calls in 24 hours. The Dec 3 quota-feed snapshot is not a substitute for exact current account, price, and quota proof.

Shared admission is enforced across native provider endpoints, model-router selection, and runtime catalog projection while retaining the existing Mesh/catalog routes. A route needs an exact model, trusted current free entitlement, USD-zero input/output pricing, and positive remaining quota bound to the same account scope. Missing or stale quota is `quota_unknown`, not zero; missing, stale, ambiguous, mismatched, nonzero-price, or exhausted evidence blocks before provider POST. Discovery is separate from runtime qualification; local counters and registry membership are not provider quota. Invocation is bounded to one POST without model fallback/retry, and blocked calls are not stamped as completed by DoE.

The build-arm selector and pre-POST gate require fresh cadence, matching source hashes, a valid fresh quota snapshot, and positive headroom. Current `ops/que/feeds/pool-cadence.json` was generated **2026-11-12T15:47:46Z**; it has **0/7 eligible**, `ledger_read=unavailable`, and no snapshot. Issue #5258 remains 0/7 until snapshot publication; #5459 remains open/unvalidated. Historical Actions run [44420320995](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/44420320995) failed at selector, skipped both builders, and made **0** provider invocations. Baseten's prepaid-credit route cannot satisfy the $0 gate. Preserve headroom as `exact | lower_bound | zero_until_reset | unknown` and bounded probe→next-cycle semantics; no probe is authorized by this evidence.

Keep the denominator unresolved: #3095 accounts for **88 invoke-wired + GitHub excluded-by-kind = 89 accounted**, not 89 qualified/selectable routes. “89 wired” remains disputed until a current full-surface roster is joined to dispatch receipts; #5587/#5928 repeat the count without reconciling the denominator. #5587's **10/0/10 `quota_unknown`** is build-executor-only, not fleet-wide; no fleet-wide gap may be claimed without the required cross-channel receipts.

Evidence tiers remain separate. #3141 records 26 provider-invocation verdicts, including two `ok:true`: Cohere `c4ai-aya-expanse-32b` and Baseten `openai/gpt-oss-120b`; these historical verdicts do not establish current endpoint qualification. Six dated cert-unit completions (2 Cohere, 4 Sealion) are task proofs, not endpoint qualification. Census run **43362362482** separately records four agent-loop arms: Sealion, Cohere, Baseten, and Gemini CLI. The Nov 2 “21” is a self-counted dispatch tally, not success; a workflow exit/pass is not task completion. SiliconFlow HTTP 200 without completion text is `ok:false`; `live-3` says `model_never_invoked`; `gemini-dispatch.yml` is retired. #3443 hardened cert-unit stamp landing after fan-out loss with patch snapshots/retries against fresh master.

Quota evidence nuance: pre-#5587 diagnostics distinguished request/token windows, shared pools, credits/promotions, and reset cycles. The three-bucket taxonomy is a later synthesis; `limit_diagnostic` began Nov 18. Missing/stale evidence remains `quota_unknown`/HOLD, never zero.

Remaining blockers: fresh trusted exact provider/model/account free-entitlement proof, USD-zero input/output prices, and positive remaining quota bound to that account; a published fresh quota snapshot plus qualifying cadence/headroom for any build arm; provider credentials/setup where applicable; and cross-channel receipts before any fleet-wide inventory claim. Preserve the FLY-006/QDesk collision-screen hold and unresolved FLY-014 confirmation. No authorized Muse/Hark route was confirmed; messages sent and participant evidence authored by this task: **0**.

Validation on the separate revalidation branch: **171 local mock-only tests passed**; these validate mechanics only. No provider POST, quota probe, deployment, stress test, quota mutation, signup, new terms acceptance, manual workflow dispatch, or promotion occurred. The branch push automatically ran DO Statement Style, Sweep Accountability, and Devin Wiki reconciliation. Run **47136217904** completed successfully after the indexing step found `DEVIN_API_KEY` absent and recorded `not_provisioned`; no Devin API request or ACU use is evidenced. Hosted-runner billing is not reported by that workflow and is **not established**. Workspace storage after creating the additional worktree was **98% used (2.0 GB free)**; no user worktree or backup was removed, and only the test-generated catalog projection was restored.

## Whole-system DoE and PR-trigger disposition (2026-12-03)

The canonical protocol is [DOE-FAMILY.md](DOE-FAMILY.md) with its
[scoring intake](DOE-SCORING-INTAKE.md). Production verification must use
existing real Issues, PRs, and registered FlyWheel tasks from
`termux-monorepo` and Tribute Lanes, routed through provider/model
harvesting, QDesk selection/dispatch, router/runtime, telemetry/provenance,
and scoring. The minimum 172 service-record floor is not a catalog cap;
retain G4F/Puter and `REFERENCE_ONLY` inventory semantics. Do not collapse
inventory, routes, dispatches, invocations, task completions, agent-loop
proofs, or scored work into a single count.

The branch changes `.github/workflows/build-arm-census.yml`, so a matching
PR-open/synchronize event runs its bounded synthetic `Reply OK` and
read-file census. Its request path is `chat_once` → `http_chat` →
`arm_proof_denial` → shared `authorize_invocation`, before provider POST.
The workflow supplies neither `LLM_API_HUB_PROVIDER_POLICY` nor
`PROVIDER_QUOTA_EVIDENCE_FILE`; with those proofs absent, the request is
denied before network I/O. `ENFORCE_FREE_ONLY=true` also excludes
credit-funded arms. Any green census result is mechanics evidence only,
not live route qualification or production DoE. The separate live-build
job requires an `arm-live-build` label; this task does not apply that label.

As of the checked-in latest evidence on 2026-12-03: the provider/model
projection generated at **14:30:36Z** has **99 records and 0 positive
remaining-quota readings**, and it carries no exact account-scope plus
USD-zero pricing proof. Pool cadence remains dated **2026-11-12T15:47:46Z**
with **0 eligible arms**, `ledger_read=unavailable`, and no snapshot. No
exact provider × model × account route is established; do not report
production verification until a real task completes through a route with
fresh matching free-entitlement, zero-price, and positive-quota evidence.
