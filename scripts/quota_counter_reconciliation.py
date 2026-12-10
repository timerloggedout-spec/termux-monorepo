#!/usr/bin/env python3
"""Offline comparison of signed provider counters with local dispatch receipts.

The reconciliation subsection of the public feed exposes only state and source
links; signed counter values and account references remain private. A separate,
schema-allowlisted projection may publish OpenRouter free-model daily request
counts in credential-selected-key scope with account identity unverified.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

try:
    from scripts.ops import provider_quota_attestation
    from scripts.provider_quota_scope import valid_credential_scope_ref
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from scripts.ops import provider_quota_attestation
    from scripts.provider_quota_scope import valid_credential_scope_ref

SCHEMA = "quota.counter-reconciliation/v1"
PUBLIC_COUNTER_SCHEMA = "quota.public-openrouter-counter/v1"
COUNTER_KEY = "free_model_daily_requests"
NON_FREE_COST_CLASSES = {"free-credit", "metered", "funded-out", "card-gated"}
PROOF_PATH = "ops/quota/provider-quota-proof.json"
PROOF_BUNDLE_PATH = "ops/quota/provider-quota-proof.sigstore.jsonl"
OPENROUTER_KEY_SOURCE = "https://openrouter.ai/api/v1/key"
MAX_AGE_SECONDS = 60 * 60
LOCAL_SOURCES = [
    "ops/3l0/intake.jsonl",
    "experiments/doe/routed-dispatch/records/*.json",
    "experiments/doe/routed-dispatch/stamps/*.json",
    "ops/tracking/nested-family.json",
]


def _parse_ts(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("timestamp missing")
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp timezone missing")
    return parsed.astimezone(timezone.utc)


def _age_status(observed_at, now):
    try:
        age = (now - _parse_ts(observed_at)).total_seconds()
    except (TypeError, ValueError):
        return "not_comparable", None
    if age < -60:
        return "not_comparable", age
    if age > MAX_AGE_SECONDS:
        return "stale", age
    return "available", age


def _public_counter_handoff(record, counter, *, status):
    """Return only public-eligible fields from a verified key-counter record."""
    return {
        "schema": PUBLIC_COUNTER_SCHEMA,
        "status": status,
        "provider": "openrouter",
        "counter_key": COUNTER_KEY,
        "used": counter["used"],
        "limit": counter["limit"],
        "remaining": counter["remaining"],
        "unit": "requests",
        "window": "daily UTC",
        "window_start": counter["window_start"],
        "window_end": counter["window_end"],
        "reset": "UTC midnight",
        "observed_at": record["observed_at"],
        "valid_until": record["valid_until"],
        "scope": "credential-selected-key",
        "account_identity_status": "unverified",
        "source": {
            "endpoint": OPENROUTER_KEY_SOURCE,
            "method": "GET",
            "read_only": True,
        },
    }


def _read_records(root):
    """Read exact local dispatch sources; never infer account or counter scope."""
    root = Path(root)
    events = {}
    parse_errors = 0

    def add(row, source):
        nonlocal parse_errors
        if not isinstance(row, dict):
            parse_errors += 1
            return
        provider = str(row.get("provider") or "").strip().lower()
        if provider != "openrouter":
            return
        ts = row.get("ts")
        try:
            parsed_ts = _parse_ts(ts)
        except (TypeError, ValueError):
            parse_errors += 1
            parsed_ts = None
        dispatch_id = row.get("dispatch_id")
        if not dispatch_id:
            dispatch_id = "|".join(str(row.get(k) or "")
                                    for k in ("provider", "model", "ts"))
        key = str(dispatch_id)
        binding = row.get("counter_binding")
        quota = row.get("quota")
        metrics = row.get("metrics")
        cost_class = (quota.get("cost_class") if isinstance(quota, dict) else
                      row.get("quota_cost_class"))
        if cost_class is None and isinstance(metrics, dict):
            cost_class = metrics.get("quota_cost_class")
        candidate = {
            "provider": provider,
            "model": row.get("model"),
            "ts": ts,
            "parsed_ts": parsed_ts,
            "binding": binding if isinstance(binding, dict) else None,
            "cost_class": cost_class,
            "sources": [source],
            "conflict": False,
        }
        prior = events.get(key)
        if prior is None:
            events[key] = candidate
            return
        prior["sources"].append(source)
        prior_binding = prior.get("binding")
        prior_cost_class = prior.get("cost_class")
        if (prior_cost_class is not None and candidate["cost_class"] is not None
                and prior_cost_class != candidate["cost_class"]):
            prior["conflict"] = True
        elif prior_cost_class is None and candidate["cost_class"] is not None:
            prior["cost_class"] = candidate["cost_class"]
        if (prior.get("ts") != candidate.get("ts")
                or prior.get("model") != candidate.get("model")
                or prior_binding != candidate["binding"]):
            prior["conflict"] = True
        elif prior_binding is None and candidate["binding"] is not None:
            prior["binding"] = candidate["binding"]

    intake = root / "ops/3l0/intake.jsonl"
    if intake.is_file():
        for line_no, line in enumerate(intake.read_text(
                encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                add(json.loads(line), {"path": "ops/3l0/intake.jsonl",
                                      "line": line_no})
            except (json.JSONDecodeError, UnicodeError):
                parse_errors += 1

    for sub in ("records", "stamps"):
        rel = f"experiments/doe/routed-dispatch/{sub}"
        for path in sorted((root / rel).glob("*.json")):
            try:
                add(json.loads(path.read_text(encoding="utf-8")),
                    {"path": str(path.relative_to(root))})
            except (OSError, UnicodeError, json.JSONDecodeError):
                parse_errors += 1

    nested_path = root / "ops/tracking/nested-family.json"
    if nested_path.is_file():
        try:
            nested = json.loads(nested_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            parse_errors += 1
            nested = {}
        providers = nested.get("providers", []) if isinstance(nested, dict) else []
        if not isinstance(providers, list):
            parse_errors += 1
            providers = []
        for provider in providers:
            if not isinstance(provider, dict):
                parse_errors += 1
                continue
            if str(provider.get("provider") or "").strip().lower() != "openrouter":
                continue
            models = provider.get("models", [])
            if not isinstance(models, list):
                parse_errors += 1
                continue
            for model in models:
                if not isinstance(model, dict):
                    parse_errors += 1
                    continue
                tasks = model.get("tasks", [])
                if not isinstance(tasks, list):
                    parse_errors += 1
                    continue
                for task in tasks:
                    if not isinstance(task, dict):
                        parse_errors += 1
                        continue
                    add({**task, "provider": provider.get("provider"),
                         "model": model.get("model")},
                        {"path": "ops/tracking/nested-family.json"})

    return events, parse_errors


def _counter_membership(event):
    """Return included/excluded/unknown for the free-model request counter."""
    cost_class = event.get("cost_class")
    binding = event.get("binding")
    if not isinstance(cost_class, str):
        return "unknown"
    if cost_class == "free-tier":
        return "included"
    if cost_class in NON_FREE_COST_CLASSES:
        return "excluded" if binding is None else "unknown"
    return "unknown"


def local_ledger_coverage(root, credential_ref, window_start, observed):
    """Describe whether every current-window local OpenRouter receipt is key-bound."""
    root = Path(root)
    required_sources = (
        root / "ops/3l0/intake.jsonl",
        root / "experiments/doe/routed-dispatch/records",
        root / "experiments/doe/routed-dispatch/stamps",
        root / "ops/tracking/nested-family.json",
    )
    sources_present = all(source.exists() for source in required_sources)
    events, parse_errors = _read_records(root)
    start = _parse_ts(window_start)
    end = _parse_ts(observed)
    unbound = 0
    for event in events.values():
        ts = event.get("parsed_ts")
        if ts is None or not (start <= ts <= end):
            continue
        membership = _counter_membership(event)
        if membership == "excluded":
            continue
        binding = event.get("binding")
        if (membership != "included" or event.get("conflict")
                or not isinstance(binding, dict)
                or binding.get("key") != COUNTER_KEY
                or binding.get("credential_scope_ref") != credential_ref
                or binding.get("model_scope") != "all-free-models"):
            unbound += 1
    complete = (valid_credential_scope_ref(credential_ref) and sources_present
                and parse_errors == 0 and unbound == 0)
    return {
        "coverage": "complete" if complete else "incomplete",
        "account_use_scope": "credential-scope",
        "credential_scope_ref": credential_ref,
        "sources": LOCAL_SOURCES,
    }


def _provider_observation(root, now, proof_path=None, proof_bundle_path=None):
    path = Path(proof_path) if proof_path else Path(root) / PROOF_PATH
    if not path.is_file():
        return {"status": "missing", "reason": "signed provider counter proof absent",
                "source": PROOF_PATH}, None
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"status": "not_comparable",
                "reason": "provider proof is unreadable or malformed",
                "source": PROOF_PATH}, None

    bundle_path = (Path(proof_bundle_path) if proof_bundle_path else
                   Path(root) / PROOF_BUNDLE_PATH)
    attestation, error = provider_quota_attestation.verify_envelope(
        envelope, root=Path(root), proof_path=str(path),
        sigstore_bundle_path=(str(bundle_path) if bundle_path.is_file() else None))
    if error:
        return {"status": "not_comparable",
                "reason": error,
                "source": PROOF_PATH}, None
    records = [row for row in attestation["records"]
               if isinstance(row, dict)
               and str(row.get("provider", "")).lower() == "openrouter"]
    if not records:
        return {"status": "missing",
                "reason": "signed proof contains no OpenRouter record",
                "source": PROOF_PATH}, None
    with_counter = [row for row in records
                    if isinstance(row.get("counter_observation"), dict)
                    and row["counter_observation"].get("key") == COUNTER_KEY]
    if len(with_counter) != 1:
        state = "missing" if not with_counter else "not_comparable"
        reason = ("signed OpenRouter record has no daily counter observation"
                  if not with_counter else "multiple OpenRouter counter observations")
        return {"status": state, "reason": reason,
                "source": PROOF_PATH}, None

    record = with_counter[0]
    credential_scoped = record.get("record_type") == "provider-key-counter/v1"
    model = record.get("model")
    account_ref = record.get("account_or_project_ref")
    credential_ref = record.get("credential_scope_ref")
    if credential_scoped:
        if (account_ref is not None
                or record.get("account_identity_status") != "unverified"
                or record.get("credential_scope_algorithm") != "hmac-sha256-v1"
                or not valid_credential_scope_ref(credential_ref)):
            return {"status": "not_comparable",
                    "reason": "credential scope is missing or conflated with account identity",
                    "source": PROOF_PATH}, None
        source_error = provider_quota_attestation.validate_openrouter_key_source(
            record, record.get("source"), root=Path(root))
        if source_error:
            return {"status": "not_comparable", "reason": source_error,
                    "source": PROOF_PATH}, None
    else:
        route = record.get("route_identity")
        route_id = route.get("quota_record_id") if isinstance(route, dict) else None
        route_error = provider_quota_attestation.validate_route_identity(
            "openrouter", model, route, root=Path(root))
        source_error = provider_quota_attestation.validate_provider_origin_source(
            record.get("source"), "openrouter", model, route_id or "",
            root=Path(root))
        source = record.get("source") if isinstance(record.get("source"), dict) else {}
        try:
            ref = urlsplit(source.get("ref", ""))
            exact_endpoint = (ref.scheme == "https" and ref.path == "/api/v1/key"
                              and not ref.query and not ref.fragment
                              and not ref.username and not ref.password
                              and ref.port in (None, 443))
        except (TypeError, ValueError):
            exact_endpoint = False
        if route_error or source_error or not exact_endpoint:
            return {"status": "not_comparable",
                    "reason": route_error or source_error
                              or "counter source is not the exact /api/v1/key endpoint",
                    "source": PROOF_PATH}, None
        if (not isinstance(account_ref, str) or not account_ref.strip()
                or record.get("zero_cost_entitlement") is not True):
            return {"status": "not_comparable",
                    "reason": "exact account binding or $0 entitlement is unproven",
                    "source": PROOF_PATH}, None

    counter = record["counter_observation"]
    expected_counter_scope = ("credential-key-daily" if credential_scoped
                              else "account-key-daily")
    if (counter.get("unit") != "requests"
            or counter.get("scope") != expected_counter_scope
            or type(counter.get("used")) is not int
            or type(counter.get("limit")) is not int
            or type(counter.get("remaining")) is not int
            or min(counter["used"], counter["limit"],
                   counter["remaining"]) < 0
            or counter["used"] + counter["remaining"] != counter["limit"]):
        return {"status": "not_comparable",
                "reason": "provider counter fields are incomplete or inconsistent",
                "source": PROOF_PATH}, None
    try:
        start = _parse_ts(counter.get("window_start"))
        end = _parse_ts(counter.get("window_end"))
        observed = _parse_ts(record.get("observed_at"))
        valid_until = _parse_ts(record.get("valid_until"))
    except (TypeError, ValueError):
        return {"status": "not_comparable",
                "reason": "counter window or freshness timestamps are invalid",
                "source": PROOF_PATH}, None
    age_status, age = _age_status(record.get("observed_at"), now)
    if end <= start or not (start <= observed < end):
        return {"status": "not_comparable",
                "reason": "provider observation is outside its declared counter window",
                "source": PROOF_PATH}, None
    expected_start = datetime(start.year, start.month, start.day,
                               tzinfo=timezone.utc)
    if (start != expected_start
            or end != expected_start + timedelta(days=1)):
        return {"status": "not_comparable",
                "reason": "provider counter window is not a UTC-midnight daily window",
                "source": PROOF_PATH}, None
    if valid_until <= observed or (valid_until - observed).total_seconds() > MAX_AGE_SECONDS:
        return {"status": "not_comparable",
                "reason": "provider proof validity window is invalid",
                "source": PROOF_PATH}, None
    if age_status == "not_comparable":
        return {"status": age_status, "reason": "provider observation clock is invalid",
                "source": PROOF_PATH}, None
    handoff_status = ("stale" if age_status == "stale" or now >= valid_until
                      else "fresh")
    public_handoff = (_public_counter_handoff(
        record, counter, status=handoff_status) if credential_scoped else None)
    if age_status == "stale" or now >= valid_until:
        return {"status": "stale", "reason": "provider counter observation is stale",
                "source": PROOF_PATH,
                "observed_at": record.get("observed_at"),
                "public_counter_handoff": public_handoff}, None

    local_ledger = counter.get("local_ledger")
    covered_sources = (local_ledger.get("sources")
                       if isinstance(local_ledger, dict) else None)
    complete = (isinstance(local_ledger, dict)
                and local_ledger.get("coverage") == "complete"
                and isinstance(covered_sources, list)
                and all(isinstance(source, str) for source in covered_sources)
                and set(covered_sources) == set(LOCAL_SOURCES))
    if credential_scoped:
        complete = (complete
                    and local_ledger.get("account_use_scope") == "credential-scope"
                    and local_ledger.get("credential_scope_ref") == credential_ref)
    else:
        complete = (complete
                    and local_ledger.get("account_use_scope") == "dedicated-key")
    if not complete:
        return {"status": "not_comparable",
                "reason": "signed evidence does not establish complete matching local receipt coverage",
                "source": PROOF_PATH,
                "observed_at": record.get("observed_at"),
                "public_counter_handoff": public_handoff}, None
    return {
        "status": "available", "reason": None, "source": PROOF_PATH,
        "observed_at": record.get("observed_at"),
        "public_counter_handoff": public_handoff,
        "account_ref": account_ref,
        "credential_scope_ref": credential_ref,
        "used": counter["used"], "limit": counter["limit"],
        "remaining": counter["remaining"],
        "window_start": start, "window_end": end,
        "observed": observed,
    }, record


def _local_count(root, observation, record):
    if observation.get("status") != "available":
        root = Path(root)
        local_ledger = root / "ops/quota/usage-series.json"
        required_sources = (
            root / "ops/3l0/intake.jsonl",
            root / "experiments/doe/routed-dispatch/records",
            root / "experiments/doe/routed-dispatch/stamps",
            root / "ops/tracking/nested-family.json",
        )
        available = local_ledger.is_file() and all(
            source.exists() for source in required_sources)
        return {"status": "available" if available else "missing",
                "reason": ("existing local usage/dispatch ledger is present; no fresh provider counter window/account binding is available for an exact slice"
                           if available else "local usage or dispatch ledger source is unavailable"),
                "count": None, "source": LOCAL_SOURCES}
    root = Path(root)
    required_sources = (
        root / "ops/3l0/intake.jsonl",
        root / "experiments/doe/routed-dispatch/records",
        root / "experiments/doe/routed-dispatch/stamps",
        root / "ops/tracking/nested-family.json",
    )
    if not all(source.exists() for source in required_sources):
        return {"status": "missing",
                "reason": "one or more declared local receipt sources are absent",
                "count": None, "source": LOCAL_SOURCES}
    events, parse_errors = _read_records(root)
    matched = {}
    unbound_in_window = 0
    for dispatch_id, event in events.items():
        ts = event.get("parsed_ts")
        if ts is None or not (observation["window_start"] <= ts
                              <= observation["observed"]):
            continue
        binding = event.get("binding")
        membership = _counter_membership(event)
        if membership == "excluded":
            continue
        if not isinstance(binding, dict):
            unbound_in_window += 1
            continue
        if membership != "included":
            unbound_in_window += 1
            continue
        scope_matches = (
            binding.get("credential_scope_ref") == observation["credential_scope_ref"]
            if observation.get("credential_scope_ref") else
            binding.get("account_ref") == observation.get("account_ref")
        )
        if (binding.get("key") != COUNTER_KEY or not scope_matches
                or binding.get("model_scope") != "all-free-models"):
            unbound_in_window += 1
            continue
        if event.get("conflict"):
            return {"status": "not_comparable",
                    "reason": "duplicate dispatch receipt has conflicting identity",
                    "count": None, "source": LOCAL_SOURCES}
        matched[dispatch_id] = event
    if unbound_in_window or parse_errors:
        return {"status": "not_comparable",
                "reason": "local receipts contain unbound or malformed candidate records",
                "count": None, "source": LOCAL_SOURCES}
    return {"status": "available", "reason": None,
            "count": len(matched), "source": LOCAL_SOURCES}


def _historical_observation(root, now):
    rel = "docs/ops/OPENROUTER-FREE-COUNTER-PROBE.md"
    path = Path(root) / rel
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    match = re.search(
        r"free counter live: used (\d+) / limit (\d+) / remaining (\d+) at ([0-9T:.+-]+Z)",
        text)
    run_match = re.search(r"probe v1 run (\d+)", text)
    if not match:
        return None
    used, limit, remaining = map(int, match.groups()[:3])
    observed_at = match.group(4)
    status, age = _age_status(observed_at, now)
    return {
        "status": "stale" if status == "available" and age is not None
        else status,
        "evidence_kind": "documented_historical_provider_observation",
        "observed_at": observed_at,
        "used": used, "limit": limit, "remaining": remaining,
        "run_id": run_match.group(1) if run_match else None,
        "usable_for_current_decision": False,
        "source": {
            "path": rel,
            "url": ("https://github.com/timerloggedout-spec/termux-monorepo/"
                    "blob/master/docs/ops/OPENROUTER-FREE-COUNTER-PROBE.md#L11-L15"),
            "run_url": ("https://github.com/timerloggedout-spec/termux-monorepo/"
                        "actions/runs/" + run_match.group(1))
            if run_match else None,
        },
    }


def _historical_dual_ledger(root):
    root = Path(root)
    contract_path = root / "docs/ops/QUOTA-USAGE-RECORDS.md"
    builder_path = root / "scripts/quota_usage_series.py"
    usage_path = root / "ops/quota/usage-series.json"
    status_path = root / "docs/ops/generated/quota-status.json"
    usage = {}
    status = {}
    try:
        usage = json.loads(usage_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        pass
    try:
        status = json.loads(status_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        pass
    readings = status.get("readings", [])
    openrouter = next((row for row in readings
                       if row.get("resource_id") == "openrouter.key"), None)
    established = (contract_path.is_file() and builder_path.is_file()
                   and bool(usage) and bool(status))
    return {
        "status": "established" if established else "incomplete",
        "temporal_scope": "historically-established dual-ledger system; distinct from current account quota proof",
        "reconciliation_contract": {
            "method": "quota_delta: local measured consumption reconciled with the mapped Registry entitlement when units and windows permit",
            "path": "docs/ops/QUOTA-USAGE-RECORDS.md",
            "url": ("https://github.com/timerloggedout-spec/termux-monorepo/"
                    "blob/master/docs/ops/QUOTA-USAGE-RECORDS.md#L81-L127"),
        },
        "local_usage_ledger": {
            "status": "available" if usage else "missing",
            "path": "ops/quota/usage-series.json",
            "generated_at": usage.get("generated_at"),
            "builder": "scripts/quota_usage_series.py",
        },
        "provider_readings_projection": {
            "status": "available" if status else "missing",
            "path": "docs/ops/generated/quota-status.json",
            "generated_at": status.get("generated_at"),
            "readings_rows": len(readings),
            "openrouter_key": {
                "status": openrouter.get("status") if openrouter else None,
                "used": None, "limit": None, "remaining": None,
                "values_withheld": True,
            },
        },
        "sources": [
            "docs/ops/QUOTA-USAGE-RECORDS.md",
            "scripts/quota_usage_series.py",
            "ops/quota/usage-series.json",
            "docs/ops/generated/quota-status.json",
        ],
        "note": ("The existing local consumption ledger and separate provider-readings projection are retained as historical dual-ledger evidence. They do not provide a fresh authenticated OpenRouter account counter for a matching window."),
    }


def build(root, now=None):
    """Build a redacted, offline reconciliation summary for the public feed."""
    root = Path(root)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)

    provider, signed_record = _provider_observation(root, now)
    local = _local_count(root, provider, signed_record)
    if provider.get("status") == "stale":
        status = "stale"
        reason = provider.get("reason")
    elif provider.get("status") in ("missing", "not_comparable"):
        status = provider["status"]
        reason = provider.get("reason")
    elif local.get("status") in ("missing", "stale", "not_comparable"):
        status = local["status"]
        reason = local.get("reason")
    else:
        status = ("match" if provider["used"] == local["count"]
                  else "mismatch")
        reason = None

    public_projection = provider.get("public_counter_handoff")
    if not isinstance(public_projection, dict):
        public_status = ("missing" if provider.get("status") == "missing"
                         else "not_comparable")
        public_projection = {
            "schema": PUBLIC_COUNTER_SCHEMA,
            "status": public_status,
            "provider": "openrouter",
            "counter_key": COUNTER_KEY,
            "used": None, "limit": None, "remaining": None,
            "unit": "requests",
            "window": "daily UTC",
            "window_start": None, "window_end": None,
            "reset": "UTC midnight",
            "observed_at": None, "valid_until": None,
            "scope": None, "account_identity_status": None,
            "source": {
                "proof_path": PROOF_PATH,
                "endpoint": OPENROUTER_KEY_SOURCE,
                "method": "GET",
                "read_only": True,
            },
            "note": (provider.get("reason")
                     or "No validated credential-selected-key handoff is available."),
        }
    historical = _historical_observation(root, now)

    # Do not serialize account aliases, live counter values, local totals, or deltas.
    provider_view = {
        "status": provider.get("status"),
        "observed_at": provider.get("observed_at"),
        "source": provider.get("source", PROOF_PATH),
        "reason": provider.get("reason"),
    }
    local_view = {
        "status": local.get("status"),
        "source": LOCAL_SOURCES,
        "reason": local.get("reason"),
        "count_withheld": True,
    }
    result = {
        "schema": SCHEMA,
        "execution": {
            "network_requests": 0,
            "provider_inference_calls": 0,
            "cash_spend_usd": 0,
        },
        "policy": {
            "max_age_seconds": MAX_AGE_SECONDS,
            "comparison_requires": [
                "verified signed read-only collector envelope",
                "exact OpenRouter /api/v1/key origin and mapped observation route",
                "matching opaque credential scope for the aggregate key counter; account identity remains unverified",
                "actual provider used/limit/remaining fields",
                "UTC-midnight daily window and complete matching free-tier local receipt ledger",
                "separate exact provider × model × account and $0 evidence for dispatch admission",
            ],
            "redacted_fields": [
                "account reference and aliases", "opaque credential scope reference",
                "signature, raw proof, and response digest", "local request count",
                "difference", "monetary signals",
            ],
            "publicly_projected_fields": [
                "verified OpenRouter used/limit/remaining as requests",
                "UTC daily window and reset", "observed_at and valid_until",
                "credential-selected-key scope; account identity unverified",
            ],
        },
        "comparison": {
            "provider": "openrouter",
            "counter_key": COUNTER_KEY,
            "status": status,
            "reason": reason,
            "provider_observation": provider_view,
            "local_receipts": local_view,
            "difference": None,
            "sources": [
                {"id": "signed-provider-counter-proof", "path": PROOF_PATH},
                {"id": "local-dispatch-and-usage-receipts",
                 "paths": LOCAL_SOURCES},
                {"id": "usage-series", "path": "ops/quota/usage-series.json",
                 "role": "derived activity/consumption context; not an account counter"},
            ],
        },
        "historical_dual_ledger": _historical_dual_ledger(root),
        "public_projection": public_projection,
        "historical_provider_observation": historical,
    }
    return result
