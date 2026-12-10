#!/usr/bin/env python3
"""Build ops/quota/swarm-feed.json (quota.swarm-feed/v1) - the swarm-
scoped quota feed for quota-swarm.html. Swarm (owner definition
2026-11-01) = ALL providers' inference model endpoints participating
in 3L0 DoE. Envelope aligned with Tracking's nested-family/v1
{schema, generated_at, generated_by, spec, sources, summary,
providers, gaps}: providers are families (registry model-lane records
grouped by id family; the 61 g4f.* upstreams nest under ONE g4f
family), each carrying its registry records with limits, the census
verdict/evidence for the family, readings status, and any usage
series points. The GitHub rate-limit events series
(ops/quota/rate-limit-events.json) is embedded whole. Values are
carried only where a source establishes them - the public readings
projection may carry the allowlisted OpenRouter free-model daily request
counter with credential-selected-key scope and unverified account identity;
other account and monetary values remain withheld. Census evidence says what
is known independently of current quota qualification. stdlib only.

Usage: python3 scripts/quota_swarm_feed.py [--root .] [--out PATH]
"""
import argparse
import ast
import csv
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.quota_counter_reconciliation import (
    PUBLIC_COUNTER_SCHEMA,
    build as build_counter_reconciliation,
)

OWNER_CORRECTED_REGISTRY_COUNT = 172

FRESH_MEASUREMENT_EPOCH = {
    "epoch_at": "2026-12-09T19:22:04Z",
    "source": {
        "id": "FLY-042 growth state",
        "path": "docs/ops/flywheel-comms/channels/enrollment-activation-growth.jsonl",
        "line": 2,
        "url": "https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/channels/enrollment-activation-growth.jsonl#L2",
        "receipt_url": "https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/channels/enrollment-activation-growth.jsonl#L3",
    },
    "quota_model_records": 99,
    "providers": 97,
    "remaining_nonnull_records": 0,
    "fresh_quota_qualified_routes": 0,
    "activity": {
        "inference_ledger_run": {
            "id": "48193600138",
            "at": "2026-12-09T00:13:00Z",
            "measured_calls_prior_24h": 0,
            "recent_ok_providers": 0,
            "url": "https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/48193600138",
        },
        "epoch_calls": {
            "activation": 0,
            "enrollment": 0,
            "inference": 0,
        },
    },
    "spend": {"amount": 0, "currency": "USD"},
    "interpretation": (
        "Zero counts describe this dated fresh-evidence epoch and activity "
        "window; historical wiring and active-endpoint snapshots are shown "
        "separately."
    ),
}

HISTORICAL_OPERATIONAL_SNAPSHOTS = [
    {
        "id": "owner-reported-active-endpoints",
        "snapshot_at": "2026-11-18T10:29:48Z",
        "evidence_kind": "owner_report",
        "active_endpoints_reported": "80+",
        "wired_endpoints_context": 89,
        "source": {
            "label": "Owner correction on issue #5587",
            "url": "https://github.com/timerloggedout-spec/termux-monorepo/issues/5587#issuecomment-6975871317",
        },
        "interpretation": (
            "Historical owner-reported activity; this snapshot is separate "
            "from the Dec. 9 fresh-measurement epoch."
        ),
    },
    {
        "id": "issue-5587-ledger-snapshot",
        "snapshot_at": "2026-11-26T21:15:33Z",
        "evidence_kind": "merged_ledger_comment",
        "endpoint_rows": 9589,
        "provider_classes": 68,
        "wired_endpoints": 89,
        "fired_endpoints": 18,
        "activated_endpoints": 1,
        "activated_provider": "Baseten",
        "agent_loop_proven_arms": 4,
        "on_duty_endpoints": 1,
        "on_duty_denominator": 9589,
        "source": {
            "label": "Merged #5587 ledger snapshot",
            "url": "https://github.com/timerloggedout-spec/termux-monorepo/issues/5587#issuecomment-7203548241",
        },
        "interpretation": (
            "Historical ledger counts retain their Nov. 26 denominators; "
            "the current registry and endpoint-database denominators are "
            "reported separately."
        ),
    },
]


def load(root, rel):
    p = Path(root) / rel
    return json.loads(p.read_text()) if p.exists() else None


def _parse_counter_timestamp(value):
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp missing")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp timezone missing")
    return parsed.astimezone(timezone.utc)


