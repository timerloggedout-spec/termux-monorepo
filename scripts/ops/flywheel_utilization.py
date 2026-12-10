#!/usr/bin/env python3
"""Read-only observer for registry-driven Flywheel utilization evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY = ROOT / "docs/ops/flywheel-comms/REGISTRY.json"
REQUIRED_CHANNEL_FIELDS = (
    "id", "name", "store_repo", "path", "format", "participants",
    "cadence", "owner_seat", "status",
)
VALID_STATUSES = {"proposed", "established", "retired"}
RESULTS = {"PASS", "DRIFT", "DEFECT", "UNKNOWN"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _ref(source: str, path: str, digest: str | None) -> dict[str, str | None]:
    return {"source": source, "ref": path, "sha256": digest}


def _check(status: str, reason: str, evidence: list[dict[str, str | None]], confidence: str = "high") -> dict[str, Any]:
    return {"status": status, "reason": reason, "confidence": confidence, "evidence": evidence}


def _registry_fields(format_text: str) -> list[str]:
    match = re.search(r"\{([^{}]+)\}", format_text)
    if not match:
        return []
    return [part.strip().strip("`'") for part in match.group(1).split(",") if part.strip()]


def _expected_path(path: str) -> str:
    return path.split(" (", 1)[0].strip()


def _path_matches(expected: str, observed: str) -> bool:
    expected = expected.strip()
    observed = observed.strip()
    if expected.endswith("/"):
        return observed == expected.rstrip("/") or observed.startswith(expected)
    return observed == expected


def _ratio_metric(numerator: int | None, denominator: int | None, status: str, missing_reason: str) -> dict[str, Any]:
    if status == "UNKNOWN":
        return {"status": "UNKNOWN", "numerator": None, "denominator": None, "ratio": None, "note": missing_reason}
    if denominator == 0:
        return {"status": "PASS", "numerator": 0, "denominator": 0, "ratio": None, "note": "N/A (zero denominator)"}
    return {
        "status": status,
        "numerator": numerator,
        "denominator": denominator,
        "ratio": round(numerator / denominator, 6) if numerator is not None and denominator else None,
        "note": "Unthresholded observed ratio; retain as a shadow score.",
    }


def _event_stats(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    if "events" not in data or not isinstance(data.get("events"), list):
        unknown = _ratio_metric(None, None, "UNKNOWN", "Runtime event telemetry is absent or malformed.")
        return unknown, {"status": "UNKNOWN", "reason": "Runtime event telemetry is absent or malformed."}
    events = data["events"]
    if any(not isinstance(item, dict) or not isinstance(item.get("eligible"), bool) for item in events):
        unknown = _ratio_metric(None, None, "UNKNOWN", "Eligible-event proof is incomplete.")
        return unknown, {"status": "UNKNOWN", "reason": "Eligible-event proof is incomplete."}
    eligible = [item for item in events if item["eligible"]]
    if any(not isinstance(item.get("actioned"), bool) for item in eligible):
        unknown = _ratio_metric(None, None, "UNKNOWN", "Action proof is incomplete for eligible events.")
        return unknown, {"status": "UNKNOWN", "reason": "Action proof is incomplete for eligible events."}
    actioned = sum(1 for item in eligible if item["actioned"])
    metric = _ratio_metric(actioned, len(eligible), "PASS", "")
    return metric, {"status": "PASS", "reason": "Eligible events and action outcomes are observable."}


def _cadence_stats(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    cadence = data.get("cadence")
    if not isinstance(cadence, dict):
        unknown = _ratio_metric(None, None, "UNKNOWN", "Cadence runtime proof is absent.")
        return unknown, {"status": "UNKNOWN", "reason": "Cadence runtime proof is absent."}
    expected = cadence.get("expected_cycles")
    observed = cadence.get("observed_cycles")
    proof_ok = bool(cadence.get("expected_proof_ref")) and bool(cadence.get("observed_proof_ref"))
    counts_ok = all(isinstance(value, int) and not isinstance(value, bool) and value >= 0 for value in (expected, observed))
    if not proof_ok or not counts_ok:
        unknown = _ratio_metric(None, None, "UNKNOWN", "Expected and observed cycles require runtime proof.")
        return unknown, {"status": "UNKNOWN", "reason": "Expected and observed cycles require runtime proof."}
    misses = max(expected - observed, 0)
    status = "DEFECT" if misses else "PASS"
    metric = _ratio_metric(observed, expected, "PASS", "")
    return metric, {
        "status": status,
        "reason": "Proven expected reader cycles were missed." if misses else "No proven cadence misses in this window.",
        "expected_cycles": expected,
        "observed_cycles": observed,
        "proven_misses": misses,
    }


def _request_stats(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    requests = data.get("requests")
    if not isinstance(requests, list):
        unknown = _ratio_metric(None, None, "UNKNOWN", "Request due/answer telemetry is absent.")
        return unknown, {"status": "UNKNOWN", "reason": "Request due/answer telemetry is absent."}
    if any(not isinstance(item, dict) or not isinstance(item.get("due"), bool) for item in requests):
        unknown = _ratio_metric(None, None, "UNKNOWN", "Request due-state proof is incomplete.")
        return unknown, {"status": "UNKNOWN", "reason": "Request due-state proof is incomplete."}
    due = [item for item in requests if item["due"]]
    if any(not isinstance(item.get("answered"), bool) for item in due):
        unknown = _ratio_metric(None, None, "UNKNOWN", "Answer proof is incomplete for due requests.")
        return unknown, {"status": "UNKNOWN", "reason": "Answer proof is incomplete for due requests."}
    answered = sum(1 for item in due if item["answered"])
    overdue = len(due) - answered
    metric = _ratio_metric(answered, len(due), "PASS", "")
    status = "DEFECT" if overdue else "PASS"
    return metric, {
        "status": status,
        "reason": "Due requests remain unanswered." if overdue else "No overdue requests are evidenced.",
        "due_requests": len(due),
        "answered_requests": answered,
        "overdue_requests": overdue,
    }


def _overall(checks: dict[str, dict[str, Any]], review_flags: list[dict[str, Any]]) -> str:
    statuses = [item["status"] for item in checks.values()]
    statuses.extend(item["status"] for item in review_flags)
    for status in ("DEFECT", "DRIFT", "UNKNOWN"):
        if status in statuses:
            return status
    return "PASS"


def _channel_report(
    row: dict[str, Any],
    observation: Any,
    registry_sha: str,
    observations_sha: str | None,
    source_sha: str,
    window: str,
    id_counts: dict[str, int],
    confirmation_target_available: bool,
) -> dict[str, Any]:
    channel_id = str(row.get("id", "UNKNOWN"))
    registry_ref = f"docs/ops/flywheel-comms/REGISTRY.json#channels/{channel_id}"
    row_evidence = [_ref("registry", registry_ref, registry_sha)]
    is_object = isinstance(observation, dict)
    data = observation if is_object else {}

    missing = [field for field in REQUIRED_CHANNEL_FIELDS if field not in row]
    string_fields = ("name", "store_repo", "path", "format", "cadence", "owner_seat")
    malformed = (
        not re.fullmatch(r"FLY-\d{3}", str(row.get("id", "")))
        or any(not isinstance(row.get(field), str) or not row.get(field) for field in string_fields)
        or not isinstance(row.get("participants"), list)
        or not row.get("participants")
        or any(not isinstance(participant, str) or not participant for participant in row.get("participants", []))
        or row.get("status") not in VALID_STATUSES
        or id_counts.get(channel_id, 0) > 1
    )
    if missing or malformed:
        registration = _check("DEFECT", "Registry row fails the required registration shape.", row_evidence)
    else:
        registration = _check("PASS", "Registry row satisfies the required registration shape.", row_evidence)

    obs_ref = lambda suffix: _ref("observations", f"observations.channels.{channel_id}.{suffix}", observations_sha)
    snapshot = data.get("source_snapshot") if is_object else None
    records = snapshot.get("records") if isinstance(snapshot, dict) else None
    if not isinstance(records, list):
        schema = _check("UNKNOWN", "Source records were not supplied for schema inspection.", [obs_ref("source_snapshot.records")], "low")
    else:
        required = _registry_fields(str(row.get("format", "")))
        valid = all(isinstance(record, dict) for record in records)
        if required:
            valid = valid and all(set(required).issubset(record) for record in records if isinstance(record, dict))
        schema = _check(
            "PASS" if valid else "DEFECT",
            "Source records match the declared object shape." if valid else "Source records conflict with the declared schema.",
            [obs_ref("source_snapshot.records"), *row_evidence],
        )

    if row.get("status") != "established":
        protocol = _check("UNKNOWN", "Protocol conformance is evaluated after establishment.", row_evidence, "low")
    elif not isinstance(data.get("protocol_present"), bool):
        protocol = _check("UNKNOWN", "Protocol presence lacks source evidence.", [obs_ref("protocol_present")], "low")
    else:
        present = data["protocol_present"]
        protocol = _check("PASS" if present else "DEFECT", "Protocol source is evidenced." if present else "Established channel protocol source is missing.", [obs_ref("protocol_present"), *row_evidence])

    round_trip = data.get("round_trip")
    participants = row.get("participants", [])
    if not isinstance(round_trip, dict):
        roundtrip_check = _check("UNKNOWN", "Round-trip evidence is absent.", [obs_ref("round_trip")], "low")
    elif not isinstance(records, list):
        roundtrip_check = _check("UNKNOWN", "Source records are required to verify the round trip.", [obs_ref("round_trip"), obs_ref("source_snapshot.records")], "low")
    else:
        message, reply = round_trip.get("message"), round_trip.get("reply")
        complete = all(isinstance(item, dict) and isinstance(item.get("from"), str) and isinstance(item.get("to"), str) for item in (message, reply))
        indexes = [message.get("record_index"), reply.get("record_index")] if complete else []
        index_proof = complete and all(isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(records) for index in indexes)
        records_match = index_proof and all(
            isinstance(records[index], dict)
            and records[index].get("from") == item["from"]
            and records[index].get("to") == item["to"]
            for index, item in zip(indexes, (message, reply))
        )
        valid_roundtrip = complete and records_match and message["from"] in participants and message["to"] in participants and reply["from"] == message["to"] and reply["to"] == message["from"] and message["from"] != message["to"]
        roundtrip_check = _check("PASS" if valid_roundtrip else "DEFECT", "Two registered participants show a directed message and reply in source records." if valid_roundtrip else "Round-trip evidence fails record, participant, or direction checks.", [obs_ref("round_trip"), obs_ref("source_snapshot.records"), *row_evidence])

    if isinstance(records, list) and isinstance(snapshot, dict) and isinstance(snapshot.get("previous_records"), list):
        previous = snapshot["previous_records"]
        append_ok = len(records) >= len(previous) and all(_canonical(old) == _canonical(new) for old, new in zip(previous, records))
        append_only = _check("PASS" if append_ok else "DEFECT", "Earlier records remain an exact prefix." if append_ok else "Earlier records changed or disappeared.", [obs_ref("source_snapshot.previous_records"), obs_ref("source_snapshot.records")])
    else:
        append_only = _check("UNKNOWN", "A prior source snapshot is required to verify append-only integrity.", [obs_ref("source_snapshot.previous_records"), obs_ref("source_snapshot.records")], "low")

    cadence_metric, cadence_result = _cadence_stats(data)
    cadence_evidence = [obs_ref("cadence")]
    cadence_check = _check(cadence_result["status"], cadence_result["reason"], cadence_evidence, "high" if cadence_result["status"] != "UNKNOWN" else "low")
    cadence_details = {key: value for key, value in cadence_result.items() if key not in {"status", "reason"}}
    if cadence_details:
        cadence_check["details"] = cadence_details
    event_metric, event_result = _event_stats(data)
    event_evidence = [obs_ref("events")]
    request_metric, request_result = _request_stats(data)
    request_evidence = [obs_ref("requests")]
    overdue_check = _check(request_result["status"], request_result["reason"], request_evidence, "high" if request_result["status"] != "UNKNOWN" else "low")
    request_details = {key: value for key, value in request_result.items() if key not in {"status", "reason"}}
    if request_details:
        overdue_check["details"] = request_details

    expected_path = _expected_path(str(row.get("path", "")))
    observed_path = data.get("observed_path") if is_object else None
    if not isinstance(observed_path, str):
        path_check = _check("UNKNOWN", "Observed source path is absent.", [obs_ref("observed_path")], "low")
    else:
        path_ok = _path_matches(expected_path, observed_path)
        path_check = _check("PASS" if path_ok else "DRIFT", "Observed source path matches registration." if path_ok else "Observed source path differs from registration.", [obs_ref("observed_path"), *row_evidence])

    routing = data.get("routing_events") if is_object else None
    if not confirmation_target_available:
        routing_check = _check("UNKNOWN", "The active registered confirmation target is unavailable.", row_evidence, "low")
    elif not isinstance(routing, list):
        routing_check = _check("UNKNOWN", "Confirmation routing telemetry is absent.", [obs_ref("routing_events")], "low")
    else:
        confirmations = [item for item in routing if isinstance(item, dict) and item.get("kind") == "confirmation"]
        if any(not isinstance(item, dict) or not isinstance(item.get("kind"), str) for item in routing):
            routing_check = _check("UNKNOWN", "Routing telemetry contains malformed entries.", [obs_ref("routing_events")], "low")
        elif not confirmations:
            routing_check = _check("PASS", "No confirmation misroute is evidenced in this window.", [obs_ref("routing_events")])
        elif any(not isinstance(item.get("route_channel"), str) for item in confirmations):
            routing_check = _check("UNKNOWN", "A confirmation route lacks a destination.", [obs_ref("routing_events")], "low")
        elif any(item["route_channel"] != "FLY-003" for item in confirmations):
            routing_check = _check("DEFECT", "A confirmation was routed outside the registered FLY-003 feed.", [obs_ref("routing_events")])
        else:
            routing_check = _check("PASS", "Confirmations route through the registered FLY-003 feed.", [obs_ref("routing_events")])

    access = data.get("access_check") if is_object else None
    if not isinstance(access, dict) or access.get("live") is not True or not access.get("proof_ref") or not isinstance(access.get("required"), list) or not isinstance(access.get("observed"), list) or any(not isinstance(value, str) for value in access.get("required", []) + access.get("observed", [])):
        permission_check = _check("UNKNOWN", "Permission status requires live access evidence.", [obs_ref("access_check")], "low")
    else:
        missing_access = set(access["required"]) - set(access["observed"])
        permission_check = _check("DEFECT" if missing_access else "PASS", "Live evidence confirms required access." if not missing_access else "Live evidence shows a required access gap.", [obs_ref("access_check")])

    review_input = data.get("semantic_review") if is_object else None
    review_flags: list[dict[str, Any]] = []
    if isinstance(review_input, list):
        for index, item in enumerate(review_input):
            if isinstance(item, dict) and item.get("candidate") is True:
                review_flags.append({
                    "type": "semantic_convention_drift",
                    "status": "DRIFT",
                    "review_required": True,
                    "confidence": "low",
                    "reason": "Ambiguous semantic convention requires human adjudication.",
                    "evidence": [obs_ref(f"semantic_review[{index}]")],
                })
    semantic_status = "DRIFT" if review_flags else ("PASS" if isinstance(review_input, list) else "UNKNOWN")
    semantic_check = _check(semantic_status, "Semantic candidates are queued for human adjudication." if review_flags else ("Review input contains no candidates." if isinstance(review_input, list) else "Semantic review telemetry is absent."), [obs_ref("semantic_review")], "low" if semantic_status != "PASS" else "medium")

    checks = {
        "registration": registration,
        "schema": schema,
        "protocol": protocol,
        "round_trip": roundtrip_check,
        "append_only": append_only,
        "cadence_misses": cadence_check,
        "overdue_requests": overdue_check,
        "path_drift": path_check,
        "confirmation_routing": routing_check,
        "permission_access": permission_check,
        "semantic_convention": semantic_check,
    }
    record_count = len(records) if isinstance(records, list) else None
    event_count = len(data["events"]) if isinstance(data.get("events"), list) else None
    request_count = len(data["requests"]) if isinstance(data.get("requests"), list) else None
    metrics = {
        "event_coverage": event_metric,
        "cadence_coverage": cadence_metric,
        "request_closure": request_metric,
        "raw_volume_context": {"source_records": record_count, "events_observed": event_count, "requests_observed": request_count},
    }
    status = _overall(checks, review_flags)
    return {
        "report_key": {"channel": channel_id, "window": window, "source_sha256": source_sha},
        "name": str(row.get("name", "")),
        "registry_status": str(row.get("status", "unknown")),
        "status": status,
        "checks": checks,
        "metrics": metrics,
        "review_flags": review_flags,
    }


def build_report(registry_bytes: bytes, observations_bytes: bytes | None = None, window: str | None = None) -> dict[str, Any]:
    """Build a deterministic report from already-read, immutable source bytes."""
    registry = json.loads(registry_bytes.decode("utf-8"))
    observations = json.loads(observations_bytes.decode("utf-8")) if observations_bytes is not None else {}
    if not isinstance(registry, dict) or not isinstance(registry.get("channels"), list):
        raise ValueError("registry shape")
    if not isinstance(observations, dict) or not isinstance(observations.get("channels", {}), dict):
        raise ValueError("observations shape")
    selected_window = str(window or observations.get("window") or "unspecified")
    registry_sha = _sha256(registry_bytes)
    observations_sha = _sha256(observations_bytes) if observations_bytes is not None else None
    source_bundle = b"flywheel-utilization/v1\0" + registry_bytes + b"\0" + (observations_bytes or b"")
    source_sha = _sha256(source_bundle)
    active_rows = [row for row in registry["channels"] if isinstance(row, dict) and row.get("status") != "retired"]
    retired_rows = [row for row in registry["channels"] if isinstance(row, dict) and row.get("status") == "retired"]
    ids = [str(row.get("id", "UNKNOWN")) for row in active_rows]
    id_counts = {channel_id: ids.count(channel_id) for channel_id in set(ids)}
    active_fly003 = any(row.get("id") == "FLY-003" for row in active_rows)
    observation_channels = observations.get("channels", {})
    reports = [
        _channel_report(row, observation_channels.get(str(row.get("id", "UNKNOWN"))), registry_sha, observations_sha, source_sha, selected_window, id_counts, active_fly003)
        for row in active_rows
    ]
    reports.sort(key=lambda item: item["report_key"]["channel"])
    retired_history = sorted(
        ({"channel": str(row.get("id", "UNKNOWN")), "name": str(row.get("name", "")), "status": "retired"} for row in retired_rows),
        key=lambda item: item["channel"],
    )
    return {
        "schema_version": 1,
        "observer": "flywheel-utilization/v1",
        "window": selected_window,
        "sources": {
            "registry_sha256": registry_sha,
            "observations_sha256": observations_sha,
            "source_bundle_sha256": source_sha,
        },
        "channels": reports,
        "retired_history": retired_history,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only registry-driven Flywheel utilization observer")
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--observations", type=Path, help="Optional JSON telemetry snapshot; the file is read only")
    parser.add_argument("--window", help="Explicit report window; defaults to the observations window or 'unspecified'")
    args = parser.parse_args(argv)
    try:
        registry_bytes = args.registry.read_bytes()
        observations_bytes = args.observations.read_bytes() if args.observations else None
        report = build_report(registry_bytes, observations_bytes, args.window)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        sys.stderr.write("flywheel observer: source input could not be read or parsed\n")
        return 2
    sys.stdout.write(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
