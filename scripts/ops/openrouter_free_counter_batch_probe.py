#!/usr/bin/env python3
"""Retired paid OpenRouter counter batch; executes no provider requests."""
import json
from pathlib import Path


def main():
    result = {
        "schema": "retired-provider-probe/v1",
        "probe": "openrouter-free-counter-batch",
        "status": "held",
        "reason": "paid_inference_probe_retired_under_zero_cash_policy",
        "requested_provider_calls": 10,
        "provider_calls": 0,
        "cash_spend_usd": 0,
    }
    Path("batch-probe-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
