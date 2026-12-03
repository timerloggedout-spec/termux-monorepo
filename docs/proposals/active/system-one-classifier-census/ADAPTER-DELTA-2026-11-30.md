# System One adapter delta — Gemini structured decisions

**Recorded:** 2026-11-30  
**Proposal:** `system-one-classifier-census`  
**Item:** SC-007 / S4-17  
**Layer:** adapter (separate from model families)

## Classification

Gemini is a general-purpose generative model provider. This integration uses its structured-output capability to implement a training-free typed-decision adapter over caller-defined Choice, Score, and Noul questions.

The adapter is catalogued as **S4-17** in `config/system_one_catalog.json` and as adapter infrastructure in `config/classifier_graph_registry.json`. It is excluded from the native model-candidate count. The original source census remains preserved; this is a steward-added, separately dated delta.

Google documents structured JSON output and response schemas for classification use cases:
https://ai.google.dev/gemini-api/docs/structured-output

## Implementation

- `deepcli/deepcli/llm/adapters/gemini.py` implements `decide(state, questions)` using `generateContent`, `responseMimeType=application/json`, and `responseJsonSchema`.
- `deepcli/deepcli/observatory/decide.py` routes between native System One and Gemini decision providers.
- `deepcli/deepcli/observatory/dispatch.py` exposes `--decide-provider gemini`.
- `.github/workflows/classifier-trial-dispatch.yml` exposes the manual `decision_provider=gemini` route.
- `deepcli/tests/test_gemini_decision.py` covers schema construction, answer validation, numeric bounds, input/output budgets, single-shot provider failure handling, and decision-stage mapping with stubbed transport.

## Evidence and limits

- **Code path:** implemented.
- **Offline contract:** mocked tests are authored; remote CI execution remains pending.
- **Provider credential:** previously provisioned name `GEMINI_API_KEY`; credential value remains in secret storage.
- **Live entitlement:** **UNVERIFIED / BLOCKED**. The prior provider probe returned HTTP 404 for the observed Gemini 2.5 Flash and 2.0 Flash routes.
- **Calibration:** **UNVERIFIED**. Gemini numeric values are model estimates, marked `uncalibrated-model-estimate`; they remain separate from native System One probability outputs.
- **Production authority:** zero. The workflow is manual; the decision stage contributes optional observation evidence and carries zero merge authority.

## Cost and failure boundaries

- Input admission estimates serialized request tokens and compares them with model context capability and measured available-memory headroom; a conservative minimum headroom protects small valid requests.
- Output tokens scale with requested answer types, model output capability, and measured memory headroom.
- Prompt/completion token counts and latency are retained in success and post-response parse/validation failure records; transport failures retain usage as unknown.
- Provider invocation is single-shot. HTTP 404 / 429 / 5xx, malformed JSON, schema mismatch, and out-of-range values become recorded decision-stage failures; each failure preserves the original trial result and produces no decision score.

## Admission path

1. Confirm provider entitlement through a bounded owner-authorized smoke run.
2. Preserve the exact model ID, response schema, prompt/rubric version, and execution receipt.
3. Compare Gemini against a native System One endpoint on the same held-out cohort.
4. Measure calibration and task correctness before promoting the adapter beyond `catalogued`.

