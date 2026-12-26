# Compounding Batch W2 — Next 25 Evidence-Joined Candidates

**Status:** candidate manifest; all 25 admission decisions are `HOLD_UNKNOWN`  
**Parent specification:** `docs/PROVIDER-COMPOUNDING-WAVE-PLAN.md`  
**Prior batch:** `docs/PROVIDER-COMPOUNDING-W1-CANDIDATES.md`  
**Target branch:** `chatgpt/compounding-wiring-expansion`  
**Selection:** successful smoke-artifact rows 26–50 after filtering the 160-row artifact to `inference_ok=true`; exact provider + model join to `ops/quota/endpoints-db.csv`.

> Naming: “Compounding Batch W2” means the second 25-row delivery batch. The parent plan’s evidence-class “W2” remains the separate 77-candidate probe-confirmed cohort.

## 1. Evidence snapshot

| Source | Snapshot / identity |
|---|---|
| G4F smoke artifact | Artifact ID `13154370032`; run ID `41457191473`; ZIP SHA-256 `7b55a463403a5319d5fd0248de11f2863e1e63d4737949f667987b74cd613c55` |
| Artifact payload | `g4f-inference-smoke.json`; SHA-256 `309d121157551bab9713bed5cae0c157ee5a16fa15f49ba4b21f1877e43bc8ff` |
| Smoke observation | `2026-11-02T14:23:55.445475+00:00`; 160 result rows; 83 `inference_ok=true` |
| Workflow state | `smoke` job concluded `cancelled`; bounded-smoke step `cancelled`; sanitized receipt upload `success`. Per-row successful results remain historical evidence; workflow-level success is unclaimed. |
| `endpoints-db.csv` | Blob SHA `df7a2a0302b899dc2471ac5da0045ac6268f57c2`; 9,588 data rows |
| G4F working inventory | Blob SHA `2a824787b423c9a0e0edeff899b586203abe7666`; `probed_at=2026-11-01T15:51:00.715199+00:00` |
| Quota feed | `ops/que/feeds/bucket-headroom.json`; blob SHA `c2a203c5f70e0e6ea248da5a89fbc4273dd84b80`; generated `2026-12-03T12:57:07Z` |

The 25 selected artifact rows join one-to-one to `endpoints-db.csv` by exact provider and model. Every joined row has `probe_ok=True`; every corresponding artifact row has `inference_ok=true`. Both signals are historical and require refresh before execution.

## 2. Next 25 candidates

Ordinal is the position in the filtered 83-row successful-result sequence, continuing after W1 ordinals 01–25. Latency is the artifact’s recorded value.

| # | Provider | Exact model | Probe | Completion | Latency | Admission |
|---:|---|---|---|---|---:|---|
| 26 | AnyProvider | `srv_mp5miql908c8738d71be:community/NamanSoni78/nemotron-3-ultra-550b-a55b` | `true` | `true` | 3.23 s | **HOLD_UNKNOWN** |
| 27 | AnyProvider | `srv_mve15k17fe3d549fd0b8:nvidia/nemotron-3-ultra-550b-a55b:free` | `true` | `true` | 2.87 s | **HOLD_UNKNOWN** |
| 28 | AnyProvider | `stabilityai/sdxl-turbo` | `true` | `true` | 3.79 s | **HOLD_UNKNOWN** |
| 29 | AnyProvider | `stealth/glyph-cluster` | `true` | `true` | 6.49 s | **HOLD_UNKNOWN** |
| 30 | AnyProvider | `turbo` | `true` | `true` | 3.34 s | **HOLD_UNKNOWN** |
| 31 | CohereForAI_C4AI_Command | `command-a` | `true` | `true` | 1.43 s | **HOLD_UNKNOWN** |
| 32 | CohereForAI_C4AI_Command | `command-a-03-2025` | `true` | `true` | 0.26 s | **HOLD_UNKNOWN** |
| 33 | CohereForAI_C4AI_Command | `command-r-08-2024` | `true` | `true` | 0.62 s | **HOLD_UNKNOWN** |
| 34 | CohereForAI_C4AI_Command | `command-r-plus-08-2024` | `true` | `true` | 0.22 s | **HOLD_UNKNOWN** |
| 35 | CohereForAI_C4AI_Command | `command-r7b-12-2024` | `true` | `true` | 0.21 s | **HOLD_UNKNOWN** |
| 36 | Gemini | `cf41b0e0dd7d53e5` | `true` | `true` | 67.85 s | **HOLD_UNKNOWN** |
| 37 | Gemini | `gemini-2.0` | `true` | `true` | 87.67 s | **HOLD_UNKNOWN** |
| 38 | Gemini | `gemini-2.0-flash` | `true` | `true` | 73.71 s | **HOLD_UNKNOWN** |
| 39 | Gemini | `gemini-2.0-flash-thinking` | `true` | `true` | 76.02 s | **HOLD_UNKNOWN** |
| 40 | Gemini | `gemini-2.0-flash-thinking-with-apps` | `true` | `true` | 69.95 s | **HOLD_UNKNOWN** |
| 41 | Gemini | `gemini-2.5-flash` | `true` | `true` | 69.69 s | **HOLD_UNKNOWN** |
| 42 | Gemini | `gemini-3.1-flash-lite` | `true` | `true` | 69.86 s | **HOLD_UNKNOWN** |
| 43 | Gemini | `gemini-3.5-flash` | `true` | `true` | 45.70 s | **HOLD_UNKNOWN** |
| 44 | Gemini | `gemini-3.5-flash-lite` | `true` | `true` | 40.85 s | **HOLD_UNKNOWN** |
| 45 | Gemini | `gemini-3.5-flash-lite-thinking` | `true` | `true` | 49.43 s | **HOLD_UNKNOWN** |
| 46 | Gemini | `gemini-3.5-flash-thinking` | `true` | `true` | 59.66 s | **HOLD_UNKNOWN** |
| 47 | Gemini | `gemini-3.5-flash-thinking-lite` | `true` | `true` | 46.43 s | **HOLD_UNKNOWN** |
| 48 | Gemini | `gemini-3.6-flash` | `true` | `true` | 63.91 s | **HOLD_UNKNOWN** |
| 49 | Gemini | `gemini-3.6-flash-thinking` | `true` | `true` | 57.84 s | **HOLD_UNKNOWN** |
| 50 | Gemini | `gemini-3.7-flash` | `true` | `true` | 63.29 s | **HOLD_UNKNOWN** |

