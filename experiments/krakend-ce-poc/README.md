# KrakenD CE 3.0.6 POC

## Scope

Compare direct and KrakenD-proxied calls to the local mocker, `llm_api_hub`, and existing MCP endpoint. The existing model-router remains authoritative for model/provider selection, fallback, policy, and routing. KrakenD is evaluated as a gateway layer only. Bifrost remains a separate evaluation candidate.

## Pinned runtime and config

Use image `krakend:3.0.6`. KrakenD CE 3.x requires config syntax `"version": 4`. The profiles reference the official v3.0 JSON schema. CE 3.0 removes Go plugin support; this POC uses native components.

- `krakend.json`: transparent `no-op` pass-through profile with endpoint/client router rate limiting.
- `krakend-qos.json`: JSON-encoded proxy profile with backend proxy rate limiting and circuit breakers enabled.

KrakenD documents that `no-op` bypasses backend proxy-pipe features while retaining router-pipe features. Use the JSON profile for backend QoS experiments and the `no-op` profile for opaque payload fidelity.

Upstreams in `krakend.json` are placeholders:
- mocker: `http://host.docker.internal:9001/`
- llm_api_hub: `http://host.docker.internal:8000/v1/chat/completions`
- MCP: `http://host.docker.internal:3000/mcp`

On Linux, `host.docker.internal` may require `--add-host=host.docker.internal:host-gateway`. In Compose/Kubernetes, use service DNS.

The sample MCP route assumes JSON-RPC POST at `/mcp`. Confirm the actual MCP transport/path and headers before interpreting results; SSE/Streamable HTTP requires a separate compatibility test.

## Run

```bash
docker run --detach --name krakend-poc \
  --add-host=host.docker.internal:host-gateway \
  -p 8080:8080 \
  -v "$PWD/krakend.json:/etc/krakend/krakend.json:ro" \
  krakend:3.0.6 run --config /etc/krakend/krakend.json

# Validate with the pinned CE runtime
for config in krakend.json krakend-qos.json; do
  docker run --rm --add-host=host.docker.internal:host-gateway \
    -v "$PWD:/etc/krakend:ro" \
    krakend:3.0.6 check --lint -t -d -c "/etc/krakend/$config"
done

export POC_AUTH_TOKEN='short-lived-test-token'
python3 harness.py --target all --mode both --order direct-first \
  --requests 50 --warmup-requests 10 --concurrency 1 \
  --min-interval-ms 125 --container krakend-poc
```

Set `MOCKER_DIRECT_URL`, `LLM_API_HUB_DIRECT_URL`, and `MCP_DIRECT_URL` to override direct URLs. Set `KRAKEND_BASE_URL` to override the gateway URL. The harness records response hashes and metadata, never response bodies or bearer-token values. Use the `--order` option to alternate which path runs first across measurement blocks. Use `--client-ids id-01,id-02,...` to rotate client identities for backend limiter tests.

## Benchmark plan

See [benchmark-plan.md](benchmark-plan.md) for ordered comparisons, sample sizes, test controls, and metric-specific gates.

## Config validation findings

See [krakend-validation.md](krakend-validation.md) for the official schema review, verified configuration fields, CE runtime-validation status, and behavior caveats.

## Runtime validation and CI

See [runtime-runbook.md](runtime-runbook.md) for the exact CE 3.0.6 container check, container startup commands, and GitHub Actions protocol. The workflow runs the pinned image on `ubuntu-latest`, exercises deterministic upstream fixtures, and archives five direct/proxy measurement blocks.

## Operational caveats

- Router rate limits apply per endpoint/client. The sample identifies clients by `X-Client-ID`; this is a lab convenience. Production identity should come from a trusted, validated identity source.
- Backend proxy rate-limit counters are per backend entry; the configured 100 requests/second applies independently to each backend entry in `krakend-qos.json`.
- The transparent `no-op` profile bypasses backend proxy-pipe rate limiting and circuit breakers. The JSON-encoded QoS profile enables those components. Standard CE circuit breakers evaluate connectivity/network, timeout, security, and component failures; ordinary HTTP 500 responses require a separate pass-through test and do not by themselves count as breaker errors.
- The config forwards Authorization and does not validate JWTs at the gateway. The upstream remains the authentication authority.
- OpenTelemetry exporter configuration is intentionally left to the deployment environment. Validate actual gateway logs, traces, and metrics; a response trace header alone does not prove export completeness.
- Resource sampling in the original harness is a single Docker stats snapshot at the end of each cohort. Capture time-series gateway and upstream resource metrics externally for benchmark decisions.
- For deterministic mocker/MCP responses, compare body hashes. For stochastic LLM responses, compare JSON/schema validity, selected model/provider metadata, and a defined semantic rubric rather than exact body equality.
