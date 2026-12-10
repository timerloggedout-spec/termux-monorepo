#!/usr/bin/env python3
"""Retired paid OpenRouter value probe; executes no provider requests."""
import json
from pathlib import Path


def main():
    result = {
        "schema": "retired-provider-probe/v1",
        "probe": "openrouter-paid-value-review",
        "status": "held",
        "reason": "paid_inference_probe_retired_under_zero_cash_policy",
        "provider_calls": 0,
        "cash_spend_usd": 0,
    }
    Path("paid-value-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    Path("review-output.md").write_text(
        "# Probe held\n\nThis paid inference probe is retired under the $0 cash-spend rule. "
        "No provider request was made.\n",
        encoding="utf-8",
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