## 3. Exact join and route reconciliation

| Provider | Rows | endpoints-db evidence | Route identity | Admission evidence |
|---|---:|---|---|---|
| AnyProvider | 5 | All five exact joins have `probe_ok=True`; source `upstream-g4f`; endpoint URL, auth, quota key, and limit are blank; diagnostic `unmapped` | Physical endpoint unresolved | Provider-scoped bucket/headroom absent |
| CohereForAI_C4AI_Command | 5 | All five exact joins have `probe_ok=True`; quota key `g4f.cohereforai_c4ai_command`; limit blank; window `unknown`; diagnostic `upstream-enforced` | One shared URL: `https://coherelabs-c4ai-command.hf.space` | No matching provider-arm headroom record; upstream enforcement metadata supplies no remaining-request bound |
| Gemini | 15 | All 15 exact joins have `probe_ok=True`; quota key `gemini.api_free`; limit blank; window `daily (RPD)`; diagnostic `live-read` | One shared URL: `https://gemini.google.com` | Current feed has `gemini-api-free` in `unreadable` state; its lower-bound observation is dated `2026-11-13T22:44:41Z` with `valid_until=null`; feed key-to-endpoint quota-scope coverage is unproven |

**Identity result:** 3 provider IDs; 2 resolved endpoint URLs; 1 unresolved route group. The 15 Gemini model rows share one URL and the five Cohere model rows share one URL. Model-row count therefore does not equal independent physical endpoint count or three-endpoint probation capacity.

## 4. Admission determination

Apply the parent contract per provider credential/bucket scope immediately before dispatch:

- **AnyProvider:** `HOLD_UNKNOWN` — endpoint URL and quota scope are unmapped; no provider-scoped headroom proof exists.
- **CohereForAI_C4AI_Command:** `HOLD_UNKNOWN` — quota key is recorded, while limit, remaining headroom, validity window, and matching provider-arm feed evidence are absent.
- **Gemini:** `HOLD_UNKNOWN` — current provider-arm record is unreadable and its only lower-bound observation is stale, lacks `valid_until`, and has no demonstrated coverage join to `gemini.api_free`.

The quota feed’s GitHub token and App-installation capacity describe GitHub API capacity, not inference quota. Configured limits, upstream-enforced labels, old successful completions, and historical probes do not establish current provider-scoped headroom.

**Batch decision:** 25/25 `HOLD_UNKNOWN`; 0 admitted; 0 provider invocations authorized.

## 5. Next gates

1. Refresh endpoint probes and preserve fresh source timestamps.
2. Resolve AnyProvider’s canonical endpoint, adapter, model route, and credential/quota scope.
3. Resolve Cohere and Gemini credential scopes and map each exact scope to a current provider-arm headroom record or valid coverage-stamped bound.
4. Recompute admission immediately before each dispatch.
5. Count probation slots by distinct canonical physical route and independently proven quota scope, not model rows.
6. Emit one `endpoint-participation/v1` receipt for every eventual attempt, including held decisions.

This manifest records historical evidence and current admission state. It changes no provider wiring and authorizes zero provider calls.
