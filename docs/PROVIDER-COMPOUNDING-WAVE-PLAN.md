# Provider Compounding: Evidence-Gated Wiring Wave Plan

**Status:** design specification  
**Scope:** endpoint enrollment, evidence qualification, bounded probation, participation receipts, and active-pool promotion  
**Repository:** `timerloggedout-spec/termux-monorepo`  
**Base:** `master`  
**Primary objective:** increase the count of distinct endpoints that complete an accepted inference invocation, with attributable evidence and quota-safe admission.

## 1. Operating model

The provider pool compounds through a repeatable loop:

`registered endpoint → evidence-qualified → wired → admitted → probation → participating → active`

A provider catalog entry establishes discoverability. A credential and successful catalog read establish configuration. An endpoint-level probe or accepted completion establishes operational evidence. An accepted completion receipt establishes participation.

Treat each canonical provider + exact model + endpoint identity as one participant. Reconcile aliases and fork/upstream duplicates before counting. Keep provider-class counts, endpoint counts, model-lane counts, and distinct active participants as separate denominators.

The working inventory inputs for this plan are:

| Measure | Working value | Interpretation |
|---|---:|---|
| Registered endpoint pool | 9,588 | Candidate inventory |
| Wired endpoints | 89 | Existing integration coverage |
| G4F probed candidates | 160 | Evidence-backed source inventory |
| G4F completion-confirmed | 83 | Historical successful completions |
| Credential-resolved provider records | 17 | Provider configuration evidence; inference still requires endpoint proof |

These values are a planning snapshot, not a claim that every record is current or eligible to fire. The repository's diagnostic ledger records adjacent snapshots and differing denominators; reconcile source timestamps and canonical identities before publishing a single fleet-wide percentage.

## 2. Evidence classes and wave selection

Assign exactly one current evidence class to each endpoint. Preserve historical evidence in its provenance fields.

| Class | Entry criterion | Wave | Admission treatment |
|---|---|---|---|
| A — completion-confirmed | Exact endpoint has a successful completion receipt | W1 | First priority after identity, wiring, and quota preflight |
| B — probe-confirmed | Fresh endpoint-level `probe_ok=true`, without accepted completion | W2 | Revalidate, then bounded completion probation |
| C — credential-resolved | Credential is present and catalog read succeeds, but endpoint completion is unproven | W3 | Discover exact models and probe; credentials alone do not qualify |
| D — catalog-discovered | Public catalog or model listing only | W4 | Discovery and probe queue only |
| E — unknown / unprobed | Registration exists without qualifying endpoint evidence | W5+ | Census, deduplication, and probe queue |

### W0 — census and identity reconciliation

1. Read the current endpoints-db, G4F working inventory, wiring registry, completion receipts, credential observations, and catalog snapshots.
2. Normalize provider IDs, endpoint URLs, model IDs, and aliases into a canonical participant key.
3. Join evidence by canonical endpoint + exact model; preserve source IDs and source timestamps.
4. Produce explicit sets for A, B, C, D, and E, plus overlap and stale-evidence counts.
5. Publish the census SHA, observation timestamps, and denominators with each wave manifest.

The current 83 Actions-confirmed completions and the 77 remaining records in the 160-item G4F inventory are useful planning partitions. The exact 83 endpoint IDs require joining the Actions artifact to the source inventory; provider-level counts alone do not establish membership. Treat the 77 as probe/history candidates until their endpoint evidence is refreshed.

### W1 — 83 completion-confirmed candidates

Select the exact endpoint identities represented by accepted Actions completion receipts. Revalidate source freshness, route mapping, exact-model compatibility, and per-endpoint quota admission. Existing completion evidence earns first review priority; it does not bypass current admission controls.

### W2 — 77 remaining G4F candidates

Select the remaining records from the 160-item G4F working inventory after the W1 identity join. Refresh endpoint probes because the inventory snapshot is historical. Promote a candidate to W1-equivalent completion status only after an accepted, endpoint-attributed completion receipt.

### W3 — 17 credential-resolved provider records

Use the observed credential-resolved set as a discovery cohort, not a dedicated provider program. The snapshot records credential presence and catalog success while inference success remains false. For each record: enumerate exact models, resolve the endpoint route, run a low-cost probe, then request a bounded completion only after the admission gate passes.

