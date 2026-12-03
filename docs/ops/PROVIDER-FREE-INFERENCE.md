# Existing credentials and no-cost inference

## Production outcome: historical free access, inference rate-limited

[Production run 39432211461](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39432211461), on merged safety implementation `9dee06ef18d70f373e961e6d767a051c24814d10` ([PR #1321](https://github.com/timerloggedout-spec/termux-monorepo/pull/1321)), completed its contract and observation jobs. The guarded smoke authenticated the existing `OPENROUTER_API_KEY`, verified `is_free_tier: true`, and verified live zero pricing for the exact allowlisted `liquid/lfm-2.5-2.6b:free` model. It issued exactly **one** bounded synthetic completion request. The endpoint returned **HTTP 429**; the receipt is `inference_ok: false`, `reason: inference_http_429`.

This establishes a historical rate-limit response, not successful inference or current eligibility. That run did not retain the current free-model request counter, so it does not prove positive quota today. Its sanitized evidence does not determine whether the 429 was account-wide, daily, model-specific, or upstream capacity. There was no retry, alternate model, paid fallback, key creation, payment, plan change, or account change. No successful completion or zero-cost usage receipt is claimed. Production admission and routing weights were unchanged; reconciliation still reports zero runtime-eligible research candidates. The workflow's green status means observations were collected, not that inference succeeded.

The same run re-confirmed the existing OpenRouter, Gemini, and Felo secret mappings below, with no repository Groq key or supported Hugging Face alias. Gemini and Felo remain blocked on current account-specific free entitlement, exact zero-USD pricing, and positive quota evidence. No inference request was sent to either. The earlier run's successful free-tier and zero-price checks are historical only; they are not current entitlement or quota proof.

## Current candidate: GET-only evidence; inference held

The isolated implementation is on `cue/provider-doe-production-20261203`. Its `provider_free_smoke.py --get-only` collector performs only the private OpenRouter `GET /api/v1/key` observation and exact-model `GET /api/v1/models` lookup. It writes detailed evidence to a new owner-only private file outside Git and emits a status-only `HOLD`; it does not send a completion request. The deprecated `--execute` switch is also network-free and always returns `HOLD`.

The key observation may contain provider-returned identity fields. When present, the service reduces them to a credential-keyed HMAC scope in private evidence; the original identifiers and counters stay private. That does not provide the exact endpoint-specific request headroom required by #5587. The collector therefore holds even when its key-level counter is positive and the exact model’s input/output prices are USD zero. No current route qualification or live inference outcome is established.

⌖OpenRouter `liquid/lfm-2.5-2.6b:free` → ▶ check the [official model page](https://openrouter.ai/liquid/lfm-2.5-2.6b) → ⊗ status=unavailable; latest provider-served date=2026-11-13 → ⤵ account-bound free entitlement, USD-zero price, and positive quota=`UNPROVEN`; provider API requests=0; route qualification=`NOT_ESTABLISHED`.

## What the current Actions inventory proves

[Trusted run 39431075928](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39431075928), on master `99acf512fbaf82d6a2d12924d547fa791200fac2`, successfully used the existing authorized operator credential to inspect repository Actions secret **names only**. The provider credentials relevant to this implementation are already mapped correctly:

| Stored Actions secret | Supported provider environment variable | Verified outcome |
|---|---|---|
| OPENROUTER_API_KEY | OPENROUTER_API_KEY | Resolved in Actions; historical free-tier and exact zero-price checks passed in run 39432211461; the single inference request returned HTTP 429. |
| GEMINI_API_KEY | GEMINI_API_KEY | Resolved in Actions; official model catalog observed. No current account-specific no-cost entitlement or quota established. |
| FELO_AI_API | FELO_AI_API | Resolved in Actions; model catalog observed. No current account-specific no-cost entitlement or quota established. |

No `GROQ_API_KEY` or supported Hugging Face alias appears in the current repository Actions inventory. This is not evidence about an unbound organization or environment secret. The supplied Groq Free account context does not create an API key. No key was created, copied out of Actions, renamed, rotated, or assigned to a different provider. Unrelated service and GitHub administration credentials are not inference-token substitutes.

The inventory now derives `provider_credentials` from the reviewed catalog credential registry. It reports canonical environment-variable names, recognized stored aliases, and either `missing_secret` or `configured_entitlement_unverified`. A stored name never establishes valid authentication, remaining quota, or free-account eligibility. Incomplete inventory reads never publish partial provider diagnosis.

## No inference path is currently enabled

The `execute_free_smoke` workflow input is deprecated, defaults to **false**, and invokes only the network-free `--execute` HOLD path. The separate `observe_openrouter_quota` input also defaults to **false**; when explicitly selected on the trusted default branch after its contract dependency passes, its job runs `--get-only`. The job stores its temporary detailed evidence under a mode-0700 directory outside Git, deletes the directory on exit, and uploads no artifact. The status output contains only a fixed decision, reason code, and `inference_attempted: false`.

The GET-only collector can establish neither the required exact account-to-route binding nor positive endpoint-specific headroom. It is not production admission, a quota reservation, a free-capacity guarantee, acceptance of new terms, or permission for inference. It does not change `LLM_API_HUB_PROVIDER_POLICY`, routing weights, provider keys, or account settings. The exact provider/model/account gates remain fail-closed; the real #5587 workload remains held until fresh evidence satisfies all of them. See [OpenRouter key metadata](https://openrouter.ai/docs/api-reference/limits), [provider routing and maximum prices](https://openrouter.ai/docs/guides/routing/provider-selection), and the [private quota service](../../scripts/provider_quota_service.py).

## Scheduled health is not inference authorization

Previously, the continuity probe could POST to Gemini based solely on a token and discovered model, and its OpenRouter POST lacked explicit maximum-price and no-fallback controls. The continuity path is now **catalog-only**. Gemini no-cost entitlement is unverified, so no Gemini completion is sent. OpenRouter smoke is available only through the explicit guarded manual path above. Strict continuity checks now judge catalogs, not unapproved inference.

Historical `inference_ok` values are not upgraded into current no-cost evidence. New receipts distinguish credential configuration, live catalogs, verification blockers, attempted requests, and successful zero-cost inference.

## 429 diagnosis: original details were not retained

The original run's retained Actions logs and sanitized smoke artifact contain `inference_http_429`, but no `Retry-After`, `X-RateLimit-*`, typed error category, or raw provider error. The original HTTP exception handler discarded those details. Therefore its exact cause and actionable reset cannot be recovered: neither elapsed wall time nor current free-account status establishes that the original restriction has cleared. **That historical receipt alone does not authorize another inference.** This branch has no active inference path: `--execute` returns network-free `HOLD`, and `--get-only` collects private evidence without a completion request. A real #5587 workload remains conditional on fresh exact-route and endpoint-headroom gates; the current key-level diagnostic does not satisfy them.

The manual `diagnose_free_limits` input defaults to false. When explicitly selected on trusted master, it runs a dedicated read-only job with only the existing `OPENROUTER_API_KEY`; it excludes the ordinary observation/smoke job even if both inputs are selected. Its only provider request is `GET /api/v1/key`. The artifact contains sanitized eligibility/quota booleans and reset-state enums, never balances, quota figures, labels, account identifiers, token values, or full responses. It cannot reconstruct the prior error or authorize an inference retry; the execution smoke independently obtains fresh quota evidence on the same key. On live master `9e27353a4f3aa1532f08109a7c42f7d1f352b9d2`, contracts fail on the proposal-workflow assertion and the quota-allocation mapping for `local.bonsai_llama_server`, and the coverage check is stale; the separate SambaNova key-isolation test passes. The `contracts_diagnostics` job can post the failure tail to issue #2672 on any contracts failure, so no dispatch was made in this task.

Any future inference implementation would need to preserve only allowlisted 429 categories and header/reset-state indicators. Generic 429/rate-limit errors remain unknown; upstream capacity requires explicit provider evidence. Daily token and request limits are distinct. Error-body reads must be bounded and raw error text kept out of logs and persisted evidence. The current branch sends no inference request and introduces no retry loop, model switch, paid fallback, secret mutation, production admission change, or scheduled inference.

Official semantics: [OpenRouter limits and read-only key metadata](https://openrouter.ai/docs/api_reference/limits) distinguish platform limits from upstream rate limiting; [error handling](https://openrouter.ai/docs/api_reference/errors-and-debugging) explains typed error metadata and optional `Retry-After`. A missing reset is not proof that waiting is sufficient, and deprecated key spending-limit fields are not a free-model request quota. The current branch collector is GET-only; it does not retry or send an inference request.

## 2026-12-03 full catalog observation and route boundary

`provider-batch.yml` now derives its catalog request list from `scripts.provider_model_catalog.ENDPOINTS` (29 provider-level catalog adapters/URLs at this revision). The observer is still trusted-default-branch/manual and GET-only; it preserves the larger provider inventory, including G4F, Puter, and `REFERENCE_ONLY` metadata. This transport-observer set is distinct from the provider×model endpoint census, service inventory, and routing qualification set.

The optional `provider-model-catalog/v5` projection remains caller-optional, and current production router callers do not pass it. Catalog observations therefore do not activate routes. Each production POST still requires fresh exact provider × model × account free entitlement, USD 0 input/output pricing, positive same-scope quota, positive endpoint-specific request headroom for the resolved endpoint, and positive finite role suitability. Shared `/key` counters remain insufficient for endpoint headroom; current qualification is `HOLD`.

Validation remains offline: 249 focused tests pass, while four `tests/test_doe_family.py` feed/record/schema consistency failures remain in unchanged data paths. Provider GETs=0; inference POSTs=0; workflow dispatches=0; real-task completions=0 for this continuation.