def _openrouter_reading(handoff):
    """Project only the exact verified public-counter handoff contract."""
    expected = {
        "schema", "status", "provider", "counter_key", "used", "limit",
        "remaining", "unit", "window", "window_start", "window_end",
        "reset", "observed_at", "valid_until", "scope",
        "account_identity_status", "source",
    }
    try:
        if (not isinstance(handoff, dict) or set(handoff) != expected
                or handoff.get("schema") != PUBLIC_COUNTER_SCHEMA
                or handoff.get("status") not in ("fresh", "stale")
                or handoff.get("provider") != "openrouter"
                or handoff.get("counter_key") != "free_model_daily_requests"
                or handoff.get("unit") != "requests"
                or handoff.get("window") != "daily UTC"
                or handoff.get("reset") != "UTC midnight"
                or handoff.get("scope") != "credential-selected-key"
                or handoff.get("account_identity_status") != "unverified"):
            raise ValueError("handoff metadata invalid")
        source = handoff.get("source")
        if (not isinstance(source, dict)
                or set(source) != {"endpoint", "method", "read_only"}
                or source.get("endpoint") != "https://openrouter.ai/api/v1/key"
                or source.get("method") != "GET"
                or source.get("read_only") is not True):
            raise ValueError("handoff source invalid")
        counts = (handoff.get("used"), handoff.get("limit"),
                  handoff.get("remaining"))
        if (any(type(value) is not int or value < 0 for value in counts)
                or counts[0] + counts[2] != counts[1]):
            raise ValueError("handoff counter invalid")
        start = _parse_counter_timestamp(handoff.get("window_start"))
        end = _parse_counter_timestamp(handoff.get("window_end"))
        observed = _parse_counter_timestamp(handoff.get("observed_at"))
        valid_until = _parse_counter_timestamp(handoff.get("valid_until"))
        if (start.hour or start.minute or start.second or start.microsecond
                or end - start != timedelta(days=1)
                or end.hour or end.minute or end.second or end.microsecond
                or not start <= observed < end
                or not observed < valid_until <= end):
            raise ValueError("handoff time window invalid")
    except (TypeError, ValueError, OverflowError):
        status = (handoff.get("status") if isinstance(handoff, dict) else None)
        status = "missing" if status == "missing" else "not_comparable"
        return {
            "status": status, "used": None, "limit": None,
            "remaining": None, "unit": "requests", "reset": "UTC midnight",
            "public_counter": None, "note": (
                "No validated, public-eligible read-only OpenRouter counter handoff."),
            "evidence_status": None, "horizon": None, "observed_at": None,
            "window_start": None, "window_end": None, "valid_until": None,
            "source": None,
        }
    return {
        "status": handoff["status"],
        "used": handoff["used"], "limit": handoff["limit"],
        "remaining": handoff["remaining"], "unit": "requests",
        "reset": "UTC midnight",
        "public_counter": {
            "key": "free_model_daily_requests", "unit": "requests",
            "window": "daily UTC", "reset": "UTC midnight",
            "scope": "credential-selected-key",
            "account_identity_status": "unverified",
        },
        "note": None, "evidence_status": "confirmed", "horizon": "H0",
        "observed_at": handoff["observed_at"],
        "window_start": handoff["window_start"],
        "window_end": handoff["window_end"],
        "valid_until": handoff["valid_until"],
        "source": {
            "endpoint": "https://openrouter.ai/api/v1/key",
            "method": "GET", "read_only": True,
        },
    }


def _has_reading_evidence(reading):
    if not isinstance(reading, dict):
        return False
    return (reading.get("status") not in
            (None, "unknown", "missing", "not_comparable")
            or reading.get("used") is not None
            or reading.get("observed_at") is not None)


def fam_of(rec_id):
    return str(rec_id).split(".")[0]


def usage_series_index(series):
    """Index populated series without collapsing equal display keys."""
    by_key = {}
    by_axis_key = {}
    for axis_name, rows in (series.get("axes") or {}).items():
        if not isinstance(rows, list):
            continue
        for source in rows:
            if not isinstance(source, dict) or not source.get("points"):
                continue
            key = source.get("key")
            if key is None:
                continue
            axis = str(axis_name)
            entry = {**source, "axis": axis}
            entry["series_identity"] = {
                "axis": axis,
                "key": str(key),
                "metric": source.get("metric"),
                "unit": source.get("unit"),
                "kind": source.get("kind"),
                "provenance": source.get("provenance"),
                "title": source.get("title"),
            }
            by_key.setdefault(str(key), []).append(entry)
            by_axis_key.setdefault((axis, str(key)), []).append(entry)

    # Preserve source order for the first-match v1 compatibility value.
    return {"by_key": by_key, "by_axis_key": by_axis_key}


