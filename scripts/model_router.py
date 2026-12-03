#!/usr/bin/env python3
"""Optimized model router with evidence-driven candidate selection.

There is no provider hierarchy. Candidates are admitted by capability, credential,
catalog, quota, and evidence gates, then selected by the active routing policy.
Topology (single/series/dynamic/parallel/nested/co-working/volley) is an orchestration
concern and is recorded as experiment metadata rather than encoded as provider rank.
"""

import json
import datetime as dt
import math
import os
import re
import sys
import time
from pathlib import Path

from scripts import capability_spine

COUNTER_DIR = os.environ.get("COUNTER_DIR", "/tmp/model-router")
KEY_VAL_RE = re.compile(r'^("[^"]+"|\'[^\']+\'|[^:]+):\s*(.*)$')

# Proven-only fallback when the OpenRouter catalog cannot be fetched. Newly listed
# free models remain ineligible until a live or stale catalog has observed them.
LEGACY_MODELS = {
    "meta-llama/llama-3.3-70b-instruct:free",
    "google/gemma-3-12b-it:free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "qwen/qwen3-coder:free",
    "deepseek/deepseek-r1:free",
    "cohere/north-mini-code:free",
    "stealth/ox-alpha",  # free by pricing ($0/$0), no :free suffix
    "auto/best-free",
}

# Module-level constant set and dictionaries to eliminate allocation overhead per route evaluation
KNOWN_FREE_MODELS_WITHOUT_PRICING = {
    "stealth/ox-alpha",
    "google/lyria-3-clip-preview",
    "google/lyria-3-pro-preview",
}

ZERO_PRICING = {"0", "0.0", 0, 0.0}

LIMITS = {
    "omni/auto/best-free": {"triage": 400, "review": 250, "invoke": 400},
    "openrouter/stealth/ox-alpha": {"triage": 80, "review": 80, "invoke": 80},
    "openrouter/meta-llama/llama-3.3-70b-instruct:free": {"triage": 80, "review": 80, "invoke": 80},
    "openrouter/google/gemma-3-12b-it:free": {"triage": 80, "review": 80, "invoke": 80},
    "openrouter/qwen/qwen3-coder:free": {"triage": 60, "review": 60, "invoke": 60},
    "openrouter/deepseek/deepseek-r1:free": {"triage": 40, "review": 40, "invoke": 40},
    "openrouter/google/gemma-4-31b-it:free": {"triage": 80, "review": 80, "invoke": 80},
    "openrouter/google/gemma-4-26b-a4b-it:free": {"triage": 80, "review": 80, "invoke": 80},
    "openrouter/cohere/north-mini-code:free": {"triage": 60, "review": 60, "invoke": 60},
    "gemini-3.1-flash-lite": {"triage": 1400, "review": 1400, "invoke": 1400},
    "gemini-3.5-flash-lite": {"triage": 1400, "review": 1400, "invoke": 1400},
    "gemini-2.5-flash-lite": {"triage": 1000, "review": 1000, "invoke": 1000},
    "gemini-3.5-flash": {"triage": 1400, "review": 1400, "invoke": 1400},
    "gemini-2.5-flash": {"triage": 1400, "review": 1400, "invoke": 1400},
    "gemini-3-flash": {"triage": 1400, "review": 1400, "invoke": 1400},
}

ROLE_PEERS = {
    "triage": [
        ("omni", "auto/best-free"),
        ("openrouter", "stealth/ox-alpha"),
        ("openrouter", "google/gemma-4-31b-it:free"),
        ("openrouter", "google/gemma-4-26b-a4b-it:free"),
        ("openrouter", "meta-llama/llama-3.3-70b-instruct:free"),
        ("openrouter", "google/gemma-3-12b-it:free"),
    ],
    "review": [
        ("omni", "auto/best-free"),
        ("openrouter", "stealth/ox-alpha"),
        ("openrouter", "cohere/north-mini-code:free"),
        ("openrouter", "google/gemma-4-31b-it:free"),
        ("openrouter", "qwen/qwen3-coder:free"),
        ("openrouter", "meta-llama/llama-3.3-70b-instruct:free"),
        ("openrouter", "deepseek/deepseek-r1:free"),
    ],
    "invoke": [
        ("omni", "auto/best-free"),
        ("openrouter", "stealth/ox-alpha"),
        ("openrouter", "google/gemma-4-31b-it:free"),
        ("openrouter", "google/gemma-4-26b-a4b-it:free"),
        ("openrouter", "meta-llama/llama-3.3-70b-instruct:free"),
        ("openrouter", "google/gemma-3-12b-it:free"),
    ],
}