### W4 — public catalog discoveries

Add public catalogs as discovery sources. Catalog visibility creates candidate records and model metadata; endpoint probes and completions create operational evidence.

### W5+ — remaining endpoints-db inventory

Process remaining candidates in bounded batches, ordered by freshness, model compatibility, adapter reuse, and expected quota headroom. Keep the 9,588 registered pool as the inventory ceiling until the census removes duplicates and retired identities.

## 3. Admission gate

Every endpoint invocation requires an endpoint-specific admission decision immediately before dispatch.

**Required evidence (either path):**

- **Live read:** a successful, current provider/bucket headroom read tied to the exact credential scope and endpoint; or
- **Coverage-stamped bound:** a documented bound with scope, observation time, validity window, and remaining-request lower bound.

A usable admission record carries:

- provider, canonical endpoint, exact model, credential scope identifier;
- bucket or quota dimension;
- headroom value and unit;
- evidence kind: `live_read` or `coverage_stamped_bound`;
- `observed_at`, `valid_until`, coverage/source reference;
- decision and decision timestamp.

**Admission decisions:**

| Decision | Condition | Dispatch |
|---|---|---|
| ADMIT | Fresh evidence proves at least one request of headroom | One bounded probation invocation |
| HOLD_UNKNOWN | Headroom is unreadable, absent, unstamped, or expired | Hold; refresh evidence |
| HOLD_CAPACITY | Proven headroom is below one request | Hold; retry after quota refresh |
| HOLD_TERMINAL | Provider reports terminal quota/entitlement exhaustion | Hold until entitlement or quota state changes |

The checked repository headroom feed is generated 2026-12-03. Its Gemini free-tier observation is unreadable and carries a stale 2026-11-13 observation with no validity bound. It does not qualify as current admission evidence. Provider dispatch therefore remains held until a fresh live read or valid coverage-stamped bound exists.

A provider-wide quota observation can support an endpoint only when its coverage explicitly includes that endpoint's credential and quota bucket. GitHub Actions capacity, worker availability, or general provider catalog status does not establish inference quota.

## 4. Three-endpoint probation

A probation set contains exactly three independently admitted endpoints.

1. Choose three endpoints with distinct canonical identities. Prefer provider and route diversity where evidence supports it.
2. Evaluate each admission gate independently immediately before its invocation.
3. Issue one bounded invocation per admitted endpoint.
4. Capture one receipt per endpoint, including failures.
5. Evaluate each endpoint independently. A peer's success or failure does not alter another endpoint's result.
6. Keep a partial set open when fewer than three endpoints pass admission; fill the remaining slots from the next eligible candidates.

The set of three is a coordination and reporting boundary. It does not increase the executor's per-run conversion limit. Preserve the existing one-conversion-per-run default unless a separately reviewed executor change explicitly revises it.

Planning arithmetic: 83 candidates form 27 complete sets plus 2 held remainder candidates; 160 candidates form 53 complete sets plus 1 held remainder candidate. These are cohort counts only; admission and current evidence determine actual dispatch.

## 5. Participation receipt contract

Emit one immutable receipt for every endpoint attempt, including held decisions and execution failures. Use schema identifier `endpoint-participation/v1`.

```json
{
  "schema": "endpoint-participation/v1",
  "cohort_id": "wave-id/set-id",
  "participant": {
    "canonical_endpoint_id": "provider/model/endpoint",
    "provider_id": "provider",
    "model_id": "exact-model",
    "specialty": "optional-classification"
  },
  "evidence": {
    "class": "A|B|C|D|E",
    "source_ref": "repo-path-or-artifact-id",
    "source_sha": "source-commit-or-content-sha",
    "observed_at": "RFC3339"
  },
  "wiring": {
    "adapter": "adapter-id",
    "adapter_version": "version-or-commit",
    "route_id": "route-id"
  },
  "admission": {
    "decision": "ADMIT|HOLD_UNKNOWN|HOLD_CAPACITY|HOLD_TERMINAL",
    "bucket_id": "quota-scope",
    "headroom": 1,
    "unit": "requests",
    "evidence_kind": "live_read|coverage_stamped_bound",
    "observed_at": "RFC3339",
    "valid_until": "RFC3339",
    "coverage_ref": "source-ref"
  },
  "execution": {
    "run_id": "workflow-or-queue-run",
    "attempt_id": "unique-attempt",
    "http_status": 200,
    "completion_confirmed": true,
    "latency_ms": 1234
  },
  "outcome": "PARTICIPATING|FAILED|HELD",
  "failure_class": null,
  "recorded_at": "RFC3339"
}
```

