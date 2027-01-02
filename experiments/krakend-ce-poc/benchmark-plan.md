# KrakenD CE 3.0.6 benchmark run plan

## Objective and invariants

Measure the incremental effect of KrakenD between clients and the existing local mocker, `llm_api_hub`, and MCP endpoint. The model-router remains authoritative for model/provider selection, fallback, policy, and routing. Run direct and proxied requests against the same upstream build and data. Treat Bifrost as a separate future evaluation.

Keep request bodies, auth credentials, client identity, network placement, upstream state, and concurrency matched between paths. Preserve raw JSONL, aggregate CSV, config hash, image digest, and environment notes for every block.

## Comparison order

| Stage | Comparison | Execution order | Purpose |
|---|---|---|---|
| 0 | Config and environment | Validate config with pinned CE 3.0.6 `check`; record image digest, CPU/memory limits, kernel, upstream versions, and config SHA-256 | Establish reproducible baseline |
| 1 | Route smoke | Direct then proxy for each target, 50 requests/path at concurrency 1; repeat once with proxy-first order | Confirm routing, request forwarding, response shape, and auth parity |
| 2 | Single-target latency | Mocker, MCP, then LLM hub; run one target at a time | Isolate per-upstream gateway overhead |
| 3 | Load curve | Mocker and MCP at concurrency 1, 5, 10, 25, 50; LLM hub at 1, 5, 10 | Compare latency/error behavior under controlled load |
| 4 | Authentication | For each target: valid token, invalid token, missing token; direct/proxy paired cohorts | Verify equivalent auth outcomes and upstream header propagation |
| 5 | Rate limiting | Router client bucket, then backend proxy bucket, then combined | Verify the configured 10/client RPS and 100/backend RPS token buckets |
| 6 | Fault and recovery | Connection refusal, timeout/delay, upstream HTTP 500, recovery | Separate connectivity breaker behavior from HTTP status pass-through |
| 7 | Resource and telemetry | Repeat representative load while sampling gateway and upstream resources and collecting logs/traces/metrics | Quantify resource cost and observability completeness |

Within each stage, execute five measured blocks. Alternate path order by block: 1 direct-first, 2 proxy-first, 3 direct-first, 4 proxy-first, 5 randomized. Use `--order direct-first` or `--order proxy-first` for the corresponding harness invocation. Run a 100-request warm-up per path before measured traffic and discard warm-up data. Allow the upstream to return to a steady state between blocks.

The CI smoke profile is deliberately smaller: 10 warm-ups plus 50 measured requests per target/path/block at concurrency 1. Its global admission gate spaces request starts at 125 ms (8 RPS), including warm-ups, to remain below the configured 10 RPS per-client router bucket. The full load matrix uses a separately hashed profile with rate limits removed or raised above the tested load; record its exact config hash and pace to the intended offered load. The CI smoke result is a runtime/fidelity gate, not a substitute for the full load matrix.

## Sample sizes

| Workload | Concurrency | Measured requests per block, per path | Blocks | Total per path |
|---|---:|---:|---:|---:|
| Mocker | 1, 5, 10, 25, 50 | 1,000 | 5 | 5,000 per concurrency cell |
| MCP JSON-RPC | 1, 5, 10, 25, 50 | 1,000 | 5 | 5,000 per concurrency cell |
| LLM hub | 1, 5, 10 | 200 | 5 | 1,000 per concurrency cell |
| Smoke | 1 | 50 | 2 orderings | 100 per path/target |
| Auth cases | 1 | 100 | 5 | 500 per auth case/path/target |
| Rate-limit probe | burst and sustained | 120-second observation per limiter scenario | 5 | 10 minutes per scenario |
| Fault/recovery | 1, then 5 | 100 per injected fault | 5 | 500 per fault/path |

The primary load matrix totals 106,000 requests across both paths: 100,000 for mocker+MCP and 6,000 for the LLM hub. Treat LLM p99 as exploratory at this sample size; use p50/p95 and report confidence intervals. For stable p99 gating on LLM, increase to at least 5,000 requests per path/cell.

The 5,000-request deterministic cells provide approximately 50 observations in the upper 1% tail. Report percentile confidence intervals and avoid treating individual requests as fully independent; calculate paired deltas within each block and use a block-aware bootstrap (10,000 resamples) for 95% confidence intervals.

## Load-profile controls

The transparent `krakend.json` profile uses `no-op` encoding. KrakenD's documented `no-op` proxy pipe bypasses backend proxy-pipe features, including backend rate limiting and circuit breaking; router-pipe features such as endpoint/client rate limiting remain available. The separate `krakend-qos.json` profile uses JSON encoding to activate backend proxy-pipe components. Keep the two profiles distinct and hash each config used.

Run three profiles:
- **Transparent fidelity profile (`krakend.json`):** preserve opaque request/response bodies, headers, and statuses; test router/client rate limiting only.
- **Gateway overhead profile:** clone `krakend-qos.json`, raise or remove router and backend rate limits, and disable circuit breakers for the baseline latency/load matrix. Keep topology and other config identical; record the profile hash.
- **QoS enforcement profile (`krakend-qos.json`):** restore the configured router 10 RPS / 10-token client bucket and independent backend 100 RPS / 100-token buckets. Use one stable `X-Client-ID` for router-bucket tests.