def usage_series_for(index, record_id, family):
    """Prefer exact record-keyed series; otherwise use provider-axis series."""
    exact = index["by_key"].get(str(record_id), [])
    if exact:
        return exact
    return index["by_axis_key"].get(("provider", str(family)), [])


def endpoint_mapping_index(root, model_ids):
    """Index exact endpoint-to-model-quota links, not account quota."""
    path = Path(root) / "ops/quota/endpoints-db.csv"
    by_record = {}
    registered = set()
    mapped = set()
    provider_labels = set()
    mapped_sources = set()
    source_rows = 0
    if path.exists():
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                source_rows += 1
                provider = (row.get("provider") or "").strip()
                model = (row.get("model") or "").strip()
                if not provider or not model:
                    continue
                pair = (provider, model)
                registered.add(pair)
                provider_labels.add(provider)
                record_id = (row.get("quota_record") or "").strip()
                if record_id not in model_ids:
                    continue
                mapped.add(pair)
                source = (row.get("source") or "").strip()
                entry = by_record.setdefault(
                    record_id, {"endpoint_models": set(), "source_kinds": set()})
                entry["endpoint_models"].add(pair)
                if source:
                    entry["source_kinds"].add(source)
                    mapped_sources.add(source)
    summary = {
        "source_rows": source_rows,
        "registered_endpoint_models": len(registered),
        "registered_provider_labels": len(provider_labels),
        "mapped_endpoint_models": len(mapped),
        "mapped_quota_records": len(by_record),
        "mapped_source_kinds": sorted(mapped_sources),
    }
    index = {
        record_id: {
            "endpoint_models": sorted(entry["endpoint_models"]),
            "source_kinds": sorted(entry["source_kinds"]),
        }
        for record_id, entry in by_record.items()
    }
    return index, summary


def _function_source(text, name):
    match = re.search(rf"^def {re.escape(name)}\s*\(.*?(?=^def |\Z)",
                      text, re.MULTILINE | re.DOTALL)
    return match.group(0) if match else ""


