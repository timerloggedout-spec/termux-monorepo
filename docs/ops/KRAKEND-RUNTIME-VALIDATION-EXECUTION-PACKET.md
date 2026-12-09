# KrakenD CE 3.0.6 Runtime-Validation Execution Packet

**Status:** READY FOR CONTROLLED EXECUTION  
**Scope:** Runtime, route/contract, latency, error, authentication, rate-limit, resilience, resource, and telemetry validation of the KrakenD CE proof of concept  
**POC source:** PR [#6022](https://github.com/timerloggedout-spec/termux-monorepo/pull/6022)  
**POC branch/head:** `chatgpt/krakend-ce-poc` @ `90614936b90abf8db91fe45d0cfe90166a1fe740`  
**Runtime:** `krakend:3.0.6`, config version `4`  
**Execution target:** An isolated staging/live-PoC deployment with the three upstreams reachable from the gateway  
**Decision owner:** POC operator; record the named approver in each evidence manifest

---

## 1. Purpose and execution boundary

This packet turns the existing KrakenD CE POC into an executable validation campaign. It preserves the architecture invariant:

> KrakenD is evaluated as an API gateway. The existing model-router remains authoritative for model/provider selection, fallback, policy, and routing. Bifrost remains a separate evaluation candidate.

The checked-in gateway maps three client-facing routes to the mocker, LLM API hub, and MCP upstream. The current CI workflow proves the pinned image can parse the config, start, and route deterministic fixtures. It does not establish production authentication, live MCP transport compatibility, live model-routing fidelity, configured rate-limit behavior under load, telemetry export completeness, or production latency.

### 1.1 Current evidence baseline

The latest observed KrakenD workflow run for POC head `90614936b90abf8db91fe45d0cfe90166a1fe740` is [run 47507567421](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47507567421).

| Check | Observed result |
|---|---|
| Python compile + JSON parse | PASS |
| Pull pinned CE 3.0.6 image | PASS |
| KrakenD `check --lint -t -d` | PASS — `Syntax OK!` |
| Deterministic upstream fixtures | PASS |
| KrakenD container startup / health | PASS |
| Five alternating smoke blocks | Executed |
| Direct/proxy verifier | FAIL — mocker response-body hash mismatch |
| Artifact upload | PASS — artifact `krakend-ce-3.0.6-ci-47507567421`, 30-day retention |

Observed verifier failure at mocker request index 0:

- Direct body SHA-256: `e9f3c20456327ccbf8c8905f7e5f6e07bddce967631d43b993c0aeff88061328`
- Proxied body SHA-256: `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a`

The second digest is the SHA-256 of an empty JSON object (`{}`). Treat this as an observed request/response fidelity defect requiring diagnosis. The evidence establishes a mismatch; it does not yet establish its root cause. Preserve this as the initial regression case and close it with a reproduced request capture plus a passing rerun.

**Initial gate state:** runtime/schema/startup PASS; deterministic body fidelity FAIL; live-service validation PENDING. The POC is not eligible for an overall PASS until all mandatory gates below pass.

### 1.2 Safety and traffic controls

1. Execute first against isolated staging services or deterministic fixtures.
2. Obtain explicit operator approval before load, limiter, timeout, or circuit-breaker tests against shared services.
3. Use short-lived test credentials with least privilege. Supply secrets through process environment or the approved secret manager.
4. Keep request/response bodies, bearer values, API keys, cookies, and personal data out of evidence artifacts. Store hashes, status metadata, sanitized headers, and redacted logs.
5. Establish a per-target request budget and an abort contact before each load block.
6. Keep fault injection confined to disposable fixtures or an approved staging deployment.
7. Preserve the model-router as the decision authority throughout every test.

---

## 2. Gateway routes and endpoint contracts

The following contract is the checked-in POC contract. Upstream service owners must confirm each live upstream path, method, transport, authentication policy, and request schema before live execution. The POC configuration uses placeholders for upstream hostnames.

| ID | Gateway request | Configured upstream | Method | Encoding |
|---|---|---|---|---|
| RTE-01 | `POST /poc/mocker` | `http://host.docker.internal:9001/` | POST | `no-op` |
| RTE-02 | `POST /poc/llm_api_hub` | `http://host.docker.internal:8000/v1/chat/completions` | POST | `no-op` |
| RTE-03 | `POST /poc/mcp` | `http://host.docker.internal:3000/mcp` | POST | `no-op` |

### 2.1 Shared request contract

The three configured routes admit these request headers:

- `Authorization`
- `Content-Type`
- `Accept`
- `X-Client-ID`
- `X-Request-ID`

The configuration forwards query strings via `input_query_strings: ["*"]`. Each route uses `output_encoding: "no-op"`; each backend uses `encoding: "no-op"`.

**Required checks**

- Verify method and route matching; unsupported methods and paths return the documented gateway response.
- Verify the request body reaches the upstream byte-for-byte for opaque JSON payloads.
- Verify allowed headers and query strings reach the upstream as intended.
- Verify response status, Content-Type, and body semantics survive the gateway.
- Verify request correlation using `X-Request-ID` in upstream logs and gateway telemetry.
- Verify upstream error responses remain distinguishable from gateway-generated errors.
- Verify the configured 30-second gateway/backend timeout against the live service's documented timeout budget.

### 2.2 Target-specific contracts

**RTE-01 — mocker**

- Request: deterministic JSON payload accepted by the mocker.
- Expected response: mocker-defined response; deterministic fixtures echo the request body.
- Fidelity rule: exact status, Content-Type, and response-body SHA-256 match for paired direct/proxy requests.
- Required live evidence: upstream access log showing method, path, request ID, body length/hash, and auth decision.

**RTE-02 — LLM API hub**

- Request: the actual `/v1/chat/completions` request schema accepted by the deployed LLM API hub.
- Preserve the model alias and all model-router-owned routing metadata.
- Expected response: valid chat-completion envelope with required fields; capture selected model/provider metadata from the trusted response or upstream trace.
- Fidelity rule: schema validity 100%; selected model/provider identity matches the direct path 100%; semantic equivalence rubric at least 98% on the agreed deterministic cohort. Use exact body hashes only when the upstream response is deterministic.
- Required live evidence: sanitized upstream trace showing model alias, resolved provider/model, fallback decision (if any), status, request ID, and duration.
- Architecture gate: KrakenD forwards the request; the existing model-router selects the model/provider and applies policy.

**RTE-03 — MCP**

- Current POC assumption: JSON-RPC POST at `/mcp`, with a JSON-RPC request such as `tools/list`.
- Confirm the deployed MCP transport and exact endpoint path before interpreting results.
- JSON-RPC contract: preserve `jsonrpc`, `id`, `method`, `params`, and the corresponding `result` or `error` envelope.
- Fidelity rule: 100% JSON-RPC envelope validity and ID correlation; compare normalized envelopes for dynamic fields.
- If the live service uses SSE or Streamable HTTP, execute a separate transport compatibility campaign covering streaming response headers, connection lifetime, event framing, cancellation, and reconnect behavior. The current POST-only POC does not establish streaming compatibility.

### 2.3 Contract evidence matrix

| Check ID | Contract assertion | PASS | FAIL |
|---|---|---|---|
| CT-01 | Route and method map to intended upstream | All three mappings verified from gateway and upstream logs | Wrong upstream, path, or method |
| CT-02 | Request body forwarding | 100% expected body bytes/hash at upstream for deterministic requests | Any unexplained mutation, truncation, or empty body |
| CT-03 | Header forwarding | Every required header observed at upstream, with values safely redacted | Required header missing or altered |
| CT-04 | Query forwarding | Approved query keys and values arrive unchanged | Missing or changed query data |
| CT-05 | Response status and Content-Type | 100% paired parity outside documented gateway-generated outcomes | Any unexplained difference |
| CT-06 | Response body | Exact deterministic hash parity; target-specific schema/semantic checks for dynamic responses | Invalid schema or unexplained content mutation |
| CT-07 | Request correlation | 100% of test requests correlate across client, gateway, and upstream evidence | Correlation gap |
| CT-08 | Router authority | Model/provider decision and policy remain owned by the existing router | Gateway changes, overrides, or bypasses router decisions |
| CT-09 | MCP transport | Live transport and framing match the declared contract | Transport/path/header incompatibility |

---

## 3. Latency, error, and capacity budgets

These are proposed POC acceptance budgets from the benchmark plan. They are decision gates, not claims about measured production performance. Apply each gate per target and concurrency cell.

### 3.1 Latency budgets

| Metric | PASS budget | FAIL condition |
|---|---|---|
| p50 overhead | Proxy minus direct ≤ `max(5 ms, 5% of direct p50)` | Exceeds budget in 2 or more of 5 blocks |
| p95 overhead | Proxy minus direct ≤ `max(10 ms, 10% of direct p95)`; 95% CI upper bound stays within budget | Exceeds budget in 2 or more blocks or CI upper bound exceeds budget |
| p99 overhead | Mocker/MCP only at ≥5,000 requests per path/cell; ≤ `max(25 ms, 15% of direct p99)` | Exceeds budget in 2 or more blocks |
| LLM p99 | Exploratory at 1,000 requests/path/cell; promote to a gate at ≥5,000 requests/path/cell | Mark INCONCLUSIVE when sample size is insufficient |
| Stability | 0 gateway restarts/panics; recovery within 2 minutes after fault removal | Any restart/panic or recovery beyond 2 minutes |

Report absolute direct and proxy values, proxy-minus-direct delta, percentage delta, and block-aware 95% confidence intervals. Use 10,000 block-aware bootstrap resamples. Treat requests within one block as correlated observations.

### 3.2 Error budgets

| Metric | PASS budget | FAIL condition |
|---|---|---|
| Healthy-run proxy error rate | ≤0.5% absolute | >0.5% |
| Error-rate delta | Proxy minus direct ≤+0.2 percentage points | >+0.2 percentage points |
| Status fidelity | 100% equal outside documented gateway limiter/breaker outcomes | Any unexplained status mismatch |
| Transport errors | 0 unexplained transport errors in healthy baseline | Any reproducible unexplained transport error |
| Recovery | Service returns to baseline within 2 minutes after fault removal | Recovery exceeds 2 minutes |

Classify every error by origin: client, gateway route, router limiter, backend limiter, circuit breaker, upstream application, upstream limiter, DNS/network, timeout, or harness. Keep gateway-generated 429/503 separate from upstream-originated statuses.

### 3.3 Capacity matrix

Use two distinct profiles:

**Profile A — gateway-overhead baseline**

- Disable or raise the client and backend limiters consistently for this profile only.
- Keep routing, encoding, timeout, circuit-breaker, and deployment topology unchanged.
- Record the profile config hash.
- Mocker and MCP concurrency: 1, 5, 10, 25, 50.
- LLM concurrency: 1, 5, 10.
- Five blocks per cell.
- Mocker/MCP: 1,000 measured requests per path/block/cell.
- LLM: 200 measured requests per path/block/cell.
- Total primary matrix: 106,000 measured requests across direct and proxy paths.

**Profile B — QoS enforcement**

Restore the checked-in limits and verify each limiter independently:

- Router client bucket: 10 requests/second, capacity 10, per client and endpoint.
- Backend proxy bucket: 100 requests/second, capacity 100, independently per backend entry.
- Use a stable client identity for each client-bucket cohort.
- Test a second client concurrently to confirm independent client buckets.
- Drive each backend entry independently to verify counter isolation.
- Record the actual CE status/body behavior for rejected requests; classify observed behavior rather than assuming a particular status code.

### 3.4 Resource budgets

| Metric | PASS budget | FAIL condition |
|---|---|---|
| Gateway CPU | ≤0.25 vCPU at 50 RPS | Exceeds budget |
| Gateway memory | ≤256 MiB at 50 RPS | Exceeds budget |
| Upstream resource delta | Proxy path ≤5% above matched direct path | >5% increase in 2 or more blocks |

Capture time-series CPU and memory for gateway and upstream processes throughout each load block. A single end-of-block Docker stats snapshot is diagnostic only; use a time-series sampler for acceptance.

---

## 4. Authentication and rate-limit behavior

### 4.1 Authentication model

The current configuration forwards `Authorization` and leaves authentication acceptance/rejection to the upstream. It does not configure gateway JWT validation. Treat the upstream as the authentication authority for this POC.

Execute paired direct/proxy cohorts for each target:

1. Valid short-lived test token.
2. Invalid test token.
3. Missing Authorization header.
4. Expired token, where the upstream exposes a deterministic test credential.
5. Insufficient-scope token, where the upstream supports scope-based authorization.

**PASS**

- Direct and proxy authentication outcomes match 100%.
- Credentialed requests show the Authorization header at the upstream in redacted evidence.
- Invalid/missing credentials receive the upstream's expected rejection.
- Protected operations remain protected through every gateway route.
- The gateway logs and artifacts contain no credential values.

**FAIL**

- Any protected request succeeds only because it passed through the gateway.
- Any credentialed request loses or changes Authorization.
- Direct/proxy outcomes diverge without an explicitly approved policy difference.
- A secret appears in logs, JSONL, CSV, screenshots, or artifacts.

The current harness supports one token environment variable per invocation. Run separate invocations for valid, invalid, and missing-token cases. Upstream logs provide the authoritative header-forwarding and auth-decision evidence.

### 4.2 Client identity and router limiter

The current config keys the router limiter from caller-supplied `X-Client-ID`. This is suitable for isolated POC testing when the caller is controlled. Production deployment requires a trusted edge to authenticate the caller and overwrite or validate this identity before KrakenD uses it as the limiter key.

Test:

- One client: burst 15 requests; verify the initial 10-token capacity and subsequent refill behavior.
- One client: sustain 10 RPS for 120 seconds; verify stable enforcement and refill.
- Two clients: run concurrently; verify independent buckets.
- One client across two gateway endpoints: verify endpoint-scoped limiter behavior.
- Spoofed identity: change `X-Client-ID` while retaining the same authenticated principal; verify the trusted ingress controls the effective identity.

**PASS:** expected enforcement, zero false positives below the configured budget, independent client buckets, and refill behavior consistent with the token-bucket configuration.

**FAIL:** sustained over-budget traffic passes, below-budget traffic is rejected, or a caller can evade its intended identity bucket by changing an untrusted header.

### 4.3 Backend limiter

Test each backend entry separately at more than 100 RPS, then test two backends concurrently.

**PASS:** each entry enforces its own 100 RPS / 100-token bucket, with zero unexplained cross-backend interference. Sustained overshoot remains ≤5% after the initial token-bucket transient.

**FAIL:** sustained overshoot exceeds 5%, one backend consumes another backend's budget, or below-budget requests are rejected.

Record observed rejection status/body and the source of each rejection. The three configured backend entries have independent counters; the configuration does not create one shared 100 RPS pool.

---

## 5. Resilience, circuit-breaker, and telemetry checks

### 5.1 Fault and recovery

Use a controllable fixture or isolated staging upstream. The current deterministic fixture is a success-only fixture; fault modes require a dedicated fault-capable fixture or staging controls.

| Check ID | Injected condition | PASS | FAIL |
|---|---|---|---|
| RES-01 | Upstream connection refusal | Gateway produces bounded, classifiable failure; no process crash; recovery within 2 minutes after service returns | Crash, stuck requests, or recovery beyond 2 minutes |
| RES-02 | Upstream delay beyond configured timeout | Request terminates within configured gateway timeout plus documented tolerance; failure is classified | Unbounded hang or unexplained success |
| RES-03 | Upstream HTTP 500 | 500 is passed through and measured as an application response under current `no-op` encoding | Unexpected response mutation or mistaken classification as a breaker trip |
| RES-04 | Circuit-breaker open/recovery | Connectivity/timeout failures exercise the configured CE breaker; state changes appear in logs; traffic recovers after the breaker window | Breaker fails to contain the configured failure mode or fails to recover |
| RES-05 | Gateway restart | Health returns within the agreed startup budget; route smoke passes | Persistent route failure or process crash loop |

Configured breaker values per backend: `interval: 30`, `timeout: 5`, `max_errors: 5`. The standard CE breaker with `no-op` encoding does not count ordinary HTTP 500 status responses as breaker errors. Use connection refusal and timeout to validate breaker behavior; test HTTP 500 pass-through separately.

### 5.2 Telemetry acceptance

The POC leaves OpenTelemetry exporter configuration to the deployment environment. Configure the approved exporter and collector before telemetry acceptance.

| Metric | PASS | FAIL |
|---|---|---|
| Gateway log coverage | ≥99% of sent request IDs found in gateway logs | <99% |
| Trace coverage | ≥95% correlated request spans with 100% sampling during POC | <95% |
| Metric coverage | 100% of expected gateway/upstream metric series and intervals present | Any expected series/interval absent |
| Telemetry completeness | ≥95% of required telemetry fields present | <95% |
| Secret hygiene | 0 credential values or sensitive bodies in retained evidence | Any exposure |

Required correlation fields: run ID, request ID, target, path, method, status, latency, error class, upstream identity, gateway image digest, config hash, and timestamp. Capture trace/span IDs where configured. Response `traceparent` presence alone does not establish successful export.

---

## 6. Step-by-step execution runbook

### Phase 0 — admission and environment lock

1. Record operator, approver, UTC start, deployment identifier, and change window.
2. Confirm the target is an isolated POC/staging environment and identify the abort contact.
3. Confirm the exact upstream URLs, route paths, methods, MCP transport, auth policy, and rate-limit identity source with service owners.
4. Confirm all upstreams are healthy and record their versions/build SHAs.
5. Record gateway host/container CPU and memory limits, OS/kernel, network placement, DNS, and region.
6. Confirm test credentials are short-lived and available through the approved secret store.
7. Record baseline upstream health and error rates for a 5-minute quiet window.

**Gate:** proceed when the environment record is complete, upstream owners confirm the contracts, and the operator authorizes the planned request budget.

### Phase 1 — pinned runtime and configuration

From `experiments/krakend-ce-poc/` on the POC branch:

```bash
set -euo pipefail
docker pull krakend:3.0.6
docker image inspect krakend:3.0.6 --format='{{index .RepoDigests 0}}'
sha256sum krakend.json harness.py mock_upstreams.py verify_results.py

docker run --rm \
  -v "$PWD:/etc/krakend:ro" \
  krakend:3.0.6 check --lint -t -d -c /etc/krakend/krakend.json
```

For the live deployment, create a runtime-specific config from the checked-in POC config and substitute the approved upstream service DNS names. Preserve the original file and record both config hashes. Keep credentials outside the config file.

**PASS:** pinned image digest recorded; CE check exits 0 and prints `Syntax OK!`; route summary contains all three endpoints; config hash recorded.

### Phase 2 — gateway startup and route smoke

Start KrakenD with the runtime-specific config and the deployment's approved network configuration. Example for host-based staging upstreams:

```bash
docker run --detach --name krakend-poc \
  --publish 8080:8080 \
  --volume "$PWD/krakend.runtime.json:/etc/krakend/krakend.json:ro" \
  krakend:3.0.6 run --config /etc/krakend/krakend.json

for attempt in $(seq 1 30); do
  curl --silent --fail http://127.0.0.1:8080/__health >/dev/null && break
  sleep 2
done
```

For each target, issue one direct and one proxied request with the same request body, headers, and client identity. Use a unique `X-Request-ID` for every request. Capture status, Content-Type, body hash, duration, and upstream correlation.

**PASS:** gateway health is ready; all routes resolve to their intended upstream; smoke requests return the expected target contract; request IDs correlate end-to-end.

### Phase 3 — deterministic fidelity regression

Run the fixture smoke protocol first. The existing CI defaults provide 5 alternating blocks, 10 discarded warm-ups, 50 measured requests per path/target/block, concurrency 1, and 125 ms pacing.

```bash
python3 harness.py \
  --target all --mode both --order direct-first \
  --requests 50 --warmup-requests 10 --concurrency 1 \
  --min-interval-ms 125 --container krakend-poc --out results/block-1

python3 harness.py \
  --target all --mode both --order proxy-first \
  --requests 50 --warmup-requests 10 --concurrency 1 \
  --min-interval-ms 125 --container krakend-poc --out results/block-2

python3 verify_results.py results
```

Repeat blocks 3–5 with alternating/randomized order. Preserve the original failure case as a regression test: mocker direct/proxy request and response bodies must match exactly.

**PASS:** verifier passes all three targets; each block has 50 paired requests per target/path; status, response hash, Content-Type, and request-ID echo match.

**FAIL:** any missing cohort, non-2xx response in the healthy fixture, missing correlation header, or unexplained fidelity mismatch. Open a fix item and retain the failing artifact.

### Phase 4 — live endpoint contract validation

For each route, repeat direct/proxy paired tests using the actual staging upstream and service-owner-approved payloads.

- Mocker: deterministic request/response fidelity.
- LLM API hub: schema, model alias, selected model/provider, router policy, and semantic rubric.
- MCP: JSON-RPC envelope and ID correlation; run separate streaming protocol validation when the live transport requires it.

Run 100 requests per path for initial contract confidence, then five blocks for the formal contract gate. Capture upstream logs for body/header forwarding and target-specific behavior.

**PASS:** all target-specific CT checks pass. Record target-specific exceptions and approved normalization rules.

### Phase 5 — latency and error baseline

Run Profile A with limiters disabled/raised in a runtime-only config. Execute the full concurrency matrix and five blocks per cell. Run one target at a time. Keep the direct and proxy request cohorts paired and alternate order.

Record per-request JSONL and aggregate CSV. Calculate p50/p95/p99, absolute and percentage deltas, status histograms, error-rate delta, and block-aware 95% confidence intervals. Mark cells INCONCLUSIVE when sample size or environmental stability is insufficient.

**PASS:** every mandatory latency/error gate passes for every supported target/cell. LLM p99 remains exploratory until its sample threshold is met.

### Phase 6 — authentication

Run the valid, invalid, and missing-token cohorts separately. Set `POC_AUTH_TOKEN` for valid-token tests. Use a dedicated environment variable for invalid credentials and pass that variable through the harness `--token-env` option. Leave the selected variable empty for missing-token tests.

Example:

```bash
export POC_AUTH_TOKEN="$VALID_TEST_TOKEN"
python3 harness.py --target all --mode both --requests 100 --concurrency 1 --out results/auth-valid

export POC_INVALID_AUTH_TOKEN="$INVALID_TEST_TOKEN"
python3 harness.py --target all --mode both --token-env POC_INVALID_AUTH_TOKEN \
  --requests 100 --concurrency 1 --out results/auth-invalid

unset POC_AUTH_TOKEN POC_INVALID_AUTH_TOKEN
python3 harness.py --target all --mode both --requests 100 --concurrency 1 \
  --out results/auth-missing
```

Obtain upstream auth-decision and header-forwarding logs for each cohort. The harness's `auth_configured` field proves only that a token was sent; it does not prove acceptance or forwarding.

**PASS:** 100% direct/proxy outcome parity, upstream confirms credential forwarding, and evidence passes secret-hygiene checks.

### Phase 7 — rate limiting

Run Profile B with checked-in limits restored.

- Client bucket: 15-request burst, then 120 seconds at 10 RPS.
- Independent client buckets: two authenticated test identities in parallel.
- Identity trust: verify the effective key is derived from trusted identity, not a caller-controlled spoofable header.
- Backend buckets: drive each endpoint independently above 100 RPS; repeat with two backends concurrently.
- Record every status and the responsible limiter using gateway/upstream logs.

**PASS:** configured budgets and bucket isolation behave as specified, with zero false positives below budget and sustained overshoot ≤5% after token-bucket transient.

### Phase 8 — fault, recovery, and telemetry

Use fault-capable staging fixtures. Execute connection refusal, delayed response/timeout, HTTP 500 pass-through, breaker open/recovery, and gateway restart checks. Run representative load while collecting gateway/upstream resource time series and logs/traces/metrics.

**PASS:** RES checks and telemetry gates pass; gateway remains stable and recovers within 2 minutes after fault removal.

### Phase 9 — analysis and closeout

1. Validate every evidence file against the schema and required fields.
2. Re-fetch the gateway image digest, config hash, harness SHA, deployment ID, and upstream versions.
3. Compare actual evidence to every check ID and threshold.
4. Classify failures using the fix template in Section 8.
5. Re-run only after a documented fix and preserve the original failed run.
6. Produce a signed decision record: PASS, CONDITIONAL, FAIL, or INCONCLUSIVE.
7. Stop the gateway and fixtures using the approved teardown procedure.
8. Retain the sanitized evidence bundle according to the repository's artifact-retention policy.

---

## 7. Pass/fail register and decision rules

Use this register for every execution. Each row receives exactly one state: PASS, FAIL, INCONCLUSIVE, or NOT RUN. Attach an evidence reference for every PASS and FAIL.

| ID | Validation area | Required evidence | Acceptance |
|---|---|---|---|
| ENV-01 | Environment admission | Signed environment record | Target, owner, approval, abort contact, versions, budgets recorded |
| CFG-01 | Pinned runtime/config | Image digest, check log, config SHA | CE 3.0.6 check exits 0; all three routes present |
| RT-01 | Startup/health | Startup log, health result | Ready within 60 seconds; 0 crash loops |
| CT-01–09 | Endpoint contracts | Paired request metadata, upstream logs | Section 2 contract gates pass |
| LAT-01 | p50 overhead | Raw JSONL, per-block CSV, CI | Section 3.1 p50 budget |
| LAT-02 | p95 overhead | Raw JSONL, bootstrap output | Section 3.1 p95 budget |
| LAT-03 | p99 overhead | ≥5,000 samples/path/cell | Section 3.1 p99 budget; otherwise INCONCLUSIVE |
| ERR-01 | Error-rate delta | Status histograms, classified errors | ≤+0.2 percentage points and ≤0.5% proxy absolute |
| AUTH-01 | Valid/invalid/missing auth | Redacted upstream auth logs | 100% parity and correct forwarding |
| RL-01 | Router client limiter | Request timestamps, IDs, statuses, limiter logs | 10 RPS / 10 capacity; per trusted client and endpoint |
| RL-02 | Backend limiter | Per-route request series and logs | 100 RPS / 100 capacity per backend entry |
| RES-01–05 | Fault/recovery | Fault schedule, gateway logs, recovery timing | Section 5.1 gates pass |
| RES-06 | Resource envelope | Time-series samples | ≤0.25 vCPU and ≤256 MiB gateway at 50 RPS; upstream delta ≤5% |
| OBS-01 | Logs/traces/metrics | Exporter/collector receipts and correlation report | Section 5.2 coverage thresholds |
| SEC-01 | Evidence hygiene | Artifact scan result | 0 secrets or sensitive bodies |
| DEC-01 | Overall decision | Completed register + owner sign-off | Decision follows rules below |

### Overall decision

- **PASS:** every mandatory check passes for all three targets and every declared supported operating cell.
- **CONDITIONAL:** all security, auth, routing-authority, and fidelity gates pass; only explicitly named high-load cells exceed a performance budget; the supported operating envelope is narrowed and approved.
- **FAIL:** any auth bypass, router-authority violation, unexplained fidelity regression, secret exposure, gateway instability, or telemetry completeness below 95%; or any mandatory contract/latency/error gate fails.
- **INCONCLUSIVE:** missing live endpoint contract confirmation, insufficient samples, missing required evidence, unstable test environment, or an unmeasured transport mode.

A schema/config check PASS is a configuration result. A startup PASS is a runtime result. A smoke PASS is a route/fidelity result. Keep these states independent; the overall campaign decision is derived from the full register.

---

## 8. Evidence capture format

### 8.1 Required evidence bundle

Create one directory per campaign:

```text
evidence/krakend/<campaign-id>/
  manifest.json
  validation-register.csv
  environment.json
  config/
    krakend.runtime.redacted.json
    config.sha256
  runtime/
    image-digest.txt
    check.log
    startup.log
    final.log
  requests/
    raw-events.jsonl
    aggregates.csv
    verifier.txt
  auth/
    auth-results.json
    upstream-auth-redacted.log
  qos/
    client-limiter.json
    backend-limiter.json
  resilience/
    fault-schedule.json
    recovery-events.jsonl
  telemetry/
    coverage.json
    redacted-gateway.log
    trace-summary.json
    metric-series.json
  resources/
    gateway.csv
    upstreams.csv
  analysis/
    latency-summary.json
    confidence-intervals.json
    decision.md
  fixes/
    FIX-001.md
```

Keep raw evidence immutable after capture. Store sanitized copies for sharing. Use artifact retention of at least 30 days for the POC; record the exact expiry date and archive location.

### 8.2 Campaign manifest

Use this JSON shape. Replace example values with observed values and preserve null for unavailable measurements.

```json
{
  "schema_version": "krakend-runtime-validation.v1",
  "campaign_id": "krakend-YYYYMMDD-<short-id>",
  "started_at_utc": "YYYY-MM-DDTHH:MM:SSZ",
  "completed_at_utc": null,
  "operator": "<github-login-or-team>",
  "approver": "<approver>",
  "decision": "INCONCLUSIVE",
  "poc_pr": 6022,
  "poc_head_sha": "90614936b90abf8db91fe45d0cfe90166a1fe740",
  "gateway_image": "krakend:3.0.6",
  "gateway_image_digest": "<sha256-digest>",
  "gateway_config_sha256": "<sha256>",
  "harness_sha256": "<sha256>",
  "upstreams": {
    "mocker": {"url_redacted": "<host/path>", "version": "<version-or-null>"},
    "llm_api_hub": {"url_redacted": "<host/path>", "version": "<version-or-null>"},
    "mcp": {"url_redacted": "<host/path>", "transport": "jsonrpc-post", "version": "<version-or-null>"}
  },
  "environment": {
    "region": "<region>",
    "os_kernel": "<value>",
    "cpu_limit": "<value>",
    "memory_limit": "<value>",
    "network_topology": "<description>",
    "config_profile": "overhead-baseline|qos-enforcement"
  },
  "limits": {
    "router_rps": 10,
    "router_capacity": 10,
    "backend_rps_per_entry": 100,
    "backend_capacity_per_entry": 100,
    "gateway_timeout_seconds": 30
  },
  "checks": [
    {"id": "CFG-01", "state": "PASS", "evidence": "runtime/check.log"},
    {"id": "CT-02", "state": "FAIL", "evidence": "requests/verifier.txt"}
  ],
  "artifact": {
    "name": "<artifact-name>",
    "url": "<artifact-url>",
    "sha256": "<artifact-zip-sha256>",
    "expires_at_utc": "<timestamp>"
  },
  "notes": []
}
```

### 8.3 Per-request JSONL event

Record one sanitized object per request. Keep the existing harness fields and extend the capture adapter with the additional fields where available:

```json
{
  "campaign_id": "krakend-YYYYMMDD-<short-id>",
  "run_id": "<block-id>",
  "timestamp_utc": "YYYY-MM-DDTHH:MM:SSZ",
  "request_id": "<uuid>",
  "target": "mocker|llm_api_hub|mcp",
  "mode": "direct|proxy",
  "route_id": "RTE-01",
  "method": "POST",
  "path": "/poc/mocker",
  "request_body_sha256": "<sha256>",
  "request_bytes": 128,
  "auth_case": "valid|invalid|missing",
  "client_key_fingerprint": "<non-reversible-test-id>",
  "status": 200,
  "latency_ms": 12.34,
  "body_sha256": "<sha256>",
  "response_bytes": 128,
  "content_type": "application/json",
  "error_origin": null,
  "error_class": null,
  "gateway_image_digest": "<digest>",
  "config_sha256": "<sha256>",
  "upstream_request_id": "<correlated-id-or-null>",
  "trace_id": "<trace-id-or-null>",
  "span_id": "<span-id-or-null>"
}
```

### 8.4 Aggregate CSV fields

At minimum include: campaign_id, run_id, target, route_id, mode, config_profile, requests, warmup_requests, concurrency, success_count, error_count, success_rate, p50_ms, p95_ms, p99_ms, mean_ms, min_ms, max_ms, status_counts_json, body_fidelity_rate, status_fidelity_rate, content_type_fidelity_rate, auth_accept_rate, auth_reject_rate, auth_header_forward_rate, rate_limit_triggered, rate_limit_reject_count, rate_limit_false_positive_count, gateway_cpu_pct, gateway_memory_bytes, upstream_cpu_pct, upstream_memory_bytes, gateway_log_coverage, trace_coverage, metric_coverage, request_id_echo_rate, telemetry_completeness, notes.

The checked-in `measurement-schema.json` remains the base schema. Keep additional fields versioned and validate each campaign's schema version.

### 8.5 Evidence integrity

- Hash every config, harness, raw JSONL, aggregate CSV, log bundle, and final archive.
- Record the exact image digest rather than relying only on the mutable tag.
- Record workflow run ID, attempt, URL, artifact ID/name, and retention expiry.
- Redact credentials and sensitive payloads before artifact upload.
- Preserve original failed evidence; add a new campaign ID for every rerun.
- Link every validation-register row to one or more immutable evidence files.

---

## 9. Fix-list template

Create one issue or `FIX-NNN.md` per independently actionable defect.

```markdown
# FIX-NNN — <short failure statement>

- Campaign ID:
- Check ID:
- Severity: S0-blocker | S1-critical | S2-major | S3-minor
- State: OPEN | TRIAGED | FIXED | RETESTED | CLOSED
- Owner:
- First observed UTC:
- Affected target/route:
- POC head SHA:
- Gateway image digest:
- Config SHA-256:
- Evidence references:

## Expected
<Contract or budget with exact threshold>

## Observed
<Actual status, latency, hash, rate, trace, or resource result>

## Reproduction
<Exact safe command, payload fixture ID, concurrency, pacing, auth case, and environment>

## Impact
<Correctness, security, performance, resilience, or observability consequence>

## Diagnosis
<Confirmed root cause with evidence; use HYPOTHESIS for unconfirmed causes>

## Remediation
<Smallest safe change, owner, and target SHA>

## Retest plan
<Exact check IDs, sample size, acceptance thresholds, and evidence destination>

## Retest result
<PASS/FAIL/INCONCLUSIVE, rerun campaign ID, evidence links>

## Closure
<Reviewer, closure UTC, and residual risk>
```

### Initial seeded fix

**FIX-001 — mocker direct/proxy body fidelity mismatch**

- Severity: S1-critical for the fidelity gate.
- First observed: workflow run `47507567421`.
- Check: CT-02 / CT-06.
- Evidence: verifier reports direct hash `e9f3c20456327ccbf8c8905f7e5f6e07bddce967631d43b993c0aeff88061328` and proxy hash `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a`.
- Confirmed statement: the direct and proxied mocker response bodies differ; the proxied response hashes to `{}`.
- Diagnosis: OPEN. Reproduce with request-body capture at the mocker upstream and inspect KrakenD ingress/backend body handling.
- Closure: verifier passes all three targets across five alternating blocks, with body hash parity for deterministic mocker and fixture cohorts.

---

## 10. Execution schedule and stop conditions

| Batch | Scope | Exit condition |
|---|---|---|
| B0 | Admission, contracts, environment, credentials | Owner approval and complete environment record |
| B1 | Config, image, startup, route smoke | CFG-01 and RT-01 PASS |
| B2 | Deterministic fidelity regression | CT-02/CT-06 PASS; FIX-001 closed |
| B3 | Live target contracts | CT-01–09 PASS or documented transport-specific INCONCLUSIVE |
| B4 | Latency/error baseline | LAT-01–03 and ERR-01 PASS for supported cells |
| B5 | Auth and rate limits | AUTH-01 and RL-01/RL-02 PASS |
| B6 | Resilience, resources, telemetry | RES and OBS gates PASS |
| B7 | Evidence audit and decision | DEC-01 signed |

Pause the campaign when upstream health degrades outside the agreed baseline, unexpected production traffic is affected, error rate exceeds the abort threshold, credential exposure occurs, request budget is exhausted, or the operator/approver withdraws authorization.

For a failed check, preserve evidence, create a fix item, and rerun only the affected bounded cohort after remediation. Keep the original result in the campaign history.

---

## 11. Thinking — auditable decision record

This section records the engineering rationale and trade-offs supporting the execution plan. It is a concise decision record, rather than private internal reasoning.

### Convergence

- Keep KrakenD as the gateway layer and the existing model-router as the model/provider authority.
- Validate direct and proxied requests as paired cohorts against the same upstream build, credentials, identity, and payload.
- Separate configuration validity, runtime startup, route fidelity, performance, QoS, security, resilience, and telemetry into independent evidence gates.
- Treat the deterministic CI fixture as a runtime integration smoke test; use live staging upstreams for service contracts and security behavior.
- Preserve raw request events, aggregate metrics, immutable hashes, and explicit check IDs so each decision can be independently reproduced.

### Alternatives considered

| Option | Decision | Rationale |
|---|---|---|
| Treat successful config lint/startup as overall validation | REJECT | Runtime startup proves configuration and process viability; it does not prove service contracts or operational budgets |
| Use only deterministic fixtures | REJECT | Fixtures establish repeatability; live upstreams establish real auth, transport, model-routing, and service compatibility |
| Compare stochastic LLM bodies by exact hash | REJECT | Use schema, model/provider identity, and a semantic rubric for dynamic responses |
| Run performance tests with production QoS limits enabled | REJECT FOR BASELINE | Token buckets cap the load curve; use a separate QoS enforcement profile |
| Treat HTTP 500 as a CE circuit-breaker trigger | REJECT | Current no-op encoding passes ordinary HTTP 500 responses through; connectivity and timeout faults exercise the standard CE breaker |
| Trust caller-provided X-Client-ID as production identity | REJECT | Caller-controlled identity permits limiter-key spoofing; use an authenticated, trusted identity source |
| Combine all targets into one average | REJECT | Per-target gates preserve MCP transport and LLM routing regressions from being averaged away |

### Convergence and divergence notes

- **Convergence:** the existing POC architecture, measurement harness, schema, and runbook provide the starting contract. This packet adds live-service gates, security/QoS evidence requirements, a fix workflow, and an explicit decision register.
- **Divergence:** the current CI verifier expects exact body-hash equality for all three fixtures. The live LLM contract uses schema/model/provider/semantic validation; the live MCP contract uses JSON-RPC envelope validation and a separate streaming campaign where applicable.
- **Divergence:** the current CI smoke sends 50 measured requests per path/target/block at concurrency 1. The formal benchmark plan uses larger target-specific cohorts and concurrency matrices. Smoke evidence remains separate from performance acceptance.
- **Divergence:** the current harness records whether a token was configured and whether a response echoed a request ID. Upstream auth logs and gateway telemetry remain authoritative for actual token acceptance, header forwarding, and end-to-end trace coverage.
- **Open issue:** run 47507567421 passed the pinned runtime check and gateway startup, then failed deterministic mocker body fidelity. FIX-001 is the first remediation gate.

### Decision

Execute B0–B2 first. Promote to live contract, load, auth, QoS, resilience, and telemetry phases after the deterministic body-fidelity defect is resolved and the service owners confirm the endpoint contracts. Final acceptance requires the complete register, immutable evidence bundle, and named owner sign-off.

---

## 12. Source references

- POC PR: https://github.com/timerloggedout-spec/termux-monorepo/pull/6022
- POC runtime workflow: https://github.com/timerloggedout-spec/termux-monorepo/blob/chatgpt/krakend-ce-poc/.github/workflows/krakend-ce-poc.yml
- POC configuration: https://github.com/timerloggedout-spec/termux-monorepo/blob/chatgpt/krakend-ce-poc/experiments/krakend-ce-poc/krakend.json
- POC benchmark plan: https://github.com/timerloggedout-spec/termux-monorepo/blob/chatgpt/krakend-ce-poc/experiments/krakend-ce-poc/benchmark-plan.md
- POC runtime runbook: https://github.com/timerloggedout-spec/termux-monorepo/blob/chatgpt/krakend-ce-poc/experiments/krakend-ce-poc/runtime-runbook.md
- POC measurement schema: https://github.com/timerloggedout-spec/termux-monorepo/blob/chatgpt/krakend-ce-poc/experiments/krakend-ce-poc/measurement-schema.json
- Observed runtime run: https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47507567421
- KrakenD CE schema: https://www.krakend.io/schema/v3.0/krakend.json