For client rate limiting, issue a burst of 15 requests from one client and verify the 10-token initial capacity, then sustain 10 requests/second for 120 seconds and probe recovery/refill. Run a second client concurrently to confirm independent client buckets. For each backend limiter, distribute 120 requests/second across at least 12 distinct `X-Client-ID` values (10 requests/second/client) for 120 seconds. Use the harness `--client-ids` option to rotate identities. This keeps each client below the router limit while exercising the 100 RPS backend bucket. Test each endpoint independently because counters are per backend entry. Keep the combined router-and-backend test as a separate step. Record actual CE status/body behavior rather than assuming a specific rejection status.

## Metric gates

All thresholds below are proposed POC acceptance gates. Apply them to each target and concurrency cell; mark a cell inconclusive when sample count or environment stability is insufficient.

| Metric | Measurement | PASS | FAIL |
|---|---|---|---|
| p50 latency overhead | Paired proxy minus direct p50 | <= max(5 ms, 5% of direct p50) | Above gate in 2+ of 5 blocks |
| p95 latency overhead | Paired proxy minus direct p95 | <= max(10 ms, 10% of direct p95) and 95% CI upper bound within gate | Above gate in 2+ blocks or CI upper bound exceeds gate |
| p99 latency overhead | Mocker/MCP only at n>=5,000/path/cell | <= max(25 ms, 15% of direct p99) | Above gate in 2+ blocks |
| Error-rate delta | Proxy error rate minus direct error rate | <= +0.2 percentage points; proxy absolute error rate <=0.5% in healthy runs | Either limit exceeded |
| Status fidelity | Paired HTTP status comparison | 100% equal outside expected gateway rate-limit responses | Any unexplained mismatch |
| Content-type fidelity | Paired Content-Type comparison | 100% equal | Any unexplained mismatch |
| Body fidelity | Exact SHA-256 for deterministic mocker; normalized JSON-RPC envelope for MCP | 100% after documented normalization | Any unexplained payload mutation |
| LLM response validity | JSON parse, required response fields, selected model/provider metadata | 100% valid; model/provider identity 100% matches direct path; semantic rubric >=98% | Invalid payload, routing mismatch, or rubric below 98% |
| Auth parity | Valid/invalid/missing token result compared with direct; upstream log confirms forwarded header | 100% outcome parity and 100% observed forwarding for credentialed requests | Any auth bypass, unexpected reject, or missing forwarding |
| Router limiter | Client bucket under 10 RPS plus 10-token burst | Correct enforcement; 0 false positives below budget; expected client-limit rejection behavior; recovery follows refill window | Missed over-limit traffic or any below-budget rejection |
| Backend limiter | Per-backend bucket under 100 RPS plus 100-token burst | Each backend independently enforces configured budget; 0 unexplained cross-backend interference | Sustained budget overshoot >5% after token-bucket transient or cross-backend interference |
| Gateway resources | CPU and memory at matched throughput | <=0.25 vCPU and <=256 MiB at 50 RPS, unless environment budget is explicitly reset before run | Either limit exceeded |
| Upstream resource delta | Upstream CPU/memory proxy path vs direct at matched load | <=5% increase | >5% increase in 2+ blocks |
| Gateway log coverage | Correlated request IDs in gateway logs / sent requests | >=99% | <99% |
| Trace coverage | Sampled trace spans correlated to request IDs / sent requests | >=95% with 100% sampling during POC | <95% |
| Metric coverage | Expected gateway and upstream metric series present for each interval | 100% of expected series/intervals | Missing expected series/interval |
| Telemetry completeness | Required log, trace, metric, and correlation fields present | >=95% | <95% |
| Stability | Restarts, panics, stuck connections, recovery | 0 gateway restarts/panics; recovery within 2 minutes after fault removal | Any restart/panic or recovery >2 minutes |

## Analysis and decision

1. Keep per-target results separate; do not average away an MCP transport regression or an LLM routing mismatch.
2. Report absolute values, proxy-minus-direct deltas, percentage deltas, and 95% confidence intervals.
3. Split gateway-generated 429/503 and backend rate-limit effects from upstream-originated errors.
4. The config uses `no-op` encoding. Its standard CE circuit breaker observes connectivity/network, timeout, security, and component failures; ordinary upstream HTTP 500 responses are not breaker errors. Test 500 pass-through as a separate response-fidelity case, and use connection refusal/timeout for breaker-open/recovery verification.
5. Declare **PASS** only when all mandatory gates pass for all three targets at supported concurrency. Declare **CONDITIONAL** when only a named high-load cell exceeds a gate and the supported operating envelope is explicitly narrowed. Declare **FAIL** for any auth bypass, unexplained fidelity regression, model-router authority violation, gateway instability, or telemetry completeness below 95%.
6. Record the final decision with the exact image digest, config hash, harness version, raw-data locations, deviations, and owner sign-off.
