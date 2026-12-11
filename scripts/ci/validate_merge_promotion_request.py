#!/usr/bin/env python3
"""Validate a repository_dispatch merge-promotion request envelope."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

EXPECTED_ACTION = "merge_promotion_request"
EXPECTED_SHA = re.compile(r"[0-9a-fA-F]{40}\Z")
ALLOWED_MERGE_METHODS = {"merge", "squash", "rebase"}


class RequestValidationError(ValueError):
    """Represent a malformed or unsupported promotion request."""


def validate_event(event: Any) -> dict[str, str]:
    if type(event) is not dict or event.get("action") != EXPECTED_ACTION:
        raise RequestValidationError("Request event action does not match the promotion event type")
    payload = event.get("client_payload")
    if type(payload) is not dict:
        raise RequestValidationError("Request client_payload must be an object")

    pr_number = payload.get("pr_number")
    if type(pr_number) is not int or pr_number < 1:
        raise RequestValidationError("PR number must be a positive JSON integer")
    expected_head_sha = payload.get("expected_head_sha")
    if type(expected_head_sha) is not str or not EXPECTED_SHA.fullmatch(expected_head_sha):
        raise RequestValidationError("Expected head SHA must contain exactly 40 hexadecimal characters")
    merge_method = payload.get("merge_method")
    if type(merge_method) is not str or merge_method not in ALLOWED_MERGE_METHODS:
        raise RequestValidationError("Merge method must match the repository allowlist")
    return {
        "pr_number": str(pr_number),
        "expected_head_sha": expected_head_sha.lower(),
        "merge_method": merge_method,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True)
    parser.add_argument("--github-output", required=True)
    args = parser.parse_args()
    try:
        with Path(args.event).open(encoding="utf-8") as stream:
            event = json.load(stream)
        values = validate_event(event)
        with Path(args.github_output).open("a", encoding="utf-8") as stream:
            for key, value in values.items():
                stream.write(f"{key}={value}\n")
    except (OSError, json.JSONDecodeError, RequestValidationError) as exc:
        print(f"Promotion request validation blocked: {exc}", file=sys.stderr)
        return 1
    print("Promotion request payload validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
