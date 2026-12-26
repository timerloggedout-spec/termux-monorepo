#!/usr/bin/env python3
"""Generate a live GitHub Actions runner-plane census."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

API_ROOT = "https://api.github.com"


def git_text(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def next_link(header: str) -> str | None:
    for part in header.split(","):
        match = re.search(r'<([^>]+)>;\s*rel="next"', part)
        if match:
            return match.group(1)
    return None


def api_pages(url: str, token: str) -> Iterable[dict[str, Any]]:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "termux-monorepo-runner-plane-census",
    }
    current: str | None = url
    while current:
        request = urllib.request.Request(current, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
                link_header = response.headers.get("Link", "")
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"GitHub API returned {error.code}: {body}") from error
        yield payload
        current = next_link(link_header)


def parse_time(value: str | None) -> dt.datetime | None:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[round((len(ordered) - 1) * quantile)], 3)


def block_lines(source: str, key: str) -> list[str]:
    lines = source.splitlines()
    start = next((i for i, line in enumerate(lines) if re.match(rf"^{re.escape(key)}:\s*", line)), None)
    if start is None:
        return []
    block = [lines[start]]
    for line in lines[start + 1 :]:
        if line.strip() and not line.startswith((" ", "\t", "#")):
            break
        block.append(line)
    return block


def extract_runs_on(source: str) -> list[str]:
    lines = source.splitlines()
    values: list[str] = []
    for index, line in enumerate(lines):
        match = re.match(r"^(\s*)runs-on:\s*(.*)$", line)
        if not match:
            continue
        indent = len(match.group(1))
        value = match.group(2).strip()
        if value:
            values.append(value.strip("'\""))
            continue
        for child in lines[index + 1 :]:
            if not child.strip():
                continue
            item = re.match(r"^(\s*)-\s*(.+)$", child)
            if item and len(item.group(1)) > indent:
                values.append(item.group(2).strip().strip("'\""))
                continue
            if len(child) - len(child.lstrip()) <= indent:
                break
    return sorted(set(values))


def extract_triggers(source: str) -> tuple[list[str], list[str]]:
    lines = source.splitlines()
    start = next((i for i, line in enumerate(lines) if re.match(r"^(?:on|['\"]on['\"]):\s*", line)), None)
    if start is None:
        return [], []
    first = re.sub(r"^(?:on|['\"]on['\"]):\s*", "", lines[start]).strip()
    events: list[str] = []
    crons: list[str] = []
    if first.startswith("["):
        events.extend(item.strip().strip("'\"") for item in first.strip("[]").split(",") if item.strip())
    for line in lines[start + 1 :]:
        if line.strip() and not line.startswith((" ", "\t", "#")):
            break
        event = re.match(r"^\s{2}([A-Za-z0-9_-]+):", line)
        if event and event.group(1) != "inputs":
            events.append(event.group(1))
        cron = re.search(r"cron:\s*['\"]([^'\"]+)['\"]", line)
        if cron:
            crons.append(cron.group(1))
    return sorted(set(events)), sorted(set(crons))


def classify_runner(labels: list[str], source: str) -> str:
    searchable = " ".join(labels).lower()
    detected: set[str] = set()
    if "blacksmith" in searchable:
        detected.add("blacksmith-managed")
    if "self-hosted" in searchable:
        detected.add("self-hosted-runner")
    if re.search(r"\b(?:ubuntu|windows|macos)-", searchable):
        detected.add("github-hosted")
    dynamic = any(("$" in label and "{" in label) for label in labels)
    if dynamic:
        literals = re.findall(
            r"\b(?:ubuntu-[a-z0-9.-]+|windows-[a-z0-9.-]+|macos-[a-z0-9.-]+|blacksmith-[a-z0-9.-]+|self-hosted)\b",
            source.lower(),
        )
        if any(value.startswith("blacksmith-") for value in literals):
            detected.add("blacksmith-managed")
        if "self-hosted" in literals:
            detected.add("self-hosted-runner")
        if any(re.match(r"^(?:ubuntu|windows|macos)-", value) for value in literals):
            detected.add("github-hosted")
    if len(detected) > 1:
        return "mixed"
    if detected:
        return next(iter(detected))
    if dynamic:
        return "dynamic"
    return "custom-or-unresolved" if labels else "no-runs-on"


def classify_execution_plane(path: str, labels: list[str], source: str) -> str:
    if "gravitee-selfhost" in path.lower():
        return "fleet-self-host"
    return classify_runner(labels, source)


def concurrency_policy(source: str) -> dict[str, Any] | None:
    block = block_lines(source, "concurrency")
    if not block:
        return None
    text = "\n".join(block)
    group = re.search(r"^\s+group:\s*(.+)$", text, re.MULTILINE)
    cancel = re.search(r"^\s+cancel-in-progress:\s*(true|false)\s*$", text, re.MULTILINE)
    return {
        "group": group.group(1).strip().strip("'\"") if group else None,
        "cancel_in_progress": cancel.group(1).lower() == "true" if cancel else None,
    }


def workflow_files(ref: str) -> dict[str, str]:
    listing = git_text("ls-tree", "-r", "--name-only", ref, "--", ".github/workflows")
    result: dict[str, str] = {}
    for path in listing.splitlines():
        if path.lower().endswith((".yml", ".yaml")):
            try:
                result[path] = subprocess.check_output(["git", "show", f"{ref}:{path}"], text=True)
            except subprocess.CalledProcessError:
                continue
    return result


def run_summary(records: list[dict[str, Any]], window_days: int = 7) -> dict[str, Any]:
    events: Counter[str] = Counter()
    conclusions: Counter[str] = Counter()
    latest: tuple[dt.datetime, dict[str, Any]] | None = None
    for run in records:
        events[run.get("event") or "unknown"] += 1
        conclusions[run.get("conclusion") or run.get("status") or "unknown"] += 1
        created = parse_time(run.get("created_at"))
        if created and (latest is None or created > latest[0]):
            latest = (created, run)
    return {
        "runs_7d": len(records),
        "runs_per_day": round(len(records) / window_days, 3),
        "success_count": conclusions.get("success", 0),
        "failure_count": conclusions.get("failure", 0),
        "cancelled_count": conclusions.get("cancelled", 0),
        "active_or_other_count": sum(v for k, v in conclusions.items() if k not in {"success", "failure", "cancelled"}),
        "event_counts": dict(sorted(events.items())),
        "last_run_at": latest[0].isoformat() if latest else None,
        "last_run_event": latest[1].get("event") if latest else None,
        "last_run_conclusion": latest[1].get("conclusion") if latest else None,
    }


def job_metrics(records: list[dict[str, Any]], base: str, token: str, sample_size: int = 3) -> dict[str, Any]:
    selected = sorted(records, key=lambda item: item.get("created_at") or "", reverse=True)[:sample_size]
    queue_values: list[float] = []
    duration_values: list[float] = []
    fetch_errors = 0
    runs_without_jobs = 0
    latest_jobs: list[dict[str, Any]] = []
    for index, run in enumerate(selected):
        try:
            pages = list(api_pages(f"{base}/actions/runs/{run['id']}/jobs?per_page=100", token))
            jobs = [job for page in pages for job in page.get("jobs", [])]
        except RuntimeError:
            fetch_errors += 1
            continue
        if index == 0:
            latest_jobs = jobs
        if not jobs:
            runs_without_jobs += 1
            continue
        starts = [parse_time(job.get("started_at")) for job in jobs]
        starts = [value for value in starts if value]
        completes = [parse_time(job.get("completed_at")) for job in jobs]
        completes = [value for value in completes if value]
        created = parse_time(run.get("created_at"))
        if starts and created:
            first_start = min(starts)
            queue_values.append(max(0.0, (first_start - created).total_seconds()))
            if completes:
                duration_values.append(max(0.0, (max(completes) - first_start).total_seconds()))
    return {
        "job_sample_runs": len(selected),
        "job_sample_started_runs": len(queue_values),
        "job_runs_without_jobs": runs_without_jobs,
        "job_fetch_errors": fetch_errors,
        "job_queue_p50_seconds": percentile(queue_values, 0.5),
        "job_queue_p90_seconds": percentile(queue_values, 0.9),
        "job_duration_p50_seconds": percentile(duration_values, 0.5),
        "job_duration_p90_seconds": percentile(duration_values, 0.9),
        "latest_run_job_count": len(latest_jobs),
        "latest_run_runner_names": sorted({job.get("runner_name") for job in latest_jobs if job.get("runner_name")}),
        "latest_run_job_labels": sorted({label for job in latest_jobs for label in (job.get("labels") or [])}),
    }


def pair(first: Any, second: Any) -> str:
    left = first if first is not None else "—"
    right = second if second is not None else "—"
    return f"{left}/{right}"


def assignment_recommendation(row: dict[str, Any]) -> dict[str, Any]:
    plane = row.get("runner_plane")
    physical = row.get("physical_runner_plane")
    runs = int(row.get("runs_7d") or 0)
    failures = int(row.get("failure_count") or 0)
    cache = bool(row.get("cache_actions"))
    p90 = row.get("job_duration_p90_seconds")
    failure_rate = round(failures / runs, 3) if runs else None

    if plane == "fleet-self-host":
        recommended = "fleet-self-host"
        status = "established"
        rationale = "Owner-defined service surface; retain the Gravitee selfhost reference and its cache/state handoff."
    elif physical == "blacksmith-managed":
        recommended = "blacksmith"
        status = "established"
        rationale = "Current workflow uses a Blacksmith-managed runner; capture trial quota and matched performance receipts."
    elif physical == "self-hosted-runner":
        recommended = "review-required"
        status = "owner-mapping-required"
        rationale = "Self-hosted runner label requires owner mapping to the fleet self-host service definition."
    elif physical == "github-hosted":
        if runs and failure_rate is not None and failure_rate > 0.2:
            recommended = "github-hosted"
            status = "stabilize-before-migration"
            rationale = "Failure history exceeds 20%; stabilize reliability before changing runner plane."
        elif runs >= 3 and cache and p90 is not None and p90 >= 300:
            recommended = "blacksmith"
            status = "trial-candidate"
            rationale = "Long-running cache-enabled workload; compare against Blacksmith with matched inputs and quota receipt."
        elif runs >= 3 and p90 is not None and p90 >= 600:
            recommended = "blacksmith"
            status = "trial-candidate"
            rationale = "Long-duration compute workload; compare against Blacksmith with matched inputs and quota receipt."
        else:
            recommended = "github-hosted"
            status = "retain-incumbent"
            rationale = "Short, low-volume, or orchestration workload; preserve the incumbent pending measured benefit."
    else:
        recommended = "review-required"
        status = "owner-review"
        rationale = "Runner label, workflow registration, or execution plane requires owner mapping."

    return {
        "recommended_plane": recommended,
        "recommendation_status": status,
        "assignment_rationale": rationale,
        "quota_gate": "account-trial-receipt-pending" if recommended == "blacksmith" else "not-applicable",
        "cache_signal": "actions-cache-detected" if cache else "cache-not-detected",
        "failure_rate": failure_rate,
    }


def cell(value: Any) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, list):
        value = ", ".join(str(item) for item in value)
    if isinstance(value, dict):
        value = json.dumps(value, sort_keys=True)
    return str(value).replace("|", r"\|").replace("\n", " ")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--ref", default="origin/master")
    parser.add_argument("--window-days", type=int, default=7)
    parser.add_argument("--output-dir", default="docs/ops/runner-plane-census")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN or GH_TOKEN is required")
    if "/" not in args.repository:
        raise SystemExit("--repository must use owner/name form")

    now = dt.datetime.now(dt.timezone.utc)
    start_date = (now.date() - dt.timedelta(days=args.window_days)).isoformat()
    end_date = now.date().isoformat()
    owner, name = args.repository.split("/", 1)
    base = f"{API_ROOT}/repos/{owner}/{name}"

    workflow_pages = list(api_pages(f"{base}/actions/workflows?per_page=100", token))
    workflow_total = workflow_pages[0].get("total_count", 0) if workflow_pages else 0
    workflows = [item for page in workflow_pages for item in page.get("workflows", [])]

    all_run_query = urllib.parse.urlencode({
        "per_page": 100,
        "created": f"{start_date}..{end_date}",
    })
    all_run_pages = list(api_pages(f"{base}/actions/runs?{all_run_query}", token))
    all_run_total = all_run_pages[0].get("total_count", 0) if all_run_pages else 0

    run_events = [
        "push", "pull_request", "pull_request_target", "workflow_run",
        "workflow_dispatch", "schedule", "issue_comment", "repository_dispatch",
        "release", "merge_group", "create", "delete", "check_run", "check_suite",
        "pull_request_review", "pull_request_review_comment", "deployment",
        "deployment_status", "status", "discussion", "discussion_comment",
        "watch", "fork", "gollum", "page_build", "public", "registry_package",
        "workflow_job",
    ]
    run_records_by_id: dict[int, dict[str, Any]] = {}
    run_event_totals: dict[str, int] = {}
    run_event_complete: dict[str, bool] = {}
    for event in run_events:
        query = urllib.parse.urlencode({
            "per_page": 100,
            "created": f"{start_date}..{end_date}",
            "event": event,
        })
        event_pages = list(api_pages(f"{base}/actions/runs?{query}", token))
        event_total = event_pages[0].get("total_count", 0) if event_pages else 0
        event_records = [item for page in event_pages for item in page.get("workflow_runs", [])]
        run_event_totals[event] = event_total
        run_event_complete[event] = len(event_records) >= event_total
        for item in event_records:
            run_records_by_id[int(item["id"])] = item
    run_records = list(run_records_by_id.values())
    run_total = sum(run_event_totals.values())

    files = workflow_files(args.ref)
    by_path = {item.get("path"): item for item in workflows}
    runs_by_id: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for run in run_records:
        if run.get("workflow_id") is not None:
            runs_by_id[int(run["workflow_id"])].append(run)

    rows: list[dict[str, Any]] = []
    missing_files: list[str] = []
    for workflow in workflows:
        path = workflow.get("path") or ""
        source = files.get(path)
        if source is None:
            missing_files.append(path)
            parsed = {
                "runner_labels": [],
                "runner_plane": "registered-file-missing",
                "physical_runner_plane": "unknown",
                "triggers": [],
                "schedule_crons": [],
                "concurrency": None,
                "timeout_minutes": [],
                "cache_actions": False,
                "workload_topology": "unclassified",
            }
            file_status = "registered-file-missing"
        else:
            labels = extract_runs_on(source)
            triggers, crons = extract_triggers(source)
            timeouts = sorted({int(v) for v in re.findall(r"^\s+timeout-minutes:\s*(\d+)", source, re.MULTILINE)})
            parsed = {
                "runner_labels": labels,
                "runner_plane": classify_execution_plane(path, labels, source),
                "physical_runner_plane": classify_runner(labels, source),
                "triggers": triggers,
                "schedule_crons": crons,
                "concurrency": concurrency_policy(source),
                "timeout_minutes": timeouts,
                "cache_actions": bool(re.search(r"uses:\s*actions/cache(?:/|@)", source)),
                "workload_topology": "fleet-self-host-service-surface" if "gravitee-selfhost" in path.lower() else "standard",
            }
            file_status = "present"
        row = {
            "workflow_id": workflow.get("id"),
            "name": workflow.get("name"),
            "path": path,
            "state": workflow.get("state"),
            "file_status": file_status,
            **parsed,
            **run_summary(runs_by_id.get(int(workflow["id"]), []), args.window_days),
            **job_metrics(runs_by_id.get(int(workflow["id"]), []), base, token),
        }
        rows.append(row)

    unregistered_files: list[str] = []
    for path, source in files.items():
        if path in by_path:
            continue
        unregistered_files.append(path)
        labels = extract_runs_on(source)
        triggers, crons = extract_triggers(source)
        name_match = re.search(r"^name:\s*(.+)$", source, re.MULTILINE)
        rows.append({
            "workflow_id": None,
            "name": name_match.group(1).strip().strip("'\"") if name_match else Path(path).name,
            "path": path,
            "state": "unregistered",
            "file_status": "yaml-file-unregistered",
            "runner_labels": labels,
            "runner_plane": classify_execution_plane(path, labels, source),
            "physical_runner_plane": classify_runner(labels, source),
            "triggers": triggers,
            "schedule_crons": crons,
            "concurrency": concurrency_policy(source),
            "timeout_minutes": sorted({int(v) for v in re.findall(r"^\s+timeout-minutes:\s*(\d+)", source, re.MULTILINE)}),
            "cache_actions": bool(re.search(r"uses:\s*actions/cache(?:/|@)", source)),
            "workload_topology": "fleet-self-host-service-surface" if "gravitee-selfhost" in path.lower() else "standard",
            **run_summary([], args.window_days),
            **job_metrics([], base, token),
        })

    known_ids = {int(item["id"]) for item in workflows if item.get("id") is not None}
    orphan_ids = sorted(set(runs_by_id) - known_ids)
    for workflow_id in orphan_ids:
        records = runs_by_id[workflow_id]
        latest = max(records, key=lambda item: item.get("created_at") or "")
        rows.append({
            "workflow_id": workflow_id,
            "name": latest.get("name") or "Historical workflow",
            "path": None,
            "state": "historical",
            "file_status": "run-history-without-current-registration",
            "runner_labels": [],
            "runner_plane": "historical-unmapped",
            "physical_runner_plane": "unknown",
            "triggers": [],
            "schedule_crons": [],
            "concurrency": None,
            "timeout_minutes": [],
            "cache_actions": False,
            "workload_topology": "unclassified",
            **run_summary(records, args.window_days),
            **job_metrics(records, base, token),
        })

    for row in rows:
        row.update(assignment_recommendation(row))

    rows.sort(key=lambda row: (str(row.get("name") or "").lower(), str(row.get("workflow_id") or "")))
    runner_counts = dict(sorted(Counter(row["runner_plane"] for row in rows).items()))
    recommendation_counts = dict(sorted(Counter(row["recommended_plane"] for row in rows).items()))
    sample_start = min((r.get("created_at") for r in run_records if r.get("created_at")), default=None)
    sample_end = max((r.get("created_at") for r in run_records if r.get("created_at")), default=None)
    pagination_complete = all(run_event_complete.values()) and len(run_records) >= all_run_total
    inventory_sha = git_text("rev-parse", args.ref)

    summary = {
        "registered_workflow_count": len(workflows),
        "registered_workflow_api_total": workflow_total,
        "active_workflow_count": sum(1 for item in workflows if item.get("state") == "active"),
        "disabled_workflow_count": sum(1 for item in workflows if item.get("state") != "active"),
        "workflow_yaml_file_count": len(files),
        "registered_workflow_missing_file_count": len(missing_files),
        "yaml_file_unregistered_count": len(unregistered_files),
        "historical_run_only_workflow_count": len(orphan_ids),
        "job_sampled_workflow_count": sum(1 for row in rows if row.get("job_sample_runs", 0) > 0),
        "job_fetch_errors_total": sum(row.get("job_fetch_errors", 0) for row in rows),
        "runner_plane_counts": runner_counts,
        "recommended_plane_counts": recommendation_counts,
        "run_api_total_count": run_total,
        "run_all_events_api_total_count": all_run_total,
        "run_event_partition_coverage": round(run_total / all_run_total, 4) if all_run_total else 1.0,
        "run_records_returned": len(run_records),
        "run_records_unique_count": len(run_records_by_id),
        "run_pagination_complete": pagination_complete,
        "run_event_api_totals": run_event_totals,
        "run_window_days": args.window_days,
        "run_window_start_date": start_date,
        "run_window_end_date": end_date,
        "run_sample_start": sample_start,
        "run_sample_end": sample_end,
    }
    report = {
        "schema_version": "1.0",
        "repository": args.repository,
        "inventory_ref": args.ref,
        "inventory_sha": inventory_sha,
        "snapshot_at": now.isoformat(),
        "summary": summary,
        "missing_registered_workflow_files": sorted(missing_files),
        "unregistered_yaml_files": sorted(unregistered_files),
        "workflows": rows,
    }

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y-%m-%d")
    json_path = output_dir / f"runner-plane-census-{stamp}.json"
    markdown_path = output_dir / f"runner-plane-census-{stamp}.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# GitHub Actions runner-plane census — {stamp}",
        "",
        f"- Repository: {args.repository}",
        f"- Inventory ref: {args.ref} at {inventory_sha}",
        f"- Snapshot: {now.isoformat()}",
        f"- Run window: {start_date} through {end_date} UTC",
        f"- Registered workflows: {len(workflows)} (API total {workflow_total})",
        f"- Workflow YAML files: {len(files)}",
        f"- Registered workflows with missing files: {len(missing_files)}",
        f"- YAML files without an Actions registration: {len(unregistered_files)}",
        f"- Historical run-only workflow IDs: {len(orphan_ids)}",
        f"- Run records returned: {len(run_records)} / API-reported {run_total}; pagination complete: {pagination_complete}",
        f"- Run sample timestamps: {sample_start or '—'} to {sample_end or '—'}",
        "",
        "## Runner-plane distribution",
        "",
        "| Runner plane | Workflows |",
        "|---|---:|",
    ]
    for plane, count in runner_counts.items():
        lines.append(f"| {cell(plane)} | {count} |")
    lines.extend([
        "",
        "## Workflow inventory",
        "",
        "| ID | Workflow | State | File status | Execution plane | Physical runner plane | runs-on | Triggers | Cron | Runs 7d | Job samples | Job queue p50/p90 s | Job duration p50/p90 s | Failures | Timeout min | Concurrency | Cache |",
        "|---:|---|---|---|---|---|---|---|---|---|---:|---|---|---:|---|---|---|---|",
    ])
    for row in rows:
        queue = pair(row.get("job_queue_p50_seconds"), row.get("job_queue_p90_seconds"))
        duration = pair(row.get("job_duration_p50_seconds"), row.get("job_duration_p90_seconds"))
        concurrency = row.get("concurrency") or {}
        concurrency_text = f"group={concurrency.get('group')};cancel={concurrency.get('cancel_in_progress')}" if concurrency else "—"
        values = [
            cell(row.get("workflow_id")),
            cell(row.get("name")),
            cell(row.get("state")),
            cell(row.get("file_status")),
            cell(row.get("runner_plane")),
            cell(row.get("physical_runner_plane")),
            cell(row.get("runner_labels")),
            cell(row.get("triggers")),
            cell(row.get("schedule_crons")),
            cell(row.get("runs_7d")),
            cell(row.get("job_sample_started_runs")),
            cell(queue),
            cell(duration),
            cell(row.get("failure_count")),
            cell(row.get("timeout_minutes")),
            cell(concurrency_text),
            "yes" if row.get("cache_actions") else "—",
        ]
        lines.append("| " + " | ".join(values) + " |")
    lines.extend([
        "",
        "## Recommended per-workflow assignment",
        "",
        "| ID | Workflow | Current plane | Recommended plane | Status | Rationale | Runs 7d | Failures | Cache | Job p90 s | Quota gate |",
        "|---:|---|---|---|---|---|---:|---:|---|---:|---|",
    ])
    for row in rows:
        lines.append("| " + " | ".join([
            cell(row.get("workflow_id")),
            cell(row.get("name")),
            cell(row.get("runner_plane")),
            cell(row.get("recommended_plane")),
            cell(row.get("recommendation_status")),
            cell(row.get("assignment_rationale")),
            cell(row.get("runs_7d")),
            cell(row.get("failure_count")),
            cell(row.get("cache_signal")),
            cell(row.get("job_duration_p90_seconds")),
            cell(row.get("quota_gate")),
        ]) + " |")
    lines.extend([
        "",
        "## Interpretation",
        "",
        "- Job queue latency uses workflow created_at to the first job started_at across the latest three runs per workflow.",
        "- Job duration uses the first job started_at to the last job completed_at across the same sample. Runner names and labels are recorded from the latest run.",
        "- Run frequency uses live Actions API records returned for the selected date window; API totals and pagination coverage are recorded above.",
        "- Dynamic runner expressions and missing workflow files remain explicit inventory states for operator review.",
        "- Gravitee selfhost is the owner-defined fleet self-host execution plane; its physical runner is GitHub-hosted ubuntu-latest and its APIM stack is ephemeral.",
        "",
        "Generated by scripts/ops/runner_plane_census.py.",
    ])
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"summary": summary, "json_path": str(json_path), "markdown_path": str(markdown_path)}, indent=2))


if __name__ == "__main__":
    main()
