#!/usr/bin/env python3
"""util-1 auditor: read desk-feed dispatch stamps, emit EXPERIMENT records.
Bench is read from the registry at run time (DOE-FAMILY rule 6: routes
re-verified, never pinned). Unstamped dispatches are flagged, not scored.
"""
import csv
import datetime
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
FEED = ROOT / "apps/help-wanted-dashboard/data/desk-feed.json"
REG = ROOT / "ops/quota/registry.json"
OUT = ROOT / "experiments/doe/util-1-provider-rotation/records"

_METRIC_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]{0,127}$")
_METRIC_DENY = re.compile(r"(?:secret|credential|authorization|api[_-]?key|prompt|completion|request[_-]?body|response[_-]?body|header|cookie)", re.I)
_METRIC_UNIT = re.compile(r"^[A-Za-z0-9 _./%-]{1,48}$")
_ISO_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
_ENDPOINT_MAPPING_PATHS = (
    "ops/quota/endpoint-mappings.csv",
    "ops/quota/endpoints-db.csv",
)
_DISPATCH_ROUTE_FIELDS = (
    "registry_service_id", "service_id", "provider_service_id", "endpoint_id", "route_id",
)


def _registry_rows():
    """Read current registry services while keeping route rows available."""
    try:
        reg = json.loads(REG.read_text())
        if isinstance(reg, list):
            rows = reg
        elif isinstance(reg, dict):  # quota.registry.v2; tolerate providers[] too
            rows = reg.get("services") or reg.get("providers") or []
        else:
            rows = []
        return [row for row in rows if isinstance(row, dict)]
    except (OSError, json.JSONDecodeError):
        return []


def _provider_label(row):
    label = row.get("provider") or row.get("id") or row.get("name")
    return label.strip() if isinstance(label, str) and label.strip() else None


def _quota_record_provider_map():
    """Load only unambiguous provider identities from exact quota_record joins."""
    grouped = {}
    for relative_path in _ENDPOINT_MAPPING_PATHS:
        path = ROOT / relative_path
        try:
            with path.open(newline="", encoding="utf-8") as source:
                reader = csv.DictReader(source)
                fields = set(reader.fieldnames or ())
                if not {"provider", "quota_record"}.issubset(fields):
                    continue
                for row in reader:
                    quota_record = (row.get("quota_record") or "").strip()
                    provider = (row.get("provider") or "").strip()
                    if not quota_record or not provider:
                        continue
                    entry = grouped.setdefault(quota_record, {
                        "providers": set(), "source_files": set(),
                    })
                    entry["providers"].add(provider)
                    entry["source_files"].add(relative_path)
        except (OSError, csv.Error, UnicodeError):
            continue
    return {
        quota_record: {
            "provider": next(iter(entry["providers"])),
            "source_files": sorted(entry["source_files"]),
        }
        for quota_record, entry in grouped.items()
        if len(entry["providers"]) == 1
    }


def _identity_context():
    """Join registry service IDs to quota records; leave unmapped labels verbatim."""
    rows = _registry_rows()
    quota_map = _quota_record_provider_map()
    service_entries = {}
    label_entries = {}
    members = set()
    known_labels = set()
    for row in rows:
        label = _provider_label(row)
        if label:
            known_labels.add(label)
        raw_service_id = row.get("id")
        service_id = raw_service_id.strip() if isinstance(raw_service_id, str) else None
        mapping = quota_map.get(service_id) if service_id else None
        member = mapping["provider"] if mapping else label
        if not member:
            continue
        entry = {"member": member, "row": row, "service_id": service_id, "mapping": mapping}
        members.add(member)
        if service_id:
            service_entries.setdefault(service_id, []).append(entry)
        if label:
            label_entries.setdefault(label, []).append(entry)
    by_service_id = {
        service_id: entries[0]
        for service_id, entries in service_entries.items()
        if len(entries) == 1
    }
    label_members = {}
    for label, entries in label_entries.items():
        targets = {entry["member"] for entry in entries}
        if len(targets) == 1:
            label_members[label] = next(iter(targets))
    return {
        "rows": rows,
        "quota_map": quota_map,
        "by_service_id": by_service_id,
        "label_entries": label_entries,
        "label_members": label_members,
        "members": members,
        "known_labels": known_labels,
    }


