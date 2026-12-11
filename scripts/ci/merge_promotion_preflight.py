#!/usr/bin/env python3
"""Evaluate repository-authoritative promotion contexts for one exact commit."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SHA40 = re.compile(r"[0-9a-fA-F]{40}\Z")
CHECK_RUN_STATUSES = {"queued", "in_progress", "completed"}
CHECK_RUN_CONCLUSIONS = {
    "success", "failure", "neutral", "cancelled", "timed_out",
    "action_required", "stale", "skipped", "startup_failure",
}
BLOCKING_CHECK_CONCLUSIONS = {
    "failure", "timed_out", "action_required", "startup_failure",
}
COMMIT_STATUS_STATES = {"success", "failure", "error", "pending"}


class PreflightError(ValueError):
    """Represent unreadable policy or incomplete exact-head evidence."""


def _read_json(path: str | Path, label: str) -> Any:
    try:
        with Path(path).open(encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise PreflightError(f"{label} could not be read as JSON") from exc


def _context_names(value: Any, label: str, *, required: bool = False) -> list[str]:
    if type(value) is not list:
        raise PreflightError(f"Policy field {label} must be a list")
    if required and not value:
        raise PreflightError(f"Policy field {label} must name at least one context")
    if any(type(item) is not str or not item or item.strip() != item for item in value):
        raise PreflightError(f"Policy field {label} contains an invalid context name")
    if len(set(value)) != len(value):
        raise PreflightError(f"Policy field {label} contains duplicate context names")
    return value


def load_policy(path: str | Path) -> dict[str, list[str]]:
    raw = _read_json(path, "Promotion context policy")
    if type(raw) is not dict or type(raw.get("schema_version")) is not int:
        raise PreflightError("Promotion context policy has an invalid schema version")
    if raw["schema_version"] != 1:
        raise PreflightError("Promotion context policy schema version is unsupported")
    sources = raw.get("policy_sources")
    if (type(sources) is not list or not sources
            or any(type(source) is not str or not source.strip() for source in sources)):
        raise PreflightError("Promotion context policy requires versioned source documents")

    required_checks = _context_names(
        raw.get("required_check_runs"), "required_check_runs", required=True
    )
    required_statuses = _context_names(
        raw.get("required_commit_statuses"), "required_commit_statuses"
    )
    optional_statuses = _context_names(
        raw.get("optional_commit_statuses"), "optional_commit_statuses"
    )
    if set(required_statuses) & set(optional_statuses):
        raise PreflightError("A commit-status context appears as both required and optional")
    return {
        "required_check_runs": required_checks,
        "required_commit_statuses": required_statuses,
        "optional_commit_statuses": optional_statuses,
    }


def _flatten_pages(pages: Any, item_key: str, label: str) -> list[dict[str, Any]]:
    if type(pages) is not list or not pages:
        raise PreflightError(f"{label} pagination returned no readable pages")
    page_totals: list[int] = []
    items: list[dict[str, Any]] = []
    for page_number, page in enumerate(pages, 1):
        if type(page) is not dict:
            raise PreflightError(f"{label} page {page_number} is malformed")
        total = page.get("total_count")
        batch = page.get(item_key)
        if type(total) is not int or total < 0 or type(batch) is not list:
            raise PreflightError(f"{label} page {page_number} is missing pagination metadata")
        if any(type(item) is not dict for item in batch):
            raise PreflightError(f"{label} page {page_number} contains a malformed record")
        page_totals.append(total)
        items.extend(batch)
    if len(set(page_totals)) != 1:
        raise PreflightError(f"{label} pages report conflicting total counts")
    if len(items) != page_totals[0]:
        raise PreflightError(
            f"{label} pagination is incomplete: received {len(items)} of {page_totals[0]} records"
        )
    return items


def _validate_check_runs(
    pages: Any, expected_sha: str, required_contexts: list[str]
) -> list[str]:
    runs = _flatten_pages(pages, "check_runs", "Check-runs API")
    by_name: dict[str, list[dict[str, Any]]] = {}
    for run in runs:
        name = run.get("name")
        head_sha = run.get("head_sha")
        status = run.get("status")
        if type(name) is not str or not name or type(head_sha) is not str:
            raise PreflightError("Check-run record is missing its exact name or head SHA")
        if not SHA40.fullmatch(head_sha) or head_sha.lower() != expected_sha.lower():
            raise PreflightError("Check-run evidence contains a different or malformed head SHA")
        if type(status) is not str or status not in CHECK_RUN_STATUSES:
            raise PreflightError(f"Check-run {name!r} has an unknown status")
        conclusion = run.get("conclusion")
        if status == "completed":
            if type(conclusion) is not str or conclusion not in CHECK_RUN_CONCLUSIONS:
                raise PreflightError(f"Completed check-run {name!r} has an unknown conclusion")
            if conclusion in BLOCKING_CHECK_CONCLUSIONS:
                raise PreflightError(f"Exact-head check-run {name!r} concluded {conclusion}")
        elif conclusion is not None:
            raise PreflightError(f"Incomplete check-run {name!r} has a conclusion")
        by_name.setdefault(name, []).append(run)

    for context in required_contexts:
        matches = by_name.get(context, [])
        if len(matches) != 1:
            raise PreflightError(
                f"Required check-run {context!r} has {len(matches)} exact-name records; expected one"
            )
        run = matches[0]
        if run["status"] != "completed" or run["conclusion"] != "success":
            raise PreflightError(
                f"Required check-run {context!r} is not completed successfully"
            )
    return required_contexts


def _validate_commit_statuses(
    pages: Any,
    expected_sha: str,
    required_contexts: list[str],
    optional_contexts: list[str],
) -> tuple[list[str], list[str]]:
    statuses = _flatten_pages(pages, "statuses", "Commit-status API")
    by_context: dict[str, dict[str, Any]] = {}
    for status in statuses:
        context = status.get("context")
        state = status.get("state")
        if type(context) is not str or not context or type(state) is not str:
            raise PreflightError("Commit-status record is missing its context or state")
        if state not in COMMIT_STATUS_STATES:
            raise PreflightError(f"Commit-status context {context!r} has an unknown state")
        sha = status.get("sha")
        if sha is not None and (
            type(sha) is not str or not SHA40.fullmatch(sha) or sha.lower() != expected_sha.lower()
        ):
            raise PreflightError("Commit-status evidence contains a different or malformed head SHA")
        if context in by_context:
            raise PreflightError(f"Commit-status context {context!r} is ambiguous")
        by_context[context] = status

    for context in required_contexts:
        status = by_context.get(context)
        if status is None:
            raise PreflightError(f"Required commit-status context {context!r} is missing")
        if status["state"] != "success":
            raise PreflightError(
                f"Required commit-status context {context!r} is {status['state']}, not success"
            )

    optional_observed = sorted(set(optional_contexts) & set(by_context))
    required_set = set(required_contexts)
    optional_set = set(optional_contexts)
    for context, status in by_context.items():
        if context in required_set or context in optional_set:
            continue
        if status["state"] != "success":
            raise PreflightError(
                f"Unclassified commit-status context {context!r} is {status['state']}"
            )
    return required_contexts, optional_observed


def evaluate_preflight(
    expected_sha: str,
    policy: dict[str, list[str]],
    check_run_pages: Any,
    commit_status_pages: Any,
) -> dict[str, list[str]]:
    if type(expected_sha) is not str or not SHA40.fullmatch(expected_sha):
        raise PreflightError("Expected head SHA must contain exactly 40 hexadecimal characters")
    _validate_check_runs(check_run_pages, expected_sha, policy["required_check_runs"])
    required_statuses, optional_observed = _validate_commit_statuses(
        commit_status_pages,
        expected_sha,
        policy["required_commit_statuses"],
        policy["optional_commit_statuses"],
    )
    return {
        "required_check_runs": policy["required_check_runs"],
        "required_commit_statuses": required_statuses,
        "optional_commit_statuses_observed": optional_observed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head-sha", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--check-run-pages", required=True)
    parser.add_argument("--commit-status-pages", required=True)
    args = parser.parse_args()
    try:
        policy = load_policy(args.manifest)
        summary = evaluate_preflight(
            args.expected_head_sha,
            policy,
            _read_json(args.check_run_pages, "Check-runs response"),
            _read_json(args.commit_status_pages, "Commit-status response"),
        )
    except PreflightError as exc:
        print(f"Exact-head preflight blocked: {exc}", file=sys.stderr)
        return 1
    print(f"Exact-head check-runs passed: {', '.join(summary['required_check_runs'])}")
    if summary["required_commit_statuses"]:
        print("Required commit statuses passed: " + ", ".join(summary["required_commit_statuses"]))
    else:
        print("Required commit statuses: none declared by the versioned policy manifest")
    if summary["optional_commit_statuses_observed"]:
        print(
            "Explicitly optional commit statuses observed: "
            + ", ".join(summary["optional_commit_statuses_observed"])
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
