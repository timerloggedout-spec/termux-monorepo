# KrakenD CE 3.0.6 configuration validation

## Result

- **Schema review:** PASS for the CE 3.0 schema field and placement rules.
- **Pinned runtime check:** `krakend.json` PASS in workflow run `47507567421` (`Syntax OK!`, three endpoints, no route collisions).
- **QoS profile runtime check:** CI validation added for `krakend-qos.json`; result pending the post-fix workflow run.
- **Measurement:** run `47507567421` completed all five smoke blocks but its fidelity verifier failed because the fixture treated a chunked backend request as an empty body. The fixture parser now decodes chunked transfer encoding; the follow-up workflow is the acceptance gate.

## Schema checks

Both profiles use `"version": 4` and the official KrakenD v3.0 schema line.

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

1. The backend rate-limit counter is scoped to each backend entry. Each backend in `krakend-qos.json` has its own `max_rate: 100` and `capacity: 100`; this is not a shared 100 RPS budget across all three backends.
2. KrakenD documents `no-op` as a transparent proxy pipe that bypasses backend proxy-pipe features, including backend rate limiting and circuit breaking. Router-pipe features such as endpoint/client rate limiting remain available. The original combination of `no-op` and backend QoS components was therefore split into two explicit profiles.
3. `krakend.json` uses `no-op` for opaque payload fidelity and retains router rate limiting only. `krakend-qos.json` uses JSON encoding and carries backend proxy rate limiting and circuit-breaker settings.
4. The standard CE circuit breaker does not count an ordinary upstream HTTP 500 response as a breaker error. Validate connectivity refusal and timeout separately from HTTP 500 pass-through.
5. The router `client_max_rate: 10` and `client_capacity: 10` form a token bucket per client and endpoint. The sample uses caller-provided `X-Client-ID` for lab isolation; production identity should come from a trusted, validated identity source.
6. Both profiles forward `Authorization`; neither enables JWT validation. Authentication acceptance/rejection remains an upstream behavior in this POC.

## Runtime validation procedure

Run from this directory on a Docker host:

```bash
for config in krakend.json krakend-qos.json; do
  docker run --rm \
    -v "$PWD:/etc/krakend:ro" \
    krakend:3.0.6 check --lint -t -d -c "/etc/krakend/$config"
done
```

The flags request online official-schema lint (`--lint`), Gin route-collision testing (`-t`), and an interpreted config summary (`-d`). For offline schema lint, use `--lint-no-network` instead of `--lint`. The GitHub Actions workflow runs both checks in a GitHub-hosted Docker runner, then starts the transparent profile and executes the deterministic integration measurement protocol. See [runtime-runbook.md](runtime-runbook.md).
