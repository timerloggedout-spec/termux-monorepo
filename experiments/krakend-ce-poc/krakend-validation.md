# KrakenD CE 3.0.6 configuration validation

## Result

<badge>Schema review: PASS</badge> <badge>Runtime check: PENDING</badge>

The checked-in `krakend.json` was parsed as JSON and reviewed against KrakenD's official v3.0 JSON Schema and component schemas. The schema version is the KrakenD v3 schema line; the pinned CE 3.0.6 container's own `check` command remains the definitive runtime validation and must run in an environment with Docker.

## Schema checks

| Area | Checked rule | Result |
|---|---|---|
| Root | Root object requires `version`; CE 3.x syntax constant is `4` | PASS |
| Root | `name`, `port`, `timeout`, `cache_ttl`, `endpoints` are recognized root properties | PASS |
| Endpoint | `endpoint`, `method`, `input_headers`, `input_query_strings`, `output_encoding`, `backend`, `extra_config` use supported endpoint fields | PASS |
| Backend | `host`, `url_pattern`, `method`, `encoding`, `extra_config` use supported backend fields | PASS |
| Router rate limit | `client_max_rate` satisfies the schema's anyOf requirement; `client_capacity`, `every`, `strategy`, and `key` are recognized | PASS |
| Proxy rate limit | Required `max_rate` and `capacity` are present; `every` is explicit | PASS |
| Circuit breaker | Required integer `interval`, `timeout`, `max_errors` are present; optional `name` and boolean `log_status_change` are supported | PASS |
| Component placement | Router limiter is endpoint-scoped; proxy limiter and circuit breaker are backend-scoped | PASS |

Official schema references:
- Root: https://www.krakend.io/schema/v3.0/krakend.json
- Router limiter: https://www.krakend.io/schema/v3.0/qos/ratelimit/router.json
- Proxy limiter: https://www.krakend.io/schema/v3.0/qos/ratelimit/proxy.json
- Circuit breaker: https://www.krakend.io/schema/v3.0/qos/circuit-breaker.json

## Behavioral constraints found during review

1. The backend rate-limit counter is scoped to each backend entry. Each configured backend has its own `max_rate: 100` and `capacity: 100`; this is not a shared 100 RPS budget across all three backends.
2. The standard CE circuit breaker with `no-op` encoding does not evaluate HTTP response status codes. The configured breaker detects connectivity/network, timeout, security, and component errors. An upstream HTTP 500 is passed through and does not, by itself, count toward `max_errors`.
3. The router `client_max_rate: 10` and `client_capacity: 10` are a token bucket per client and endpoint. The sample uses the caller-provided `X-Client-ID` for lab isolation; this is unsuitable as a production identity unless a trusted layer validates or replaces it.
4. The configuration forwards `Authorization`; it does not enable JWT validation. Authentication acceptance/rejection remains an upstream behavior in this POC.

## Runtime validation procedure

Run from this directory on a Docker host:

```bash
docker run --rm \
  -v "$PWD:/etc/krakend:ro" \
  krakend:3.0.6 check --lint -t -d -c /etc/krakend/krakend.json
```

The flags request online official-schema lint (`--lint`), Gin route-collision testing (`-t`), and an interpreted config summary (`-d`). For offline schema lint, use `--lint-no-network` instead of `--lint`. The GitHub Actions workflow runs this exact check in a GitHub-hosted Docker runner, then starts the same pinned image and executes the deterministic integration measurement protocol. See [runtime-runbook.md](runtime-runbook.md). The earlier authoring environment lacked Docker; runtime validation is delegated to the PR workflow and its retained run artifact.
