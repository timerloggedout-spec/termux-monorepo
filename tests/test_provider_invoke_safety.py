from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

from scripts.ops import provider_invoke

MODEL = "llama-3.3-70b-versatile"
SCOPE = "opaque-scope-groq-test"


def iso(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def evidence_docs(*, price_updates=None, quota_updates=None):
    now = dt.datetime.now(dt.timezone.utc)
    admission = {
        "provider": "groq",
        "model": MODEL,
        "free_account_verified": True,
        "terms_accepted": True,
        "data_class": "public",
        "expires_at": iso(now + dt.timedelta(hours=1)),
        "account_scope_id": SCOPE,
        "account_evidence": {
            "status": "confirmed",
            "account_scope_id": SCOPE,
            "account_type": "free",
            "observed_at": iso(now),
            "expires_at": iso(now + dt.timedelta(minutes=4)),
            "source_url": "https://provider.example/account-plan",
        },
        "pricing": {
            "currency": "USD",
            "account_scope_id": SCOPE,
            "input_usd_per_1m_tokens": 0,
            "output_usd_per_1m_tokens": 0,
            "observed_at": iso(now),
            "expires_at": iso(now + dt.timedelta(minutes=4)),
            "source_url": "https://provider.example/pricing",
        },
    }
    quota = {
        "provider": "groq",
        "model": MODEL,
        "account_scope_id": SCOPE,
        "quota_unit": "requests",
        "evidence_status": "confirmed",
        "horizon": "H0",
        "limit": 10,
        "used": 2,
        "remaining": 8,
        "observed_at": iso(now),
        "reset_at": iso(now + dt.timedelta(hours=1)),
        "expires_at": iso(now + dt.timedelta(minutes=4)),
        "source_url": "https://provider.example/quota",
        "endpoint_headroom": {
            "endpoint_url": provider_invoke.resolve_provider("groq")[0],
            "account_scope_id": SCOPE,
            "bucket_key": "groq/llama-3.3-70b-versatile/h0",
            "unit": "requests",
            "basis": "live",
            "remaining_requests": 8,
            "observed_at": iso(now),
            "expires_at": iso(now + dt.timedelta(minutes=4)),
            "source_url": "https://provider.example/quota",
        },
    }
    admission["pricing"].update(price_updates or {})
    quota.update(quota_updates or {})
    policy = {"schema": "research-provider-admission/v1", "entries": [admission]}
    quota_doc = {"schema": "provider-quota-evidence/v1", "entries": [quota]}
    return policy, quota_doc


def run_invoke(tmp_path, monkeypatch, capsys, *, policy_doc=None, quota_doc=None, model=MODEL, response=None):
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("synthetic public test prompt", encoding="utf-8")
    policy_path = tmp_path / "admission.json"
    quota_path = tmp_path / "quota.json"
    if policy_doc is not None:
        policy_path.write_text(json.dumps(policy_doc), encoding="utf-8")
        monkeypatch.setenv("LLM_API_HUB_PROVIDER_POLICY", str(policy_path))
    else:
        monkeypatch.delenv("LLM_API_HUB_PROVIDER_POLICY", raising=False)
    if quota_doc is not None:
        quota_path.write_text(json.dumps(quota_doc), encoding="utf-8")
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-test-credential")
    monkeypatch.delenv("INVOKE_MODEL", raising=False)

    argv = ["provider_invoke.py", "--provider", "groq", "--prompt-file", str(prompt),
            "--out", str(tmp_path / "out.txt"), "--quota-evidence-file", str(quota_path)]
    if model is not None:
        argv.extend(["--model", model])
    monkeypatch.setattr(sys, "argv", argv)
    calls = []

    def fake_http(method, url, token, payload=None, timeout=90):
        calls.append((method, url, token, payload, timeout))
        return response if response is not None else (200, {"choices": [{"message": {"content": "synthetic completion"}}]})

    monkeypatch.setattr(provider_invoke, "http_json", fake_http)
    assert provider_invoke.main() == 0
    verdict = json.loads(capsys.readouterr().out.split(" ", 1)[1])
    return verdict, calls, tmp_path / "out.txt"


@pytest.mark.parametrize("case", [
    "missing", "stale", "mismatched", "nonzero_price", "exhausted",
    "missing_endpoint_headroom", "stale_endpoint_headroom",
    "mismatched_endpoint", "mismatched_endpoint_scope", "exhausted_endpoint_headroom",
])
def test_invalid_or_incomplete_evidence_blocks_before_post(tmp_path, monkeypatch, capsys, case):
    policy, quota = evidence_docs()
    if case == "missing":
        policy_doc = None
    else:
        policy_doc = policy
    if case == "stale":
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=10)
        policy["entries"][0]["pricing"]["observed_at"] = iso(old)
        policy["entries"][0]["pricing"]["expires_at"] = iso(old + dt.timedelta(minutes=1))
    elif case == "mismatched":
        quota["entries"][0]["account_scope_id"] = "different-account-scope"
    elif case == "nonzero_price":
        policy["entries"][0]["pricing"]["output_usd_per_1m_tokens"] = 0.0001
    elif case == "exhausted":
        quota["entries"][0].update({"used": 10, "remaining": 0})
    elif case == "missing_endpoint_headroom":
        quota["entries"][0].pop("endpoint_headroom")
    elif case == "stale_endpoint_headroom":
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=10)
        quota["entries"][0]["endpoint_headroom"].update({
            "observed_at": iso(old), "expires_at": iso(old + dt.timedelta(minutes=1))
        })
    elif case == "mismatched_endpoint":
        quota["entries"][0]["endpoint_headroom"]["endpoint_url"] = "https://api.groq.com/v1/chat/completions"
    elif case == "mismatched_endpoint_scope":
        quota["entries"][0]["endpoint_headroom"]["account_scope_id"] = "different-account-scope"
    elif case == "exhausted_endpoint_headroom":
        quota["entries"][0]["endpoint_headroom"]["remaining_requests"] = 0

    verdict, calls, _ = run_invoke(tmp_path, monkeypatch, capsys,
                                   policy_doc=policy_doc, quota_doc=quota)
    assert verdict["ok"] is False
    assert verdict["diagnosis"].startswith("blocked:")
    assert calls == []


