# W1 Candidate Manifest — First 25 Evidence-Qualified Provider/Model Rows

**Status:** candidate manifest; all 25 admission decisions are HOLD_UNKNOWN  
**Parent specification:** `docs/PROVIDER-COMPOUNDING-WAVE-PLAN.md`  
**Target branch:** `chatgpt/compounding-wiring-expansion`  
**Selection:** first 25 rows with `inference_ok=true` in the archived G4F smoke artifact, joined by exact provider + model to `ops/quota/endpoints-db.csv`.

## 1. Evidence snapshot

| Source | Snapshot / identity |
|---|---|
| G4F smoke artifact | Artifact ID `13154370032`; run ID `41457191473`; SHA-256 `7b55a463403a5319d5fd0248de11f2863e1e63d4737949f667987b74cd613c55` |
| Smoke observation | `2026-11-02T14:23:55.445475+00:00`; 160 result rows; 83 `inference_ok=true` |
| Smoke artifact workflow state | Job and bounded-smoke step concluded `cancelled`; sanitized artifact upload step succeeded. Per-row successful results are retained as historical evidence; the workflow run is not represented as a successful run. |
| endpoints-db | `ops/quota/endpoints-db.csv`; blob SHA `df7a2a0302b899dc2471ac5da0045ac6268f57c2` |
| G4F working inventory | `data/g4f-working/working-endpoints.json`; blob SHA `2a824787b423c9a0e0edeff899b586203abe7666`; `probed_at=2026-11-01T15:51:00.715199+00:00` |
| Quota feed | `ops/que/feeds/bucket-headroom.json`; blob SHA `c2a203c5f70e0e6ea248da5a89fbc4273dd84b80`; generated `2026-12-03T12:57:07Z` |

The candidate order below follows the artifact order after filtering to `inference_ok=true`. Every row has an exact provider/model match in endpoints-db with `probe_ok=True`. Therefore each row carries both evidence flags:

- `probe_ok=true` — endpoints-db probe evidence.
- `completion_receipt=true` — sanitized artifact row with `inference_ok=true`.

The completion evidence is historical and predates this manifest by approximately one month. Refresh the endpoint probe and admission evidence before dispatch.

## 2. First 25 candidates

| # | Provider | Exact model | Evidence | Artifact latency | Admission | Admission basis |
|---:|---|---|---|---:|---|---|
| 01 | AgentTools | `auto` | `probe_ok ✓` + `completion ✓` | 3.01 s | **HOLD_UNKNOWN** | Static `g4f.agenttools` limit 250/day; current remaining headroom absent |
| 02 | AnyProvider | `nemotron-3-ultra-550b-a55b` | `probe_ok ✓` + `completion ✓` | 5.17 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 03 | AnyProvider | `nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B` | `probe_ok ✓` + `completion ✓` | 5.21 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 04 | AnyProvider | `nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16` | `probe_ok ✓` + `completion ✓` | 4.33 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 05 | AnyProvider | `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | `probe_ok ✓` + `completion ✓` | 6.20 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 06 | AnyProvider | `nvidia/nemotron-3-ultra` | `probe_ok ✓` + `completion ✓` | 5.20 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 07 | AnyProvider | `nvidia/nemotron-3-ultra-550b-a55b` | `probe_ok ✓` + `completion ✓` | 4.52 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 08 | AnyProvider | `nvidia/nemotron-3-ultra-550b-a55b:free` | `probe_ok ✓` + `completion ✓` | 3.66 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 09 | AnyProvider | `nvidia/nemotron-3.5-lightning:free` | `probe_ok ✓` + `completion ✓` | 6.88 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 10 | AnyProvider | `o4-mini` | `probe_ok ✓` + `completion ✓` | 246.60 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 11 | AnyProvider | `o4-mini-2025-04-16` | `probe_ok ✓` + `completion ✓` | 265.78 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 12 | AnyProvider | `openai/gpt-4` | `probe_ok ✓` + `completion ✓` | 166.72 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 13 | AnyProvider | `openai/gpt-4o-2024-05-13` | `probe_ok ✓` + `completion ✓` | 43.46 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 14 | AnyProvider | `openai/gpt-4o:batch` | `probe_ok ✓` + `completion ✓` | 62.88 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 15 | AnyProvider | `openai/o3-mini` | `probe_ok ✓` + `completion ✓` | 234.49 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 16 | AnyProvider | `openai/o4-mini` | `probe_ok ✓` + `completion ✓` | 197.40 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 17 | AnyProvider | `openrouter/auto` | `probe_ok ✓` + `completion ✓` | 192.23 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 18 | AnyProvider | `openrouter/free` | `probe_ok ✓` + `completion ✓` | 2.50 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 19 | AnyProvider | `perplexity` | `probe_ok ✓` + `completion ✓` | 3.45 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 20 | AnyProvider | `perplexity/sonar` | `probe_ok ✓` + `completion ✓` | 3.69 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 21 | AnyProvider | `pplx_pro` | `probe_ok ✓` + `completion ✓` | 3.46 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 22 | AnyProvider | `r1-1776` | `probe_ok ✓` + `completion ✓` | 3.40 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 23 | AnyProvider | `reasoning` | `probe_ok ✓` + `completion ✓` | 3.48 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 24 | AnyProvider | `reflection/beam-free` | `probe_ok ✓` + `completion ✓` | 0.76 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |
| 25 | AnyProvider | `sdxl-turbo` | `probe_ok ✓` + `completion ✓` | 3.45 s | **HOLD_UNKNOWN** | Quota record and provider headroom absent |

## 3. Admission determination

The current quota feed contains no provider-arm bucket for `AgentTools` or `AnyProvider`. The feed's healthy GitHub App installation buckets describe GitHub API capacity and do not cover inference quota. The Gemini provider-arm entry is unreadable and carries a stale observation; it does not cover these candidates.

- **AgentTools / auto:** endpoints-db records quota key `g4f.agenttools` and configured limit 250 requests/day. A configured limit supplies a ceiling; current remaining requests and a validity window remain unobserved.
- **AnyProvider / 24 model rows:** endpoints-db quota fields are blank. Provider credential scope, route identity, and current remaining headroom require resolution.
- **All 25:** admission state `HOLD_UNKNOWN`; refresh provider-scoped live headroom or attach a valid coverage-stamped bound before any invocation.

## 4. Identity and cohort constraints

The source CSV records provider/model rows, not independently resolved physical routes. Its `endpoint_url` field is blank for all 25 candidates. The list contains two provider IDs: AgentTools (one model row) and AnyProvider (24 model rows).

Treat these as 25 evidence-qualified provider/model candidates. Resolve canonical route IDs and exact endpoint URLs before counting distinct physical endpoints or assigning three independent probation slots. The 24 AnyProvider model rows may share one provider route and one quota bucket; keep their admission decisions independently recorded while applying the shared bucket's actual scope.

## 5. W1 execution gate

1. Refresh probe evidence for the selected provider/model rows.
2. Resolve route identity, endpoint URL, adapter, exact model mapping, and credential scope.
3. Obtain a current live quota read or a coverage-stamped bound covering each exact credential/bucket scope.
4. Recompute admission state immediately before dispatch.
5. Form probation sets from three distinct, independently admitted canonical endpoints.
6. Emit one endpoint-attributed receipt per attempt and retain the historical smoke artifact as provenance.

This manifest is a candidate and admission ledger. It authorizes zero provider invocations while all 25 rows remain `HOLD_UNKNOWN`.
