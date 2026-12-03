#!/usr/bin/env python3
"""One explicitly requested zero-price smoke; never enables production routing."""
from __future__ import annotations

import argparse
import datetime as dt
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import sys
import tempfile
import urllib.error
import urllib.request

BASE = "https://openrouter.ai/api/v1"
# Reviewed exact identity from the production catalog; never select the first model.
MODEL = "liquid/lfm-2.5-2.6b:free"
MAX_BYTES = 2 * 1024 * 1024
TIMEOUT = 30

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import provider_quota_service


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(path, token, payload=None):
    if path not in {"/key", "/models", "/chat/completions"}:
        raise ValueError("invalid_endpoint")
    req = urllib.request.Request(
        BASE + path, data=None if payload is None else json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json",
                 "Content-Type": "application/json", "User-Agent": "provider-free-smoke/1"},
        method="GET" if payload is None else "POST")
    with urllib.request.build_opener(NoRedirect).open(req, timeout=TIMEOUT) as response:
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("response_too_large")
        if not 200 <= response.status < 300:
            raise ValueError("invalid_status")
    value = json.loads(body)
    if not isinstance(value, dict):
        raise ValueError("invalid_response")
    return value


def zero(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return False
    try:
        number = Decimal(str(value))
        return number.is_finite() and number == 0
    except InvalidOperation:
        return False


def free_model(row):
    if not isinstance(row, dict) or row.get("id") != MODEL:
        return False
    pricing = row.get("pricing")
    return (isinstance(pricing, dict) and {"prompt", "completion"} <= pricing.keys()
            and all(zero(price) for price in pricing.values()))


def _timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(dt.timezone.utc)


def quota_decision(observation, now=None):
    """Validate one fresh observation from the established private quota reader."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        return "quota_clock_unverified", False, False, False
    now = now.astimezone(dt.timezone.utc)
    if (not isinstance(observation, dict)
            or observation.get("schema") != "provider-quota-service-observation/v1"
            or observation.get("service_id") != "openrouter.key"
            or observation.get("provider_family") != "openrouter"
            or observation.get("source") != provider_quota_service.OPENROUTER_KEY_URL
            or observation.get("scope") != "key:primary"
            or observation.get("scope_status") != "credential_selected_key_account_identity_unverified"
            or observation.get("status") != "observed"
            or observation.get("request_quota") != "observed"):
        return "quota_observation_unverified", False, False, False
    signals = observation.get("signals")
    if not isinstance(signals, dict) or signals.get("openrouter_is_free_tier") is not True:
        return "free_account_unverified", False, False, False
    used = signals.get("free_model_daily_used")
    limit = signals.get("free_model_daily_limit")
    remaining = signals.get("free_model_daily_remaining")
    if any(type(value) is not int or value < 0 for value in (used, limit, remaining)) or limit <= 0 or used + remaining != limit:
        return "free_model_quota_unverified", True, False, False
    observed = _timestamp(observation.get("observed_at"))
    valid_until = _timestamp(observation.get("valid_until"))
    if (observed is None or valid_until is None or observed > now
            or (now - observed).total_seconds() > 60 or valid_until <= now):
        return "stale_or_expired_quota_evidence", True, False, False
    if remaining <= 0:
        return "free_model_quota_exhausted", True, True, False
    return None, True, True, True


def _apply_quota_observation(report, observation):
    reason, free_account, quota_verified, positive = quota_decision(observation)
    report.update(free_account_verified=free_account,
                  free_model_quota_verified=quota_verified,
                  positive_remaining_quota_verified=positive)
    if isinstance(observation, dict) and isinstance(observation.get("observed_at"), str):
        report["quota_observed_at"] = observation["observed_at"]
    return reason


def observe_get_only(token):
    """Read exact catalog pricing and key-level quota; never infer account identity."""
    observed_at = dt.datetime.now(dt.timezone.utc)
    evidence = {
        "schema": "provider-get-only-evidence/v1",
        "provider": "openrouter",
        "model": MODEL,
        "observed_at": observed_at.isoformat().replace("+00:00", "Z"),
        "scope": {"kind": "credential_selected_key",
                  "alias": "key:primary",
                  "source_scope_status": None,
                  "account_identity_status": "unverified"},
        "free_tier": {"status": "unverified", "is_free_tier": None,
                       "source_url": provider_quota_service.OPENROUTER_KEY_URL,
                       "observed_at": None},
        "quota": {"verified": False, "positive_remaining": False,
                  "measurement": "free_model_daily_requests", "unit": "requests",
                  "source_url": provider_quota_service.OPENROUTER_KEY_URL,
                  "observed_at": None, "valid_until": None,
                  "used": None, "limit": None, "remaining": None},
        "pricing": {"verified": False, "currency": "USD",
                    "source_url": BASE + "/models", "observed_at": None,
                    "prompt": None, "completion": None},
        "qualification": {"decision": "HOLD",
                          "missing_fields": ["independent_account_identity",
                                             "endpoint_specific_request_headroom"]},
    }
    if not token:
        evidence["qualification"]["reason"] = "missing_secret"
        return evidence

    try:
        quota = provider_quota_service.observe_service(
            "openrouter.key", token, scope="key:primary")
        evidence["scope"]["source_scope_status"] = quota.get("scope_status") \
            if isinstance(quota, dict) else None
        evidence["free_tier"]["observed_at"] = quota.get("observed_at") if isinstance(quota, dict) else None
        signals = quota.get("signals") if isinstance(quota, dict) else None
        if isinstance(signals, dict) and type(signals.get("openrouter_is_free_tier")) is bool:
            evidence["free_tier"].update(status="observed",
                                         is_free_tier=signals["openrouter_is_free_tier"])
        quota_reason, free_ok, quota_ok, positive = quota_decision(quota)
        if quota_ok and isinstance(signals, dict):
            evidence["quota"].update(
                verified=True, positive_remaining=positive,
                observed_at=quota.get("observed_at"),
                valid_until=quota.get("valid_until"),
                used=signals.get("free_model_daily_used"),
                limit=signals.get("free_model_daily_limit"),
                remaining=signals.get("free_model_daily_remaining"),
            )
        if not free_ok or not quota_ok:
            evidence["qualification"]["reason"] = quota_reason or "quota_observation_unverified"
    except (OSError, ValueError, TypeError, KeyError):
        evidence["qualification"]["reason"] = "quota_observation_unavailable"

    try:
        catalog = request("/models", token)
        rows = catalog.get("data")
        matches = [row for row in rows if isinstance(row, dict) and row.get("id") == MODEL] \
            if isinstance(rows, list) else []
        if len(matches) == 1 and free_model(matches[0]):
            pricing = matches[0]["pricing"]
            evidence["pricing"].update(verified=True,
                                       observed_at=dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                                       prompt=pricing.get("prompt"),
                                       completion=pricing.get("completion"))
        else:
            evidence["qualification"].setdefault("reason", "exact_zero_price_model_unverified")
    except (OSError, ValueError, TypeError, KeyError):
        evidence["qualification"].setdefault("reason", "catalog_observation_unavailable")

    if (evidence["free_tier"]["is_free_tier"] is True
            and evidence["quota"]["verified"]
            and evidence["pricing"]["verified"]
            and evidence["quota"]["positive_remaining"]):
        evidence["qualification"]["reason"] = "account_identity_and_endpoint_headroom_unverified"
    elif evidence["quota"]["verified"] and not evidence["quota"]["positive_remaining"]:
        evidence["qualification"]["reason"] = "free_model_quota_exhausted"
    return evidence


def get_only_status(evidence):
    """Status-only projection safe for logs and public workflow artifacts."""
    return {"decision": "HOLD", "reason": (evidence.get("qualification") or {}).get(
                "reason", "evidence_unverified"),
            "get_only": True, "inference_attempted": False}


def observe(token, execute=False):
    report = {"schema": "provider-free-smoke/v2", "provider": "openrouter",
              "credential_environment": "OPENROUTER_API_KEY", "credential_present": bool(token),
              "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "model": MODEL, "free_account_verified": False, "free_model_quota_verified": False,
              "positive_remaining_quota_verified": False, "quota_observed_at": None,
              "zero_price_verified": False,
              "inference_attempted": False, "inference_ok": False,
              "completion_requests": 0, "paid_fallback_allowed": False,
              "production_admission_changed": False, "reason": "explicit_smoke_not_requested"}
    if not execute:
        return report
    if not token:
        report["reason"] = "missing_secret"
        return report
    stage = "quota"
    try:
        first_quota = provider_quota_service.observe_service("openrouter.key", token, scope="key:primary")
        quota_reason = _apply_quota_observation(report, first_quota)
        if quota_reason:
            report["reason"] = quota_reason
            return report
        # Do not persist labels, balances, quotas, identifiers, or account responses.
        stage = "catalog"
        models = request("/models", token).get("data")
        matches = [row for row in models if isinstance(row, dict) and row.get("id") == MODEL] if isinstance(models, list) else []
        if len(matches) != 1 or not free_model(matches[0]):
            report["reason"] = "exact_zero_price_model_unverified"
            return report
        report["zero_price_verified"] = True
        # Re-read immediately before the POST: no reservation exists, and another
        # job may consume the credential-scoped daily free-model request pool.
        stage = "quota"
        final_quota = provider_quota_service.observe_service("openrouter.key", token, scope="key:primary")
        quota_reason = _apply_quota_observation(report, final_quota)
        if quota_reason:
            report["reason"] = quota_reason
            return report
        payload = {"model": MODEL, "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
                   "max_tokens": 16, "stream": False,
                   "provider": {"allow_fallbacks": False, "require_parameters": True,
                                "max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0}}}
        stage = "inference"
        report.update(inference_attempted=True, completion_requests=1)
        value = request("/chat/completions", token, payload)
        # Never persist a response body or any provider-supplied identifiers.
        choices = value.get("choices")
        content = choices[0].get("message", {}).get("content") if isinstance(choices, list) and choices and isinstance(choices[0], dict) and isinstance(choices[0].get("message"), dict) else None
        usage = value.get("usage")
        if value.get("error") or value.get("model") not in {MODEL, MODEL.removesuffix(":free")} or not isinstance(content, str) or content.strip() != "OK":
            report["reason"] = "inference_response_unverified"
            return report
        if not isinstance(usage, dict) or not zero(usage.get("cost")):
            report["reason"] = "inference_zero_cost_receipt_unverified"
            return report
        report.update(inference_ok=True, reason="verified_zero_cost_smoke", observed_cost_zero=True)
    except urllib.error.HTTPError as exc:
        report["reason"] = f"{stage}_http_{exc.code}"
        if exc.code == 429:
            # The original receipt lost the cause. Never persist raw error data.
            if __package__:
                from scripts.ops.provider_free_diagnostics import classify_http_error
            else:
                from provider_free_diagnostics import classify_http_error
            report["rate_limit_diagnostic"] = classify_http_error(exc)
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        report["reason"] = f"{stage}_transport_or_response_failure"
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--execute", action="store_true")
    modes.add_argument("--get-only", action="store_true",
                       help="read /key and /models only; never post inference")
    parser.add_argument("--output", required=True)
    parser.add_argument("--private-output",
                        help="owner-only evidence file outside Git, required with --get-only")
    args = parser.parse_args(argv)
    if args.get_only and not args.private_output:
        parser.error("--get-only requires --private-output outside the worktree")
    if args.get_only:
        evidence = observe_get_only(os.environ.get("OPENROUTER_API_KEY"))
        try:
            provider_quota_service.write_private(args.private_output, evidence)
            report = get_only_status(evidence)
        except (OSError, ValueError):
            report = {"decision": "HOLD", "reason": "private_output_unavailable",
                      "get_only": True, "inference_attempted": False}
    else:
        report = observe(os.environ.get("OPENROUTER_API_KEY"), execute=args.execute)
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(report, handle, sort_keys=True, indent=2)
        handle.write("\n")
        temporary = handle.name
    os.replace(temporary, path)
    if args.get_only:
        print(json.dumps(report, sort_keys=True))
    else:
        print(json.dumps({"reason": report["reason"], "inference_ok": report["inference_ok"],
                          "completion_requests": report["completion_requests"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
