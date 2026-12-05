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
| TPO-007 | Join real Temporal provider execution receipts to DoE and ATES/WTCV evidence | proposed | Actual provider Activity receipt, desk stamp, DoE identity, and ATES/WTCV reducer linkage |
| TPO-008 | Wire QUE/VM/scheduled producers through Temporal | proposed | Issue #5632 done-evidence: producer, workflow ID, result, first scheduled-lane execution, and throughput surfaced from plane data |

## Execution boundaries

- Provider catalogue remains the discovery, eligibility, quota, health, and admission authority.
- Temporal remains the workflow, retry, recovery, and execution-history authority.
- DoE remains the treatment-assignment and experiment-identity authority.
- ATES/WTCV remains the throughput-measurement authority; quality remains a separate evidence dimension.
- Unknown and absent values remain null/unknown; measured zero remains numeric zero.
- Provider payloads, prompts, completions, credentials, authorization headers, and arbitrary errors remain outside exported evidence.
- Runtime activation follows issue #5632 and each existing credential, admission, quota, spend, host, and schedule owner gate.
