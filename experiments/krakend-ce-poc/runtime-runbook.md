# KrakenD CE 3.0.6 runtime and container runbook

## Pinned command

Run from `experiments/krakend-ce-poc/`:

```bash
docker run --rm \
  -v "$PWD:/etc/krakend:ro" \
  krakend:3.0.6 check --lint -t -d -c /etc/krakend/krakend.json
```

Flag contract:

- `check`: parse and validate the selected config.
- `--lint`: validate against KrakenD's official online v3.0 JSON schema.
- `-t`: exercise endpoint patterns against a real Gin router, catching route collisions.
- `-d`: print the interpreted configuration summary.
- `-c`: select the mounted config path.

The command exits non-zero on validation failure. CI captures stdout/stderr as an artifact. For an offline schema check, replace `--lint` with `--lint-no-network`; the primary CI gate uses online schema lint.

## Local container execution

```bash
docker pull krakend:3.0.6
docker image inspect krakend:3.0.6 --format='{{index .RepoDigests 0}}'

# Optional deterministic fixtures; real upstreams may be used instead.
python3 mock_upstreams.py > /tmp/krakend-mock-upstreams.log 2>&1 &
MOCK_PID=$!

docker run --detach --name krakend-poc \
  --add-host=host.docker.internal:host-gateway \
  --publish 8080:8080 \
  --volume "$PWD/krakend.json:/etc/krakend/krakend.json:ro" \
  krakend:3.0.6 run --config /etc/krakend/krakend.json

curl --fail http://127.0.0.1:8080/__health

python3 harness.py \
  --target all --mode both --order direct-first \
  --requests 50 --warmup-requests 10 --concurrency 1 \
  --min-interval-ms 125 \
  --container krakend-poc --out results/block-1

python3 harness.py \
  --target all --mode both --order proxy-first \
  --requests 50 --warmup-requests 10 --concurrency 1 \
  --min-interval-ms 125 \
  --container krakend-poc --out results/block-2

python3 verify_results.py results
docker logs krakend-poc
docker rm --force krakend-poc
kill "$MOCK_PID" 2>/dev/null || true
```

The fixture binds host ports 9001 (mocker), 8000 (LLM hub), and 3000 (MCP). Docker's `host-gateway` mapping makes these host services reachable as `host.docker.internal` from the gateway container. For real services, set `MOCKER_DIRECT_URL`, `LLM_API_HUB_DIRECT_URL`, and `MCP_DIRECT_URL` for the host-side harness, and align the three backend hosts in `krakend.json` with the gateway container's network.

## GitHub Actions protocol

Workflow: `.github/workflows/krakend-ce-poc.yml`

The workflow runs on `ubuntu-latest` for relevant pull-request changes and manual dispatch. Docker is provided by the GitHub-hosted runner; the protocol has zero local Docker dependency.

1. Pull `krakend:3.0.6`.
2. Run the pinned `check --lint -t -d` validation.
3. Start deterministic upstream fixtures on the runner host.
4. Start KrakenD with `host.docker.internal:host-gateway`.
5. Execute five blocks across all three targets. Blocks 1/3 are direct-first, 2/4 proxy-first, and block 5 randomizes order. Each path/target receives 10 discarded warm-up requests followed by 50 measured requests at concurrency 1, paced at 125 ms start-to-start (8 RPS) to stay below the configured 10 RPS router bucket.
6. Verify each direct/proxy pair for 2xx status, exact response-body hash, content type, and echoed request ID.
7. Upload raw JSONL, summary CSV, runtime/config hashes, container logs, and check output as a 30-day workflow artifact.

CI smoke volume: 5 blocks × 3 targets × 2 paths × 50 measured requests = 1,500 measured requests, plus 300 discarded warm-up requests. This integration smoke protocol complements the full concurrency matrix and acceptance thresholds in `benchmark-plan.md`.

## Interpretation boundary

The CI fixtures validate KrakenD runtime startup, host-to-container routing, path forwarding, header propagation, deterministic payload fidelity, and harness execution. They do not validate production upstream behavior, real authentication, model selection, streaming MCP transports, rate-limit load behavior, telemetry export completeness, or production performance.

Record the workflow run URL, artifact name, image digest, config SHA-256, and workflow commit SHA with each experiment receipt.