def _mapping_provenance(entries, member):
    mapped = [entry for entry in entries if entry.get("mapping")]
    if not mapped:
        return None
    return {
        "canonical_provider": member,
        "quota_records": sorted({entry["service_id"] for entry in mapped if entry.get("service_id")}),
        "source_files": sorted({
            source for entry in mapped for source in entry["mapping"]["source_files"]
        }),
    }


def _row_member(row, context):
    raw_service_id = row.get("id")
    service_id = raw_service_id.strip() if isinstance(raw_service_id, str) else None
    entry = context["by_service_id"].get(service_id) if service_id else None
    if entry:
        return entry["member"]
    label = _provider_label(row)
    return context["label_members"].get(label, label) if label else None


def bench():
    """Return provider members resolved by exact Registry-to-quota-record joins."""
    return sorted(_identity_context()["members"])


def _provider_route_catalog(context):
    """Expose routes when a mapped provider label differs from its canonical identity."""
    alias_members = {
        entry["member"]
        for entries in context["label_entries"].values()
        for entry in entries
        if _provider_label(entry["row"]) != entry["member"]
    }
    routes = {}
    for row in context["rows"]:
        member = _row_member(row, context)
        if member not in alias_members:
            continue
        label = _provider_label(row)
        raw_service_id = row.get("id")
        service_id = raw_service_id.strip() if isinstance(raw_service_id, str) else None
        entry = context["by_service_id"].get(service_id) if service_id else None
        route = {"provider_member": member}
        if service_id:
            route["service_id"] = service_id
        if label:
            route["registry_provider"] = label
        for source_key, target_key in (
            ("lane", "lane"), ("metric", "metric"), ("source", "source"), ("live", "live"),
        ):
            value = row.get(source_key)
            if isinstance(value, str) and value:
                route[target_key] = value
        for key in ("limit", "limit_diagnostic", "reset", "unit", "window", "zone"):
            if key in row:
                route[key] = row[key]
        if entry:
            provenance = _mapping_provenance([entry], member)
            if provenance:
                route["identity_mapping"] = provenance
        routes.setdefault(member, []).append(route)
    return {
        member: sorted(items, key=lambda item: item.get("service_id", "").casefold())
        for member, items in routes.items()
    }


def _provider_identity(dispatch, context):
    for key in _DISPATCH_ROUTE_FIELDS:
        value = dispatch.get(key)
        if not isinstance(value, str) or not value.strip():
            continue
        service_id = value.strip()
        entry = context["by_service_id"].get(service_id)
        if entry:
            return (
                entry["member"], service_id, key,
                _mapping_provenance([entry], entry["member"]),
            )
    label = dispatch.get("provider")
    if not isinstance(label, str) or not label.strip():
        return label, None, None, None
    label = label.strip()
    member = context["label_members"].get(label, label)
    entries = context["label_entries"].get(label, [])
    basis = "provider" if label in context["known_labels"] else None
    return member, None, basis, _mapping_provenance(entries, member)


def _route_provenance(dispatch):
    keys = (
        "registry_service_id", "service_id", "provider_service_id", "endpoint_id",
        "route_id", "route", "route_label", "model_id", "protocol", "workflow_id",
    )
    return {
        key: dispatch[key]
        for key in keys
        if isinstance(dispatch.get(key), str) and len(dispatch[key]) <= 512
    }


def _safe_provider_metrics(dispatch):
    """Project scalar provider metrics with provenance; exclude arbitrary payloads.

    Accepted inputs are provider_metrics/metrics mappings. Values must be
    numeric scalars or objects containing a numeric value. Optional unit and
    source timestamp metadata are retained; strings and nested payloads are
    never copied as metric values.
    """
    projected = {}
    timestamp_map = dispatch.get("metric_timestamps")
    if not isinstance(timestamp_map, dict):
        timestamp_map = {}
    fallback_timestamp = dispatch.get("source_timestamp") or dispatch.get("observed_at")
    for source_key in ("provider_metrics", "metrics"):
        source = dispatch.get(source_key)
        if not isinstance(source, dict):
            continue
        for raw_name, raw_metric in source.items():
            if not isinstance(raw_name, str) or not _METRIC_NAME.fullmatch(raw_name):
                continue
            if _METRIC_DENY.search(raw_name):
                continue
            metric = raw_metric if isinstance(raw_metric, dict) else {"value": raw_metric}
            value = metric.get("value")
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            if isinstance(value, float) and not math.isfinite(value):
                continue
            entry = {"value": value, "provenance": "provider_reported"}
            unit = metric.get("unit")
            if isinstance(unit, str) and _METRIC_UNIT.fullmatch(unit) and not _METRIC_DENY.search(unit):
                entry["unit"] = unit
            source_timestamp = (
                metric.get("source_timestamp")
                or metric.get("timestamp")
                or metric.get("observed_at")
                or timestamp_map.get(raw_name)
                or fallback_timestamp
            )
            if isinstance(source_timestamp, str) and _ISO_TIMESTAMP.fullmatch(source_timestamp):
                entry["source_timestamp"] = source_timestamp
            projected[raw_name] = entry
    return projected


