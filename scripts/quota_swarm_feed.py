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
projection withholds account values by design, so remaining/used
stay null there and the census evidence class says what is known.
stdlib only.

Usage: python3 scripts/quota_swarm_feed.py [--root .] [--out PATH]
"""
import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

OWNER_REFERENCE_SERVICE_FLOOR = 172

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


def fam_of(rec_id):
    return str(rec_id).split(".")[0]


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


def build(root):
    reg = load(root, "ops/quota/registry.json") or {}
    census = load(root, "ops/quota/allocation-verification.json") or {}
    status = load(root, "docs/ops/generated/quota-status.json") or {}
    series = load(root, "ops/quota/usage-series.json") or {}
    events_doc = load(root, "ops/quota/rate-limit-events.json") or {}

    cen_by_fam = {}
    for row in census.get("rows", []):
        cen_by_fam[str(row.get("provider"))] = row
    # census names the google family 'gemini'/'jules'; registry ids use
    # 'gemini' for model records already - alias google-family rows.
    read_by_id = {}
    for r in status.get("readings", []):
        read_by_id[r.get("resource_id")] = r
    pts_by_key = {}
    for axis in (series.get("axes") or {}).values():
        for s in axis:
            if s.get("points"):
                pts_by_key.setdefault(s.get("key"), s)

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
            endpoint_mapping = endpoint_by_record.get(rec["id"], {})
            records.append({
                "id": rec["id"],
                "provider": rec.get("provider"),
                "metric": rec.get("metric"),
                "limit": rec.get("limit"),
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
                "readings": {
                    "status": rd.get("status"),
                    "used": rd.get("used"),
                    "remaining": None,
                    "evidence_status": rd.get("evidence_status"),
                    "horizon": rd.get("horizon"),
                    "observed_at": rd.get("observed_at"),
                } if rd else None,
                "usage_series": pts_by_key.get(rec["id"])
                or pts_by_key.get(fam),
                "populated": bool(
                    pts_by_key.get(rec["id"]) or pts_by_key.get(fam)
                    or (bool(rd)
                        and (rd.get("status") not in (None, "unknown")
                             or rd.get("used") is not None
                             or rd.get("observed_at")))),
            })
        fam_bases = set()
        for r in records:
            rdg = r.get("readings") or {}
            if rdg and (rdg.get("status") not in (None, "unknown")
                        or rdg.get("used") is not None
                        or rdg.get("observed_at")):
                fam_bases.add("readings")
            if r.get("usage_series"):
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
                    "owner_reference_floor": OWNER_REFERENCE_SERVICE_FLOOR,
                    "row_delta_vs_floor": (
                        len(registry_services) - OWNER_REFERENCE_SERVICE_FLOOR),
                    "unique_id_delta_vs_floor": (
                        len(registry_service_ids)
                        - OWNER_REFERENCE_SERVICE_FLOOR),
                    "reconciliation_note": (
                        f"Source has {len(registry_services)} service rows and "
                        f"{len(registry_service_ids)} unique IDs; delta "
                        f"{len(registry_services) - OWNER_REFERENCE_SERVICE_FLOOR:+d} "
                        f"rows / "
                        f"{len(registry_service_ids) - OWNER_REFERENCE_SERVICE_FLOOR:+d} "
                        f"IDs versus the owner-stated "
                        f"{OWNER_REFERENCE_SERVICE_FLOOR}-service floor."),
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
        "events": {
            "schema": events_doc.get("schema"),
            "source": "ops/quota/rate-limit-events.json",
            "events": events,
        },
        "gaps": [
            "readings used/remaining are null in the public projection "
            "by design (account values withheld); per-provider "
            "remaining/usage render only where the census or a usage "
            "series establishes them.",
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