ROLE_RESIDUALS = {
    "triage": ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite"],
    "review": ["gemini-3.5-flash", "gemini-2.5-flash", "gemini-3-flash", "gemini-3.1-flash-lite"],
    "invoke": ["gemini-3.1-flash-lite", "gemini-2.5-flash-lite"],
}

# Pre-grouped peer models by role and provider to eliminate per-evaluation list comprehensions
ROLE_PEER_MODELS = {
    role: {
        "omni": [m for p, m in peers if p == "omni"],
        "openrouter": [m for p, m in peers if p == "openrouter"],
    }
    for role, peers in ROLE_PEERS.items()
}


def is_free_openrouter_model(model_id, pricing=None):
    """True for :free suffix OR zero prompt+completion pricing (e.g. stealth/ox-alpha)."""
    if not model_id:
        return False
    if model_id.endswith(":free"):
        return True
    if pricing is None:
        return model_id in KNOWN_FREE_MODELS_WITHOUT_PRICING
    try:
        p_prompt = pricing.get("prompt", 1.0)
        p_comp = pricing.get("completion", 1.0)
        prompt_zero = (p_prompt in ZERO_PRICING) or (float(p_prompt) == 0.0)
        comp_zero = (p_comp in ZERO_PRICING) or (float(p_comp) == 0.0)
        return prompt_zero and comp_zero
    except (TypeError, ValueError):
        return False


def parse_yaml(filepath):
    if not os.path.exists(filepath):
        return {}
    result = {}
    path = []
    with open(filepath, "r", encoding="utf-8") as handle:
        for line in handle:
            # Single-pass string stripping and indent calculation to eliminate duplicate lstrip calls
            lstripped = line.lstrip()
            stripped = lstripped.rstrip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(line) - len(lstripped)
            while path and path[-1][0] >= indent:
                path.pop()
            if not path:
                parent = result
                parent_key = None
            else:
                parent = path[-1][1]
                parent_key = path[-1][2]
            if stripped.startswith("- "):
                item_str = stripped[2:].strip()
                if ":" in item_str and not item_str.startswith(('"', "'")):
                    key, value = item_str.split(":", 1)
                    key = key.strip().strip('"\'')
                    value = value.strip().strip('"\'')
                    try:
                        value = float(value) if "." in value else int(value)
                    except ValueError:
                        pass
                    item_value = {key: value}
                else:
                    item_value = item_str.strip('"\'')
                    try:
                        item_value = float(item_value) if "." in item_value else int(item_value)
                    except ValueError:
                        pass
                if isinstance(parent, dict) and parent_key is not None:
                    if parent_key not in parent or not isinstance(parent[parent_key], list):
                        parent[parent_key] = []
                    parent[parent_key].append(item_value)
                    if isinstance(item_value, dict):
                        sub_key = next(iter(item_value))
                        path.append((indent, item_value, sub_key))
                continue
            match = KEY_VAL_RE.match(stripped)
            if not match:
                continue
            key = match.group(1).strip().strip('"\'')
            value = match.group(2).strip()
            if "#" in value:
                value = value.split("#")[0].strip()
            value = value.strip('"\'')
            if not value:
                new_dict = {}
                if isinstance(parent, dict):
                    parent[key] = new_dict
                path.append((indent, new_dict, key))
            else:
                if value.startswith("[") and value.endswith("]"):
                    parsed_value = [item.strip().strip('"\'') for item in value[1:-1].split(",")]
                elif value.lower() == "true":
                    parsed_value = True
                elif value.lower() == "false":
                    parsed_value = False
                else:
                    try:
                        parsed_value = float(value) if "." in value else int(value)
                    except ValueError:
                        parsed_value = value
                if isinstance(parent, dict):
                    parent[key] = parsed_value
                path.append((indent, parent, key))
    return result


