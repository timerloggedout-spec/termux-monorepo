#!/usr/bin/env python3
"""Post completed workflow receipts to their Rule-12 owning FLY channel."""
from __future__ import annotations
import argparse, json, os, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

POSTER = "github-actions-workflows"
PROVENANCE_FIELDS = ("inference_provider", "model", "doe_pool_tournament_arm", "context_available", "routing", "prompt_tool_refs")
WORKFLOW_CHANNELS = {
    "⚙️ Dispatch Executor (admitted -> claim + fire)": "FLY-001",
    "Dispatch stamp fan-out": "FLY-001",
    "dispatch-watchdog": "FLY-001",
    "project-task-dispatch": "FLY-001",
    "flywheel-comms-feed": "FLY-003",
    "Provider invoke (inference batch)": "FLY-013",
    "Prnvider availability cnntinuity": "FLY-013",
    "Provider batch production contracts": "FLY-013",
    "🧭 Build Arm Census (#5151)": "FLY-013",
}
CHANNEL_FILES = {"FLY-003": "ops/tracking/backup-relays.jsonl",
                 "FLY-013": "docs/ops/flywheel-comms/channels/doe-stress-test.jsonl"}
CHANNEL_SCOPE_TERMS = {
    "FLY-001": ("que dispatch", "queue"),
    "FLY-003": ("backup", "export"),
    "FLY-013": ("endpoint diagnostics", "stress tests"),
}
QUE_CHANNEL_ISSUE = 5641

def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def api_request(repo: str, token: str, method: str, path: str, body: dict | None = None) -> tuple[Any, dict]:
    url = "https://api.github.com/repos/" + repo + path
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Authorization", "Bearer " + token)
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read()
        return (json.loads(raw) if raw else None), dict(response.headers.items())

def load_registry(path: Path) -> dict:
    registry = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(registry, dict):
        raise ValueError("Registry root must be an object")
    channels, peers = registry.get("channels"), registry.get("peers")
    if (not isinstance(channels, list) or not isinstance(peers, list)
            or any(not isinstance(row, dict) for row in channels)
            or any(not isinstance(peer, dict) for peer in peers)):
        raise ValueError("Registry channels/peers shape is invalid")
    return registry

def resolve_channel(registry: dict, workflow: str) -> tuple[str, dict | None, dict | None]:
    channel_id = WORKFLOW_CHANNELS.get(workflow)
    if channel_id is None:
        raise ValueError("workflow is outside the wired set: " + workflow)
    peer = next((p for p in registry["peers"] if p.get("name") == POSTER), None)
    row = next((c for c in registry["channels"] if c.get("id") == channel_id), None)
    return channel_id, row, peer

def authorization_reasons(channel_id: str, row: dict | None, peer: dict | None) -> list[str]:
    reasons = []
    if row is None:
        reasons.append("owning channel Registry row is missing")
    if peer is None:
        reasons.append("poster peer github-actions-workflows is missing from Registry peers")
    elif peer.get("status") != "registered" or channel_id not in peer.get("channels", []):
        reasons.append("poster peer is absent or unregistered in Registry channel enrollment")
    if row is None:
        return reasons
    scope = str(row.get("scope") or "").strip().lower()
    expected_scope = CHANNEL_SCOPE_TERMS.get(channel_id, ())
    if not scope:
        reasons.append("channel scope is missing")
    elif expected_scope and not any(term in scope for term in expected_scope):
        reasons.append("channel scope does not match the workflow routing surface")
    if POSTER not in row.get("participants", []):
        reasons.append("poster github-actions-workflows is absent from channel participants")
    if "workflow_receipt" not in row.get("post_classes", []):
        reasons.append("workflow_receipt is absent from channel post_classes")
    if row.get("status") in ("reserved", "retired"):
        reasons.append("channel lifecycle status is " + str(row.get("status")))
    return reasons

def clean_stamp(value: Any) -> str:
    if isinstance(value, list):
        value = ";".join(str(item) for item in value if str(item).strip())
    return " ".join(str(value).replace("\x00", " ").split())[:500]

