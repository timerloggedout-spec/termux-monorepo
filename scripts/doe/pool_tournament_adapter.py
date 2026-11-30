#!/usr/bin/env python3
"""Deterministic offline planning and evidence adapter for the GVS5H DoE arena.

The adapter validates existing pool/quota evidence and frozen identities,
then emits Scout requests. It never invokes providers or dispatch machinery.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deepcli"))
from deepcli.observatory.doe import mvt_shuffle  # noqa: E402

_ik_spec = importlib.util.spec_from_file_location(
    "instance_key", Path(__file__).with_name("instance_key.py"))
IK = importlib.util.module_from_spec(_ik_spec)
_ik_spec.loader.exec_module(IK)

PLAN_SCHEMA = "gvs5h-manager-plan/v1"
COHORT_SCHEMA = "gvs5h-manager-cohort/v1"
POOL_SCHEMA = "pool-cadence/v1"
SNAPSHOT_SCHEMA = "ledger-snapshot/v1"
MANAGER_VERSIONS = ("incumbent-native", "gvs5h-ledger-v1")
ALLOWED_STATUSES = {"observed", "running", "passed", "failed", "skipped", "blocked", "superseded"}
PROVENANCE = {"github", "linear", "notion", "hex", "vercel", "forensic", "manual", "other"}
CONFIDENCE = {"high", "medium", "low"}
FEED_MAX_AGE = timedelta(hours=48)
CENSUS_MAX_AGE = timedelta(hours=48)
SNAPSHOT_MAX_AGE = timedelta(seconds=3600)
SPECIALTY_LEDGER = Path("ops/compute/diagnostic/LEDGER.md")
SPECIALTY_LABEL = "agent-loop build (code)"


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"json_read_failed:{path}:{exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"json_object_required:{path}")
    return value


def _parse_ts(value: str, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError(f"timestamp_missing:{label}")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"timestamp_invalid:{label}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"timestamp_timezone_missing:{label}")
    return parsed.astimezone(timezone.utc)


def _check_fresh(value: str, now: datetime, max_age: timedelta, label: str) -> None:
    observed = _parse_ts(value, label)
    age = now.astimezone(timezone.utc) - observed
    if age < timedelta(0):
        raise ValueError(f"timestamp_from_future:{label}")
    if age > max_age:
        raise ValueError(f"{label}_stale")


def _canonical_sha256(value: dict) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _repo_file(repo_root: Path, relative: str, label: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"source_path_invalid:{label}")
    path = (repo_root / candidate).resolve()
    root = repo_root.resolve()
    if root not in path.parents:
        raise ValueError(f"source_path_invalid:{label}")
    if not path.is_file():
        raise ValueError(f"source_file_missing:{label}")
    return path


def _verify_source(repo_root: Path, sources: dict, path_key: str,
                   digest_key: str) -> tuple[Path, str]:
    relative = sources.get(path_key)
    expected = sources.get(digest_key)
    if not relative or not re.fullmatch(r"[0-9a-f]{64}", str(expected or "")):
        raise ValueError(f"source_stamp_missing:{path_key}")
    path = _repo_file(repo_root, relative, path_key)
    actual = _sha256(path)
    if actual != expected:
        raise ValueError(f"source_digest_mismatch:{path_key}")
    return path, actual


def _load_cohort(repo_root: Path, cohort_path: Path) -> dict:
    cohort = _read_json(cohort_path)
    if cohort.get("schema") != COHORT_SCHEMA or cohort.get("cohort_state") != "frozen":
        raise ValueError("cohort_must_be_frozen")
    schema_path = cohort_path.with_name("COHORT.schema.json")
    if not schema_path.is_file():
        schema_path = repo_root / "experiments/doe/gvs5h-manager-version-arena/COHORT.schema.json"
    if not schema_path.is_file():
        raise ValueError("cohort_schema_missing")
    try:
        import jsonschema
        schema = _read_json(schema_path)
        jsonschema.Draft202012Validator(schema).validate(cohort)
    except ImportError as exc:
        raise ValueError("jsonschema_dependency_missing") from exc
    except Exception as exc:
        raise ValueError(f"cohort_schema_invalid:{exc.message if hasattr(exc, 'message') else exc}") from exc
    if not re.fullmatch(r"[0-9a-f]{40}", cohort.get("baseline_sha", "")):
        raise ValueError("baseline_sha_invalid")
    if not re.fullmatch(r"[0-9a-f]{40}", cohort.get("candidate_sha", "")):
        raise ValueError("candidate_sha_invalid")
    if not cohort.get("cohort_id"):
        raise ValueError("cohort_id_missing")
    if not isinstance(cohort.get("randomization_seed"), int) or cohort["randomization_seed"] < 0:
        raise ValueError("randomization_seed_invalid")
    if not isinstance(cohort.get("repetitions"), int) or cohort["repetitions"] < 1:
        raise ValueError("repetitions_invalid")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", cohort.get("cohort_id", "")):
        raise ValueError("cohort_id_invalid")
    tasks = cohort.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("cohort_tasks_empty")
    seen = set()
    for task in tasks:
        task_id = task.get("task_id")
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", task_id) or task_id in seen:
            raise ValueError("task_id_missing_or_duplicate")
        seen.add(task_id)
        if not task.get("capability_class") or not task.get("task_ref"):
            raise ValueError(f"task_reference_missing:{task_id}")
        if not re.fullmatch(r"[0-9a-f]{64}", task.get("task_sha256", "")):
            raise ValueError(f"task_sha256_invalid:{task_id}")
        if not task.get("required_specialties"):
            raise ValueError(f"task_specialties_empty:{task_id}")
    return cohort


def _validate_instance(stamp: dict, label: str) -> None:
    if not isinstance(stamp, dict):
        raise ValueError(f"instance_stamp_missing:{label}")
    for field in ("provider", "model", "role", "moniker", "context"):
        if not isinstance(stamp.get(field), str) or not stamp[field].strip():
            raise ValueError(f"instance_field_missing:{label}:{field}")
    for field in ("system_prompt", "tools"):
        artifact = stamp.get(field)
        if not isinstance(artifact, dict) or not artifact.get("ref"):
            raise ValueError(f"instance_artifact_missing:{label}:{field}")
        if not re.fullmatch(r"[0-9a-f]{64}", artifact.get("sha256", "")):
            raise ValueError(f"instance_artifact_sha_invalid:{label}:{field}")
    expected = IK.instance_key(
        provider=stamp["provider"], model=stamp["model"],
        system_prompt_sha256=stamp["system_prompt"]["sha256"],
        tools_sha256_=stamp["tools"]["sha256"], role=stamp["role"],
        moniker=stamp["moniker"], context=stamp["context"])
    if stamp.get("instance_key") != expected:
        raise ValueError(f"instance_key_mismatch:{label}")


def _specialties(repo_root: Path) -> tuple[dict[str, str], str]:
    path = _repo_file(repo_root, SPECIALTY_LEDGER.as_posix(), "specialty_ledger")
    content = path.read_text(encoding="utf-8")
    assignments: dict[str, str] = {}
    for line in content.splitlines():
        if "| Build-arm set {" not in line or f"**{SPECIALTY_LABEL}**" not in line:
            continue
        match = re.search(r"Build-arm set \{([^}]+)\}", line)
        if not match:
            continue
        for arm_id in match.group(1).split("·"):
            normalized = arm_id.strip()
            if normalized:
                assignments[normalized] = SPECIALTY_LABEL
    if not assignments:
        raise ValueError("specialty_evidence_missing")
    return assignments, _sha256(path)


def _validate_pool(repo_root: Path, feed_path: Path, snapshot_path: Path,
                   now: datetime) -> tuple[dict, dict, dict, dict, dict]:
    feed = _read_json(feed_path)
    if feed.get("schema") != POOL_SCHEMA:
        raise ValueError("pool_schema_invalid")
    _check_fresh(feed.get("generated_at"), now, FEED_MAX_AGE, "feed")
    census = feed.get("census") or {}
    if census.get("fresh") is not True:
        raise ValueError("census_not_fresh")
    _check_fresh(census.get("generated_at"), now, CENSUS_MAX_AGE, "census")
    if census.get("availability_env") != "actions":
        raise ValueError("census_environment_unproven")
    if (feed.get("ledger_read") or {}).get("status") != "available":
        raise ValueError("ledger_snapshot_unavailable")
    sources = feed.get("sources") or {}
    arms_path, arms_digest = _verify_source(repo_root, sources, "arms", "arms_sha256")
    census_path, census_digest = _verify_source(repo_root, sources, "census", "census_sha256")
    _registry_path, registry_digest = _verify_source(repo_root, sources, "registry", "registry_sha256")
    snapshot_rel = sources.get("snapshot")
    if not snapshot_rel:
        raise ValueError("snapshot_source_missing")
    expected_snapshot = _repo_file(repo_root, snapshot_rel, "snapshot")
    supplied_snapshot = snapshot_path.resolve()
    if expected_snapshot != supplied_snapshot:
        raise ValueError("snapshot_path_mismatch")
    if _sha256(expected_snapshot) != sources.get("snapshot_sha256"):
        raise ValueError("snapshot_digest_mismatch")
    snapshot = _read_json(expected_snapshot)
    if snapshot.get("schema") != SNAPSHOT_SCHEMA:
        raise ValueError("snapshot_schema_invalid")
    _check_fresh(snapshot.get("generated_at"), now, SNAPSHOT_MAX_AGE, "snapshot")
    coverage = snapshot.get("coverage") or {}
    if coverage.get("complete") is not True:
        raise ValueError("snapshot_coverage_incomplete")
    _check_fresh(coverage.get("stamped_at"), now, SNAPSHOT_MAX_AGE, "snapshot_coverage")
    if _parse_ts(coverage["stamped_at"], "snapshot_coverage") > _parse_ts(snapshot["generated_at"], "snapshot_generated_at"):
        raise ValueError("snapshot_coverage_after_publication")

    pool = feed.get("pool") or {}
    eligible = pool.get("eligible")
    if not isinstance(eligible, list) or any(not isinstance(item, str) or not item for item in eligible):
        raise ValueError("pool_eligible_invalid")
    if len(set(eligible)) != len(eligible):
        raise ValueError("pool_eligible_invalid")
    if pool.get("eligible_count") != len(eligible):
        raise ValueError("pool_count_mismatch")
    if not eligible:
        raise ValueError("pool_empty")

    feed_arm_rows = feed.get("arms", [])
    if not isinstance(feed_arm_rows, list):
        raise ValueError("feed_arms_invalid")
    feed_ids = [row.get("arm_id") for row in feed_arm_rows if isinstance(row, dict)]
    if len(feed_ids) != len(feed_arm_rows) or len(set(feed_ids)) != len(feed_ids):
        raise ValueError("feed_arm_rows_duplicate_or_invalid")
    feed_rows = {row["arm_id"]: row for row in feed_arm_rows}
    arms_doc = _read_json(arms_path)
    build_arm_rows = arms_doc.get("arms", [])
    if arms_doc.get("schema") != "build-arms/v1" or not isinstance(build_arm_rows, list):
        raise ValueError("build_arms_source_invalid")
    build_ids = [row.get("arm_id") for row in build_arm_rows if isinstance(row, dict)]
    if len(build_ids) != len(build_arm_rows) or len(set(build_ids)) != len(build_ids):
        raise ValueError("build_arm_rows_duplicate_or_invalid")
    arm_rows = {row["arm_id"]: row for row in build_arm_rows}
    census_doc = _read_json(census_path)
    if census_doc.get("schema") != "arm-census/v1":
        raise ValueError("census_source_schema_invalid")
    if not census_doc.get("run_id"):
        raise ValueError("census_source_run_id_missing")
    _check_fresh(census_doc.get("generated_at"), now, CENSUS_MAX_AGE, "census_source")
    if census_doc.get("generated_at") != census.get("generated_at"):
        raise ValueError("census_timestamp_mismatch")
    census_arm_rows = census_doc.get("arms", [])
    if not isinstance(census_arm_rows, list):
        raise ValueError("census_arm_rows_invalid")
    census_ids = [row.get("arm_id") for row in census_arm_rows if isinstance(row, dict)]
    if len(census_ids) != len(census_arm_rows) or len(set(census_ids)) != len(census_ids):
        raise ValueError("census_arm_rows_duplicate_or_invalid")
    census_rows = {row["arm_id"]: row for row in census_arm_rows}
    today = now.astimezone(timezone.utc).date().isoformat()
    for arm_id in eligible:
        feed_row = feed_rows.get(arm_id)
        arm = arm_rows.get(arm_id)
        census_row = census_rows.get(arm_id)
        if not feed_row or feed_row.get("status") != "eligible":
            raise ValueError(f"feed_arm_not_eligible:{arm_id}")
        if not arm or arm.get("selectable") is not True:
            raise ValueError(f"arm_not_selectable:{arm_id}")
        if (arm.get("live_state") or {}).get("routing") == "deselected":
            raise ValueError(f"arm_deselected:{arm_id}")
        endpoint = arm.get("endpoint") or {}
        if not endpoint.get("route_id") or not (endpoint.get("url") or
                (arm.get("harness") and arm.get("harness_ref"))):
            raise ValueError(f"arm_route_unproven:{arm_id}")
        if not census_row or census_row.get("verdict") not in {"passed", "eligible"}:
            raise ValueError(f"arm_census_unproven:{arm_id}")
        day = ((snapshot.get("arms") or {}).get(arm_id) or {}).get(today)
        budget = (snapshot.get("budgets") or {}).get(arm_id) or {}
        if not isinstance(day, dict) or not isinstance(day.get("draws"), (int, float)):
            raise ValueError(f"arm_quota_draws_unproven:{arm_id}")
        if not budget.get("reset_window") or not budget.get("reset_tz"):
            raise ValueError(f"arm_quota_reset_unproven:{arm_id}")

    source_digests = {"arms": arms_digest, "census": census_digest,
                      "registry": registry_digest, "snapshot": sources["snapshot_sha256"]}
    return feed, snapshot, arms_doc, census_doc, source_digests


def build_plan(repo_root: Path, design_path: Path, feed_path: Path,
               snapshot_path: Path, cohort_path: Path, now: datetime) -> dict:
    repo_root = Path(repo_root).resolve()
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now_timezone_missing")
    design = _read_json(Path(design_path))
    campaign_id = design.get("campaign_id")
    if campaign_id != "gvs5h-manager-version-arena":
        raise ValueError("campaign_id_invalid")
    levels = ((design.get("design") or {}).get("factor") or {}).get("levels")
    if tuple(levels or ()) != MANAGER_VERSIONS:
        raise ValueError("manager_versions_mismatch")
    cohort = _load_cohort(repo_root, Path(cohort_path))
    for version in MANAGER_VERSIONS:
        _validate_instance(cohort["manager_instances"].get(version), f"manager:{version}")
    feed, snapshot, arms_doc, census_doc, source_digests = _validate_pool(
        repo_root, Path(feed_path), Path(snapshot_path), now)
    specialty_by_arm, specialty_sha = _specialties(repo_root)
    arm_rows = {row["arm_id"]: row for row in arms_doc["arms"]}
    eligible = feed["pool"]["eligible"]
    candidate_arms = [arm_id for arm_id in eligible if arm_id in specialty_by_arm]
    excluded_arms = [{"arm_id": arm_id, "reason": "specialty_unestablished"}
                     for arm_id in eligible if arm_id not in specialty_by_arm]
