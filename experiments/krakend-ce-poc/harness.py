#!/usr/bin/env python3
"""
Direct-vs-KrakenD POC harness. Python 3.10+, standard library only.
Writes per-request JSONL and per-cohort CSV. It records hashes and metadata,
never response bodies or bearer-token values.
"""
from __future__ import annotations
import argparse, concurrent.futures, csv, hashlib, json, os, statistics, subprocess
import threading, time, urllib.error, urllib.request, uuid
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter

TARGETS = {
    "mocker": {
        "direct_env": "MOCKER_DIRECT_URL",
        "default_direct": "http://127.0.0.1:9001/",
        "proxy_path": "/poc/mocker",
        "default_body": {"poc": "krakend", "target": "mocker", "echo": "fidelity-check"}
    },
    "llm_api_hub": {
        "direct_env": "LLM_API_HUB_DIRECT_URL",
        "default_direct": "http://127.0.0.1:8000/v1/chat/completions",
        "proxy_path": "/poc/llm_api_hub",
        "default_body": {"model": "router-owned-model-alias", "messages": [{"role":"user","content":"Reply with exactly: POC_OK"}], "temperature": 0}
    },
    "mcp": {
        "direct_env": "MCP_DIRECT_URL",
        "default_direct": "http://127.0.0.1:3000/mcp",
        "proxy_path": "/poc/mcp",
        "default_body": {"jsonrpc":"2.0","id":"poc-1","method":"tools/list","params":{}}
    }
}

def percentile(values, p):
    if not values: return None
    s = sorted(values)
    idx = min(len(s)-1, max(0, int(round((p/100)*(len(s)-1)))))
    return round(s[idx], 3)

def call(url, body, headers, timeout):
    data = json.dumps(body, separators=(",", ":")).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    started = time.perf_counter_ns()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            status, response_headers = resp.status, {k.lower(): v for k, v in resp.headers.items()}
        error_class = ""
    except urllib.error.HTTPError as exc:
        status, response_headers = exc.code, {k.lower(): v for k, v in exc.headers.items()}
        try:
            raw = exc.read()
            error_class = "http_error"
        except Exception as read_exc:
            raw = b""
            error_class = type(read_exc).__name__
    except Exception as exc:
        raw, status, response_headers = b"", 0, {}
        error_class = type(exc).__name__
    elapsed = (time.perf_counter_ns() - started) / 1_000_000
    return {
        "status": status, "latency_ms": round(elapsed, 3),
        "body_sha256": hashlib.sha256(raw).hexdigest(),
        "body_bytes": len(raw),
        "content_type": response_headers.get("content-type", ""),
        "request_id_echo": response_headers.get("x-request-id", ""),
        "server_timing": response_headers.get("server-timing", ""),
        "traceparent_present": bool(response_headers.get("traceparent")),
        "error_class": error_class
    }