Schema requirements:

- Preserve stable endpoint and attempt identifiers across retries.
- Keep evidence source, source timestamp, workflow run, job/step, correlation ID, and artifact digest in receipt metadata where available.
- Record credential resolution as a boolean and a non-secret environment-variable name or scope ID.
- Store headroom values with units and the exact quota scope.
- Keep provider failure, orchestration failure, and infrastructure failure distinguishable.
- Exclude credential values, authorization headers, prompts, completion bodies, and arbitrary provider payloads from the receipt.
- Treat the receipt as the audit record; aggregate dashboards derive from receipts and retain source references.

## 6. Failure taxonomy

| Code | Class | Meaning | Retry / remediation |
|---|---|---|---|
| F01 | Identity | Alias, endpoint, or model identity mismatch | Reconcile canonical identity |
| F02 | Evidence | Probe or completion evidence stale | Refresh endpoint evidence |
| F03 | Credential | Credential absent or unresolved | Resolve approved credential mapping |
| F04 | Authentication | Provider rejects credential | Repair credential scope; revalidate |
| F05 | Entitlement | Model unavailable to account or plan | Check model access / entitlement |
| F06 | Quota unknown | Current headroom cannot be established | Refresh live or stamped quota evidence |
| F07 | Capacity | Proven headroom below one request | Hold for quota recovery |
| F08 | Rate limit | Provider returns terminal rate-limit response | Respect reset window; refresh admission |
| F09 | Route / transport | DNS, TLS, network, endpoint, or route failure | Repair route; bounded retry policy |
| F10 | Protocol | Request/response contract or normalization failure | Repair adapter and contract tests |
| F11 | Completion | Response received without confirmed completion | Inspect completion semantics; re-probe |
| F12 | Infrastructure | Worker, queue, runner, or orchestration failure | Repair infrastructure; preserve provider state |
| F13 | Receipt integrity | Receipt missing, malformed, duplicate, or unverifiable | Quarantine attempt; repair receipt pipeline |
| F14 | Privacy | Secret or prohibited payload enters receipt/log | Quarantine artifact; remediate data path |

Every failed attempt receives exactly one primary failure class and may carry secondary diagnostic tags. Classify the failure at the narrowest proven layer. A worker crash is F12; it is not evidence that the provider endpoint failed.

## 7. Promotion and demotion

| State | Entry condition | Exit condition |
|---|---|---|
| REGISTERED | Canonical endpoint exists in inventory | Evidence classification complete |
| EVIDENCE-SELECTED | Current class A–E and source provenance recorded | Wiring check passes |
| WIRED | Adapter, auth mapping, route, and exact-model mapping validate | Admission passes |
| ADMITTED | Current endpoint-specific quota evidence proves capacity | Invocation starts or evidence expires |
| PROBATION | Endpoint is in a three-member cohort | Receipt accepted or endpoint held/failed |
| PARTICIPATING | Accepted completion receipt confirms endpoint completion | Revalidation window or failure signal |
| ACTIVE | Promotion criteria satisfied and current admission policy supports routine dispatch | Evidence expiry, repeated failure, or quota hold |
| HELD | Admission/evidence/entitlement gate requires remediation | Gate re-evaluated and passes |
| RETIRED | Endpoint identity is superseded, withdrawn, or permanently unusable | Explicit re-enrollment with new evidence |

**Promotion rule:** promote PROBATION → PARTICIPATING only when an endpoint-attributed receipt confirms a complete, normalized inference response and passes receipt-integrity and privacy checks. Promote PARTICIPATING → ACTIVE after the configured observation window contains the required accepted completions and no unresolved terminal failure. Set the exact completion-count and observation-window thresholds in the implementation config; this document defines the state contract, not a hard-coded provider-specific threshold.

A wiring PR, registration, catalog listing, or credential presence alone does not establish participation.

Demote ACTIVE → HELD when quota evidence expires, headroom becomes unknown, entitlement changes, or a terminal failure threshold is reached. Preserve historical participation receipts through every state transition.