def quota_transport_audit(root, providers):
    """Classify repository-described quota surfaces without making requests."""
    root = Path(root)
    manager_doc = load(root, "ops/quota/provider-managers.json") or {}
    managers = {
        row.get("provider_family"): row
        for row in manager_doc.get("provider_families", [])
        if isinstance(row, dict) and isinstance(row.get("provider_family"), str)
    }
    invoke_text = (root / "scripts/ops/provider_invoke.py").read_text(
        encoding="utf-8") if (root / "scripts/ops/provider_invoke.py").exists() else ""
    invoke_http = _function_source(invoke_text, "http_json")
    catalog_text = (root / "scripts/provider_model_catalog.py").read_text(
        encoding="utf-8") if (root / "scripts/provider_model_catalog.py").exists() else ""
    transport_text = "\n".join(
        (root / rel).read_text(encoding="utf-8")
        for rel in ("scripts/provider_quota_transport.py",
                    "scripts/provider_quota_service.py",
                    "scripts/ops/provider_free_smoke.py")
        if (root / rel).exists())
    service_text = (root / "scripts/provider_quota_service.py").read_text(
        encoding="utf-8") if (root / "scripts/provider_quota_service.py").exists() else ""
    read_only_services = []
    try:
        service_tree = ast.parse(service_text)
        service_constants = {}
        transport_module = root / "scripts/provider_quota_transport.py"
        if transport_module.exists():
            transport_tree = ast.parse(transport_module.read_text(
                encoding="utf-8"))
            for node in transport_tree.body:
                if isinstance(node, ast.Assign) and len(node.targets) == 1:
                    target = node.targets[0]
                    if isinstance(target, ast.Name):
                        try:
                            service_constants[target.id] = ast.literal_eval(
                                node.value)
                        except (ValueError, TypeError):
                            pass
        service_node = None
        for node in service_tree.body:
            if not isinstance(node, ast.Assign):
                continue
            names = [target.id for target in node.targets
                     if isinstance(target, ast.Name)]
            if "SERVICES" in names:
                service_node = node.value
            elif len(names) == 1:
                try:
                    service_constants[names[0]] = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    pass
        if isinstance(service_node, ast.Dict):
            for key_node, row_node in zip(service_node.keys, service_node.values):
                service_id = ast.literal_eval(key_node)
                if not isinstance(row_node, ast.Dict):
                    continue
                row = {}
                for field_node, value_node in zip(row_node.keys, row_node.values):
                    field = ast.literal_eval(field_node)
                    if isinstance(value_node, ast.Name):
                        row[field] = service_constants.get(value_node.id)
                    else:
                        row[field] = ast.literal_eval(value_node)
                read_only_services.append({
                    "service_id": service_id,
                    "provider_family": row.get("provider_family"),
                    "endpoint": row.get("source"),
                    "scope": row.get("scope"),
                    "activation": row.get("activation"),
                })
    except (SyntaxError, ValueError):
        read_only_services = []
    manager_text = (root / "scripts/provider_quota_managers.py").read_text(
        encoding="utf-8") if (root / "scripts/provider_quota_managers.py").exists() else ""
    catalog_header_families = []
    try:
        tree = ast.parse(manager_text)
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                    isinstance(target, ast.Name)
                    and target.id == "_CATALOG_HEADER_SOURCES"
                    for target in node.targets):
                catalog_header_families = sorted(ast.literal_eval(node.value))
                break
    except (SyntaxError, ValueError):
        catalog_header_families = []

    route_rows = []
    for family in providers:
        family_name = family.get("provider")
        manager = managers.get(family_name, {})
        for record in family.get("records", []):
            live = record.get("live")
            text = live if isinstance(live, str) else ""
            lower = text.lower()
            headers = sorted({h.lower() for h in re.findall(
                r"\b(?:x-[a-z0-9-]+|retry-after)\b", text, re.IGNORECASE)})
            if "billed_units" in lower:
                response_class = "registry-listed-usage-metadata-not-remaining-quota"
                response_fields = ["billed_units"]
            elif "hub ratelimit" in lower:
                response_class = "registry-listed-hub-header-not-hosted-inference-quota"
                response_fields = ["RateLimit"]
            elif headers and ("response headers" in lower
                              or any("ratelimit" in h for h in headers)):
                response_class = "registry-listed-inference-rate-limit-headers"
                response_fields = headers
            elif "response" in lower and "retry-after" in lower:
                response_class = "registry-listed-inference-retry-hint-only"
                response_fields = ["Retry-After"]
            else:
                response_class = "no-inference-quota-response-signal-listed"
                response_fields = []

            separate_reads = []
            for endpoint in re.findall(r"\bGET\s+([^\s;,]+)", text,
                                       re.IGNORECASE):
                endpoint_lower = endpoint.lower()
                if "/models" in endpoint_lower:
                    kind = "catalog-read-not-account-quota"
                elif "/api/v1/key" in endpoint_lower:
                    kind = "separate-live-account-counter-reader"
                elif "usage" in endpoint_lower:
                    kind = "separate-usage-reader"
                elif "balance" in endpoint_lower or "userinfo" in endpoint_lower:
                    kind = "separate-balance-reader"
                else:
                    kind = "separate-account-reader"
                wired = endpoint_lower in transport_text.lower()
                separate_reads.append({
                    "endpoint": endpoint,
                    "kind": kind,
                    "scope_binding": manager.get("scope"),
                    "implementation": (
                        "read-only-transport-present-not-current-proof" if wired
                        else "documented-or-mapped-only"),
                })
            route_rows.append({
                "quota_record_id": record.get("id"),
                "provider_family": family_name,
                "documented_tier_limit": record.get(
                    "documented_tier_limit"),
                "inference_response": {
                    "classification": response_class,
                    "fields": response_fields,
                    "remaining_quota_proof": False,
                    "observation_status": "registry-description-not-live-observation",
                },
                "separate_reads": separate_reads,
                "manager": {
                    "status": manager.get("status", "unlisted"),
                    "signals": manager.get("signals", []),
                    "catalog_header_reader": (
                        "wired-for-catalog-response-only"
                        if family_name in catalog_header_families
                        else "not-wired-for-catalog-headers"),
                },
            })

    openrouter_scope_unverified = (
        "caller_declared_unverified" in transport_text)
    free_smoke_usage_cost = (
        "usage.get(\"cost\")" in transport_text
        or "usage.get('cost')" in transport_text)
    return {
        "schema": "quota-transport-audit/v1",
        "classification_basis": [
            "ops/quota/registry.json route descriptions",
            "ops/quota/provider-managers.json",
            "scripts/provider_invoke.py and provider catalog/reader code",
        ],
        "execution": {
            "network_requests": 0,
            "provider_inference_calls": 0,
            "cash_spend_usd": 0,
            "runtime_admission_changed": False,
        },
        "capture": {
            "inference_response_headers_persisted_by_provider_invoke":
                bool(re.search(r"(?:resp|response)\.headers", invoke_http)),
            "provider_invoke_http_json_returns_status_and_body_only":
                "return resp.status, json.loads" in invoke_http,
            "catalog_response_headers_captured":
                "response.headers.items()" in catalog_text,
            "catalog_header_reader_families": catalog_header_families,
            "openrouter_per_call_usage_cost_is_not_remaining_quota":
                free_smoke_usage_cost,
            "openrouter_account_reader_scope_binding": (
                "caller-declared-unverified" if openrouter_scope_unverified
                else "not-established"),
        },
        "read_only_services": read_only_services,
        "fresh_exact_account_bound_remaining_quota_routes":
            FRESH_MEASUREMENT_EPOCH["fresh_quota_qualified_routes"],
        "fresh_evidence_epoch": FRESH_MEASUREMENT_EPOCH["epoch_at"],
        "routes": route_rows,
    }