def load_provenance(directory: Path, run: dict) -> dict[str, str]:
    run_id, attempt = str(run.get("id", "")), str(run.get("run_attempt", ""))
    candidates = [directory / "workflow-provenance.json"] + list(directory.glob("**/workflow-provenance.json"))
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            payload = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict) and (str(payload.get("run_id")) == run_id
                and str(payload.get("run_attempt")) == attempt
                and payload.get("schema") == "workflow-provenance/v1"
                and payload.get("workflow") == run.get("name")):
            stamps = payload.get("stamps")
            if isinstance(stamps, dict):
                result = {}
                for field in PROVENANCE_FIELDS:
                    value = clean_stamp(stamps.get(field, ""))
                    result[field] = value or "UNDECLARED_AT_SOURCE_DISPATCH"
                return result
    reason = "UNDECLARED_AT_SOURCE_DISPATCH (matching provenance artifact unavailable)"
    return {field: reason for field in PROVENANCE_FIELDS}

def build_receipt(run: dict, provenance: dict[str, str]) -> dict:
    workflow, run_id, attempt = str(run.get("name") or "").strip(), run.get("id"), run.get("run_attempt")
    conclusion, head = run.get("conclusion"), run.get("head_sha")
    if not workflow or not run_id or not attempt or not conclusion or not head:
        raise ValueError("workflow_run payload lacks workflow, run id/attempt, conclusion, or head SHA")
    if not isinstance(head, str) or len(head) != 40 or any(char not in "0123456789abcdef" for char in head.lower()):
        raise ValueError("workflow_run head SHA is malformed")
    missing = [field for field in PROVENANCE_FIELDS if not str(provenance.get(field, "")).strip()]
    if missing:
        raise ValueError("provenance fields are incomplete: " + ", ".join(missing))
    return {"workflow": workflow, "run_id": int(run_id), "run_attempt": int(attempt),
            "conclusion": str(conclusion), "head": str(head),
            "provenance": {field: provenance[field] for field in PROVENANCE_FIELDS}, "at": utc_now()}

def marker(receipt: dict) -> str:
    return "workflow-receipt:" + str(receipt["run_id"]) + ":" + str(receipt["run_attempt"])

def issue_comment_exists(repo: str, token: str, issue: int, needle: str) -> bool:
    page = 1
    while True:
        rows, headers = api_request(repo, token, "GET", f"/issues/{issue}/comments?per_page=100&page={page}")
        if not rows:
            return False
        if any(needle in str(row.get("body", "")) for row in rows):
            return True
        if 'rel="next"' not in headers.get("Link", ""):
            return False
        page += 1

def append_issue_comment(repo: str, token: str, issue: int, body: str, dedupe_marker: str) -> bool:
    if issue_comment_exists(repo, token, issue, dedupe_marker):
        return False
    api_request(repo, token, "POST", f"/issues/{issue}/comments", {"body": body})
    return True

