# Existing credentials and no-cost inference

## Production outcome: historical free access, inference rate-limited

[Production run 39432211461](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/39432211461), on merged safety implementation `9dee06ef18d70f373e961e6d767a051c24814d10` ([PR #1321](https://github.com/timerloggedout-spec/termux-monorepo/pull/1321)), completed its contract and observation jobs. The guarded smoke authenticated the existing `OPENROUTER_API_KEY`, verified `is_free_tier: true`, and verified live zero pricing for the exact allowlisted `liquid/lfm-2.5-2.6b:free` model. It issued exactly **one** bounded synthetic completion request. The endpoint returned **HTTP 429**; the receipt is `inference_ok: false`, `reason: inference_http_429`.

This establishes a historical rate-limit response, not successful inference or current eligibility. That run did not retain the current free-model request counter, so it does not prove positive quota today. Its sanitized evidence does not determine whether the 429 was account-wide, daily, model-specific, or upstream capacity. There was no retry, alternate model, paid fallback, key creation, payment, plan change, or account change. No successful completion or zero-cost usage receipt is claimed. Production admission and routing weights were unchanged; reconciliation still reports zero runtime-eligible research candidates. The workflow's green status means observations were collected, not that inference succeeded.

The same run re-confirmed the existing OpenRouter, Gemini, and Felo secret mappings below, with no repository Groq key or supported Hugging Face alias. Gemini and Felo remain blocked on current account-specific free entitlement, exact zero-USD pricing, and positive quota evidence. No inference request was sent to either. The earlier run's successful free-tier and zero-price checks are historical only; they are not current entitlement or quota proof.

## Current candidate: quota-gated, not yet production-executed

The isolated implementation is on `cue/provider-doe-production-20261203`. Its OpenRouter smoke reuses the private `scripts/provider_quota_service.py` reader. It requires fresh free-tier evidence and a valid positive `free_model_daily_requests` counter, then repeats that check immediately before a single bounded inference POST. It also requires the exact allowlisted model's live USD-zero price in the same run. The provider reports only the credential-selected key scope (`key:primary`), not an independently verified account identifier; preserve that limitation in any receipt.

This is a branch-local guard, not yet a current production receipt. The preceding trusted-branch smoke checked free-tier status and price but did not require or recheck positive quota. Do not use its `execute_free_smoke` path until the updated gate is the code running on the trusted execution ref. No fresh exact account/model entitlement, zero-price, and positive-quota evidence was available together in this task; no current route-eligibility count or live inference outcome is established.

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

## A deliberately bounded inference path

The manual `execute_free_smoke` input in the provider-batch workflow defaults to **false** and runs only from the trusted default branch after contract tests. It binds only `OPENROUTER_API_KEY` to the smoke step. The upgraded smoke reuses `scripts/provider_quota_service.py` and its fixed, private `GET /api/v1/key` adapter. It requires literal `is_free_tier: true` and a well-formed `free_model_daily_requests` integer triplet with `used + remaining = limit` and `remaining > 0`; the observation must be fresh and within its at-most-60-second validity window. The quota check runs before catalog lookup and is repeated immediately before the completion POST, so an intervening request that exhausts the pool blocks inference. The only scope available from the API is the credential-selected key (`key:primary`); the provider does not return an independently verified account identifier. No quota values, labels, balances, account responses, or identifiers are persisted.

After the quota recheck, the smoke requires one unambiguous live catalog record for the exact allowlisted model `liquid/lfm-2.5-2.6b:free`, with explicit zero prompt/completion pricing and no nonzero or unrecognized pricing value. A `:free` suffix alone is insufficient. Only then may it send **one** synthetic completion request, with at most 16 output tokens, no tools/plugins, no streaming, no retry, no alternate model, `allow_fallbacks: false`, `require_parameters: true`, and maximum prompt/completion/request/image prices all zero. Failure or uncertain response stops execution. No paid fallback is available.

A successful receipt additionally requires the expected synthetic reply, matching model identity, and explicit zero usage cost. Only sanitized booleans, fixed reason codes, the public model ID, and observation timestamps are persisted. Neither account metadata, quota counts, inference response bodies, nor credentials are artifacts. See [OpenRouter key metadata](https://openrouter.ai/docs/api-reference/limits), [provider routing and maximum prices](https://openrouter.ai/docs/guides/routing/provider-selection), and the existing [private quota service](../../scripts/provider_quota_service.py).

This smoke is not production admission, a quota reservation, a free-capacity guarantee, accepted new terms, or permission for recurring inference. It does not write `LLM_API_HUB_PROVIDER_POLICY`, routing weights, provider keys, or account settings. Native production admission remains exact-model, current, public-data-only, and fail-closed.

## Scheduled health is not inference authorization

Previously, the continuity probe could POST to Gemini based solely on a token and discovered model, and its OpenRouter POST lacked explicit maximum-price and no-fallback controls. The continuity path is now **catalog-only**. Gemini no-cost entitlement is unverified, so no Gemini completion is sent. OpenRouter smoke is available only through the explicit guarded manual path above. Strict continuity checks now judge catalogs, not unapproved inference.

Historical `inference_ok` values are not upgraded into current no-cost evidence. New receipts distinguish credential configuration, live catalogs, verification blockers, attempted requests, and successful zero-cost inference.

## 429 diagnosis: original details were not retained

The original run's retained Actions logs and sanitized smoke artifact contain `inference_http_429`, but no `Retry-After`, `X-RateLimit-*`, typed error category, or raw provider error. The original HTTP exception handler discarded those details. Therefore its exact cause and actionable reset cannot be recovered: neither elapsed wall time nor current free-account status establishes that the original restriction has cleared. **That historical receipt alone does not authorize another inference.** The current owner direction allows one bounded current smoke only if the upgraded same-run gate freshly confirms the exact key's free tier and positive free-model request quota, then verifies the live exact-model price is USD zero.

The manual `diagnose_free_limits` input defaults to false. When explicitly selected on trusted master, it runs a dedicated read-only job with only the existing `OPENROUTER_API_KEY`; it excludes the ordinary observation/smoke job even if both inputs are selected. Its only provider request is `GET /api/v1/key`. The artifact contains sanitized eligibility/quota booleans and reset-state enums, never balances, quota figures, labels, account identifiers, token values, or full responses. It cannot reconstruct the prior error or authorize an inference retry; the execution smoke independently obtains fresh quota evidence on the same key. On live master `9e27353a4f3aa1532f08109a7c42f7d1f352b9d2`, contracts fail on the proposal-workflow assertion and the quota-allocation mapping for `local.bonsai_llama_server`, and the coverage check is stale; the separate SambaNova key-isolation test passes. The `contracts_diagnostics` job can post the failure tail to issue #2672 on any contracts failure, so no dispatch was made in this task.

Future smoke failures preserve only allowlisted 429 categories and header/reset-state indicators. Generic 429/rate-limit errors remain unknown; upstream capacity requires explicit provider evidence. Daily token and request limits are distinct. Error-body reads are bounded and no raw error text is logged or persisted. No retry loop, model switch, paid fallback, secret mutation, production admission change, or scheduled inference is introduced.

Official semantics: [OpenRouter limits and read-only key metadata](https://openrouter.ai/docs/api_reference/limits) distinguish platform limits from upstream rate limiting; [error handling](https://openrouter.ai/docs/api_reference/errors-and-debugging) explains typed error metadata and optional `Retry-After`. A missing reset is not proof that waiting is sufficient, and deprecated key spending-limit fields are not a free-model request quota.