def main():
    """Audit desk dispatches and persist evidence-backed experiment records."""
    OUT.mkdir(parents=True, exist_ok=True)
    feed = json.loads(FEED.read_text()) if FEED.exists() else {}
    dispatches = []
    if isinstance(feed, dict):
        # desk-feed/v1.3 shape: stamps live at traversals[].provider_usage[]
        for trav in feed.get("traversals", []) or []:
            if not isinstance(trav, dict):
                continue
            unit = trav.get("entry") or trav.get("id") or trav.get("name")
            for row in trav.get("provider_usage", []) or []:
                if isinstance(row, dict):
                    dispatches.append({**row, "id": row.get("id") or unit})
        # forward-compat: a future top-level dispatches list wins if present
        if isinstance(feed.get("dispatches"), list) and feed["dispatches"]:
            dispatches = feed["dispatches"]
    identity = _identity_context()
    known = set(identity["members"])
    known_labels = identity["known_labels"]
    scored, flagged = [], []
    for d in dispatches:
        if not isinstance(d, dict):
            continue
        stamp = {k: d.get(k) for k in ("provider", "selection_reason", "ts")}
        if not stamp["provider"] or not stamp["ts"]:
            flagged.append({"unit": d.get("id"), "reason": "missing_stamp"})
            continue
        provider_member, provider_route_id, member_basis, member_mapping = _provider_identity(d, identity)
        record = {
            "schema": "EXPERIMENT", "campaign_id": "util-1-provider-rotation",
            "unit": d.get("id"), "provider": stamp["provider"],
            "provider_member": provider_member,
            "in_registry": stamp["provider"] in known_labels if known_labels else None,
            "selection_reason": stamp["selection_reason"],
            "ts": stamp["ts"],
            **{key: d[key] for key in (
                "model_id", "protocol", "workflow_id", "run_id", "run_attempt",
                "temporal_workflow_id", "request_id", "doe_campaign_id",
                "experiment_instance_key", "instance_key",
            ) if d.get(key) is not None},
            "responses": {k: d.get(k) for k in
                          ("first_pass_success", "rework_cycles", "dispatch_to_pr_wall_time", "stalled_action_required")},
            "usage": {k: d.get(k) for k in (
                "input_tokens", "output_tokens", "total_tokens", "quota_tokens",
                "usage_cost", "latency_ms", "time_to_first_token_ms", "tokens_per_second",
            ) if d.get(k) is not None},
            "provider_metrics": _safe_provider_metrics(d),
            "status": "scored" if d.get("first_pass_success") is not None else "awaiting_outcome",
        }
        if member_basis:
            record["provider_member_basis"] = member_basis
        if provider_route_id:
            record["provider_route_id"] = provider_route_id
        if member_mapping:
            record["provider_member_mapping"] = member_mapping
        route_provenance = _route_provenance(d)
        if route_provenance:
            record["route_provenance"] = route_provenance
        scored.append(record)
    bench_members = sorted(known)
    provider_pool = {"member_count": len(bench_members), "member_ids": bench_members}
    route_metadata = _provider_route_catalog(identity)
    if route_metadata:
        provider_pool["route_metadata"] = route_metadata
    summary = {"campaign_id": "util-1-provider-rotation",
               "audited_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "bench_size": len(known), "provider_pool": provider_pool,
               "scored": len(scored), "flagged": len(flagged)}
    (OUT / "SUMMARY.json").write_text(json.dumps(summary, indent=1) + "\n")
    (OUT / "latest-audit.json").write_text(json.dumps(
        {"summary": summary, "scored": scored, "flagged": flagged}, indent=1) + "\n")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