def build(root):
    reg = load(root, "ops/quota/registry.json") or {}
    census = load(root, "ops/quota/allocation-verification.json") or {}
    status = load(root, "docs/ops/generated/quota-status.json") or {}
    series = load(root, "ops/quota/usage-series.json") or {}
    events_doc = load(root, "ops/quota/rate-limit-events.json") or {}
    counter_reconciliation = build_counter_reconciliation(root)
    openrouter_reading = _openrouter_reading(
        counter_reconciliation.get("public_projection"))

    cen_by_fam = {}
    for row in census.get("rows", []):
        cen_by_fam[str(row.get("provider"))] = row
    # census names the google family 'gemini'/'jules'; registry ids use
    # 'gemini' for model records already - alias google-family rows.
    read_by_id = {}
    for r in status.get("readings", []):
        read_by_id[r.get("resource_id")] = r
    series_index = usage_series_index(series)

    registry_services = reg.get("services", [])
    registry_service_ids = {
        str(s.get("id")).strip() for s in registry_services
        if isinstance(s, dict) and s.get("id")
    }
    model_recs = [s for s in registry_services
                  if s.get("lane") == "model"]
    model_ids = {s.get("id") for s in model_recs if s.get("id")}
    endpoint_by_record, endpoint_summary = endpoint_mapping_index(root, model_ids)
    mapping_doc = load(root, "ops/quota/static-service-mappings.json") or {}
    static_by_family = {
        row.get("provider_family"): row
        for row in mapping_doc.get("provider_families", [])
        if isinstance(row, dict) and isinstance(row.get("provider_family"), str)
    }
    fams = {}
    for rec in model_recs:
        fams.setdefault(fam_of(rec["id"]), []).append(rec)

    providers = []
    live_verified = 0
    for fam in sorted(fams):
        recs = sorted(fams[fam], key=lambda r: r["id"])
        cen = cen_by_fam.get(fam)
        if fam == "gemini":
            cen = cen_by_fam.get("gemini") or cen_by_fam.get("google")
        verified = bool(cen and cen.get("evidence") == "api-verified")
        static_mapping = static_by_family.get(fam)
        if verified:
            live_verified += 1
        records = []
        for rec in recs:
            rd = read_by_id.get(rec["id"]) or {}
            reading = (openrouter_reading
                       if rec.get("id") == "openrouter.free_models" else {
                           "status": rd.get("status"),
                           "used": rd.get("used"),
                           "limit": rd.get("limit"),
                           "remaining": rd.get("remaining"),
                           "unit": rd.get("unit", rec.get("unit")),
                           "reset": rd.get("reset"),
                           "public_counter": rd.get("public_counter"),
                           "note": rd.get("note"),
                           "evidence_status": rd.get("evidence_status"),
                           "horizon": rd.get("horizon"),
                           "observed_at": rd.get("observed_at"),
                       } if rd else None)
            endpoint_mapping = endpoint_by_record.get(rec["id"], {})
            usage_items = usage_series_for(series_index, rec["id"], fam)
            records.append({
                "id": rec["id"],
                "provider": rec.get("provider"),
                "metric": rec.get("metric"),
                "limit": rec.get("limit"),
                "documented_tier_limit": rec.get(
                    "documented_tier_limit"),
                "unit": rec.get("unit"),
                "window": rec.get("window"),
                "reset": rec.get("reset"),
                "live": rec.get("live"),
                "catalogue_mapping": {
                    "endpoint_model_count": len(
                        endpoint_mapping.get("endpoint_models", [])),
                    "source_kinds": endpoint_mapping.get("source_kinds", []),
                    "basis": "exact quota_record match in "
                             "ops/quota/endpoints-db.csv",
                },
                "readings": reading,
                "usage_series": usage_items[0] if usage_items else None,
                "usage_series_items": usage_items,
                "populated": bool(usage_items or _has_reading_evidence(reading)),
            })
        fam_bases = set()
        for r in records:
            rdg = r.get("readings") or {}
            if _has_reading_evidence(rdg):
                fam_bases.add("readings")
            if r.get("usage_series_items") or r.get("usage_series"):
                fam_bases.add("usage-series")
        if cen:
            fam_bases.add("census")
        providers.append({
            "provider": fam,
            "record_count": len(records),
            "providers_distinct": len({r.get("provider") for r in recs}),
            "live_verified": verified,
            "historical_api_verified": verified,
            "verification_state": "historical_api_verified" if verified
            else "not_verified",
            "service_mapping": {
                "status": static_mapping.get("status") if static_mapping else None,
                "mapping_id": static_mapping.get("mapping_id")
                if static_mapping else None,
                "evidence": static_mapping.get("evidence", [])
                if static_mapping else [],
                "live_account_state": static_mapping.get(
                    "live_account_state", "unknown") if static_mapping
                    else "unknown",
            },
            "population": {
                "state": "populated" if fam_bases else "gap",
                "bases": sorted(fam_bases),
            },
            "census": ({
                "verdict": cen.get("verdict"),
                "evidence": cen.get("evidence"),
                "free_tier": cen.get("free_tier"),
                "credits": cen.get("credits"),
                "replenishment": cen.get("replenishment"),
                "flags": cen.get("flags"),
            } if cen else None),
            "records": records,
        })

    events = events_doc.get("events", [])
    feed = {
        "schema": "quota.swarm-feed/v1",
        "generated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "generated_by": "scripts/quota_swarm_feed.py",
        "spec": {
            "doc": "docs/ops/PROVIDER-DISPATCH-CAPABILITY.md",
            "grouping": "family (registry id prefix) > registry records; "
                        "g4f upstreams nest under the single g4f family",
            "envelope": "aligned with Tracking nested-family/v1 "
                        "{schema, generated_at, generated_by, spec, "
                        "sources, summary, providers, gaps}",
            "verification_semantics": "API-verified census and operational "
            "snapshots are dated historical evidence. Fresh measurement zeros describe "
            "their source epoch/window. Legacy live_verified fields are "
            "compatibility aliases; current entitlement, remaining quota, "
            "and dispatchability require fresh evidence.",
            "swarm_definition": "owner 2026-11-01: ALL providers' "
                                "inference model endpoints participating "
                                "in 3L0 DoE",
        },
        "sources": [
            {"id": "registry", "path": "ops/quota/registry.json",
             "generated_at": reg.get("generated_at")},
            {"id": "census", "path": "ops/quota/allocation-verification.json",
             "generated_at": census.get("generated_at")},
            {"id": "readings", "path": "docs/ops/generated/quota-status.json",
             "generated_at": status.get("generated_at")},
            {"id": "usage-series", "path": "ops/quota/usage-series.json",
             "generated_at": series.get("generated_at")},
            {"id": "endpoints-db",
             "path": "ops/quota/endpoints-db.csv",
             "generated_at": None},
            {"id": "static-service-mappings",
             "path": "ops/quota/static-service-mappings.json",
             "generated_at": None},
            {"id": "fly042-growth-state",
             "path": FRESH_MEASUREMENT_EPOCH["source"]["path"],
             "observed_at": FRESH_MEASUREMENT_EPOCH["epoch_at"],
             "url": FRESH_MEASUREMENT_EPOCH["source"]["url"]},
            {"id": "issue-5587-nov18-owner-correction",
             "path": "GitHub issue #5587 comment 6975871317",
             "observed_at": HISTORICAL_OPERATIONAL_SNAPSHOTS[0]["snapshot_at"],
             "url": HISTORICAL_OPERATIONAL_SNAPSHOTS[0]["source"]["url"]},
            {"id": "issue-5587-nov26-ledger-snapshot",
             "path": "GitHub issue #5587 comment 7203548241",
             "observed_at": HISTORICAL_OPERATIONAL_SNAPSHOTS[1]["snapshot_at"],
             "url": HISTORICAL_OPERATIONAL_SNAPSHOTS[1]["source"]["url"]},
            {"id": "provider-managers",
             "path": "ops/quota/provider-managers.json",
             "generated_at": None},
            {"id": "provider-counter-proof",
             "path": "ops/quota/provider-quota-proof.json",
             "purpose": "signed read-only provider counter evidence; optional"},
            {"id": "counter-reconciliation",
             "path": "scripts/quota_counter_reconciliation.py",
             "schema": "quota.counter-reconciliation/v1"},
            {"id": "counter-reconciliation-contract",
             "path": "docs/ops/QUOTA-COUNTER-RECONCILIATION.md"},
            {"id": "historical-dual-ledger-contract",
             "path": "docs/ops/QUOTA-USAGE-RECORDS.md",
             "url": ("https://github.com/timerloggedout-spec/termux-monorepo/"
                     "blob/master/docs/ops/QUOTA-USAGE-RECORDS.md#L81-L127"),
             "purpose": "established quota_delta usage-versus-entitlement reconciliation"},
            {"id": "local-consumption-ledger",
             "path": "ops/quota/usage-series.json",
             "url": ("https://github.com/timerloggedout-spec/termux-monorepo/"
                     "blob/master/ops/quota/usage-series.json"),
             "purpose": "local usage/dispatch ledger; not an account quota counter"},
            {"id": "provider-readings-projection",
             "path": "docs/ops/generated/quota-status.json",
             "url": ("https://github.com/timerloggedout-spec/termux-monorepo/"
                     "blob/master/docs/ops/generated/quota-status.json"),
             "purpose": "separate provider-readings projection; OpenRouter free-model request counts may be public in credential-selected-key scope with account identity unverified; monetary signals and account references remain private"},
            {"id": "rate-limit-events",
             "path": "ops/quota/rate-limit-events.json",
             "generated_at": events_doc.get("generated_at")},
        ],
        "summary": {
            "service_denominators": {
                "authoritative_registry": {
                    "source": "ops/quota/registry.json",
                    "service_rows": len(registry_services),
                    "unique_service_ids": len(registry_service_ids),
                    "owner_corrected_registry_count": (
                        OWNER_CORRECTED_REGISTRY_COUNT),
                    "owner_reference_floor": OWNER_CORRECTED_REGISTRY_COUNT,
                    "row_delta_vs_owner_corrected_count": (
                        len(registry_services) - OWNER_CORRECTED_REGISTRY_COUNT),
                    "unique_id_delta_vs_owner_corrected_count": (
                        len(registry_service_ids)
                        - OWNER_CORRECTED_REGISTRY_COUNT),
                    "row_delta_vs_floor": (
                        len(registry_services) - OWNER_CORRECTED_REGISTRY_COUNT),
                    "unique_id_delta_vs_floor": (
                        len(registry_service_ids)
                        - OWNER_CORRECTED_REGISTRY_COUNT),
                    "reconciliation_note": (
                        f"Source has {len(registry_services)} service rows and "
                        f"{len(registry_service_ids)} unique IDs; delta "
                        f"{len(registry_services) - OWNER_CORRECTED_REGISTRY_COUNT:+d} "
                        f"rows / "
                        f"{len(registry_service_ids) - OWNER_CORRECTED_REGISTRY_COUNT:+d} "
                        f"IDs versus the owner-corrected "
                        f"{OWNER_CORRECTED_REGISTRY_COUNT}-service count."),
                },
                "quota_feed_model_records": len(model_recs),
                "endpoint_database": {
                    "source": "ops/quota/endpoints-db.csv",
                    "rows": endpoint_summary["source_rows"],
                    "unique_endpoint_model_pairs": endpoint_summary[
                        "registered_endpoint_models"],
                    "provider_labels": endpoint_summary[
                        "registered_provider_labels"],
                },
            },
            "registry_model_records": len(model_recs),
            "distinct_providers": len({r.get("provider")
                                       for r in model_recs}),
            "families": len(providers),
            "families_direct": len(providers) - (1 if "g4f" in fams else 0),
            "g4f_children": len(fams.get("g4f", [])),
            "live_verified_families": live_verified,
            "historical_api_verified_families": live_verified,
            "rate_limit_events": len(events),
            "families_populated": len([p for p in providers
                                       if p["population"]["state"]
                                       == "populated"]),
            "families_gap": len([p for p in providers
                                 if p["population"]["state"] == "gap"]),
            "records_populated": sum(
                1 for p in providers for r in p["records"]
                if r.get("populated")),
            "records_total": len(model_recs),
            "population": {
                "providers_total": len({r.get("provider")
                                        for r in model_recs}),
                "providers_populated": len({
                    r["provider"] for p in providers
                    for r in p["records"] if r.get("populated")}),
                "providers_gap": len({r.get("provider")
                                      for r in model_recs}) - len({
                    r["provider"] for p in providers
                    for r in p["records"] if r.get("populated")}),
                "families_total": len(providers),
                "families_populated": len([p for p in providers
                                           if p["population"]["state"]
                                           == "populated"]),
                "families_gap": len([p for p in providers
                                     if p["population"]["state"]
                                     == "gap"]),
            },
            "activity_evidence": {
                "fresh_measurement_epoch": FRESH_MEASUREMENT_EPOCH,
                "historical_operational_snapshots": (
                    HISTORICAL_OPERATIONAL_SNAPSHOTS),
            },
            "catalogue_growth": {
                "registered": {
                    "model_quota_records": len(model_recs),
                    "quota_record_providers": len({
                        r.get("provider") for r in model_recs}),
                    "endpoint_models": endpoint_summary[
                        "registered_endpoint_models"],
                    "endpoint_provider_labels": endpoint_summary[
                        "registered_provider_labels"],
                },
                "mapped": {
                    "endpoint_models": endpoint_summary[
                        "mapped_endpoint_models"],
                    "model_quota_records": endpoint_summary[
                        "mapped_quota_records"],
                    "service_families": len(set(fams) & set(static_by_family)),
                    "endpoint_mapping_source_kinds": endpoint_summary[
                        "mapped_source_kinds"],
                },
                "dispatchable": {
                    "qualified_routes": FRESH_MEASUREMENT_EPOCH[
                        "fresh_quota_qualified_routes"],
                    "evidence_state": "not_proven_by_public_projection",
                    "evidence_as_of": FRESH_MEASUREMENT_EPOCH["epoch_at"],
                    "required": "fresh provider-origin evidence for exact "
                    "provider×model×account alias, current $0 entitlement, "
                    "remaining>0, unit, window/reset, and observed_at",
                    "meaning": "Zero routes had fresh quota evidence in this "
                    "dated epoch; fleet counts and historical activity are "
                    "reported in separate dated snapshots.",
                },
                "transacting": {
                    "current_success_receipts": None,
                    "evidence_state": "not_measured",
                    "reason": "The public feed carries no current receipt "
                    "counter; see activity_evidence for the separate dated "
                    "ledger measurement.",
                },
                "historical": {
                    "api_verified_families": live_verified,
                    "meaning": "Prior census qualification only; current "
                    "entitlement, remaining quota, dispatchability, and "
                    "transactions each require fresh evidence.",
                },
            },
        },
        "providers": providers,
        "quota_counter_reconciliation": counter_reconciliation,
        "quota_transport_audit": quota_transport_audit(root, providers),
        "events": {
            "schema": events_doc.get("schema"),
            "source": "ops/quota/rate-limit-events.json",
            "events": events,
        },
        "gaps": [
            "OpenRouter free-model request counts may render from the public "
            "allowlist as credential-selected-key values with account identity "
            "unverified; they do not establish exact account binding, $0 "
            "entitlement, model-specific admission, or dispatchability. Other "
            "account and monetary values remain private.",
            "families with no census row carry census=null - their "
            "allocation state is not-established, not zero.",
            "endpoint mappings establish catalogue linkage only; they do "
            "not establish current account entitlement, remaining quota, "
            "dispatchability, or inference success.",
            "historical API-verified families are prior qualification "
            "evidence, not current quota or current transaction evidence.",
            "fresh-measurement zero counts are scoped to their dated evidence "
            "epoch and activity window; historical operational snapshots "
            "retain separate dates and denominators.",
        ],
    }
    return feed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    feed = build(a.root)
    out = Path(a.out) if a.out else Path(a.root) / "ops/quota/swarm-feed.json"
    out.write_text(json.dumps(feed, indent=1) + "\n")
    print("wrote", out, feed["summary"])


if __name__ == "__main__":
    main()