def docker_stats(container):
    if not container: return {}
    try:
        raw = subprocess.check_output(
            ["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}}|{{.MemUsage}}", container],
            stderr=subprocess.DEVNULL, text=True, timeout=3
        ).strip()
        cpu, mem = raw.split("|", 1)
        return {"container_cpu": cpu, "container_memory": mem}
    except Exception:
        return {"container_stats": "unavailable"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=[*TARGETS, "all"], default="all")
    ap.add_argument("--mode", choices=["direct", "proxy", "both"], default="both")
    ap.add_argument("--order", choices=["direct-first", "proxy-first"], default="direct-first",
                    help="Order of complete direct/proxy cohorts when --mode=both")
    ap.add_argument("--proxy-base", default=os.getenv("KRAKEND_BASE_URL", "http://127.0.0.1:8080"))
    ap.add_argument("--requests", type=int, default=50)
    ap.add_argument("--warmup-requests", type=int, default=0,
                    help="Requests per target/path discarded before measurement")
    ap.add_argument("--min-interval-ms", type=float, default=0,
                    help="Minimum start-to-start spacing for requests in each cohort")
    ap.add_argument("--concurrency", type=int, default=1)
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--client-id", default="krakend-poc-client")
    ap.add_argument("--client-ids", default="",
                    help="Comma-separated client IDs rotated per request; overrides --client-id")
    ap.add_argument("--token-env", default="POC_AUTH_TOKEN")
    ap.add_argument("--container", default=os.getenv("KRAKEND_CONTAINER", ""))
    ap.add_argument("--out", default="results")
    ap.add_argument("--body-file", help="JSON request body applied to each selected target")
    args = ap.parse_args()
    if args.requests < 1 or args.concurrency < 1 or args.warmup_requests < 0 or args.min_interval_ms < 0:
        ap.error("--requests and --concurrency must be >= 1; warm-up count and interval must be >= 0")

    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + uuid.uuid4().hex[:8]
    jsonl = out / f"krakend-poc-{stamp}.jsonl"
    aggregate = out / f"krakend-poc-{stamp}-summary.csv"
    token = os.getenv(args.token_env, "")
    targets = TARGETS if args.target == "all" else {args.target: TARGETS[args.target]}
    has_body_override = args.body_file is not None
    body_override = json.loads(Path(args.body_file).read_text()) if has_body_override else None
    client_ids = [value.strip() for value in args.client_ids.split(",") if value.strip()] or [args.client_id]
    rows = []

    with jsonl.open("w") as jf:
        for target, spec in targets.items():
            direct_url = os.getenv(spec["direct_env"], spec["default_direct"])
            modes = ["direct", "proxy"] if args.order == "direct-first" else ["proxy", "direct"]
            if args.mode != "both":
                modes = [args.mode]
            for mode in modes:
                url = direct_url if mode == "direct" else args.proxy_base.rstrip("/") + spec["proxy_path"]
                results = []
                interval_seconds = args.min_interval_ms / 1000
                admission_lock = threading.Lock()
                next_start = [0.0]
                def one(i):
                    # One shared admission gate spaces request starts across all workers,
                    # including warm-ups, so concurrency cannot create catch-up bursts.
                    with admission_lock:
                        now = time.monotonic()
                        delay = next_start[0] - now
                        if delay > 0:
                            time.sleep(delay)
                        actual_start = time.monotonic()
                        next_start[0] = actual_start + interval_seconds
                    rid = str(uuid.uuid4())
                    client_id = client_ids[i % len(client_ids)]
                    headers = {
                        "Content-Type": "application/json", "Accept": "application/json",
                        "X-Client-ID": client_id, "X-Request-ID": rid
                    }
                    if token: headers["Authorization"] = "Bearer " + token
                    body = body_override if has_body_override else spec["default_body"]
                    result = call(url, body, headers, args.timeout)
                    return {
                        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "run_id": stamp, "target": target, "mode": mode,
                        "request_index": i, "request_id": rid,
                        "request_body_sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(),
                        "auth_configured": bool(token), "client_id": client_id, **result
                    }
                with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
                    # Warm-up traffic is intentionally discarded from all result files.
                    for _ in pool.map(one, range(-args.warmup_requests, 0)):
                        pass
                    for row in pool.map(one, range(args.requests)):
                        results.append(row); jf.write(json.dumps(row) + "\n")
                lat = [r["latency_ms"] for r in results]
                status_counts = Counter(str(r["status"]) for r in results)
                success = sum(200 <= r["status"] < 300 for r in results)
                rows.append({
                    "run_id": stamp, "target": target, "mode": mode,
                    "client_ids": ",".join(client_ids),
                    "requests": len(results), "warmup_requests": args.warmup_requests,
                    "min_interval_ms": args.min_interval_ms, "concurrency": args.concurrency,
                    "success_count": success, "error_count": len(results)-success,
                    "success_rate": round(success/len(results), 4),
                    "p50_ms": percentile(lat, 50), "p95_ms": percentile(lat, 95),
                    "p99_ms": percentile(lat, 99), "mean_ms": round(statistics.mean(lat), 3),
                    "min_ms": round(min(lat), 3), "max_ms": round(max(lat), 3),
                    "status_counts_json": json.dumps(status_counts, sort_keys=True),
                    "response_hashes_unique": len({r["body_sha256"] for r in results}),
                    "request_id_echo_rate": round(sum(bool(r["request_id_echo"]) for r in results)/len(results), 4),
                    "traceparent_response_rate": round(sum(r["traceparent_present"] for r in results)/len(results), 4),
                    "server_timing_rate": round(sum(bool(r["server_timing"]) for r in results)/len(results), 4),
                    **docker_stats(args.container)
                })

    fields = sorted({k for r in rows for k in r})
    with aggregate.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(f"events: {jsonl}\nsummary: {aggregate}")
    print("Pair direct/proxy JSONL rows on run_id + target + request_index; compare status, body_sha256, and content_type.")
    print("Auth receipt and acceptance require upstream logs; auth_configured means the harness sent a token.")

if __name__ == "__main__":
    main()
