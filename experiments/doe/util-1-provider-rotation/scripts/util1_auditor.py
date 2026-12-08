#!/usr/bin/env python3
"""util-1 auditor: read desk-feed dispatch stamps, emit EXPERIMENT records.
Bench is read from the registry at run time (DOE-FAMILY rule 6: routes
re-verified, never pinned). Unstamped dispatches are flagged, not scored.
"""
import argparse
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


def bench():
    """Return the provider bench from the live registry without pinning it."""
    try:
        reg = json.loads(REG.read_text())
        if isinstance(reg, list):
            rows = reg
        else:  # quota.registry.v2: services[]; tolerate providers[] too
            rows = reg.get("services") or reg.get("providers") or []
        return sorted({(r.get("provider") or r.get("id") or r.get("name"))
                       for r in rows if isinstance(r, dict)} - {None})
    except Exception:
        return []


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


def temporal_event_to_dispatch(event):
    """Project one Temporal provider observation into the existing util-1 input shape."""
    if not isinstance(event, dict):
        return None, "invalid_temporal_event"
    if event.get("doe_campaign_id") != "util-1-provider-rotation":
        return None, "other_campaign"
    outcome = event.get("outcome")
    unit = (
        event.get("experiment_instance_key")
        or event.get("instance_key")
        or event.get("task_id")
        or event.get("event_id")
    )
    if outcome == "skipped":
        return None, "provider_invocation_skipped"
    if outcome == "unknown":
        return None, "activity_outcome_unknown"
    if outcome not in {"success", "failed", "error"}:
        return None, "invalid_provider_outcome"
    row = {
        "id": unit,
        "provider": event.get("provider_id"),
        "selection_reason": event.get("selection_reason"),
        "ts": event.get("dispatch_ts"),
        "provider_outcome": outcome,
        "event_id": event.get("event_id"),
        "provider_metrics": event.get("provider_metrics"),
    }
    for key in (
        "model_id", "requested_model_id", "model_id_reason", "protocol",
        "workflow_id", "run_id", "run_attempt", "temporal_workflow_id",
        "request_id", "doe_campaign_id", "experiment_instance_key", "instance_key",
        "agent_id", "task_id", "source_sha", "error_class", "data_class",
        "started_at", "ended_at", "input_tokens", "output_tokens", "total_tokens",
        "quota_tokens", "usage_cost", "latency_ms", "time_to_first_token_ms",
        "tokens_per_second",
    ):
        if event.get(key) is not None:
            row[key] = event[key]
    return row, None


def read_temporal_observations(source):
    """Read provider-observation/v1 JSONL from a file or stdin."""
    if source == "-":
        lines = sys.stdin
    else:
        lines = pathlib.Path(source).open(encoding="utf-8")
    events = []
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid Temporal JSONL at line {line_number}: {exc.msg}") from None
        if not isinstance(event, dict):
            raise ValueError(f"Temporal JSONL line {line_number} must contain an object")
        events.append(event)
    if source != "-":
        lines.close()
    return events


def main(argv=None):
    """Audit desk dispatches and Temporal provider observations into existing experiment records."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--temporal-observations", help="provider-observation/v1 JSONL file or '-' for stdin")
    args = parser.parse_args(argv)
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
    known = set(bench())
    scored, flagged = [], []
    temporal_events = read_temporal_observations(args.temporal_observations) if args.temporal_observations else []
    temporal_counts = {"ingested": 0, "skipped": 0, "unknown": 0, "ignored_campaign": 0, "duplicates": 0}
    seen_event_ids = set()
    seen_dispatches = {}
    for index, existing in enumerate(dispatches):
        if isinstance(existing, dict):
            identity = (
                existing.get("provider"), existing.get("ts"), existing.get("selection_reason"),
                existing.get("experiment_instance_key") or existing.get("instance_key") or existing.get("id"),
            )
            seen_dispatches[identity] = index
    for event in temporal_events:
        event_id = event.get("event_id") if isinstance(event, dict) else None
        if event_id and event_id in seen_event_ids:
            temporal_counts["duplicates"] += 1
            continue
        if event_id:
            seen_event_ids.add(event_id)
        row, reason = temporal_event_to_dispatch(event)
        if row is not None:
            identity = (
                row.get("provider"), row.get("ts"), row.get("selection_reason"),
                row.get("experiment_instance_key") or row.get("instance_key") or row.get("id"),
            )
            existing_index = seen_dispatches.get(identity)
            if existing_index is None:
                seen_dispatches[identity] = len(dispatches)
                dispatches.append(row)
            else:
                dispatches[existing_index].update({key: value for key, value in row.items() if value is not None})
            temporal_counts["ingested"] += 1
        elif reason == "other_campaign":
            temporal_counts["ignored_campaign"] += 1
        elif reason == "provider_invocation_skipped":
            temporal_counts["skipped"] += 1
            flagged.append({"unit": event.get("event_id"), "reason": reason})
        elif reason == "activity_outcome_unknown":
            temporal_counts["unknown"] += 1
            flagged.append({"unit": event.get("event_id"), "reason": reason})
        else:
            flagged.append({"unit": event.get("event_id"), "reason": reason})
    for d in dispatches:
        if not isinstance(d, dict):
            continue
        stamp = {k: d.get(k) for k in ("provider", "selection_reason", "ts")}
        if not stamp["provider"] or not stamp["selection_reason"] or not stamp["ts"]:
            flagged.append({"unit": d.get("id"), "reason": "missing_stamp"})
            continue
        scored.append({
            "schema": "EXPERIMENT", "campaign_id": "util-1-provider-rotation",
            "unit": d.get("id"), "provider": stamp["provider"],
            "in_registry": stamp["provider"] in known if known else None,
            "selection_reason": stamp["selection_reason"],
            "ts": stamp["ts"],
            **{key: d[key] for key in (
                "model_id", "requested_model_id", "model_id_reason", "protocol",
                "workflow_id", "run_id", "run_attempt", "temporal_workflow_id",
                "request_id", "doe_campaign_id", "experiment_instance_key", "instance_key",
                "event_id", "provider_outcome", "error_class", "data_class",
                "started_at", "ended_at", "agent_id", "task_id", "source_sha",
            ) if d.get(key) is not None},
            "responses": {k: d.get(k) for k in
                          ("first_pass_success", "rework_cycles", "dispatch_to_pr_wall_time", "stalled_action_required")},
            "usage": {k: d.get(k) for k in (
                "input_tokens", "output_tokens", "total_tokens", "quota_tokens",
                "usage_cost", "latency_ms", "time_to_first_token_ms", "tokens_per_second",
            ) if d.get(k) is not None},
            "provider_metrics": _safe_provider_metrics(d),
            "status": "scored" if d.get("first_pass_success") is not None else "awaiting_outcome"})
    summary = {"campaign_id": "util-1-provider-rotation",
               "audited_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "bench_size": len(known), "scored": len(scored), "flagged": len(flagged),
               "temporal_observations": temporal_counts}
    (OUT / "SUMMARY.json").write_text(json.dumps(summary, indent=1) + "\n")
    (OUT / "latest-audit.json").write_text(json.dumps(
        {"summary": summary, "scored": scored, "flagged": flagged}, indent=1) + "\n")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