def test_missing_explicit_model_blocks_without_catalog_discovery_or_post(tmp_path, monkeypatch, capsys):
    policy, quota = evidence_docs()
    verdict, calls, _ = run_invoke(tmp_path, monkeypatch, capsys,
                                   policy_doc=policy, quota_doc=quota, model=None)
    assert verdict["diagnosis"] == "blocked: an explicit exact model is required"
    assert calls == []


def test_valid_exact_free_account_and_quota_evidence_allows_one_post(tmp_path, monkeypatch, capsys):
    policy, quota = evidence_docs()
    verdict, calls, output = run_invoke(tmp_path, monkeypatch, capsys,
                                        policy_doc=policy, quota_doc=quota)
    assert verdict["ok"] is True
    assert verdict["model"] == MODEL
    assert len(calls) == 1
    method, _, credential, payload, _ = calls[0]
    assert method == "POST"
    assert credential == "synthetic-test-credential"
    assert payload["model"] == MODEL
    assert payload["max_tokens"] == 300
    assert output.read_text(encoding="utf-8") == "synthetic completion"


@pytest.mark.parametrize("response", [
    (404, {"error": {"message": "not served"}}),
    (200, {"choices": [{"message": {"content": ""}}]}),
])
def test_http_error_or_empty_response_is_not_retried(tmp_path, monkeypatch, capsys, response):
    policy, quota = evidence_docs()
    verdict, calls, _ = run_invoke(tmp_path, monkeypatch, capsys,
                                   policy_doc=policy, quota_doc=quota, response=response)
    assert len(calls) == 1
    assert calls[0][0] == "POST"
    assert verdict["ok"] is False


@pytest.mark.parametrize("provider,url,secret", [
    ("omni", "https://cloud.omniroute.online/v1/chat/completions", "OMNI_API_KEY"),
    ("felo", "https://openapi.felo.ai/api/v1/chat/completions", "FELO_AI_API"),
    ("huggingface", "https://router.huggingface.co/v1/chat/completions", "HUGGINGFACE_TOKEN"),
])
def test_direct_action_routes_resolve_to_canonical_endpoint(provider, url, secret):
    resolved_url, secret_names, catalog_url, note = provider_invoke.resolve_provider(provider)
    assert resolved_url == url
    assert secret in secret_names
    assert catalog_url.startswith("https://")
    assert note == ""
