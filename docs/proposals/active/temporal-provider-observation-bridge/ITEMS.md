# ITEMS — temporal-provider-observation-bridge

| ID | Item | State | Evidence / exit condition |
|---|---|---|---|
| TPO-000 | Register accepted scope, owner authorization, and workstream | done | Registry + MANIFEST + source record; commit carries this item ID |
| TPO-001 | Publish machine-readable provider execution observation schema | implemented | Versioned JSON Schema aligned to provider catalogue contract; validation fixtures cover required identity, optional authoritative correlations, privacy exclusions, and null semantics |
| TPO-002 | Implement pure provider-observation normalizer and Temporal correlation adapter | implemented | Deterministic conversion, idempotency key, exact provider/model/protocol identity, workflow/run/attempt/Temporal IDs, DoE attribution, sanitized scalar metrics |
| TPO-003 | Add focused contract, privacy, idempotency, and invalid-input tests | awaiting CI receipt | Standard-library tests; malformed IDs, non-finite metrics, raw payload exclusion, unknown fields, and missing evidence cases |
| TPO-004 | Integrate the normalizer as a Temporal Activity and workflow smoke | implemented | ActivityInfo supplies the Temporal workflow ID; fixture smoke emits a schema-valid event with unknown outcome and test-fixture data class |
| TPO-005 | Implement admission-gated provider invocation Activity for the native endpoint roster | implemented | Hub endpoint roster, exact-model admission, public-only bounded text request, explicit execute flag, one-attempt Temporal workflow, preflight and mocked-invocation tests |
| TPO-006 | Add bounded per-workflow provider invocation client and worker | implemented | Dedicated `provider-invocation` task queue; explicit workflow ID; client defaults to preflight; worker exits on workflow completion; no daemon |
| TPO-007 | Connect Temporal provider observations to existing DoE and ATES reducers | implemented | util-1 JSONL input adapter requires desk stamps and preserves provider outcome without inferring first-pass success; ATES tool-call projection feeds the canonical reducer with null complexity/baseline preserved |
| TPO-008 | Verify the first admitted public provider invocation end to end | proposed | Real provider Activity receipt, Temporal history, DoE audit record, ATES event, and reducer output from one admitted free-account invocation |
| TPO-009 | Wire QUE/VM/scheduled producers through Temporal | proposed | Issue #5632 done-evidence: producer, workflow ID, result, first scheduled-lane execution, and throughput surfaced from plane data |

## Execution boundaries

- Provider catalogue remains the discovery, eligibility, quota, health, and admission authority.
- Temporal remains the workflow, retry, recovery, and execution-history authority.
- DoE remains the treatment-assignment and experiment-identity authority.
- ATES/WTCV remains the throughput-measurement authority; quality remains a separate evidence dimension.
- Unknown and absent values remain null/unknown; measured zero remains numeric zero.
- Provider payloads, prompts, completions, credentials, authorization headers, and arbitrary errors remain outside exported evidence.
- Runtime activation follows issue #5632 and each existing credential, admission, quota, spend, host, and schedule owner gate.