def append_jsonl(path: Path, record: dict, dedupe_key: tuple[str, str]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                old = json.loads(line)
            except json.JSONDecodeError:
                continue
            if str(old.get("run_id")) == dedupe_key[0] and str(old.get("run_attempt")) == dedupe_key[1]:
                return False
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
    return True

def receipt_body(channel_id: str, receipt: dict) -> str:
    provenance = " ; ".join(f"{key}={receipt['provenance'][key]}" for key in PROVENANCE_FIELDS)
    return (f"workflow_receipt · channel={channel_id} · workflow={receipt['workflow']} "
            f"· run_id={receipt['run_id']} · attempt={receipt['run_attempt']} "
            f"· conclusion={receipt['conclusion']} · head={receipt['head']} · provenance[{provenance}]")

def defect_record(channel_id: str, workflow: str, run: dict, reasons: list[str]) -> dict:
    return {"ts": utc_now(), "from": POSTER, "event": "workflow_receipt_rejected", "channel": channel_id,
            "workflow": workflow, "run_id": run.get("id"), "run_attempt": run.get("run_attempt"),
            "head": run.get("head_sha"), "reasons": reasons, "rule": "Rule 12"}

def post_defect(repo: str, token: str, root: Path, channel_id: str, workflow: str, run: dict, reasons: list[str]) -> None:
    record = defect_record(channel_id, workflow, run, reasons)
    body = "workflow_receipt_rejected · " + json.dumps(record, sort_keys=True, separators=(",", ":")) + " · defect_stamp=Rule-12 <!-- workflow-receipt-defect:" + str(run.get("id")) + ":" + str(run.get("run_attempt")) + " -->"
    if channel_id == "FLY-001":
        append_issue_comment(repo, token, QUE_CHANNEL_ISSUE, body,
                             "workflow-receipt-defect:" + str(run.get("id")) + ":" + str(run.get("run_attempt")))
    else:
        append_jsonl(root / CHANNEL_FILES.get(channel_id, "ops/tracking/workflow-receipt-defects.jsonl"),
                     record, (str(run.get("id")), str(run.get("run_attempt"))))

def post_receipt(repo: str, token: str, root: Path, channel_id: str, receipt: dict) -> bool:
    body, dedupe = receipt_body(channel_id, receipt), marker(receipt)
    if channel_id == "FLY-001":
        return append_issue_comment(repo, token, QUE_CHANNEL_ISSUE, body + f"\n\n<!-- {dedupe} -->", dedupe)
    target = CHANNEL_FILES.get(channel_id)
    if target is None:
        raise ValueError("channel has no configured append-only store: " + channel_id)
    common = {"workflow": receipt["workflow"], "run_id": receipt["run_id"], "run_attempt": receipt["run_attempt"],
              "conclusion": receipt["conclusion"], "head": receipt["head"], "provenance": receipt["provenance"]}
    if channel_id == "FLY-003":
        record = {"kind": "workflow_receipt", "at": receipt["at"], **common}
    else:
        record = {"ts": receipt["at"], "from": POSTER, "event": "workflow_receipt", "body": body, **common}
    return append_jsonl(root / target, record, (str(receipt["run_id"]), str(receipt["run_attempt"])))

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", default=os.environ.get("GITHUB_EVENT_PATH"))
    parser.add_argument("--registry", default="docs/ops/flywheel-comms/REGISTRY.json")
    parser.add_argument("--provenance-dir", default="/tmp/workflow-provenance")
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    if not args.event:
        parser.error("--event or GITHUB_EVENT_PATH is required")
    repo, token = os.environ.get("GITHUB_REPOSITORY", ""), os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not repo or not token:
        raise SystemExit("GITHUB_REPOSITORY and GH_TOKEN are required")
    root = Path(args.root)
    payload = json.loads(Path(args.event).read_text(encoding="utf-8"))
    run = payload.get("workflow_run", {})
    workflow = str(run.get("name") or "")
    channel_id = WORKFLOW_CHANNELS.get(workflow)
    if channel_id is None:
        raise SystemExit("unwired workflow; no receipt emitted: " + workflow)
    try:
        registry = load_registry(root / args.registry)
    except (OSError, json.JSONDecodeError, ValueError, TypeError, AttributeError) as exc:
        post_defect(repo, token, root, channel_id, workflow, run, ["Registry unavailable or malformed: " + str(exc)])
        return 2
    resolved_channel, row, _peer = resolve_channel(registry, workflow)
    reasons = authorization_reasons(resolved_channel, row, _peer)
    if reasons:
        post_defect(repo, token, root, resolved_channel, workflow, run, reasons)
        print(json.dumps({"status": "rejected", "channel": resolved_channel, "reasons": reasons}))
        return 2
    provenance = load_provenance(Path(args.provenance_dir), run)
    try:
        receipt = build_receipt(run, provenance)
    except ValueError as exc:
        post_defect(repo, token, root, resolved_channel, workflow, run, ["workflow run payload invalid: " + str(exc)])
        return 2
    created = post_receipt(repo, token, root, resolved_channel, receipt)
    print(json.dumps({"status": "posted" if created else "duplicate", "channel": resolved_channel,
                      "run_id": receipt["run_id"], "run_attempt": receipt["run_attempt"]}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
