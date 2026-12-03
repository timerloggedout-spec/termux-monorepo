#!/usr/bin/env python3
"""Bounded provider invoke with exact, fresh free-account and quota admission.

Inference requires an explicit exact model and two local evidence documents:

* LLM_API_HUB_PROVIDER_POLICY (research-provider-admission/v1) contains exactly
  one provider/model entry with the existing free-account, terms, public-data,
  credential and expiry assertions, plus a fresh source-linked
  `account_evidence` object and opaque account_scope_id. Its `pricing` object
  must bind to that same scope and prove zero USD input and output prices.
  Account and pricing evidence must each be observed within five minutes.
* --quota-evidence-file (or PROVIDER_QUOTA_EVIDENCE_FILE) points to a
  provider-quota-evidence/v1 document with exactly one matching provider,
  model and account_scope_id. It must prove fresh H0 request quota with at
  least one remaining request and an unexpired reset, plus fresh positive
  request headroom bound to the exact resolved endpoint and same scope.

The two proofs must bind to the same account scope. Missing, stale, ambiguous,
malformed, mismatched, non-free or exhausted evidence blocks before POST.
Catalog-only mode remains a separate catalog read and never invokes a model.
Inference makes at most one POST: no catalog/default model selection, fallback
model, retry or budget increase.

Verdicts are emitted as INVOKE_VERDICT or CATALOG_VERDICT JSON lines. Provider
outcomes live in the verdict; a verdict-producing block is not a harness error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from llm_api_hub.server import research_providers, provider_extensions, provider_protocols
from scripts import provider_quota_coverage

try:
    from scripts import provider_catalog_protocols
except Exception:  # pragma: no cover - catalog protocols are an optional resolver aid
    provider_catalog_protocols = None

PRICE_EVIDENCE_TTL_SECONDS = 300
QUOTA_EVIDENCE_TTL_SECONDS = 300
MAX_TOKENS = 4096
OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"
DIRECT_ACTION_ROUTES = {
    "omni": ("https://cloud.omniroute.online/v1/chat/completions",
             ("OMNI_API_KEY", "OMNIROUTE_API_KEY"),
             "https://cloud.omniroute.online/v1/models"),
    "felo": ("https://openapi.felo.ai/api/v1/chat/completions",
             ("FELO_AI_API",), "https://openapi.felo.ai/api/v1/models"),
    "huggingface": ("https://router.huggingface.co/v1/chat/completions",
                    ("HUGGINGFACE_TOKEN", "HUGGING_FACE_HUB_TOKEN", "HF_API_TOKEN", "HF_TOKEN"),
                    "https://router.huggingface.co/v1/models"),
}


def resolve_provider(name: str):
    """Return (chat_url, secret_env_names, catalog_url_or_None, note)."""
    if name == "openrouter":
        return OPENROUTER_CHAT_URL, ("OPENROUTER_API_KEY",), OPENROUTER_MODELS_URL, ""
    if name in DIRECT_ACTION_ROUTES:
        return (*DIRECT_ACTION_ROUTES[name], "")
    if name in research_providers.ENDPOINTS:
        url, secrets = research_providers.ENDPOINTS[name]
        return url, secrets, url.replace("/chat/completions", "/models"), ""
    if name in provider_extensions.ENDPOINTS:
        url, secrets = provider_extensions.ENDPOINTS[name]
        catalog = provider_extensions.CATALOG_ENDPOINTS.get(name)
        return url, secrets, catalog, ""
    if name in provider_protocols.SECRET_ENV:
        secrets = provider_protocols.SECRET_ENV[name]
        account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
        if name == "cloudflare" and not account:
            return None, secrets, None, "account-scope-unresolved: CLOUDFLARE_ACCOUNT_ID not present in job env"
        catalog = None
        if provider_catalog_protocols is not None:
            try:
                catalog = provider_catalog_protocols.endpoint(name, account or None)
            except Exception:
                catalog = None
        if name == "cloudflare":
            return provider_protocols.cloudflare_chat_url(account), secrets, catalog, ""
        return provider_protocols.CHAT_ENDPOINTS[name], secrets, catalog, ""
    return None, (), None, "no reviewed chat endpoint in repo sources (catalog-only provider)"


def http_json(method: str, url: str, token: str, payload=None, timeout=90):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8", "replace"))
        except Exception:
            body = {}
        return exc.code, body
    except Exception as exc:  # DNS, TLS, egress blocks, timeouts
        return None, {"transport_error": f"{type(exc).__name__}: {exc}"}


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


def _fresh_source(evidence: Mapping[str, Any], now: dt.datetime, max_age: int) -> bool:
    observed = _timestamp(evidence.get("observed_at"))
    expires = _timestamp(evidence.get("expires_at"))
    source = evidence.get("source_url")
    if observed is None or expires is None or observed > now or expires <= now:
        return False
    if (now - observed).total_seconds() > max_age:
        return False
    try:
        parsed = urllib.parse.urlsplit(source)
    except (TypeError, ValueError):
        return False
    return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password


def _opaque_scope(value: Any) -> bool:
    return (isinstance(value, str) and bool(value.strip()) and len(value) <= 160
            and not any(ord(char) < 32 or ord(char) == 127 for char in value))


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _read_quota_document(path: str | None) -> Mapping[str, Any] | None:
    if not path:
        return None
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return value if isinstance(value, dict) else None


def valid_endpoint_headroom(
    quota_document: Any,
    provider: str,
    model: str,
    account_scope_id: str,
    endpoint_url: str,
    now: dt.datetime,
) -> tuple[bool, str]:
    """Validate fresh positive request headroom for this exact route and scope."""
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
            or not isinstance(headroom.get("bucket_key"), str)
            or not headroom.get("bucket_key").strip()
            or len(headroom.get("bucket_key")) > 240
            or not _fresh_source(headroom, now, QUOTA_EVIDENCE_TTL_SECONDS)):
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
            or not _fresh_source(stamp, now, QUOTA_EVIDENCE_TTL_SECONDS)
            or not isinstance(stamp.get("sha256"), str)
            or re.fullmatch(r"[0-9a-fA-F]{64}", stamp["sha256"]) is None):
        return False, "headroom_unverified"
    return True, ""


def authorize_invocation(
    provider: str,
    model: str,
    secret_names: tuple[str, ...],
    quota_path: str | None,
    *,
    now: dt.datetime | None = None,
) -> tuple[str | None, str | None]:
    """Return (credential, denial_reason); never makes a provider request."""
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        return None, "invalid_guard_clock"
    now = now.astimezone(dt.timezone.utc)
    if (not isinstance(provider, str) or not provider or
            not isinstance(secret_names, (tuple, list)) or not secret_names or
            any(not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", name)
                for name in secret_names)):
        return None, "provider_not_admitted"
    if not isinstance(model, str) or not research_providers._valid_exact_model(model):
        return None, "explicit_exact_model_required"

    try:
        policy = research_providers._policy()
    except research_providers.ProviderAdmissionError as exc:
        return None, exc.code
    matches = [entry for entry in policy.get("entries", [])
               if isinstance(entry, dict) and entry.get("provider") == provider and entry.get("model") == model]
    if len(matches) != 1:
        return None, "provider_model_admission_missing_or_ambiguous"
    admission = matches[0]
    try:
        research_providers._validate_entry(admission, provider, model, now)
    except research_providers.ProviderAdmissionError as exc:
        return None, exc.code

    account_scope_id = admission.get("account_scope_id")
    if not _opaque_scope(account_scope_id):
        return None, "account_scope_missing_or_invalid"
    account_evidence = admission.get("account_evidence")
    if (not isinstance(account_evidence, dict)
            or account_evidence.get("status") != "confirmed"
            or account_evidence.get("account_scope_id") != account_scope_id
            or account_evidence.get("account_type") not in {"free", "free_tier", "free_account", "active_free"}):
        return None, "fresh_free_account_evidence_missing_or_mismatched"
    if not _fresh_source(account_evidence, now, PRICE_EVIDENCE_TTL_SECONDS):
        return None, "stale_or_unverifiable_free_account_evidence"
    pricing = admission.get("pricing")
    if (not isinstance(pricing, dict) or pricing.get("currency") != "USD"
            or pricing.get("account_scope_id") != account_scope_id):
        return None, "exact_usd_pricing_evidence_missing"
    for key in ("input_usd_per_1m_tokens", "output_usd_per_1m_tokens"):
        price = pricing.get(key)
        if not _finite_number(price):
            return None, "exact_usd_pricing_evidence_missing"
        if price != 0:
            return None, "nonzero_model_price"
    if not _fresh_source(pricing, now, PRICE_EVIDENCE_TTL_SECONDS):
        return None, "stale_or_unverifiable_model_price"

    quota_doc = _read_quota_document(quota_path)
    if not isinstance(quota_doc, dict) or quota_doc.get("schema") != "provider-quota-evidence/v1":
        return None, "quota_evidence_missing_or_invalid"
    quota_rows = quota_doc.get("entries")
    if not isinstance(quota_rows, list):
        return None, "quota_evidence_missing_or_invalid"
    quota_matches = [row for row in quota_rows
                     if isinstance(row, dict) and row.get("provider") == provider and row.get("model") == model]
    if len(quota_matches) != 1:
        return None, "quota_evidence_missing_or_ambiguous"
    quota = quota_matches[0]
    if quota.get("account_scope_id") != account_scope_id:
        return None, "quota_account_scope_mismatch"
    if quota.get("quota_unit") != "requests" or not _opaque_scope(quota.get("account_scope_id")):
        return None, "quota_scope_or_unit_unverified"
    if quota.get("evidence_status") != "confirmed" or quota.get("horizon") != "H0":
        return None, "quota_evidence_not_currently_confirmed"
    if not _fresh_source(quota, now, QUOTA_EVIDENCE_TTL_SECONDS):
        return None, "stale_or_unverifiable_quota_evidence"
    limit, used, remaining = quota.get("limit"), quota.get("used"), quota.get("remaining")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in (limit, used, remaining)):
        return None, "quota_numeric_evidence_invalid"
    if limit <= 0 or used < 0 or remaining != limit - used:
        return None, "quota_remaining_inconsistent"
    if remaining < 1:
        return None, "quota_exhausted"

    quota_check = provider_quota_coverage.evaluate(
        provider, model, [quota], now=now, safety=1.0, cooldown_seconds=0,
        max_age_seconds=QUOTA_EVIDENCE_TTL_SECONDS,
    )
    if quota_check.get("admit") != "allow":
        return None, "quota_" + str(quota_check.get("reason", "unverified"))

    try:
        endpoint_url, canonical_secret_names, _catalog_url, _note = resolve_provider(provider)
        parsed_endpoint = urllib.parse.urlsplit(endpoint_url or "")
    except (TypeError, ValueError):
        return None, "provider_route_unverified"
    if (parsed_endpoint.scheme != "https" or not parsed_endpoint.hostname
            or parsed_endpoint.username is not None or parsed_endpoint.password is not None
            or not isinstance(canonical_secret_names, (tuple, list))
            or not set(secret_names).intersection(canonical_secret_names)):
        return None, "provider_route_unverified"
    headroom_ok, _headroom_reason = valid_endpoint_headroom(
        quota_doc, provider, model, account_scope_id, endpoint_url, now
    )
    if not headroom_ok:
        return None, "endpoint_headroom_unverified"

    credential = next((os.environ.get(name) for name in secret_names if os.environ.get(name)), None)
    if not credential:
        return None, "provider_credential_missing"
    return credential, None


def _catalog_ids(provider: str, catalog: Any) -> list[str]:
    if provider_catalog_protocols is not None and provider in provider_catalog_protocols.PROVIDERS:
        try:
            return [row["id"] for row in provider_catalog_protocols.normalize_models(provider, catalog)]
        except Exception:
            return []
    if not isinstance(catalog, dict):
        return []
    ids = [row.get("id") for row in catalog.get("data", [])
           if isinstance(row, dict) and isinstance(row.get("id"), str)]
    if not ids and isinstance(catalog.get("models"), list):
        ids = [row.get("id") or row.get("name") for row in catalog["models"]
               if isinstance(row, dict) and isinstance(row.get("id") or row.get("name"), str)]
    return ids


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", help="Exact model ID; required for inference (or set INVOKE_MODEL)")
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--out", default="/tmp/invoke-completion.md")
    parser.add_argument("--max-tokens", type=int, default=300)
    parser.add_argument("--quota-evidence-file", default=os.environ.get("PROVIDER_QUOTA_EVIDENCE_FILE"),
                        help="Path to provider-quota-evidence/v1 JSON; never loaded for catalog-only mode")
    parser.add_argument("--catalog-only", action="store_true",
                        help="Read the provider catalog only; this mode never invokes inference")
    args = parser.parse_args()

    provider = args.provider
    verdict = {"provider": provider, "ok": False, "diagnosis": "", "model": None,
               "http": None, "latency_ms": None, "catalog_http": None,
               "admission": {"status": "not_evaluated", "reason": None}}
    url, secret_names, catalog_url, note = resolve_provider(provider)
    if url is None:
        verdict["diagnosis"] = note or "unresolved provider"
        verdict["admission"] = {"status": "blocked", "reason": "provider_endpoint_unresolved"}
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0

    if args.catalog_only:
        token = next((os.environ.get(name) for name in secret_names if os.environ.get(name)), None)
        if not token:
            print("CATALOG_VERDICT " + json.dumps(
                {"provider": provider, "credential": None, "catalog_http": None, "models": None,
                 "sample": [], "diagnosis": "provider credential missing"}))
            return 0
        cverdict = {"provider": provider, "credential": next(
            (name for name in secret_names if os.environ.get(name)), None),
            "catalog_http": None, "models": None, "sample": []}
        if catalog_url:
            if provider == "cloudflare":
                status, catalog = http_json("POST", catalog_url, token, {"page": 1, "per_page": 100})
            else:
                status, catalog = http_json("GET", catalog_url, token)
            cverdict["catalog_http"] = status
            if status != 200 and provider == "cohere":
                status2, catalog2 = http_json("GET", "https://api.cohere.com/v2/models", token)
                cverdict["catalog_http_v2"] = status2
                if status2 == 200:
                    status, catalog = status2, catalog2
            if status == 200:
                ids = _catalog_ids(provider, catalog)
                cverdict["models"] = len(ids)
                cverdict["sample"] = ids[:3]
        print("CATALOG_VERDICT " + json.dumps(cverdict))
        return 0

    if provider == "openrouter":
        verdict["diagnosis"] = "blocked: OpenRouter inference is reserved for the #5587 endpoint-gated harness"
        verdict["admission"] = {"status": "blocked", "reason": "endpoint_specific_headroom_required"}
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0

    model = args.model or os.environ.get("INVOKE_MODEL")
    verdict["model"] = model
    if not model:
        verdict["diagnosis"] = "blocked: an explicit exact model is required"
        verdict["admission"] = {"status": "blocked", "reason": "explicit_exact_model_required"}
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    if isinstance(args.max_tokens, bool) or not 1 <= args.max_tokens <= MAX_TOKENS:
        verdict["diagnosis"] = f"blocked: max_tokens must be between 1 and {MAX_TOKENS}"
        verdict["admission"] = {"status": "blocked", "reason": "invalid_max_tokens"}
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0

    token, denial = authorize_invocation(provider, model, secret_names, args.quota_evidence_file)
    if denial:
        verdict["diagnosis"] = "blocked: " + denial
        verdict["admission"] = {"status": "blocked", "reason": denial}
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    verdict["admission"] = {"status": "qualified", "reason": None}
    verdict["credential"] = next((name for name in secret_names if os.environ.get(name)), None)

    try:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        verdict["diagnosis"] = f"harness: prompt file unavailable ({type(exc).__name__})"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0

    payload = {"model": model, "max_tokens": args.max_tokens,
               "messages": [{"role": "user", "content": prompt}]}
    started = time.time()
    status, body = http_json("POST", url, token, payload)
    verdict["latency_ms"] = int((time.time() - started) * 1000)
    verdict["http"] = status
    if status is None:
        verdict["diagnosis"] = "transport: " + str(body.get("transport_error"))[:200]
    elif status != 200:
        error = body.get("error") if isinstance(body, dict) else None
        message = (error.get("message") if isinstance(error, dict) else None) or ""
        verdict["diagnosis"] = f"http {status}: {str(message)[:200]}"
    else:
        text = ""
        try:
            candidate = body["choices"][0]["message"]["content"]
            if isinstance(candidate, str):
                text = candidate
        except (KeyError, IndexError, TypeError):
            pass
        if not text:
            try:
                parts = body["message"]["content"]
                text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
            except (KeyError, TypeError):
                text = ""
        if text:
            verdict["ok"] = True
            verdict["diagnosis"] = "invoke succeeded"
            Path(args.out).write_text(text, encoding="utf-8")
        else:
            keys = sorted(body.keys()) if isinstance(body, dict) else []
            verdict["diagnosis"] = f"http 200 but no completion text at max_tokens {args.max_tokens} (response shape {keys})"

    print("INVOKE_VERDICT " + json.dumps(verdict))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
