#!/usr/bin/env python3
"""Bounded provider invoke through exact-model runtime admission.

Inference requires an explicit model ID and delegates to
``research_providers.complete`` so the shared policy, candidate identity,
quota, zero-cost, terms, and release-gate checks run before credentials or
network access. One invocation makes at most one provider/model request; it
never discovers a model, substitutes a default, or retries another model.

Catalog-only mode remains an observation path and never performs inference.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from llm_api_hub.server import research_providers, provider_extensions, provider_protocols

try:
    from scripts import provider_catalog_protocols
except Exception:  # pragma: no cover - catalog protocols are an optional resolver aid
    provider_catalog_protocols = None


def resolve_provider(name: str):
    """Return (chat_url, secret_env_names, catalog_url_or_None, note)."""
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
            return None, secrets, None, "account-scope-unresolved"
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
    """Bounded JSON transport used only by catalog-only observations."""
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            body = {}
        return e.code, body
    except Exception as e:  # DNS, TLS, egress blocks, timeouts
        return None, {"transport_error": f"{type(e).__name__}: {e}"}


def _catalog_verdict(provider: str, secret_names: tuple[str, ...], catalog_url: str | None) -> int:
    token = next((os.environ.get(name) for name in secret_names if os.environ.get(name)), None)
    if not token:
        print("CATALOG_VERDICT " + json.dumps(
            {"provider": provider, "credential": None, "catalog_http": None, "models": None,
             "sample": [], "diagnosis": "no-credential"}))
        return 0

    result = {"provider": provider, "credential": "present", "catalog_http": None,
              "models": None, "sample": []}
    if not catalog_url:
        result["diagnosis"] = "catalog_not_countable"
        print("CATALOG_VERDICT " + json.dumps(result))
        return 0
    if provider == "cloudflare":
        status, catalog = http_json("POST", catalog_url, token, {"page": 1, "per_page": 100})
    else:
        status, catalog = http_json("GET", catalog_url, token)
    result["catalog_http"] = status
    if status != 200 and provider == "cohere":
        status_v2, catalog_v2 = http_json("GET", "https://api.cohere.com/v2/models", token)
        result["catalog_http_v2"] = status_v2
        if status_v2 == 200:
            status, catalog = status_v2, catalog_v2
    if status == 200 and isinstance(catalog, dict):
        ids = None
        if provider_catalog_protocols is not None and provider in provider_catalog_protocols.PROVIDERS:
            try:
                ids = [row["id"] for row in provider_catalog_protocols.normalize_models(provider, catalog)]
            except Exception:
                ids = None
        if ids is None:
            ids = [row.get("id") for row in catalog.get("data", [])
                   if isinstance(row, dict) and row.get("id")]
            if not ids and isinstance(catalog.get("models"), list):
                ids = [row.get("id") or row.get("name") for row in catalog["models"]
                       if isinstance(row, dict)]
        result["models"] = len(ids)
        result["sample"] = ids[:3]
    print("CATALOG_VERDICT " + json.dumps(result))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", default=os.environ.get("INVOKE_MODEL"),
                        help="exact admitted model ID; required for inference")
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--out", default="/tmp/invoke-completion.md")
    parser.add_argument("--max-tokens", type=int, default=300)
    parser.add_argument("--catalog-only", action="store_true",
                        help="Count a live model catalog without invoking")
    args = parser.parse_args(argv)

    provider = args.provider
    url, secret_names, catalog_url, note = resolve_provider(provider)
    if args.catalog_only:
        if url is None:
            print("CATALOG_VERDICT " + json.dumps(
                {"provider": provider, "credential": None, "catalog_http": None,
                 "models": None, "sample": [], "diagnosis": note or "unresolved_provider"}))
            return 0
        return _catalog_verdict(provider, secret_names, catalog_url)

    verdict = {"provider": provider, "ok": False, "diagnosis": "", "model": None,
               "http": None, "latency_ms": None, "catalog_http": None}
    model = args.model
    if not isinstance(model, str) or not model:
        verdict["diagnosis"] = "exact_model_required"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    if not research_providers._valid_model(model):
        verdict["diagnosis"] = "exact_model_invalid"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    verdict["model"] = model
    if provider not in research_providers.ENDPOINTS or url is None:
        verdict["diagnosis"] = note or "no_reviewed_runtime_route"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    if not 1 <= args.max_tokens <= 4096:
        verdict["diagnosis"] = "token_limit_out_of_bounds"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    try:
        prompt = open(args.prompt_file, encoding="utf-8").read()
    except OSError:
        verdict["diagnosis"] = "prompt_file_unavailable"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0

    payload = {"model": model, "max_tokens": args.max_tokens,
               "messages": [{"role": "user", "content": prompt}]}
    if provider == "openrouter":
        # Explicitly prohibit paid fallback or a non-zero-priced route.
        payload["provider"] = {
            "allow_fallbacks": False,
            "require_parameters": True,
            "max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0},
        }

    started = time.monotonic()
    try:
        response = research_providers.complete(provider, model, payload, timeout=90)
    except research_providers.ProviderAdmissionError as exc:
        verdict["http"] = exc.status
        verdict["diagnosis"] = exc.code
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    except Exception:
        verdict["diagnosis"] = "invoke_failed"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    verdict["http"] = 200
    verdict["latency_ms"] = int((time.monotonic() - started) * 1000)
    # Do not call a provider response a success if it reports another model.
    if not isinstance(response, dict) or response.get("model") != model:
        verdict["diagnosis"] = "response_model_mismatch"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    try:
        text = response["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        text = None
    if not isinstance(text, str) or not text:
        verdict["diagnosis"] = "completion_text_missing"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    try:
        with open(args.out, "w", encoding="utf-8") as output:
            output.write(text)
    except OSError:
        verdict["diagnosis"] = "completion_output_unavailable"
        print("INVOKE_VERDICT " + json.dumps(verdict))
        return 0
    verdict.update(ok=True, diagnosis="invoke succeeded")
    print("INVOKE_VERDICT " + json.dumps(verdict))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
