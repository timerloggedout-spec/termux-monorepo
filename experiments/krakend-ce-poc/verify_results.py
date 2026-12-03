#!/usr/bin/env python3
"""Fail CI on missing cohorts, non-2xx responses, or direct/proxy fidelity drift."""
from __future__ import annotations
import json
import sys
from collections import defaultdict
from pathlib import Path

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
    files = sorted(root.rglob("*.jsonl"))
    if not files:
        raise SystemExit(f"FAIL: no JSONL measurement files under {root}")
    cohorts = defaultdict(list)
    for path in files:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    row = json.loads(line)
                    cohorts[(row["run_id"], row["target"], row["mode"])].append(row)
    pairs = defaultdict(dict)
    for (run_id, target, mode), rows in cohorts.items():
        pairs[(run_id, target)][mode] = rows
        for row in rows:
            if not 200 <= row["status"] < 300 or row["error_class"]:
                raise SystemExit(
                    f"FAIL: {target}/{mode} request {row['request_index']} "
                    f"status={row['status']} error={row['error_class']}"
                )
            if not row["request_id_echo"]:
                raise SystemExit(f"FAIL: {target}/{mode} missing X-Request-ID echo")
    checked = 0
    for (run_id, target), modes in pairs.items():
        if set(modes) != {"direct", "proxy"}:
            raise SystemExit(f"FAIL: incomplete direct/proxy pair for {target} run={run_id}")
        direct = {r["request_index"]: r for r in modes["direct"]}
        proxy = {r["request_index"]: r for r in modes["proxy"]}
        if set(direct) != set(proxy):
            raise SystemExit(f"FAIL: request-index mismatch for {target} run={run_id}")
        if len(direct) != 50 or len(proxy) != 50:
            raise SystemExit(f"FAIL: expected 50 measured requests/path for {target} run={run_id}")
        for index in direct:
            left, right = direct[index], proxy[index]
            for field in ("status", "body_sha256", "content_type"):
                if left[field] != right[field]:
                    raise SystemExit(
                        f"FAIL: {target} request {index} {field}: "
                        f"direct={left[field]!r} proxy={right[field]!r}"
                    )
            checked += 1
    expected_targets = {"mocker", "llm_api_hub", "mcp"}
    observed_targets = {target for _, target, _ in cohorts}
    if observed_targets != expected_targets:
        raise SystemExit(f"FAIL: targets={sorted(observed_targets)} expected={sorted(expected_targets)}")
    print(f"PASS: {len(pairs)} target/block pairs; {checked} direct/proxy request pairs")
    print("PASS: 2xx status, response hash, content type, and X-Request-ID echo")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
