#!/usr/bin/env python3
"""Fail-closed exact provider/model/account quota proof gate.

This checker validates evidence only; it performs no provider/network calls.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dispatch_executor import account_quota_proof


def evaluate(provider: str, model: str, account_ref: str,
             proof: dict | None, now: datetime | None = None, *,
             proof_path: str | None = None,
             bundle_path: str | None = None) -> dict:
    """Return a minimal allowed/reason result without exposing proof contents."""
    arm = {
        "provider": provider,
        "model": model,
        "account_or_project_ref": account_ref,
    }
    _, reason = account_quota_proof(
        arm, proof, now if now is not None else datetime.now(timezone.utc),
        proof_path=proof_path, proof_bundle_path=bundle_path)
    return {"allowed": reason is None, "reason": reason}


def load_and_evaluate(provider: str, model: str, account_ref: str,
                      proof_path: str, now: datetime | None = None,
                      bundle_path: str | None = None) -> dict:
    try:
        with Path(proof_path).open("r", encoding="utf-8") as handle:
            proof = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError):
        proof = None
    return evaluate(provider, model, account_ref, proof, now,
                    proof_path=proof_path, bundle_path=bundle_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--account-ref", required=True)
    parser.add_argument("--proof", default="ops/quota/provider-quota-proof.json")
    parser.add_argument("--proof-bundle",
                        help="local Sigstore bundle for the exact proof file")
    parser.add_argument("--now")
    args = parser.parse_args(argv)
    now = (datetime.fromisoformat(args.now.replace("Z", "+00:00"))
           if args.now else datetime.now(timezone.utc))
    result = load_and_evaluate(
        args.provider, args.model, args.account_ref, args.proof, now,
        args.proof_bundle)
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"eligible={'true' if result['allowed'] else 'false'}\n")
            handle.write(f"reason={result['reason'] or 'proof_valid'}\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