## 8. Metrics and wave reporting

Report each metric with its numerator, denominator, timestamp, and evidence source.

- **Enrollment:** distinct canonical registered endpoints.
- **Wiring coverage:** wired endpoints / registered endpoints.
- **Evidence coverage:** endpoints with fresh probe or accepted completion / registered endpoints.
- **Admission coverage:** endpoints with valid admission evidence / evidence-qualified endpoints.
- **Participation:** distinct endpoints with accepted completion receipts.
- **Active pool:** distinct endpoints currently in ACTIVE state.
- **Probation conversion:** PARTICIPATING endpoints / endpoints entering PROBATION.
- **Compounding yield:** net new ACTIVE participants per wave, with retired/held deltas shown separately.

Primary KPI:

`distinct ACTIVE endpoint participants ÷ distinct registered eligible endpoints × 100`

Keep catalog coverage and provider-class counts as supporting discovery measures. They are not participation KPIs.

Each wave report includes: wave ID, census SHA, candidate counts by evidence class, admission outcomes, attempted endpoints, accepted completions, failure classes, new participants, state transitions, and remaining blockers.

## 9. Integration points

Extend the existing provider and queue path:

- `data/g4f-working/working-endpoints.json`: source inventory and provenance for G4F evidence.
- `ops/compute/diagnostic/LEDGER.md`: diagnostic denominator and historical evidence context.
- `ops/quota/availability-observation-2026-11-02.json`: credential/catalog observation source; treat its timestamp and inference status explicitly.
- `ops/que/feeds/bucket-headroom.json`: quota admission evidence; require a current valid observation.
- `scripts/ops/provider_invoke.py`: provider invocation and endpoint attribution.
- `scripts/ops/dispatch_executor.py`: existing dispatch/conversion boundary and execution receipts.
- `docs/ops/PROVIDER-DISPATCH-MAP.md` and `docs/ops/G4F-WORKING-PROVISIONING.md`: operator-facing inventory and provisioning guidance.

Add the canonical participant join, admission decision, receipt schema, and wave report to these existing paths. Keep QUE/QDesk as the dispatch authority. Keep provider credentials in the existing secret-management path.

Provider examples such as Baseten, Cohere, and SEA-LION remain ordinary members of the evidence-qualified pool. The program operates on endpoint evidence and admission state, rather than provider-specific showcase tracks.

## 10. Wave completion checklist

- [ ] Census and canonical identity join are reproducible from pinned source snapshots.
- [ ] Evidence classes are assigned with timestamps and source references.
- [ ] Exact W1 completion artifact membership is joined to endpoint identities.
- [ ] Every selected endpoint passes wiring and exact-model validation.
- [ ] Every invocation has a fresh live read or valid coverage-stamped quota bound.
- [ ] Probation sets contain three independently gated endpoint slots.
- [ ] Every attempt produces an `endpoint-participation/v1` receipt.
- [ ] Failures map to F01–F14 with provider/orchestration/infrastructure ownership.
- [ ] Promotion and hold transitions are receipt-backed.
- [ ] Wave metrics preserve numerator, denominator, timestamp, and provenance.

## 11. Evidence sources and caveats

Repository evidence referenced for this plan:

- `ops/compute/diagnostic/LEDGER.md` — historical inventory and wired/fired diagnostic counts.
- `docs/ops/PROVIDER-DISPATCH-MAP.md` — G4F Actions completion evidence and dispatch context.
- `docs/ops/G4F-WORKING-PROVISIONING.md` — G4F provisioning workflow.
- `data/g4f-working/working-endpoints.json` — 160-item working inventory snapshot.
- `ops/quota/availability-observation-2026-11-02.json` — credential/catalog observations and inference status.
- `ops/que/feeds/bucket-headroom.json` — current quota-feed snapshot.
- `scripts/ops/provider_invoke.py` and `scripts/ops/dispatch_executor.py` — existing invocation and dispatch integration points.

The 83 Actions-confirmed endpoint identities require a direct artifact-to-inventory join before a name-level W1 manifest can be committed. Historical `probe_ok` and credential/catalog observations require freshness checks. The headroom snapshot currently supplies no valid provider admission proof for firing. This document therefore specifies selection and gates; it authorizes no provider calls and makes no claim that any new endpoint has been wired or activated.
