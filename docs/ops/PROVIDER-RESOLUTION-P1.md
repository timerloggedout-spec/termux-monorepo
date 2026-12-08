# Provider Resolution P1 — Integration Specification

**Status:** build-seat ready; architecture/specification only  
**Slug:** `provider-resolution-p1`  
**Priority:** P1  
**Parent:** PR [#6034](https://github.com/timerloggedout-spec/termux-monorepo/pull/6034) — Video 16M interpretation + P0 endpoint pool  
**Target branch:** `chatgpt/provider-resolution-p1` → `master`  
**Owner:** next available provider-resolution build seat  
**Scope:** deterministic provider/model/endpoint resolution, safe fallback, P0 logical-pool integration, quota-aware admission, and auditable outcomes  
**Out of scope:** replacing every provider workflow, changing provider entitlements, implementing a new quota poller, changing task orchestration topology, or claiming that the P0 metadata lease already owns live sockets.

---

## 1. Executive contract

P1 introduces one provider-resolution boundary between a task request and the existing provider-specific invocation adapters.

The resolver MUST:

1. Convert a task request into a capability-constrained candidate set.
2. Apply hard admission gates before ranking.
3. Select from one unified candidate pool using the active routing policy; provider identity MUST NOT imply priority.
4. Bind the selected logical endpoint to the P0 endpoint registry and acquire a compatible transport lease lazily.
5. Reserve locally enforceable quota/concurrency capacity before dispatch.
6. Classify provider outcomes and decide whether fallback is safe.
7. Return a normalized result or a typed terminal failure with a traceable decision record.
8. Preserve the current provider adapters and dispatch paths behind a shadow/opt-in rollout until parity is demonstrated.

P1 is a routing integration, not a provider catalogue rewrite. Existing model catalogs, provider protocol adapters, exact-model native admission, quota metadata, and dispatch surfaces remain the source material for their respective domains.

### 1.1 State boundaries

| State | Meaning | P1 treatment |
|---|---|---|
| Declared | Provider/model/endpoint exists in a reviewed source | Candidate discovery input |
| Configured | Required credential reference and adapter are available | Hard eligibility gate |
| Admitted | Exact model/account/data policy permits this task | Hard eligibility gate |
| Healthy | Recent evidence supports invocation | Ranking and circuit-breaker input |
| Quota-eligible | Applicable quota/budget policy permits the attempt | Hard gate or bounded unknown-state policy |
| Selected | Deterministic policy chose the candidate | Decision record |
| Leased | Logical endpoint + compatible transport lease acquired | P0 integration evidence |
| Invoked | Adapter attempted upstream request | Runtime event |
| Completed | Response normalized and validated | Terminal success |
| Rejected/deferred | Candidate or request stopped with reason code | Terminal or fallback decision |

A catalog row, endpoint declaration, metadata lease, successful health probe, or free-price label alone MUST NOT be treated as proof of successful inference.

---

## 2. Repository baseline and verified constraints

The design is grounded in the repository state inspected for this specification:

- PR #6034 is open on `chatgpt/video-16m-interpretation`, head `14e025a2e19b1b94b0059b6fb8a895a2f233dc7f`; its P0 endpoint-pool work is metadata-only and its inventory is offline/read-only.
- `scripts/ops/logical_endpoint_pool.py` registers bounded logical endpoints and lazily leases shared transport metadata by normalized origin. It creates no sockets, network requests, or HTTP client pools.
- `scripts/ops/endpoint_pool_inventory.py` distinguishes provider-operation declarations, model-catalog endpoints, native-admission endpoints, normalized origins, provider/model pairs, and runtime transport/socket observations.
- `scripts/model_router.py` currently forms a unified role candidate list from Gemini, Omni, and OpenRouter; filters provider availability/catalog/local soft budgets; ranks by ELO × role suitability; then uses deterministic provider/model tie-breaks. Its capability-spine output is shadow/observe data.
- `llm_api_hub/server/app.py` dispatches explicit wrapper, OpenRouter, OpenAI, Anthropic, and native-admission model namespaces. It does not currently perform general cross-provider candidate resolution.
- `llm_api_hub/server/research_providers.py` enforces exact native provider/model admission, verified-free account/terms/public-data/expiry conditions, credential presence, fixed endpoint maps, redirect refusal, response bounds, and provider-specific normalization.
- `scripts/provider_quota_managers.py` is an offline registry and passive normalizer. It discards unrecognized fields, requires explicit scope/time, and keeps missing signals as unknown.
- `scripts/provider_quota_service.py` supports explicit opt-in private observations for selected services; private values and scope stay private. Its public projection is allowlisted.
- `docs/ops/QUOTA-REGISTRY.md` states that quota evaluation is not wired into runtime admission and that the 3L0 quota multiplier is a scoring default, not authorization.
- `docs/ops/ADAPTIVE-DISPATCH.md` keeps dispatch admission, lane caps, human force authorization, downstream validation, and promotion authority separate.

These are baseline facts, not claims that P1 behavior already exists.

### 2.1 Parent P0 invariants

P1 MUST preserve the P0 distinction:

```text
provider/model declarations
        ↓
logical endpoint identity
        ↓ (lazy)
transport lease metadata
        ↓ (future adapter)
real HTTP client / connection pool
        ↓
socket / protocol resources
```

Logical endpoints, provider/model pairs, origins, transport leases, active transports, and sockets are distinct cardinalities. The P0 pool lease is metadata. A P1 transport adapter owns actual HTTP connection lifecycle, TLS policy, protocol multiplexing, timeouts, cancellation, and per-origin limits.

The P1 pool key MUST refine origin sharing with transport-compatibility constraints. At minimum, compatible reuse requires matching scheme/host/port, proxy route, TLS/client-certificate policy, protocol support, and connection-authentication boundary. Credentials MUST remain request-scoped; raw credential values MUST NOT appear in pool keys, snapshots, logs, or decision records. A credential-principal identifier may partition a pool only when connection-level authentication or tenant isolation requires it.

---

## 3. Architecture

```text
Task Request
    │
    ▼
Request Normalizer ──► Capability / Data Policy
    │                         │
    ▼                         ▼
Candidate Discovery ◄── Registries / Catalogs / Admission
    │
    ▼
Hard Eligibility Gates
  ├─ capability + modality
  ├─ exact model / policy admission
  ├─ credential reference configured
  ├─ endpoint + protocol adapter available
  ├─ task/data policy
  ├─ quota / budget / concurrency
  └─ circuit-breaker state
    │
    ▼
Unified Policy Ranker
    │
    ▼
Fallback Plan (bounded, compatibility-preserving)
    │
    ▼
P0 LogicalEndpointPool
    │ register / acquire lease / release
    ▼
Transport Adapter ──► Provider Protocol Adapter
    │                         │
    └──────────────┬──────────┘
                   ▼
             Invocation Result
                   │
       ┌───────────┴───────────┐
       ▼                       ▼
   Normalize               Classify Failure
       │                       │
       ▼                       ▼
  Result + Trace         Cooldown / Retry / Fallback
```

### 3.1 Component ownership

| Component | Responsibility | Authority |
|---|---|---|
| Request normalizer | Canonical request, role, modality, data class, constraints | Request contract |
| Candidate discovery | Read declarations/catalogs/admission metadata | Existing source registries |
| Eligibility evaluator | Enforce hard policy gates | Admission and quota policy |
| Ranker | Score eligible candidates | Versioned routing policy |
| Fallback planner | Produce bounded compatible attempt sequence | Request constraints + failure policy |
| Endpoint adapter | Register endpoint and lease compatible transport | P0 pool + transport adapter |
| Protocol adapter | Serialize/normalize provider-specific request/response | Provider protocol modules |
| Quota coordinator | Local reservations, cooldowns, concurrency limits | Quota policy + private observations |
| Decision recorder | Safe provenance and reason codes | Trace schema |
| Dispatcher | Invoke selected adapter and manage attempt lifecycle | Existing execution surface |

The resolver MUST NOT become a second catalog authority, quota poller, task orchestrator, or secret store.

---

## 4. Candidate identity and discovery

### 4.1 Canonical candidate

A candidate is a provider/model/operation capability tuple, not merely a provider name.

Required fields:

```python
@dataclass(frozen=True)
class ProviderCandidate:
    provider: str
    model: str
    operation: str                 # e.g. chat.completions
    endpoint_id: str               # stable logical endpoint identity
    protocol: str                  # openai-chat, anthropic-messages, wrapper, ...
    capabilities: frozenset[str]   # text, image, video, tools, json, ...
    data_classes: frozenset[str]   # public, internal, restricted
    credential_ref: str            # env/secret reference name; never the value
    admission_ref: str | None
    quota_family: str
    region: str | None
    source_ref: str
    source_revision: str | None
    enabled: bool
```

Candidate identity key:

```text
(provider, exact_model_id, operation, endpoint_id, protocol)
```

Provider/model pairs without a target URL remain model-catalog entries; they MUST NOT be silently converted into endpoint declarations. G4F provider/model-pair counts remain separate from endpoint/origin counts as defined by the P0 inventory.

### 4.2 Discovery sources and precedence

Discovery composes existing sources with source-specific semantics:

1. `llm_api_hub/server/research_providers.py:ENDPOINTS` + exact expiring `research-provider-admission/v1` policy for native free-account providers.
2. `llm_api_hub/server/provider_protocols.py` and `provider_extensions.py` for reviewed protocol maps and fixed endpoint metadata.
3. `scripts/provider_model_catalog.py:ENDPOINTS` for catalog/model discovery metadata.
4. `.github/connectors/llm_providers.yaml` for provider-operation declarations.
5. `scripts/model_router.py` role peer/residual candidates and success matrix for existing role policy evidence.
6. Wrapper and explicitly configured upstream namespaces already implemented by `llm_api_hub/server/app.py`.

These sources are not a single override hierarchy. The resolver MUST preserve provenance and reject conflicting duplicate identities unless an explicit reviewed reconciliation rule identifies the authoritative source for that field. A model catalog can establish model availability; it cannot grant account admission, task-data permission, credential availability, or quota.

### 4.3 Refresh and cache

- Catalog snapshots carry `observed_at`, source, schema, and freshness class.
- Live catalog evidence outranks cached evidence; cached evidence outranks an allowlisted legacy snapshot.
- Stale catalog data MAY support a previously proven candidate under a bounded stale window; it MUST NOT admit a newly discovered model.
- Catalog unavailable + no admissible prior evidence yields candidate-unavailable, not a guessed route.
- Exact native admission is revalidated at invocation time, including expiry and credential presence.

---

## 5. Selection policy

### 5.1 Hard gates before scoring

A candidate is eligible only when all applicable gates pass:

1. Request operation and modality are supported by the adapter.
2. Required capability set is a subset of candidate capabilities.
3. Request data class is allowed by candidate/provider policy.
4. Provider and exact model are enabled and unambiguous in the source registry.
5. Credential reference resolves to a configured credential; secret material stays outside candidate objects.
6. Native providers pass exact-model admission, verified-free account, terms, public-data, expiry, and account-scope requirements.
7. Model/catalog evidence satisfies the freshness policy.
8. Quota and spend policy permits the attempt, including local reservations and concurrency caps.
9. Endpoint capacity and compatible transport capacity are available.
10. Candidate circuit is closed or half-open admission explicitly permits a probe.
11. Candidate has no active cooldown for the relevant quota/failure scope.

A candidate failing a hard gate is excluded with a stable reason code. The ranker MUST NOT compensate for a failed gate with a high quality score.

### 5.2 Ranking

The ranker receives only eligible candidates. The default policy is evidence-driven and role-aware:

```text
rank_score =
    quality_evidence
  × role_suitability
  × capability_fit
  × freshness_confidence
  × quota_availability_factor
  × reliability_factor
  − cost_penalty
  − latency_penalty
```

Each factor MUST be normalized, versioned, bounded, and accompanied by its evidence source. Unknown evidence remains explicitly unknown; the ranker applies the configured neutral or conservative factor for that field and records the choice. A missing quota observation MUST NOT become zero remaining or proof of exhaustion.

Tie-break order MUST be deterministic:

1. Higher policy score.
2. Higher confidence / stronger current evidence.
3. Lower expected cost within the request budget.
4. Lower recent failure rate.
5. Lower measured latency where comparable.
6. Lexicographic `provider`, `model`, `endpoint_id`.

Provider name MUST NOT imply priority. The current `model_router.py` ELO × role-suitability pattern and stable provider/model tie-break provide a migration baseline; P1 adds explicit capability, freshness, quota, cost, endpoint, and failure dimensions.

### 5.3 Explicit pins and caller preference

- An explicit exact provider/model pin is a hard preference.
- Fallback from a pin occurs only when the request explicitly enables fallback and supplies an acceptable compatibility/downgrade policy.
- A provider preference is a ranking hint among eligible candidates, not an admission bypass.
- A required model family, modality, data class, output format, or region remains a hard constraint across all fallback attempts.
- The resolver MUST return a typed `no_eligible_candidate` result when the eligible set is empty.

---

## 6. Fallback order and attempt budget

Fallback preserves task semantics before optimizing availability.

### 6.1 Default ordered tiers

For each selected candidate, generate a bounded plan:

1. **Same logical endpoint, transient transport recovery:** one bounded retry only when request replay is safe and retry policy allows it.
2. **Same provider + same exact model + alternate reviewed endpoint/region:** only when endpoint declarations identify an equivalent replica and the failure is endpoint-scoped.
3. **Same provider + compatible model:** preserve required capabilities, data policy, and quality floor.
4. **Different provider + same capability tier:** select the next candidate from the unified eligible ranking.
5. **Lower capability/quality tier:** only when the request's downgrade policy explicitly allows it.
6. **Terminal failure:** return a typed error and the complete safe attempt summary.

The resolver MUST avoid retrying the same failure domain repeatedly. A candidate on the same normalized origin is not an independent fallback merely because it has a different endpoint ID.

### 6.2 Fallback prohibitions

Fallback is forbidden for:

- Invalid request/schema or unsupported operation.
- Authentication/authorization failure (401/403) or account/payment failure (402), pending credential/policy repair.
- Native admission failure, expired admission, terms/data-policy mismatch, or credential scope mismatch.
- Content/safety refusal or provider policy refusal.
- Invalid/ambiguous model identity.
- Response normalization/schema failure where another provider could change semantics or conceal a protocol defect.
- Explicitly pinned requests with fallback disabled.
- Budget/spend cap exhaustion without an explicit alternate budget policy.

A provider 429 may trigger a compatible alternate candidate after cooldown admission. A 5xx or network failure may trigger an alternate failure domain under the replay-safety rule. Fallback MUST NOT convert a hard policy failure into success.

### 6.3 Retry safety

POST inference can complete upstream even when the caller times out. Therefore:

- Use provider-supported idempotency keys when documented.
- Retry only if the adapter can establish the request was not accepted, or the request is declared replay-safe and duplicate spend is within the request's explicit retry budget.
- Otherwise classify as `outcome_unknown`, record it, and move to a distinct provider only if the request policy permits possible duplicate execution.
- Never retry indefinitely; enforce per-request max attempts, max elapsed time, and max duplicate-spend budget.

Defaults: one attempt per candidate, at most one same-candidate transport retry, at most three total provider attempts, and a bounded request deadline. Policy owners may tune these limits with tests and versioned policy.

---

## 7. P0 endpoint-pool integration

### 7.1 Registration

For each selected candidate:

```python
pool.register(
    endpoint_id=candidate.endpoint_id,
    target=reviewed_endpoint_url,
    quota_class=candidate.quota_family,
)
lease = pool.acquire_transport(candidate.endpoint_id)
```

Registration MUST be idempotent for identical endpoint identity. Conflicting reuse of an endpoint ID MUST fail closed. URL validation MUST reject embedded credentials, query strings, fragments, malformed ports, and non-HTTP(S) targets.

### 7.2 Lease lifecycle

```text
DISCOVERED
   ↓
REGISTERED (logical endpoint only)
   ↓ acquire
LEASED (metadata lease)
   ↓ transport adapter checkout
IN_FLIGHT
   ├─ success ─► NORMALIZE ─► RELEASE
   ├─ failure ─► CLASSIFY ─► RELEASE ─► FALLBACK / TERMINAL
   └─ cancel  ─► CANCEL ─► RELEASE
```

- Acquire lazily after candidate selection and quota reservation.
- Release in a `finally` path for success, failure, cancellation, and timeout.
- Release is idempotent; endpoint unregister releases any outstanding lease.
- Transport capacity exhaustion is a local admission failure and MUST NOT be reported as provider failure.
- The resolver MUST expose logical endpoint count and metadata lease count separately from actual active transport/socket counts.
- Actual connection pooling is delegated to a bounded transport adapter. P1 MUST NOT claim that the P0 in-memory lease itself creates or reuses a socket.

### 7.3 Transport adapter contract

```python
class TransportAdapter(Protocol):
    def checkout(self, lease: TransportLease, *, timeout: float) -> ClientHandle: ...
    def request(self, handle: ClientHandle, request: ProviderRequest) -> ProviderResponse: ...
    def cancel(self, handle: ClientHandle) -> None: ...
    def release(self, handle: ClientHandle) -> None: ...
    def observe(self) -> RuntimeTransportObservation: ...
```

The adapter owns bounded response bytes, connect/read/total timeouts, TLS verification, redirect policy, proxy policy, per-origin concurrency, cancellation, keep-alive expiry, and connection reuse. Provider-specific protocol serialization remains in the provider adapter layer.

### 7.4 Runtime observer

Publish `runtime-transport-observation/v1` with timestamp, source, active transport count, active socket count, and optional per-origin aggregates. Validate schema and timezone-aware timestamps. Keep secrets, URL paths, query strings, model IDs, and account identifiers out of public snapshots. Static inventory counts MUST remain distinct from runtime counts.

---

## 8. Quota, rate-limit, and budget handling

### 8.1 Quota dimensions

Quota is a vector, not one scalar:

- provider/account or credential scope;
- model scope;
- operation scope;
- request/minute, request/day, token/minute, token/day;
- monetary balance/budget;
- concurrency;
- provider-specific rolling windows and reset semantics.

Every observation carries provider family, explicit scope, `observed_at`, source, normalized signals, and status. Counter types and reset semantics remain provider-specific. USD balances, request counts, token counts, percentages, and duration-to-reset MUST remain distinct units.

### 8.2 Evidence states

| State | Meaning | Admission behavior |
|---|---|---|
| confirmed-current | Valid documented counter, correct scope, within freshness window | Enforce remaining and reserve |
| observed-stale | Valid observation outside freshness window | Apply configured stale policy; reduce concurrency or require refresh for spend-sensitive routes |
| unknown | Missing/unsupported/malformed/ambiguous signal | Preserve unknown; apply local safety caps; do not infer zero |
| exhausted | Documented remaining counter is zero or local budget is spent | Cooldown/exclude within exact scope |
| limited | Explicit 429/Retry-After or provider limit response | Cooldown relevant scope; compatible fallback |
| unmetered-by-contract | Provider contract has no documented counter | Enforce local attempt/spend/concurrency ceilings |

The passive quota manager remains a parser/normalizer. Runtime resolution consumes normalized observations through an explicit interface; it MUST NOT start provider polling implicitly.

### 8.3 Reservation and concurrency

Before invocation, reserve the expected request and conservative token/spend allowance against the applicable local quota ledger. On completion, reconcile with actual usage when trustworthy usage fields exist. On failure, release or reconcile the reservation according to whether upstream acceptance is known.

Reservations MUST be atomic within the selected coordinator. The initial P1 implementation may provide a process-local coordinator for a single runtime, but MUST label its scope and MUST NOT claim cross-process/global quota enforcement. A distributed coordinator is a later integration requiring an explicitly selected transactional store and consistency tests.

Reservation records contain opaque reservation ID, provider family, quota scope ID, dimensions, reserved amounts, expiry, and state. They MUST exclude credential values and raw provider payloads.

### 8.4 429 and Retry-After

- Parse `Retry-After` only when validly encoded as a bounded delta or supported HTTP date.
- Clamp provider-supplied delay to configured minimum/maximum bounds.
- Record observed header presence and normalized cooldown duration; discard raw headers.
- Apply cooldown to the narrowest verified scope (credential/account, model, operation, or endpoint).
- If scope is unknown, widen conservatively to provider family for the configured short cooldown.
- Retry/fallback only after the request attempt budget and compatibility policy permit it.
- A cooldown is not evidence that quota reset occurred. Re-observe after the reset boundary where a supported reader exists.

### 8.5 Spend and free-tier safety

- Free model pricing is a price observation, not account entitlement.
- A free suffix or zero price does not satisfy native provider admission requirements.
- Prepaid providers require an explicit spend ceiling and balance/budget evidence where the source documents it.
- Unknown monetary currency or scope MUST NOT be interpreted as USD or account-wide.
- Quota multiplier / ranking signals influence preference only; hard spend caps and admission checks remain independent.
- Public telemetry contains coarse status only; private account counters and balances stay in private stores.

---

## 9. Interfaces

The following are proposed P1 interfaces. Build seat may adapt names to repository conventions while preserving behavior and typed semantics.

### 9.1 Resolver API

```python
@dataclass(frozen=True)
class ResolutionRequest:
    request_id: str
    operation: str
    role: str
    required_capabilities: frozenset[str]
    data_class: str
    preferred_provider: str | None = None
    pinned_provider: str | None = None
    pinned_model: str | None = None
    allow_fallback: bool = True
    allow_downgrade: bool = False
    min_quality_tier: str | None = None
    region: str | None = None
    max_attempts: int = 3
    deadline_seconds: float = 120.0
    max_spend: Decimal | None = None
    policy_version: str = "provider-resolution-policy/v1"

class ProviderResolver(Protocol):
    def resolve(self, request: ResolutionRequest) -> ResolutionPlan: ...
    def record_outcome(self, attempt_id: str, outcome: ProviderOutcome) -> None: ...
```

`resolve` returns an immutable plan with selected candidate, eligible candidate summary, fallback sequence, gate decisions, policy version, and evidence timestamps. It performs no upstream inference call.

### 9.2 Supporting interfaces

```python
class CandidateSource(Protocol):
    def discover(self, request: ResolutionRequest) -> Sequence[ProviderCandidate]: ...

class EligibilityPolicy(Protocol):
    def evaluate(self, request: ResolutionRequest,
                 candidate: ProviderCandidate) -> EligibilityDecision: ...

class CandidateRanker(Protocol):
    def rank(self, request: ResolutionRequest,
             candidates: Sequence[EligibleCandidate]) -> Sequence[RankedCandidate]: ...

class QuotaCoordinator(Protocol):
    def reserve(self, candidate: ProviderCandidate,
                estimate: UsageEstimate) -> QuotaReservation: ...
    def reconcile(self, reservation: QuotaReservation,
                  usage: UsageReport | None, outcome: ProviderOutcome) -> None: ...
    def cooldown(self, scope: QuotaScope, reason: FailureCode,
                 until: datetime) -> None: ...
```

### 9.3 Typed outcomes

```text
success
invalid_request
unsupported_capability
provider_unconfigured
provider_not_admitted
quota_exhausted
rate_limited
spend_limit
endpoint_capacity
transport_capacity
transport_unavailable
connect_timeout
read_timeout
outcome_unknown
upstream_5xx
upstream_auth_error
upstream_account_error
upstream_invalid_response
protocol_error
content_refusal
cancelled
deadline_exceeded
no_eligible_candidate
```

Each outcome includes `retryable`, `fallback_allowed`, `scope`, `http_status` where applicable, `retry_after_seconds` where valid, and a safe diagnostic code. Upstream response bodies, prompts, completions, headers, and credential material are excluded from default telemetry.

### 9.4 Decision and attempt events

Use a versioned `provider-resolution-event/v1` record with:

- event timestamp, request/attempt IDs, policy version;
- role, operation, required capability labels, data class;
- selected provider/model/endpoint IDs (private by default; public projection may pseudonymize);
- source refs/revisions and catalog freshness class;
- gate result codes and ranked-candidate counts;
- quota evidence state/scope class, reservation lifecycle, cooldown class;
- endpoint lease ID and sanitized origin ID;
- attempt number, failure code, latency bucket, normalized usage totals;
- final result and fallback reason.

Exclude prompt/completion text, arbitrary tool payloads, authorization headers, secrets, URL paths/query strings, and private account balances. Keep a strict schema with `additionalProperties: false` and explicit extension allowlists.

---

## 10. Failure-mode matrix

| Failure | Classification | Retry | Fallback | State update |
|---|---|---:|---:|---|
| Missing credential | `provider_unconfigured` | No | Other eligible provider | Candidate remains unconfigured |
| 401/403 | `upstream_auth_error` | No | Other eligible provider only | Credential/policy incident |
| 402 / billing block | `upstream_account_error` | No | Other eligible provider within spend policy | Account funding state |
| 429 + valid Retry-After | `rate_limited` | After cooldown only | Yes, compatible candidate | Scoped cooldown |
| 429 without valid reset | `rate_limited` | Bounded backoff | Yes | Short conservative cooldown |
| 5xx | `upstream_5xx` | At most one safe retry | Yes, alternate failure domain | Circuit failure counter |
| DNS/connect failure | `transport_unavailable` | At most one safe retry | Yes | Origin health / breaker |
| Timeout after possible send | `outcome_unknown` | Only with idempotency/replay permission | Policy-controlled | Unknown acceptance, duplicate-cost risk |
| Invalid JSON/schema | `upstream_invalid_response` | No same adapter retry by default | Protocol-compatible alternate only | Protocol error counter |
| Unsupported modality | `unsupported_capability` | No | Only candidate satisfying required capability | Candidate excluded |
| Native admission expired | `provider_not_admitted` | No | Other admitted candidate | Admission refresh required |
| Quota exhausted | `quota_exhausted` | After verified reset/refresh | Yes | Scoped cooldown |
| Local quota reservation conflict | `quota_reservation_conflict` | Re-evaluate once | Next eligible candidate | Reservation contention |
| Endpoint capacity full | `endpoint_capacity` | Bounded wait if deadline permits | Other eligible endpoint | Local admission pressure |
| Transport pool full | `transport_capacity` | Bounded wait if deadline permits | Other compatible origin | Local pool pressure |
| Cancellation | `cancelled` | No | No | Release lease/reservation |
| Deadline exhausted | `deadline_exceeded` | No | No | Terminal request state |

Circuit breaker defaults: CLOSED → OPEN after a configurable consecutive transient-failure threshold; OPEN → HALF_OPEN after cooldown; HALF_OPEN admits a bounded probe; success closes; transient failure reopens. Authentication, admission, invalid request, content refusal, and quota exhaustion MUST NOT increment the transport-failure breaker.

---

## 11. Rollout and migration

### Phase 0 — contract and fixtures
- Add candidate/decision/outcome schemas and deterministic unit fixtures.
- Add source adapters that read existing registries without mutation.
- Prove no network calls during discovery or resolution.

### Phase 1 — shadow resolution
- Run the new resolver beside current `model_router.py` / hub selection.
- Record proposed candidate and reason codes; keep existing route authoritative.
- Compare candidate eligibility, selected model, quota decision, and fallback plan.
- Shadow output excludes request content and secrets.

### Phase 2 — opt-in invocation
- Enable P1 only for a bounded internal task class and explicit feature flag.
- Use existing provider protocol adapters.
- Acquire/release P0 leases around adapter calls.
- Keep retry and spend budgets conservative.
- Capture runtime transport observations independently.

### Phase 3 — controlled expansion
- Expand by operation/provider family only after parity and failure-mode evidence.
- Keep rollback to the existing route as a feature-flag change.
- Preserve policy versions and decision records for longitudinal comparison.

### Phase 4 — default admission
- Promote only after acceptance criteria, current-head checks, and operator approval.
- Keep provider workflow dispatch, human authorization, and PR promotion boundaries intact.

Rollback MUST restore the prior resolver path without deleting observations or changing provider admission policy.

---

## 12. Verification plan

### 12.1 Unit tests

Required test groups:

1. Candidate source merge, provenance, duplicate/conflict rejection, stable identity.
2. Capability, modality, data-class, region, exact-model, credential-reference, and admission gates.
3. Deterministic rank ordering, tie-breaks, pinned-route semantics, and empty candidate set.
4. Fallback ordering, compatibility preservation, downgrade permission, attempt/deadline budgets.
5. Error classification for 400/401/402/403/429/5xx, timeouts, DNS, invalid JSON, malformed usage, and cancellation.
6. Retry safety for pre-send failure, post-send timeout, idempotency support, and unknown upstream acceptance.
7. Quota scope matching, freshness, unknown semantics, zero remaining, reset boundaries, and unit separation.
8. Atomic local reservations, duplicate reservation IDs, expiry, reconciliation, concurrent callers, and release on all terminal paths.
9. P0 pool registration idempotency, conflict rejection, lazy lease, same-origin sharing only within compatible transport boundaries, capacity, release, unregister.
10. Transport adapter timeout, response-size, TLS, redirect, cancellation, connection reuse, and per-origin cap behavior.
11. Decision-event schema closure, redaction, stable reason codes, and deterministic serialization.
12. Shadow-mode parity and feature-flag rollback.

### 12.2 Commands

Run from repository root; adapt to the repository's supported Python runner if the active environment requires `python3`:

```bash
python -m py_compile \
  scripts/provider_resolution.py \
  scripts/provider_resolution_sources.py \
  scripts/provider_resolution_quota.py \
  scripts/provider_resolution_transport.py

python -m unittest \
  tests.test_provider_resolution \
  tests.test_provider_resolution_sources \
  tests.test_provider_resolution_quota \
  tests.test_provider_resolution_transport -v

python -m unittest \
  tests.test_model_router \
  tests.test_research_provider_hub \
  tests.test_provider_protocols \
  tests.test_provider_quota_managers \
  tests.test_provider_quota_service \
  tests.test_logical_endpoint_pool \
  tests.test_endpoint_pool_inventory -v
```

The build seat MUST update commands to match the final implemented module/test names and run the repository's applicable lint, type, security, and workflow checks.

### 12.3 Integration tests

- Fake provider adapters verify request serialization and response normalization without network access.
- Fake quota observations verify scoped 429 cooldown and budget enforcement.
- Fake transport adapter verifies lease lifecycle and runtime observer accounting.
- A controlled local HTTP server verifies connection reuse, timeout, response-size cap, redirect refusal, cancellation, and retry boundaries.
- At least two providers with the same capability and distinct origins verify cross-provider fallback.
- Two endpoints sharing an origin verify metadata lease sharing and transport compatibility partitioning.
- Concurrent requests verify reservation atomicity and capacity limits within the declared coordinator scope.
- Shadow replay compares old and new route choices on a fixed fixture corpus.

### 12.4 Runtime evidence

Before opt-in invocation:
- endpoint inventory snapshot with source counts and normalized origins;
- runtime observer baseline with timestamped active transport/socket counts;
- P0 lease/transport correlation sample;
- zero-secret/zero-prompt telemetry scan;
- failure classification and fallback trace from deterministic fixtures.

After opt-in invocation:
- actual attempt and completion events;
- provider/model/endpoint identity and source revision;
- observed quota state and reservation reconciliation;
- transport/socket observations before and after;
- latency, usage, failure, fallback, and duplicate-attempt metrics;
- comparison against the legacy route.

A queued workflow is admission evidence only. Report committed, executed, validated, and promoted as separate states.

---

## 13. File map

### Existing files to integrate with

| File | Current responsibility | P1 change |
|---|---|---|
| `scripts/ops/logical_endpoint_pool.py` | Bounded logical endpoint registry + metadata transport leases | Import through a narrow pool adapter; preserve current contract; extend compatibility key only with tests |
| `scripts/ops/endpoint_pool_inventory.py` | Offline endpoint/origin census | Add optional P1 source adapter count only after schema contract |
| `scripts/model_router.py` | Role candidate selection and deterministic rank | Shadow integration first; preserve legacy route until parity |
| `llm_api_hub/server/app.py` | OpenAI-compatible API and namespace dispatch | Add resolver behind feature flag; keep existing explicit namespaces |
| `llm_api_hub/server/research_providers.py` | Native exact-model admission and invocation | Expose adapter boundary; retain authorization at invocation |
| `llm_api_hub/server/provider_protocols.py` | Core provider protocol maps/normalization | Reuse protocol helpers |
| `llm_api_hub/server/provider_extensions.py` | Reviewed extension endpoint metadata | Reuse fixed endpoint definitions |
| `scripts/provider_model_catalog.py` | Catalog discovery and provider/model rows | Read catalog snapshot and freshness metadata |
| `scripts/provider_quota_managers.py` | Offline quota registry and passive normalizer | Consume normalized observations; keep parser passive |
| `scripts/provider_quota_service.py` | Opt-in private quota observations | Reuse only explicit private observation path |
| `ops/quota/registry.json` | Existing quota registry | Keep as entitlement/source index |
| `ops/quota/provider-managers.json` | Provider quota family metadata | Keep as documented signal registry |
| `docs/ops/ENDPOINT-POOL-VIRTUALIZATION.md` | P0 pool contract | Link this P1 integration spec |
| `docs/ops/ENDPOINT-POOL-INVENTORY.md` | P0 inventory contract | Link runtime observer integration |

### Proposed P1 implementation files

| File | Purpose |
|---|---|
| `scripts/provider_resolution.py` | Request normalization, hard gates, deterministic rank, fallback plan |
| `scripts/provider_resolution_sources.py` | Candidate source adapters + provenance reconciliation |
| `scripts/provider_resolution_quota.py` | Quota evidence adapter, local reservation coordinator, cooldown state |
| `scripts/provider_resolution_transport.py` | P0 pool adapter + real transport adapter interface/lifecycle |
| `docs/schemas/provider-resolution-event.schema.json` | Closed decision/attempt event schema |
| `docs/schemas/provider-resolution-policy.schema.json` | Versioned routing/fallback policy schema |
| `tests/test_provider_resolution.py` | Core gates, ranking, fallback, determinism |
| `tests/test_provider_resolution_sources.py` | Registry merge, provenance, conflicts |
| `tests/test_provider_resolution_quota.py` | Scope, freshness, reservation, cooldown |
| `tests/test_provider_resolution_transport.py` | Pool lease, transport lifecycle, limits |
| `docs/ops/PROVIDER-RESOLUTION-P1-ROLLOUT.md` | Shadow/opt-in rollout and runtime evidence receipts |

The implementation should remain small and staged. Build the resolver contract and tests before changing the hub's production route.

---

## 14. Acceptance criteria

The build seat may claim P1 when the following are true:

- [ ] Candidate identity is stable and records source provenance.
- [ ] Candidate discovery reads existing sources without creating a competing catalogue.
- [ ] Conflicting duplicate identities fail closed with an actionable reason code.
- [ ] Hard gates execute before scoring; score cannot override admission or data policy.
- [ ] Ranking is deterministic and provider-neutral, with versioned factor evidence.
- [ ] Explicit pins and provider preferences have distinct, tested semantics.
- [ ] Fallback preserves capability, data class, region, model constraints, quality floor, spend ceiling, and request deadline.
- [ ] Retry safety handles uncertain POST acceptance and duplicate-spend risk.
- [ ] 401/402/403, policy, schema, and content failures remain outside automatic retry.
- [ ] 429 cooldown is scoped, bounded, and sourced from valid Retry-After or documented quota evidence.
- [ ] Unknown quota remains unknown; no inferred reset, remaining quota, entitlement, or currency is introduced.
- [ ] Reservation accounting is atomic within its declared scope and reconciles or releases on every terminal path.
- [ ] P0 endpoint registration and metadata leases are integrated with idempotent release.
- [ ] Real HTTP transport lifecycle is measured independently from metadata lease counts.
- [ ] Public telemetry is closed-schema and excludes prompts, completions, secrets, raw headers, URL paths, and private balances.
- [ ] Shadow mode demonstrates parity on a fixed fixture corpus.
- [ ] Existing router/hub regression tests pass.
- [ ] Opt-in rollout and rollback are feature-flagged and documented.
- [ ] Current-head CI and runtime evidence are inspected; queued/pending checks remain pending.
- [ ] A build receipt records commit SHA, tests, runtime observation, deviations, and remaining risks.

**P1 completion gate:** all required tests pass, shadow parity is accepted, quota/transport scopes are explicit, no policy boundary is weakened, and the operator approves promotion. A green unit suite alone is insufficient evidence for production routing.

---

## 15. Thinking — decision record

This section preserves the auditable design rationale, alternatives, and convergence points used to produce the specification.

### 15.1 Problem decomposition

The source architecture exposes several different units: provider, model, logical endpoint, normalized origin, transport lease, active transport, socket, quota scope, and dispatch lane. Treating these as interchangeable creates incorrect counts and unsafe fallback assumptions.

The P0 work deliberately establishes logical endpoint identity and metadata lease semantics first. P1 therefore connects resolution to that contract while retaining an explicit adapter boundary for real transport lifecycle.

### 15.2 Alternatives considered

| Alternative | Advantage | Trade-off | Decision |
|---|---|---|---|
| Hard-coded provider priority chain | Simple, easy to explain | Encodes stale preference; ignores capability, evidence, quota, and role fit | Reject |
| Provider-first waterfall | Straightforward failover | Can exhaust one provider family despite better peer candidates; creates implicit provider rank | Reject as default |
| One global score with no hard gates | Compact ranker | Lets quality/price scores compensate for policy failures | Reject |
| Unified eligible candidate pool + versioned rank | Provider-neutral; matches current model-router direction | Requires explicit source provenance and score evidence | Adopt |
| Cross-provider fallback on every exception | High apparent availability | Retries auth, policy, malformed request, or duplicate-cost failures | Reject |
| Typed failure classes + bounded compatibility plan | Preserves semantics and makes retries auditable | More explicit policy/test work | Adopt |
| Treat P0 lease as live HTTP connection pool | Fast integration | Misrepresents metadata-only implementation and hides socket/protocol concerns | Reject |
| P0 registry + real transport adapter | Preserves staged resource ownership and measurement | Requires adapter lifecycle tests | Adopt |
| Treat unknown quota as exhausted | Conservative spend posture | Converts missing evidence into false exhaustion and disables valid candidates | Reject |
| Treat unknown quota as unlimited | Higher availability | Risks spend/quota overruns | Reject |
| Unknown stays unknown + local safety caps | Honest evidence semantics with bounded risk | Local cap scope must be explicit | Adopt |
| Immediate replacement of hub/router | One canonical path quickly | Large blast radius before parity and failure evidence | Reject |
| Shadow → opt-in → controlled expansion | Measurable, reversible rollout | Takes more steps | Adopt |

### 15.3 Convergence

The design converges on five constraints already visible in repository architecture:

1. **Provider-neutral ranking:** current `model_router.py` already builds one candidate pool and states that provider identity does not imply priority.
2. **Admission remains authoritative:** native exact-model admission and task-data policy stay hard gates, independent of catalog, quality, and quota score.
3. **Quota evidence remains scoped:** passive normalizers retain explicit observation scope and unknown semantics; runtime reservations are a separate P1 capability.
4. **Endpoint resources remain distinct:** P0 logical endpoints and metadata leases are integrated without claiming they are real sockets.
5. **Execution remains staged:** shadow comparison and opt-in rollout protect the existing router and dispatch authority.

### 15.4 Divergence and unresolved choices

- **Distributed quota coordination:** the repository does not establish a transactional cross-process reservation backend for this resolver. P1 may ship a process-local coordinator with an explicit scope label; distributed enforcement requires a separate backend decision and concurrency proof.
- **Transport implementation:** the P0 pool intentionally avoids a real HTTP client. The build seat must select an existing supported client/runtime dependency or preserve the stdlib transport and implement a bounded adapter. Selection must follow repository dependency and environment constraints.
- **Scoring weights:** repository evidence supports ELO × role suitability and quota multipliers as inputs, but no validated universal weights exist for capability fit, freshness, cost, latency, and reliability. Keep weights versioned and test fixtures deterministic; calibrate from measured outcomes.
- **Provider-specific quota support:** the passive manager supports only documented signals for selected families. Unsupported/unknown providers use local safety caps and remain explicitly unmetered-by-contract until a documented signal is added.
- **Fallback across quality tiers:** downgrade is request-policy controlled. The resolver must not silently substitute a materially weaker model.

### 15.5 Final design choice

Adopt a deterministic, provider-neutral resolver that discovers from existing registries, gates on capability/admission/data/credential/quota, ranks eligible candidates, emits a bounded fallback plan, and acquires P0 endpoint leases only at invocation time. Preserve real transport ownership in a separate adapter and prove the system in shadow mode before opt-in routing.

**Reason for convergence:** this design adds the missing integration layer while preserving every established safety boundary and every evidence distinction in the P0, router, hub, quota, and adaptive-dispatch contracts.

---

## 16. Build-seat handoff

**Claim:** implement the P1 contract in the proposed file map, starting with schemas + pure resolver + fixtures.

**First bounded batch:**
1. Add schemas and pure dataclasses/interfaces.
2. Implement source discovery and conflict handling.
3. Implement hard gates, deterministic rank, and fallback-plan generation.
4. Implement quota scope/freshness adapter and process-local reservation semantics.
5. Add P0 lease adapter and transport lifecycle interface.
6. Add shadow-mode integration; keep current router authoritative.
7. Run verification, publish evidence, and request review.

**Build-seat exit receipt:**

```text
branch:
commit:
policy_version:
schemas:
tests:
shadow_fixture_count:
legacy_parity:
quota_scope:
reservation_scope:
logical_endpoint_count:
metadata_lease_count:
active_transport_count:
active_socket_count:
runtime_observed_at:
failures_exercised:
fallbacks_exercised:
secret_scan:
ci_state:
deviations:
remaining_risks:
```

**Promotion state:** SPEC LANDED → BUILD CLAIMED → IMPLEMENTED → EXECUTED → VALIDATED → OPERATOR PROMOTION. Each state requires its own evidence.