def fetch_openrouter_free_models():
    """Poll OpenRouter's public catalog for currently free model IDs."""
    url = "https://openrouter.ai/api/v1/models"
    try:
        import urllib.request

        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
        free_models = []
        for model in data.get("data", []):
            model_id = model.get("id", "")
            pricing = model.get("pricing", {})
            try:
                free = is_free_openrouter_model(model_id, pricing)
            except (ValueError, TypeError):
                free = model_id.endswith(":free")
            if free and model_id:
                free_models.append(model_id)
        return free_models or None
    except (OSError, ValueError, json.JSONDecodeError) as error:
        sys.stderr.write(
            f"Warning: Failed to poll OpenRouter models ({error}). Using hardcoded fallback list.\n"
        )
        return None


def fetch_openrouter_free_models_cached_with_source():
    """Return catalog models and one of live, cached, stale, or unavailable."""
    if ".." in Path(COUNTER_DIR).parts:
        raise ValueError(f"Path traversal detected in COUNTER_DIR: {COUNTER_DIR}")
    cache_file = os.path.join(COUNTER_DIR, "openrouter_models_cache.json")
    cached_models = None
    cached_time = 0
    if os.path.exists(cache_file) and not os.path.islink(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as handle:
                cache_data = json.load(handle)
            cached_models = cache_data.get("models")
            cached_time = cache_data.get("timestamp", 0)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
            sys.stderr.write(f"Warning: OpenRouter cache is unreadable ({error}).\n")
    if cached_models is not None and time.time() - cached_time < 3600:
        sys.stderr.write("Using cached OpenRouter free models list.\n")
        return cached_models, "cached"
    models = fetch_openrouter_free_models()
    if models is not None:
        try:
            if not os.path.islink(COUNTER_DIR):
                os.makedirs(COUNTER_DIR, exist_ok=True)
                if not os.path.islink(cache_file):
                    fd = os.open(cache_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                    with os.fdopen(fd, "w", encoding="utf-8") as handle:
                        json.dump({"timestamp": time.time(), "models": models}, handle)
        except (OSError, TypeError, ValueError) as error:
            sys.stderr.write(f"Warning: Could not persist OpenRouter catalog ({error}).\n")
        return models, "live"
    if cached_models is not None:
        sys.stderr.write("Warning: OpenRouter fresh poll failed. Falling back to stale cached models list.\n")
        return cached_models, "stale"
    return None, "unavailable"


def fetch_openrouter_free_models_cached():
    """Compatibility wrapper retained for callers and focused tests."""
    return fetch_openrouter_free_models_cached_with_source()[0]


def get_usage(provider, model):
    if ".." in Path(COUNTER_DIR).parts:
        raise ValueError(f"Path traversal detected in COUNTER_DIR: {COUNTER_DIR}")
    key = f"{provider}/{model}" if provider != "gemini" else model
    filename = os.path.join(COUNTER_DIR, key.replace("/", "_") + ".txt")
    if os.path.exists(filename) and not os.path.islink(filename):
        try:
            with open(filename, "r", encoding="utf-8") as handle:
                return int(handle.read().strip())
        except (OSError, ValueError) as error:
            sys.stderr.write(f"Warning: usage counter is unreadable ({error}).\n")
            return 0
    return 0


def increment_usage(provider, model):
    if ".." in Path(COUNTER_DIR).parts:
        raise ValueError(f"Path traversal detected in COUNTER_DIR: {COUNTER_DIR}")
    if os.path.islink(COUNTER_DIR):
        raise ValueError(f"COUNTER_DIR is a symlink: {COUNTER_DIR}")
    key = f"{provider}/{model}" if provider != "gemini" else model
    os.makedirs(COUNTER_DIR, exist_ok=True)
    filename = os.path.join(COUNTER_DIR, key.replace("/", "_") + ".txt")
    if os.path.islink(filename):
        raise ValueError(f"Usage file is a symlink: {filename}")
    current = get_usage(provider, model)
    new_usage = current + 1
    fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(str(new_usage))
    return new_usage


def current_route_admission(provider, model):
    """Check exact account, USD-zero pricing, fresh quota/headroom and credential evidence.

    Public catalog rows and the local counter are discovery/pacing inputs only.
    This pure local gate never contacts a provider.
    """
    if isinstance(model, str) and model.lower().startswith(("auto/", "router/", "policy/")):
        return {"status": "blocked", "reason": "exact_model_identity_required"}
    try:
        from scripts.provider_model_catalog import RESOLVE_SECRET_NAMES
        from scripts.ops.provider_invoke import authorize_invocation
    except ImportError:
        return {"status": "blocked", "reason": "shared_admission_gate_unavailable"}
    names = tuple(RESOLVE_SECRET_NAMES.get(provider) or ())
    if provider == "omni":
        names = tuple(dict.fromkeys((*names, "OMNIROUTE_API_KEY")))
    if not names:
        return {"status": "blocked", "reason": "provider_not_admitted"}
    _, denial = authorize_invocation(
        provider, model, names, os.environ.get("PROVIDER_QUOTA_EVIDENCE_FILE")
    )
    if denial:
        return {"status": "blocked", "reason": denial}
    return {"status": "qualified", "reason": None}


def _fresh_catalog_timestamp(value, now=None):
    """Catalog observations are projection hints only and expire after five minutes."""
    if not isinstance(value, str):
        return False
    try:
        observed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    if observed.tzinfo is None:
        return False
    now = now or dt.datetime.now(dt.timezone.utc)
    age = (now - observed.astimezone(dt.timezone.utc)).total_seconds()
    return 0 <= age <= 300


def _positive_role_suitability(entry, role):
    """Return explicit positive finite suitability, or None when unproven."""
    suitability = entry.get("role_suitability") if isinstance(entry, dict) else None
    if not isinstance(suitability, dict) or role not in suitability:
        return None
    value = suitability[role]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    score = float(value)
    return score if math.isfinite(score) and score > 0 else None


def local_catalog_routes(path, role, success_matrix):
    """Project eligible rows from a fresh local v5 catalog; never invoke providers."""
    if not path:
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            document = json.load(handle)
    except (OSError, ValueError, UnicodeError):
        return []
    if not isinstance(document, dict) or document.get("schema") != "provider-model-catalog/v5":
        return []
    if not _fresh_catalog_timestamp(document.get("observed_at")):
        return []
    observations = document.get("provider_observations")
    rows = document.get("models")
    if not isinstance(observations, dict) or not isinstance(rows, list):
        return []
    matrix = success_matrix.get("models", {})
    routes = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        provider, model = row.get("provider"), row.get("id")
        observation = observations.get(provider)
        if (not isinstance(provider, str) or not isinstance(model, str)
                or not isinstance(observation, dict)
                or not _fresh_catalog_timestamp(observation.get("catalog_observed_at"))):
            continue
        # Catalog metadata is not evidence of free access or suitability.
        entry = matrix.get(model)
        suitability_score = _positive_role_suitability(entry, role)
        if suitability_score is None:
            continue
        try:
            from scripts.ops.provider_invoke import resolve_provider
            resolved_url, secret_names, _catalog_url, _note = resolve_provider(provider)
        except Exception:
            continue
        if not resolved_url or not secret_names or not current_route_admission(provider, model).get("status") == "qualified":
            continue
        try:
            elo = float(entry.get("elo", 1000))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(elo):
            continue
        routes.append({"provider": provider, "model": model, "score": elo * suitability_score})
    return routes


def write_output(name, value):
    value = str(value)
    print(f"::set-output name={name}::{value}")
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as handle:
        if "\n" in value:
            handle.write(f"{name}<<AR18_EOF\n{value}\nAR18_EOF\n")
        else:
            handle.write(f"{name}={value}\n")


def emit_decision(
    role,
    success_matrix,
    limits,
    role_peers,
    role_residuals,
    has_omni,
    has_openrouter,
    has_gemini,
    openrouter_models,
    openrouter_catalog_state,
    target_sha=None,
    current_sha=None,
):
    """Emit AR-18 shadow data without affecting the legacy selected route."""
    if os.environ.get("CAPABILITY_SPINE_OBSERVE", "true").lower() != "true":
        write_output("decision", json.dumps({"schema_version": 2, "mode": "disabled"}))
        write_output("decision_summary", "capability-spine observe mode disabled")
        return

    catalog_models = openrouter_models
    catalog_state = openrouter_catalog_state
    if catalog_models is None:
        catalog_models = set(LEGACY_MODELS)
        catalog_state = "legacy"
    else:
        catalog_models = set(catalog_models)

    provider_flags = {
        "gemini": has_gemini,
        "omni": has_omni,
        "openrouter": has_openrouter,
    }
    models_dict = success_matrix.get("models", {})
    pairs = [("gemini", model) for model in role_residuals.get(role, [])]
    pairs.extend(role_peers.get(role, []))
    candidates = []
    seen = set()
    for provider, model in pairs:
        key = (provider, model)
        if key in seen:
            continue
        seen.add(key)
        runtime_admission = current_route_admission(provider, model)
        candidates.append(
            capability_spine.make_candidate(
                provider=provider,
                model=model,
                capability=role,
                declared_capabilities={role},
                effect="read_only_analysis",
                provenance={
                    "declared_source": "llm-peers.yaml/model-success-matrix.yaml",
                    "trusted": True,
                    "runtime_admission": runtime_admission,
                },
                policy_enabled=True,
                requires_current_sha=bool(target_sha),
                target_sha=target_sha,
                current_sha=current_sha,
                branch_write_confirmed=False,
                has_provider=provider_flags.get(provider, False),
                openrouter_models=catalog_models,
                openrouter_catalog_state=catalog_state,
                limits=limits,
                usage=get_usage(provider, model),
                success_entry=models_dict.get(model, {}),
            )
        )
    decision = capability_spine.compact_envelope(
        capability_spine.decide(capability=role, candidates=candidates)
    )
    write_output("decision", json.dumps(decision, separators=(",", ":"), sort_keys=True))
    write_output("decision_summary", decision["summary"])


def main():
    role = os.environ.get("ROLE", "triage")
    has_omni = os.environ.get("HAS_OMNI", "false").lower() == "true"
    has_openrouter = os.environ.get("HAS_OPENROUTER", "false").lower() == "true"
    has_gemini = os.environ.get("HAS_GEMINI", "true").lower() == "true"
    success_matrix = parse_yaml("docs/schemas/model-success-matrix.yaml")

    polled_free_models = None
    catalog_state = "unavailable"
    if has_openrouter:
        polled_free_models, catalog_state = fetch_openrouter_free_models_cached_with_source()

    emit_decision(
        role,
        success_matrix,
        LIMITS,
        ROLE_PEERS,
        ROLE_RESIDUALS,
        has_omni,
        has_openrouter,
        has_gemini,
        polled_free_models,
        catalog_state,
        target_sha=os.environ.get("TARGET_SHA") or None,
        current_sha=os.environ.get("CURRENT_SHA") or None,
    )

    routing_mode = os.environ.get("ROUTING_MODE", "single").strip().lower() or "single"
    allowed_modes = {"single", "series", "dynamic", "parallel", "nested", "co-working", "volley"}
    if routing_mode not in allowed_modes:
        routing_mode = "single"

    # One unified candidate pool. Provider identity never implies priority.
    candidates = []
    seen = set()
    peer_models = ROLE_PEER_MODELS.get(role, {})
    pools = [
        ("gemini", ROLE_RESIDUALS.get(role, [])),
        ("omni", peer_models.get("omni", [])),
        ("openrouter", peer_models.get("openrouter", [])),
    ]
    provider_flags = {"gemini": has_gemini, "omni": has_omni, "openrouter": has_openrouter}
    permitted_openrouter_models = (
        set(polled_free_models) if polled_free_models is not None else LEGACY_MODELS
    )
    models_dict = success_matrix.get("models", {})

    # Optional local projection augments, but never replaces or filters, static routes.
    catalog_routes = local_catalog_routes(os.environ.get("MODEL_ROUTER_CATALOG_FILE"), role, success_matrix)

    blocked_reasons = {}
    for provider, models in pools:
        if not provider_flags.get(provider, False):
            continue
        for model in models:
            key = (provider, model)
            if key in seen:
                continue
            if provider == "openrouter":
                # The live free catalog is authoritative for zero-priced models, including IDs without :free.
                if model not in permitted_openrouter_models:
                    continue
            seen.add(key)
            admission = current_route_admission(provider, model)
            if admission["status"] != "qualified":
                reason = admission.get("reason") or "quota_unknown"
                blocked_reasons[reason] = blocked_reasons.get(reason, 0) + 1
                continue
            model_entry = models_dict.get(model) or {}
            suitability_score = _positive_role_suitability(model_entry, role)
            if suitability_score is None:
                blocked_reasons["role_suitability_unverified"] = (
                    blocked_reasons.get("role_suitability_unverified", 0) + 1
                )
                continue
            try:
                score = float(model_entry.get("elo", 1000)) * suitability_score
            except (TypeError, ValueError):
                blocked_reasons["role_suitability_unverified"] = (
                    blocked_reasons.get("role_suitability_unverified", 0) + 1
                )
                continue
            if not math.isfinite(score):
                blocked_reasons["role_suitability_unverified"] = (
                    blocked_reasons.get("role_suitability_unverified", 0) + 1
                )
                continue
            limit_entry = LIMITS.get(model if provider == "gemini" else f"{provider}/{model}") or {}
            limit = limit_entry.get(role, 40)
            used = get_usage(provider, model)
            if used >= limit:
                sys.stderr.write(f"Candidate soft budget exhausted: {provider}/{model} ({used}/{limit})\n")
                continue
            candidates.append({"provider": provider, "model": model, "score": score, "used": used, "limit": limit})

    for route in catalog_routes:
        key = (route["provider"], route["model"])
        if key in seen:
            continue
        seen.add(key)
        used = get_usage(*key)
        limit = (LIMITS.get(route["model"] if key[0] == "gemini" else f"{key[0]}/{key[1]}") or {}).get(role, 40)
        if used < limit:
            candidates.append({**route, "used": used, "limit": limit})

    candidates.sort(key=lambda item: (-item["score"], item["provider"], item["model"]))
    if candidates:
        selected = candidates[0]
        new_used = increment_usage(selected["provider"], selected["model"])
        write_output("provider", selected["provider"])
        write_output("model", selected["model"])
        write_output("skip", "false")
        write_output("routing_mode", routing_mode)
        write_output("admission_state", "qualified")
        write_output("admission_reason", "exact provider/model/account free, USD-zero, and positive endpoint-headroom evidence verified")
        write_output("reason", f"role={role} mode={routing_mode} selected={selected['provider']}/{selected['model']} score={selected['score']} usage={new_used}/{selected['limit']} candidates={len(candidates)}")
        return

    write_output("provider", "none")
    write_output("model", "")
    write_output("skip", "true")
    write_output("routing_mode", routing_mode)
    write_output("admission_state", "blocked")
    if blocked_reasons:
        summary = ",".join(f"{key}:{blocked_reasons[key]}" for key in sorted(blocked_reasons))
        reason = f"no candidate passed exact provider/model/account free, USD-zero, and endpoint-headroom admission; blocked={summary}"
    else:
        reason = "no candidate passed exact provider/model/account free, USD-zero, and endpoint-headroom admission; quota_unknown"
    write_output("admission_reason", reason)
    write_output("reason", f"no eligible candidate for role={role} mode={routing_mode}; {reason}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.stderr.write(f"Error: Model Router crashed: {error}\n")
        write_output("provider", "none")
        write_output("model", "")
        write_output("skip", "true")
        write_output("routing_mode", os.environ.get("ROUTING_MODE", "single"))
        write_output("reason", f"Model Router crashed: {error}")
