#!/usr/bin/env python3
"""Offline #5587 preflight gate for one preregistered endpoint attempt.

The gate reads owner-only local evidence files. It reuses provider_invoke's
exact free-account, USD-zero, same-scope H0 quota admission and adds #5587's
pre-registration, endpoint-headroom, and receipt-bound attempt rules. It sends
no network requests, prints sanitized decision metadata, and reserves no quota;
the caller re-runs provider_invoke immediately before its one POST.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import stat
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ops import provider_invoke

PREREG_SCHEMA = "doe-endpoint-preregistration/v1"
RECEIPT_SCHEMA = "doe-endpoint-attempt-receipt/v1"
RESULT_SCHEMA = "doe-endpoint-gate-result/v1"
MAX_EVIDENCE_AGE_SECONDS = 300
SAFE_ATTEMPT_2_FAILURES = frozenset({"provider_capacity", "transport_connect_before_send"})


def _timestamp(value: Any) -> dt.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        result = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if result.tzinfo is None or result.utcoffset() is None:
        return None
    return result.astimezone(dt.timezone.utc)


def _https_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urllib.parse.urlsplit(value)
    except (TypeError, ValueError):
        return False
    return (parsed.scheme == "https" and bool(parsed.hostname)
            and parsed.username is None and parsed.password is None)


def _fresh_source(evidence: Mapping[str, Any], now: dt.datetime) -> bool:
    observed = _timestamp(evidence.get("observed_at"))
    expires = _timestamp(evidence.get("expires_at"))
    if observed is None or expires is None or observed > now or expires <= now:
        return False
    return ((now - observed).total_seconds() <= MAX_EVIDENCE_AGE_SECONDS
            and _https_url(evidence.get("source_url")))


def _nonempty_text(value: Any, *, limit: int = 500) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= limit


def _private_local_file(path: str | None) -> bool:
    """Accept an owner-only regular file outside every Git worktree."""
    if not path:
        return False
    try:
        candidate = Path(path)
        if candidate.is_symlink():
            return False
        resolved = candidate.resolve(strict=True)
        info = resolved.stat(follow_symlinks=False)
    except (OSError, RuntimeError, ValueError):
        return False
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077):
        return False
    for ancestor in (resolved.parent, *resolved.parents):
        if (ancestor / ".git").exists():
            return False
    return True


def preregistration_sha256(document: Mapping[str, Any]) -> str:
    """Return a stable digest that binds a receipt to all preregistration fields."""
    encoded = json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _valid_work_item(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    kind, ref, url = value.get("kind"), value.get("ref"), value.get("url")
    if kind in {"issue", "pull_request"}:
        if not isinstance(ref, str) or not re.fullmatch(r"[1-9][0-9]*", ref):
            return False
        route = "issues" if kind == "issue" else "pull"
        if not _https_url(url):
            return False
        parsed = urllib.parse.urlsplit(url)
        return (parsed.hostname == "github.com"
                and parsed.path == f"/timerloggedout-spec/termux-monorepo/{route}/{ref}")
    if kind == "flywheel":
        return (isinstance(ref, str) and re.fullmatch(r"FLY-[0-9]{3,}", ref) is not None
                and _https_url(url) and urllib.parse.urlsplit(url).hostname == "github.com")
    return False


def _valid_preregistration(document: Any, now: dt.datetime) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(document, dict) or document.get("schema") != PREREG_SCHEMA:
        return None, "preregistration_unverified"
    if document.get("protocol") != "5587" or not _valid_work_item(document.get("work_item")):
        return None, "preregistration_unverified"
    endpoint = document.get("endpoint")
    if (not isinstance(endpoint, dict) or not _nonempty_text(endpoint.get("provider"), limit=120)
            or not _nonempty_text(endpoint.get("model"), limit=240)):
        return None, "preregistration_unverified"
    if document.get("data_class") != "public_synthetic":
        return None, "preregistration_unverified"
    registered = _timestamp(document.get("registered_at"))
    expires = _timestamp(document.get("expires_at"))
    filing_url = document.get("filing_url")
    if (registered is None or expires is None or registered > now or expires <= now
            or not _https_url(filing_url)
            or urllib.parse.urlsplit(filing_url).hostname != "github.com"):
        return None, "preregistration_unverified"
    for field in ("success_criteria", "falsifiers"):
        items = document.get(field)
        if (not isinstance(items, list) or not items or len(items) > 20
                or any(not _nonempty_text(item) for item in items)):
            return None, "preregistration_unverified"
    retry_policy = document.get("attempt_2")
    if (not isinstance(retry_policy, dict) or type(retry_policy.get("max_attempts")) is not int
            or retry_policy.get("max_attempts") != 2
            or retry_policy.get("receipt_required") is not True
            or retry_policy.get("fresh_preflight_required") is not True
            or type(retry_policy.get("enabled")) is not bool):
        return None, "preregistration_unverified"
    eligible = retry_policy.get("eligible_failure_classes")
    if (not isinstance(eligible, list) or len(eligible) > len(SAFE_ATTEMPT_2_FAILURES)
            or any(not isinstance(item, str) for item in eligible)):
        return None, "preregistration_unverified"
    if (len(set(eligible)) != len(eligible)
            or any(item not in SAFE_ATTEMPT_2_FAILURES for item in eligible)
            or (retry_policy["enabled"] and not eligible)
            or (not retry_policy["enabled"] and eligible)):
        return None, "preregistration_unverified"
    return document, None


def _read_policy_scope(provider: str, model: str) -> tuple[str | None, str | None]:
    if not _private_local_file(os.environ.get("LLM_API_HUB_PROVIDER_POLICY")):
        return None, "provider_evidence_unverified"
    try:
        policy = provider_invoke.research_providers._policy()
    except Exception:
        return None, "provider_evidence_unverified"
    entries = policy.get("entries") if isinstance(policy, dict) else None
    matches = ([row for row in entries if isinstance(row, dict)
                and row.get("provider") == provider and row.get("model") == model]
               if isinstance(entries, list) else [])
    if len(matches) != 1:
        return None, "provider_evidence_unverified"
    scope_id = matches[0].get("account_scope_id")
    if not provider_invoke._opaque_scope(scope_id):
        return None, "provider_evidence_unverified"
    return scope_id, None


def _valid_endpoint_headroom(
    quota_document: Any,
    provider: str,
    model: str,
    account_scope_id: str,
    endpoint_url: str,
    now: dt.datetime,
) -> tuple[bool, str]:
    if (not isinstance(quota_document, dict)
            or quota_document.get("schema") != "provider-quota-evidence/v1"
            or not isinstance(quota_document.get("entries"), list)):
        return False, "headroom_unverified"
    rows = [row for row in quota_document["entries"] if isinstance(row, dict)
            and row.get("provider") == provider and row.get("model") == model]
    if len(rows) != 1:
        return False, "headroom_unverified"
    quota = rows[0]
    headroom = quota.get("endpoint_headroom")
    if (quota.get("account_scope_id") != account_scope_id
            or not isinstance(headroom, dict)
            or headroom.get("endpoint_url") != endpoint_url
            or headroom.get("account_scope_id") != account_scope_id
            or headroom.get("unit") != "requests"
            or not _nonempty_text(headroom.get("bucket_key"), limit=240)
            or not _fresh_source(headroom, now)):
        return False, "headroom_unverified"
    remaining = headroom.get("remaining_requests")
    quota_remaining = quota.get("remaining")
    if (type(remaining) is not int or remaining < 1
            or type(quota_remaining) is not int or remaining > quota_remaining):
        return False, "headroom_unverified"
    basis = headroom.get("basis")
    if basis == "live":
        if (remaining != quota_remaining or headroom.get("source_url") != quota.get("source_url")
                or headroom.get("observed_at") != quota.get("observed_at")):
            return False, "headroom_unverified"
        return True, ""
    if basis != "coverage_stamped_upper_bound":
        return False, "headroom_unverified"
    stamp = headroom.get("coverage_stamp")
    upper_bound = stamp.get("upper_bound_requests") if isinstance(stamp, dict) else None
    if (not isinstance(stamp, dict) or stamp.get("status") != "confirmed"
            or stamp.get("endpoint_url") != endpoint_url
            or stamp.get("account_scope_id") != account_scope_id
            or stamp.get("unit") != "requests"
            or type(upper_bound) is not int or upper_bound != remaining
            or not _fresh_source(stamp, now)
            or not isinstance(stamp.get("sha256"), str)
            or re.fullmatch(r"[0-9a-fA-F]{64}", stamp["sha256"]) is None):
        return False, "headroom_unverified"
    return True, ""


def _valid_attempt_one_receipt(
    receipt: Any,
    preregistration: Mapping[str, Any],
    provider: str,
    model: str,
    account_scope_id: str,
    endpoint_url: str,
    now: dt.datetime,
) -> bool:
    if not isinstance(receipt, dict) or receipt.get("schema") != RECEIPT_SCHEMA:
        return False
    policy = preregistration["attempt_2"]
    recorded = _timestamp(receipt.get("recorded_at"))
    registered = _timestamp(preregistration.get("registered_at"))
    return bool(
        policy.get("enabled") is True
        and type(receipt.get("attempt")) is int and receipt.get("attempt") == 1
        and receipt.get("work_item") == preregistration.get("work_item")
        and receipt.get("preregistration_sha256") == preregistration_sha256(preregistration)
        and receipt.get("provider") == provider
        and receipt.get("model") == model
        and receipt.get("account_scope_id") == account_scope_id
        and receipt.get("endpoint_url") == endpoint_url
        and receipt.get("result_class") in policy.get("eligible_failure_classes", [])
        and receipt.get("completed") is False
        and type(receipt.get("provider_request_count")) is int
        and receipt.get("provider_request_count") == 1
        and _nonempty_text(receipt.get("receipt_id"), limit=160)
        and _nonempty_text(receipt.get("run_id"), limit=160)
        and _https_url(receipt.get("source_url"))
        and recorded is not None and registered is not None
        and recorded >= registered and recorded <= now
    )


def evaluate_gate(
    preregistration: Any,
    quota_document: Any,
    *,
    attempt: int = 1,
    receipt: Any = None,
    quota_path: str | None = None,
    expected_work_item: Mapping[str, Any] | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Return a sanitized gate verdict; this function performs no network I/O."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if not isinstance(now, dt.datetime) or now.tzinfo is None or now.utcoffset() is None:
        return {"decision": "HOLD", "reason": "clock_unverified"}
    now = now.astimezone(dt.timezone.utc)
    prereg, error = _valid_preregistration(preregistration, now)
    if error:
        return {"decision": "HOLD", "reason": error}
    if (expected_work_item is not None
            and prereg.get("work_item") != dict(expected_work_item)):
        return {"decision": "HOLD", "reason": "work_item_unverified"}
    if type(attempt) is not int or attempt not in (1, 2):
        return {"decision": "HOLD", "reason": "attempt_unverified"}

    endpoint = prereg["endpoint"]
    provider, model = endpoint["provider"], endpoint["model"]
    try:
        endpoint_url, secret_names, _, _ = provider_invoke.resolve_provider(provider)
    except Exception:
        endpoint_url, secret_names = None, ()
    if (not isinstance(endpoint_url, str) or not _https_url(endpoint_url)
            or not isinstance(secret_names, (tuple, list)) or not secret_names):
        return {"decision": "HOLD", "reason": "provider_route_unverified"}

    account_scope_id, error = _read_policy_scope(provider, model)
    if error:
        return {"decision": "HOLD", "reason": error}
    headroom_ok, headroom_reason = _valid_endpoint_headroom(
        quota_document, provider, model, account_scope_id, endpoint_url, now)
    if not headroom_ok:
        return {"decision": "HOLD", "reason": headroom_reason}

    if attempt == 2 and not _valid_attempt_one_receipt(
            receipt, prereg, provider, model, account_scope_id, endpoint_url, now):
        return {"decision": "HOLD", "reason": "attempt_2_receipt_unverified"}

    quota_path = quota_path or os.environ.get("PROVIDER_QUOTA_EVIDENCE_FILE")
    if not _private_local_file(quota_path):
        return {"decision": "HOLD", "reason": "provider_evidence_unverified"}
    credential, denial = provider_invoke.authorize_invocation(
        provider, model, tuple(secret_names), quota_path, now=now)
    if denial:
        if denial == "provider_credential_missing":
            reason = "credential_unavailable"
        elif denial in {"provider_endpoint_unresolved", "provider_not_admitted"}:
            reason = "provider_route_unverified"
        else:
            reason = "provider_evidence_unverified"
        return {"decision": "HOLD", "reason": reason}
    # Keep the resolved credential in memory only; the sanitized verdict excludes it.
    del credential
    return {"decision": "READY", "reason": "evidence_qualified"}


class EndpointGateSession:
    """One #5587 dispatch session, bounded by its evidenced endpoint headroom.

    Evidence is revalidated at each pre-POST boundary. A private in-memory
    counter prevents one snapshot from authorizing more requests than its
    endpoint-bound headroom, even when the agent loop has several turns.
    """

    def __init__(self, preregistration: Any, quota_document: Any, *,
                 quota_path: str | None, expected_work_item: Mapping[str, Any],
                 attempt: int = 1, receipt: Any = None,
                 now: dt.datetime | None = None):
        self.preregistration = preregistration
        self.quota_document = quota_document
        self.quota_path = quota_path
        self.expected_work_item = dict(expected_work_item)
        self.attempt = attempt
        self.receipt = receipt
        self.now = now
        self.requests_authorized = 0
        self.request_limit: int | None = None

    @classmethod
    def from_environment(cls, issue: str) -> "EndpointGateSession":
        """Load only owner-private evidence files; missing paths fail closed."""
        expected = {"kind": "issue", "ref": str(issue),
                    "url": f"https://github.com/timerloggedout-spec/termux-monorepo/issues/{issue}"}
        prereg_path = os.environ.get("DOE_PREREGISTRATION_FILE")
        quota_path = os.environ.get("PROVIDER_QUOTA_EVIDENCE_FILE")
        receipt_path = os.environ.get("DOE_ATTEMPT_RECEIPT_FILE")
        try:
            attempt = int(os.environ.get("DOE_ATTEMPT", "1"))
        except (TypeError, ValueError):
            attempt = 0
        return cls(
            _read_private_json(prereg_path), _read_private_json(quota_path),
            quota_path=quota_path, expected_work_item=expected, attempt=attempt,
            receipt=_read_private_json(receipt_path) if receipt_path else None,
        )

    def _decision(self, arm: Mapping[str, Any]) -> dict[str, Any]:
        endpoint = arm.get("endpoint") if isinstance(arm, Mapping) else None
        provider = endpoint.get("provider") if isinstance(endpoint, Mapping) else None
        model = arm.get("model") if isinstance(arm, Mapping) else None
        prereg_endpoint = (self.preregistration.get("endpoint")
                           if isinstance(self.preregistration, Mapping) else None)
        if (not isinstance(prereg_endpoint, Mapping)
                or prereg_endpoint.get("provider") != provider
                or prereg_endpoint.get("model") != model):
            return {"decision": "HOLD", "reason": "preregistration_endpoint_mismatch"}
        return evaluate_gate(
            self.preregistration, self.quota_document, attempt=self.attempt,
            receipt=self.receipt, quota_path=self.quota_path,
            expected_work_item=self.expected_work_item, now=self.now,
        )

    def preflight(self, arm: Mapping[str, Any]) -> dict[str, Any]:
        """Check evidence without consuming this session's request allowance."""
        return self._decision(arm)

    def authorize(self, arm: Mapping[str, Any]) -> str | None:
        """Revalidate evidence and consume one in-memory request allowance."""
        verdict = self._decision(arm)
        if verdict.get("decision") != "READY":
            return str(verdict.get("reason") or "provider_evidence_unverified")
        if self.request_limit is None:
            endpoint = arm["endpoint"]
            provider, model = endpoint["provider"], arm["model"]
            rows = [row for row in self.quota_document.get("entries", [])
                    if isinstance(row, dict) and row.get("provider") == provider
                    and row.get("model") == model]
            quota = rows[0] if len(rows) == 1 else {}
            headroom = quota.get("endpoint_headroom") or {}
            budget = headroom.get("remaining_requests")
            self.request_limit = budget if type(budget) is int else 0
            if self.attempt == 2:
                self.request_limit = min(self.request_limit, 1)
        if self.requests_authorized >= self.request_limit:
            return "endpoint_headroom_consumed"
        # Charge the local budget before transport: ambiguous failures still
        # count as a possible provider request and never trigger a free retry.
        self.requests_authorized += 1
        return None


def _read_private_json(path: str | None) -> Any:
    if not _private_local_file(path):
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preregistration-file", required=True)
    parser.add_argument("--quota-evidence-file", default=os.environ.get("PROVIDER_QUOTA_EVIDENCE_FILE"))
    parser.add_argument("--attempt", type=int, choices=(1, 2), default=1)
    parser.add_argument("--receipt-file", help="Private attempt-1 receipt required for attempt 2")
    args = parser.parse_args(argv)
    preregistration = _read_private_json(args.preregistration_file)
    quota_document = _read_private_json(args.quota_evidence_file)
    receipt = _read_private_json(args.receipt_file) if args.receipt_file else None
    result = evaluate_gate(preregistration, quota_document, attempt=args.attempt,
                           receipt=receipt, quota_path=args.quota_evidence_file)
    print(json.dumps({"schema": RESULT_SCHEMA, **result,
                      "attempt": args.attempt, "provider_call_made": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
