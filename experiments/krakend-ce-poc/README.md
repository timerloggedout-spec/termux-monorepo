# KrakenD CE 3.0.6 POC

## Scope and architecture

Compare direct and KrakenD-proxied calls to:
1. local mocker
2. \`llm_api_hub\`
3. existing MCP endpoint

KrakenD is a gateway experiment only. The existing model-router remains authoritative for model selection, provider selection, fallback, policy, and routing. KrakenD forwards requests to the already-selected upstream. Bifrost is a separate candidate and is excluded from this POC's implementation and results.

## Pinned runtime

Use the official image \`krakend:3.0.6\`. The config uses KrakenD v3's configuration \`version: 4\`. CE 3.0 removes plugin support; this POC uses native endpoint/backend features only.

## Configure upstreams

Edit \`krakend.json\` host and \`url_pattern\` values to match the local deployment:
- mocker: \`http://host.docker.internal:9001/\`
- llm_api_hub: \`http://host.docker.internal:8000/v1/chat/completions\`
- MCP: \`http://host.docker.internal:3000/mcp\`

On Linux, \`host.docker.internal\` may require \`--add-host=host.docker.internal:host-gateway\`. In Kubernetes or Compose, use service DNS names.

The sample exposes POST routes:
- \`POST /poc/mocker\`
- \`POST /poc/llm_api_hub\`
- \`POST /poc/mcp\`

The sample MCP route assumes a JSON-RPC POST transport at \`/mcp\`. For SSE or Streamable HTTP variations, align method, path, and headers with the actual MCP endpoint before measuring.

## Run

\`\`\`bash
docker run --rm --name krakend-poc \\
  --add-host=host.docker.internal:host-gateway \\
  -p 8080:8080 \\
  -v "$PWD/krakend.json:/etc/krakend/krakend.json:ro" \\
  krakend:3.0.6

# Validate configuration in a second terminal
docker run --rm --add-host=host.docker.internal:host-gateway \\
  -v "$PWD/krakend.json:/etc/krakend/krakend.json:ro" \\
  krakend:3.0.6 check --config /etc/krakend/krakend.json

# Compare direct and proxied requests
export POC_AUTH_TOKEN='short-lived-test-token'
python3 harness.py --target all --mode both --requests 50 --concurrency 1 --container krakend-poc
\`\`\`

Set \`MOCKER_DIRECT_URL\`, \`LLM_API_HUB_DIRECT_URL\`, and \`MCP_DIRECT_URL\` to override direct URLs. Set \`KRAKEND_BASE_URL\` to override the gateway URL. The harness records response hashes and metadata, never response bodies or bearer-token values.

## Test protocol

1. Record image tag and immutable image digest, OS/kernel, CPU/memory limits, network topology, upstream versions, and config SHA-256.
2. Run a warm-up cohort, discard it, then execute at least 5 measured cohorts per target and mode.
3. Use paired identical payloads, headers, auth credentials, and concurrency. Randomize direct/proxy order between cohorts to reduce order bias.
4. Use concurrency tiers 1, 5, 10, 25, 50 (adjust to upstream safe capacity). Avoid cross-target concurrency until isolated baselines are complete.
5. Run separate valid-token, invalid-token, and missing-token cohorts. The sample forwards Authorization; upstream remains the authentication authority. Add KrakenD JWT validation only if gateway-level auth is an explicit requirement and the issuer/JWKS contract is known.
6. Probe client rate limiting with a stable \`X-Client-ID\` and a burst above the configured 10 requests/second. The sample router limiter is per client; backend proxy limiter caps aggregate traffic at 100 requests/second. KrakenD's in-memory counters are per instance.
7. Run fault cohorts: upstream 500, connection refusal, delayed response, malformed response, and recovery. Record breaker effects separately from raw upstream errors.
8. Correlate event JSONL, gateway logs, upstream logs, and OpenTelemetry collector data. Populate telemetry coverage fields from those sources; response trace headers alone do not prove trace export completeness.
9. Compare body hashes only for deterministic endpoints. For stochastic LLM responses, compare schema/semantic invariants and provider/model metadata; exact body equality is not a valid fidelity criterion.
10. Preserve raw event JSONL, aggregate CSV, config, image digest, and run notes as one immutable experiment artifact.

## Metrics and decision rules

- Latency: p50/p95/p99 and mean; report absolute and percentage overhead (\`proxy - direct\`).
- Errors: transport errors and status histogram; separate gateway-generated 429/503 from upstream errors.
- Fidelity: status, content-type, body hash (deterministic targets), selected headers, and MCP JSON-RPC envelope validity.
- Auth: valid/invalid/missing credential outcomes and upstream-observed Authorization propagation. Never place tokens in result files.
- Rate limiting: enforcement accuracy, rejection status, false positives, and recovery after token refill.
- Resources: KrakenD and upstream CPU/memory at matched load; also capture open connections and container restarts externally.
- Telemetry completeness: request correlation, gateway access-log coverage, trace coverage, metric coverage, and required-field completeness.

Suggested acceptance gates (agree before running): zero unexpected auth/fidelity regressions; proxy error-rate increase <= 0.2 percentage points; p95 overhead <= 10 ms or <= 10% (whichever is larger); rate-limit false positives = 0; telemetry completeness >= 95%; and no material upstream resource regression. These are proposed POC thresholds, not observed results.

## CE 3.0.6 constraints / caveats

- CE 3.0 uses config \`version: 4\`.
- CE 3.0 no longer supports Go plugins. Keep the POC native-config only.
- Use OpenTelemetry for traces/metrics; legacy OpenCensus and Influx components were removed in v3.
- This starter config deliberately does not claim gateway-side JWT validation. It passes Authorization through and measures the upstream auth contract.
- The sample's \`X-Client-ID\` rate-limit identity is a test convenience. Production identity should use a validated identity (for example a JWT claim/header established by trusted middleware), not an arbitrary client-controlled header.
- Streaming/SSE and long-lived MCP sessions require a dedicated compatibility test; the sample POST JSON-RPC route is not proof of streaming support.
