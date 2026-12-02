#!/usr/bin/env python3
"""Deterministic offline planning and evidence adapter for the GVS5H DoE arena.

The adapter validates existing pool/quota evidence and frozen identities,
then emits Scout requests. Provider and dispatch execution remain with Scout, Mesh, and their owning workflows.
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
COMPLETED_MANAGER_STATUSES = {"passed", "failed"}
SAFE_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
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


def _verify_ref_sha(repo_root: Path, ref: str, expected_sha: str, label: str) -> None:
    if ":" in ref:
        return
    path = _repo_file(repo_root, ref, label)
    if _sha256(path) != expected_sha:
        raise ValueError(f"cohort_artifact_digest_mismatch:{label}")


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
        _verify_ref_sha(repo_root, task["task_ref"], task["task_sha256"], f"task:{task_id}")
        if not task.get("required_specialties"):
            raise ValueError(f"task_specialties_empty:{task_id}")
    _verify_ref_sha(repo_root, cohort["rubric"]["ref"], cohort["rubric"]["sha256"], "rubric")
    _verify_ref_sha(repo_root, cohort["manager_inference_settings"]["ref"], cohort["manager_inference_settings"]["sha256"], "manager_inference_settings")
    for version, artifact in cohort["manager_policy_artifacts"].items():
        _verify_ref_sha(repo_root, artifact["ref"], artifact["sha256"], f"manager_policy:{version}")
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


def _validate_manager_pair(cohort: dict) -> None:
    shared = cohort.get("manager_inference_settings") or {}
    for version in MANAGER_VERSIONS:
        stamp = cohort["manager_instances"][version]
        if stamp["provider"] != shared.get("provider") or stamp["model"] != shared.get("model"):
            raise ValueError(f"manager_provider_model_mismatch:{version}")
    incumbent = cohort["manager_instances"][MANAGER_VERSIONS[0]]
    candidate = cohort["manager_instances"][MANAGER_VERSIONS[1]]
    for field in ("tools", "role", "moniker", "context"):
        if incumbent[field] != candidate[field]:
            raise ValueError(f"manager_non_policy_config_mismatch:{field}")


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
    design_body = design.get("design") or {}
    levels = (design_body.get("factor") or {}).get("levels")
    if tuple(levels or ()) != MANAGER_VERSIONS:
        raise ValueError("manager_versions_mismatch")
    minimum_pairs = (design_body.get("accumulation") or {}).get("minimum_completed_matched_pairs")
    if not isinstance(minimum_pairs, int) or minimum_pairs < 1:
        raise ValueError("minimum_pair_target_invalid")
    cohort = _load_cohort(repo_root, Path(cohort_path))
    for version in MANAGER_VERSIONS:
        _validate_instance(cohort["manager_instances"].get(version), f"manager:{version}")
    _validate_manager_pair(cohort)
    feed, snapshot, arms_doc, census_doc, source_digests = _validate_pool(
        repo_root, Path(feed_path), Path(snapshot_path), now)
    if len(cohort["tasks"]) * cohort["repetitions"] < minimum_pairs:
        raise ValueError("planned_pairs_below_minimum")
    specialty_by_arm, specialty_sha = _specialties(repo_root)
    arm_rows = {row["arm_id"]: row for row in arms_doc["arms"]}
    eligible = feed["pool"]["eligible"]
    candidate_arms = [arm_id for arm_id in eligible if arm_id in specialty_by_arm]
    excluded_arms = [{"arm_id": arm_id, "reason": "specialty_unestablished"}
                     for arm_id in eligible if arm_id not in specialty_by_arm]

    for arm_id in candidate_arms:
        stamp = cohort.get("worker_instances", {}).get(arm_id)
        _validate_instance(stamp, f"worker:{arm_id}")
        arm = arm_rows[arm_id]
        provider = (arm.get("endpoint") or {}).get("provider")
        model = arm.get("model_version") or arm.get("model")
        if provider and stamp["provider"] != provider:
            raise ValueError(f"worker_provider_mismatch:{arm_id}")
        if model and stamp["model"] != model:
            raise ValueError(f"worker_model_mismatch:{arm_id}")

    now_utc = now.astimezone(timezone.utc)
    requests = []
    sequence = 0
    for task in cohort["tasks"]:
        requested = task["required_specialties"]
        eligible_by_specialty = {
            specialty: sorted(arm_id for arm_id in candidate_arms
                              if specialty_by_arm.get(arm_id) == specialty)
            for specialty in requested
        }
        for specialty, arm_ids in eligible_by_specialty.items():
            if not arm_ids:
                if excluded_arms:
                    raise ValueError(f"specialty_unestablished:{excluded_arms[0]['arm_id']}")
                raise ValueError(f"specialty_unavailable:{task['task_id']}:{specialty}")
        for repetition in range(1, cohort["repetitions"] + 1):
            pair_id = f"{cohort['cohort_id']}-{task['task_id']}-r{repetition:03d}"
            orders = [list(MANAGER_VERSIONS), list(reversed(MANAGER_VERSIONS))]
            order = mvt_shuffle(orders, 1, cohort["randomization_seed"] + sequence)[0]
            requests.append({
                "pair_id": pair_id,
                "task_id": task["task_id"],
                "capability_class": task["capability_class"],
                "task_ref": task["task_ref"],
                "rubric_ref": cohort["rubric"]["ref"],
                "manager_inference_settings_ref": cohort["manager_inference_settings"]["ref"],
                "manager_policy_artifact_ref": cohort["manager_policy_artifacts"]["gvs5h-ledger-v1"]["ref"],
                "task_sha256": task["task_sha256"],
                "task_family": task["task_family"],
                "difficulty_stratum": task["difficulty_stratum"],
                "environment_fingerprint": cohort["environment_fingerprint"],
                "rubric_sha256": cohort["rubric"]["sha256"],
                "tool_inventory_sha256": cohort["tool_inventory_sha256"],
                "resource_ceiling": cohort["resource_ceiling"],
                "manager_policy_artifacts": cohort["manager_policy_artifacts"],
                "manager_inference_settings": cohort["manager_inference_settings"],
                "repetition": repetition,
                "required_specialties": requested,
                "eligible_arms_by_specialty": eligible_by_specialty,
                "manager_versions_order": order,
                "manager_instance_keys": {version: cohort["manager_instances"][version]["instance_key"]
                                           for version in MANAGER_VERSIONS},
                "randomization_seed": cohort["randomization_seed"] + sequence,
            })
            sequence += 1
    return {
        "schema": PLAN_SCHEMA,
        "campaign_id": campaign_id,
        "cohort_id": cohort["cohort_id"],
        "minimum_completed_matched_pairs": minimum_pairs,
        "planned_pair_count": len(requests),
        "planned_at": now_utc.isoformat().replace("+00:00", "Z"),
        "pool_snapshot_sha256": source_digests["snapshot"],
        "pool_feed_sha256": _sha256(Path(feed_path)),
        "cohort_sha256": _canonical_sha256(cohort),
        "manager_inference_settings": cohort["manager_inference_settings"],
        "design_sha256": _canonical_sha256(design),
        "source_digests": source_digests,
        "specialty_evidence": {
            "source": SPECIALTY_LEDGER.as_posix(),
            "sha256": specialty_sha,
            "assignments": {arm_id: specialty_by_arm[arm_id] for arm_id in candidate_arms},
        },
        "pool_eligible_arms": sorted(eligible),
        "excluded_arms": excluded_arms,
        "worker_instance_keys": {arm_id: cohort["worker_instances"][arm_id]["instance_key"]
                                  for arm_id in candidate_arms},
        "requests": requests,
        "dispatch_authority": "Scout → Mesh → existing dispatch machinery",
        "dispatch_state": "held_for_scout_and_mesh",
        "provider_dispatch": False,
        "dispatch_calls": 0,
    }


def _roster_digest(roster: list[dict]) -> str:
    canonical = json.dumps(sorted(roster, key=lambda row: row["arm_id"]),
                           sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def records_from_results(repo_root: Path, design_path: Path, plan: dict,
                         cohort: dict, result_rows: list[dict]) -> tuple[list[dict], dict]:
    if plan.get("schema") != PLAN_SCHEMA:
        raise ValueError("plan_schema_invalid")
    if plan.get("provider_dispatch") is not False or plan.get("dispatch_calls") != 0:
        raise ValueError("plan_execution_boundary_invalid")
    design = _read_json(Path(design_path))
    campaign_id = design["campaign_id"]
    if plan.get("campaign_id") != campaign_id or plan.get("cohort_id") != cohort.get("cohort_id"):
        raise ValueError("plan_cohort_identity_mismatch")
    if plan.get("cohort_sha256") != _canonical_sha256(cohort):
        raise ValueError("plan_cohort_digest_mismatch")
    if plan.get("design_sha256") != _canonical_sha256(design):
        raise ValueError("plan_design_digest_mismatch")
    if plan.get("source_digests", {}).get("snapshot") != plan.get("pool_snapshot_sha256"):
        raise ValueError("plan_snapshot_digest_mismatch")
    if not re.fullmatch(r"[0-9a-f]{64}", plan.get("pool_feed_sha256", "")):
        raise ValueError("plan_feed_digest_invalid")
    if plan.get("planned_pair_count") != len(plan.get("requests", [])):
        raise ValueError("plan_pair_count_mismatch")
    minimum_pairs = ((design.get("design") or {}).get("accumulation") or {}).get("minimum_completed_matched_pairs")
    if plan.get("minimum_completed_matched_pairs") != minimum_pairs:
        raise ValueError("plan_minimum_pair_target_mismatch")
    for version in MANAGER_VERSIONS:
        _validate_instance(cohort.get("manager_instances", {}).get(version), f"manager:{version}")
    _validate_manager_pair(cohort)
    if plan.get("manager_inference_settings") != cohort.get("manager_inference_settings"):
        raise ValueError("plan_manager_inference_settings_mismatch")
    if not re.fullmatch(r"[0-9a-f]{64}", plan.get("pool_snapshot_sha256", "")):
        raise ValueError("plan_snapshot_digest_invalid")
    for version in MANAGER_VERSIONS:
        expected_key = cohort["manager_instances"][version]["instance_key"]
        if any(request.get("manager_instance_keys", {}).get(version) != expected_key
               for request in plan.get("requests", [])):
            raise ValueError(f"plan_manager_instance_mismatch:{version}")
    specialty_assignments, specialty_sha = _specialties(Path(repo_root))
    if plan.get("specialty_evidence", {}).get("sha256") != specialty_sha:
        raise ValueError("plan_specialty_evidence_stale")
    if plan.get("specialty_evidence", {}).get("assignments") != {
            arm_id: specialty_assignments.get(arm_id)
            for arm_id in plan.get("worker_instance_keys", {})}:
        raise ValueError("plan_specialty_assignments_mismatch")
    for arm_id, key in plan.get("worker_instance_keys", {}).items():
        if cohort.get("worker_instances", {}).get(arm_id, {}).get("instance_key") != key:
            raise ValueError(f"plan_worker_instance_mismatch:{arm_id}")
    request_rows = plan.get("requests", [])
    request_ids = [row.get("pair_id") for row in request_rows if isinstance(row, dict)]
    if (
        len(request_ids) != len(request_rows)
        or not all(
            isinstance(pair_id, str) and SAFE_ID_PATTERN.fullmatch(pair_id)
            for pair_id in request_ids
        )
        or len(set(request_ids)) != len(request_ids)
    ):
        raise ValueError("plan_pair_ids_invalid")
    requests = {row["pair_id"]: row for row in request_rows}
    cohort_tasks = {task["task_id"]: task for task in cohort["tasks"]}
    for request in request_rows:
        task = cohort_tasks.get(request.get("task_id"))
        if not task or any(request.get(field) != task.get(source) for field, source in
                (("task_ref", "task_ref"), ("task_sha256", "task_sha256"),
                 ("task_family", "task_family"), ("difficulty_stratum", "difficulty_stratum"),
                 ("required_specialties", "required_specialties"))):
            raise ValueError(f"plan_task_identity_mismatch:{request.get('task_id')}")
        expected_request_fields = {
            "rubric_ref": cohort["rubric"]["ref"],
            "rubric_sha256": cohort["rubric"]["sha256"],
            "manager_inference_settings": cohort["manager_inference_settings"],
            "manager_policy_artifacts": cohort["manager_policy_artifacts"],
            "environment_fingerprint": cohort["environment_fingerprint"],
            "tool_inventory_sha256": cohort["tool_inventory_sha256"],
            "resource_ceiling": cohort["resource_ceiling"],
        }
        if any(request.get(key) != value for key, value in expected_request_fields.items()):
            raise ValueError(f"plan_cohort_fields_mismatch:{request.get('pair_id')}")
        if request.get("manager_versions_order") not in [list(MANAGER_VERSIONS), list(reversed(MANAGER_VERSIONS))]:
            raise ValueError(f"plan_version_order_invalid:{request.get('pair_id')}")
        expected_arms = {specialty: sorted(arm_id for arm_id in plan.get("worker_instance_keys", {})
                          if plan.get("specialty_evidence", {}).get("assignments", {}).get(arm_id) == specialty)
                         for specialty in request.get("required_specialties", [])}
        if request.get("eligible_arms_by_specialty") != expected_arms:
            raise ValueError(f"plan_specialty_candidates_mismatch:{request.get('pair_id')}")
    pair_rosters: dict[str, tuple[str, str]] = {}
    seen_ids = set()
    records = []
    manager_seen: dict[str, set[str]] = {}
    completed_manager_seen: dict[str, set[str]] = {}
    observed_order_by_pair: dict[str, dict[str, int]] = {}
    for row in result_rows:
        if not isinstance(row, dict):
            raise ValueError("result_row_object_required")
        pair_id = row.get("pair_id")
        request = requests.get(pair_id)
        if request is None:
            raise ValueError(f"result_pair_unknown:{pair_id}")
        if row.get("task_id") != request["task_id"]:
            raise ValueError(f"result_task_mismatch:{pair_id}")
        version = row.get("manager_version")
        if version not in MANAGER_VERSIONS:
            raise ValueError(f"manager_version_unknown:{version}")
        role = row.get("invocation_role")
        if role not in {"manager", "worker"}:
            raise ValueError("invocation_role_invalid")
        invocation_id = row.get("invocation_id")
        if not isinstance(invocation_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", invocation_id):
            raise ValueError("invocation_id_invalid")
        experiment_id = f"{campaign_id}-{pair_id}-{version}-{role}-{invocation_id}"
        if not SAFE_ID_PATTERN.fullmatch(experiment_id):
            raise ValueError("experiment_id_invalid")
        if len(experiment_id.encode("utf-8")) > 255:
            raise ValueError("experiment_id_filename_too_long")
        if experiment_id in seen_ids:
            raise ValueError(f"duplicate_invocation:{experiment_id}")
        seen_ids.add(experiment_id)
        seen_ids.add(experiment_id)
        team_key = row.get("team_key")
        scout_id = row.get("scout_id")
        roster = row.get("roster")
        if not isinstance(team_key, str) or not team_key or not isinstance(scout_id, str) or not scout_id:
            raise ValueError("scout_team_identity_missing")
        if not isinstance(roster, list) or not roster:
            raise ValueError("scout_roster_missing")
        if any(not isinstance(member, dict) or set(member) != {"arm_id", "instance_key", "specialty"}
               for member in roster):
            raise ValueError("roster_member_shape_invalid")
        calculated_roster_sha = _roster_digest(roster)
        if row.get("roster_digest") != calculated_roster_sha:
            raise ValueError("roster_digest_mismatch")
        pair_roster = (team_key, calculated_roster_sha)
        if pair_id in pair_rosters and pair_rosters[pair_id] != pair_roster:
            raise ValueError(f"matched_roster_mismatch:{pair_id}")
        pair_rosters[pair_id] = pair_roster
        required = set(request["required_specialties"])
        allowed_arms = {arm_id for arm_ids in request["eligible_arms_by_specialty"].values() for arm_id in arm_ids}
        seen_specialties = set()
        roster_ids = set()
        for member in roster:
            arm_id = member.get("arm_id")
            if not isinstance(arm_id, str) or not arm_id:
                raise ValueError("roster_arm_id_invalid")
            if arm_id in roster_ids:
                raise ValueError(f"roster_arm_duplicate:{arm_id}")
            roster_ids.add(arm_id)
            expected_key = cohort.get("worker_instances", {}).get(arm_id, {}).get("instance_key")
            expected_specialty = plan.get("specialty_evidence", {}).get("assignments", {}).get(arm_id)
            if not expected_key or arm_id not in plan.get("worker_instance_keys", {}):
                raise ValueError(f"roster_arm_unknown:{arm_id}")
            if arm_id not in allowed_arms:
                raise ValueError(f"roster_arm_outside_task_pool:{arm_id}")
            if member.get("instance_key") != expected_key:
                raise ValueError(f"roster_instance_mismatch:{arm_id}")
            if member.get("specialty") != expected_specialty:
                raise ValueError(f"roster_specialty_mismatch:{arm_id}")
            seen_specialties.add(expected_specialty)
        if not required.issubset(seen_specialties):
            raise ValueError(f"roster_specialty_coverage_missing:{pair_id}")
        team_composition = "homogeneous_specialty" if len(seen_specialties) == 1 else "heterogeneous_specialty"

        observed_order_index = row.get("observed_order_index")
        if not isinstance(observed_order_index, int) or isinstance(observed_order_index, bool) or observed_order_index not in {0, 1}:
            raise ValueError("observed_order_index_invalid")
        planned_order_index = request["manager_versions_order"].index(version)
        prior_index = observed_order_by_pair.setdefault(pair_id, {}).get(version)
        if prior_index is not None and prior_index != observed_order_index:
            raise ValueError(f"observed_order_inconsistent:{pair_id}:{version}")
        other_indices = {index for other_version, index in observed_order_by_pair[pair_id].items()
                         if other_version != version}
        if other_indices and observed_order_index in other_indices:
            raise ValueError(f"observed_order_collision:{pair_id}")
        observed_order_by_pair[pair_id][version] = observed_order_index
        if role == "manager":
            instance = cohort["manager_instances"][version]
            if row.get("status") != "running":
                manager_seen.setdefault(pair_id, set()).add(version)
            arm_id = None
            worker_index = None
        else:
            arm_id = row.get("arm_id")
            worker_index = row.get("worker_index")
            if arm_id not in roster_ids:
                raise ValueError(f"worker_not_in_roster:{arm_id}")
            if not isinstance(worker_index, int) or isinstance(worker_index, bool) or worker_index < 0:
                raise ValueError("worker_index_invalid")
            instance = cohort["worker_instances"][arm_id]
        _validate_instance(instance, f"result:{pair_id}:{role}")
        observed_at = row.get("observed_at")
        _parse_ts(observed_at, "result_observed_at")
        status = row.get("status")
        if status not in ALLOWED_STATUSES:
            raise ValueError(f"result_status_invalid:{status}")
        if role == "manager" and status in COMPLETED_MANAGER_STATUSES:
            completed_manager_seen.setdefault(pair_id, set()).add(version)
        provenance = row.get("provenance")
        confidence = row.get("confidence")
        if provenance not in PROVENANCE or confidence not in CONFIDENCE:
            raise ValueError("result_provenance_or_confidence_invalid")
        metrics = {
            "pair_id": pair_id,
            "manager_policy_version": version,
            "manager_instance_key": cohort["manager_instances"][version]["instance_key"],
            "invocation_role": role,
            "task_id": request["task_id"],
            "team_key": team_key,
            "team_composition": team_composition,
            "roster_digest": calculated_roster_sha,
            "scout_id": scout_id,
            "pool_snapshot_sha256": plan["pool_snapshot_sha256"],
            "pool_feed_sha256": plan["pool_feed_sha256"],
            "specialty_evidence_sha256": plan["specialty_evidence"]["sha256"],
            "cohort_sha256": plan["cohort_sha256"],
            "design_sha256": plan["design_sha256"],
            "task_family": request["task_family"],
            "difficulty_stratum": request["difficulty_stratum"],
            "task_fingerprint": request["task_sha256"],
            "task_ref": request["task_ref"],
            "rubric_ref": request["rubric_ref"],
            "manager_inference_settings_ref": request["manager_inference_settings_ref"],
            "manager_policy_artifact_ref": cohort["manager_policy_artifacts"][version]["ref"],
            "environment_fingerprint": request["environment_fingerprint"],
            "rubric_sha256": request["rubric_sha256"],
            "tool_inventory_sha256": request["tool_inventory_sha256"],
            "manager_policy_artifact_sha256": cohort["manager_policy_artifacts"][version]["sha256"],
            "manager_inference_settings_sha256": cohort["manager_inference_settings"]["sha256"],
            "randomization_seed": request["randomization_seed"],
            "planned_order_index": planned_order_index,
            "observed_order_index": observed_order_index,
            "planned_version_order": ",".join(request["manager_versions_order"]),
            "budget_wall_clock_seconds": request["resource_ceiling"]["wall_clock_seconds"],
            "budget_total_tokens": request["resource_ceiling"]["total_tokens"],
            "budget_tool_calls": request["resource_ceiling"]["tool_calls"],
            "budget_cost_amount": request["resource_ceiling"]["cost"]["amount"],
            "budget_cost_currency": request["resource_ceiling"]["cost"]["currency"],
            "worker_index": worker_index,
            "arm_id": arm_id,
            "worker_instance_key": instance["instance_key"] if role == "worker" else None,
        }
        reserved_metrics = set(metrics)
        evidence = design.get("evidence") or {}
        allowed_metrics = reserved_metrics | set(evidence.get("required_metrics", [])) | set(evidence.get("primary_outcomes", [])) | set(evidence.get("secondary_outcomes", []))
        extra_metrics = row.get("metrics") or {}
        if not isinstance(extra_metrics, dict):
            raise ValueError("metrics_object_required")
        for key, value in extra_metrics.items():
            if key in reserved_metrics:
                raise ValueError(f"metric_key_reserved:{key}")
            if key not in allowed_metrics:
                raise ValueError(f"metric_key_unrecognized:{key}")
            if isinstance(value, (dict, list, bool)):
                raise ValueError(f"metric_value_not_scalar:{key}")
            metrics[key] = value
        evidence_refs = row.get("evidence_refs")
        if evidence_refs is not None and (not isinstance(evidence_refs, list) or
                any(not isinstance(ref, str) or not ref for ref in evidence_refs)):
            raise ValueError("evidence_refs_invalid")
        record = {
            "schema_version": "1.0",
            "experiment_id": experiment_id,
            "observed_at": observed_at,
            "baseline_sha": cohort["baseline_sha"],
            "candidate_sha": cohort["candidate_sha"],
            "suite": f"doe-family:{campaign_id}",
            "cohort": cohort["cohort_id"],
            "treatment": {
                "manager_policy_id": version,
                "provider": instance["provider"],
                "model": instance["model"],
                "arm": arm_id,
                "instance": instance,
            },
            "status": status,
            "outcome": row.get("outcome"),
            "metrics": metrics,
            "provenance": provenance,
            "confidence": confidence,
        }
        if evidence_refs:
            record["evidence_refs"] = evidence_refs
        try:
            import jsonschema
            schema = _read_json(Path(repo_root) / "docs/ops/corpus/EXPERIMENT.schema.json")
            jsonschema.Draft202012Validator(schema,
                format_checker=jsonschema.FormatChecker()).validate(record)
        except ImportError as exc:
            raise ValueError("jsonschema_dependency_missing") from exc
        except Exception as exc:
            raise ValueError(f"experiment_schema_invalid:{exc.message if hasattr(exc, 'message') else exc}") from exc
        records.append(record)
    matched = sorted(pair_id for pair_id, versions in completed_manager_seen.items()
                     if set(MANAGER_VERSIONS).issubset(versions))
    all_pairs = sorted(requests)
    order_audit = {}
    for pair_id, observed in observed_order_by_pair.items():
        observed_order = [version for version, index in sorted(observed.items(), key=lambda item: item[1])]
        order_audit[pair_id] = {
            "planned_version_order": requests[pair_id]["manager_versions_order"],
            "observed_version_order": observed_order if len(observed_order) == 2 else None,
            "order_matches_plan": observed_order == requests[pair_id]["manager_versions_order"] if len(observed_order) == 2 else None,
        }
    observed_manager_pairs = {version: sorted(pair_id for pair_id, versions in manager_seen.items() if version in versions)
                              for version in MANAGER_VERSIONS}
    expected_count = len(requests)
    observed_counts = {version: len(observed_manager_pairs[version]) for version in MANAGER_VERSIONS}
    srm_pass = all(count == expected_count for count in observed_counts.values())
    summary = {
        "campaign_id": campaign_id,
        "cohort_id": cohort.get("cohort_id"),
        "invocations": len(records),
        "matched_pairs": matched,
        "matched_pair_count": len(matched),
        "minimum_completed_matched_pairs": plan.get("minimum_completed_matched_pairs"),
        "pair_completion_statuses": sorted(COMPLETED_MANAGER_STATUSES),
        "minimum_met": len(matched) >= plan.get("minimum_completed_matched_pairs", 1),
        "order_audit": order_audit,
        "sample_ratio_mismatch": {"expected_per_version": expected_count,
                                  "observed_per_version": observed_counts,
                                  "verdict": "PASS" if srm_pass else "FAIL"},
        "unmatched_pairs": [pair_id for pair_id in all_pairs if pair_id not in matched],
        "winner": None,
        "results_state": "NOT_ESTABLISHED",
        "note": "Descriptive coverage only; each pair needs a passed or failed manager result for both versions. "
                "Blocked, skipped, running, observed, and superseded records remain preserved but do not meet the minimum.",
    }
    return records, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GVS5H DoE offline plan/record adapter")
    sub = parser.add_subparsers(dest="mode", required=True)
    plan_parser = sub.add_parser("plan")
    plan_parser.add_argument("--repo-root", type=Path, default=ROOT)
    plan_parser.add_argument("--design", type=Path, default=Path("experiments/doe/gvs5h-manager-version-arena/DESIGN.json"))
    plan_parser.add_argument("--feed", type=Path, default=Path("ops/que/feeds/pool-cadence.json"))
    plan_parser.add_argument("--snapshot", type=Path, required=True)
    plan_parser.add_argument("--cohort", type=Path, required=True)
    plan_parser.add_argument("--now", required=True)
    plan_parser.add_argument("--out", type=Path, required=True)
    record_parser = sub.add_parser("record")
    record_parser.add_argument("--repo-root", type=Path, default=ROOT)
    record_parser.add_argument("--design", type=Path, default=Path("experiments/doe/gvs5h-manager-version-arena/DESIGN.json"))
    record_parser.add_argument("--cohort", type=Path, required=True)
    record_parser.add_argument("--plan", type=Path, required=True)
    record_parser.add_argument("--results", type=Path, required=True)
    record_parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()
    design_path = args.design if args.design.is_absolute() else repo_root / args.design
    cohort_path = args.cohort if args.cohort.is_absolute() else repo_root / args.cohort
    if args.mode == "plan":
        feed_path = args.feed if args.feed.is_absolute() else repo_root / args.feed
        snapshot_path = args.snapshot if args.snapshot.is_absolute() else repo_root / args.snapshot
        now = _parse_ts(args.now, "now")
        plan = build_plan(repo_root, design_path, feed_path, snapshot_path, cohort_path, now)
        output = args.out if args.out.is_absolute() else repo_root / args.out
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"PLAN: {len(plan['requests'])} Scout requests; provider_dispatch=false")
        return 0
    plan_path = args.plan if args.plan.is_absolute() else repo_root / args.plan
    results_path = args.results if args.results.is_absolute() else repo_root / args.results
    cohort = _load_cohort(repo_root, cohort_path)
    plan = _read_json(plan_path)
    rows = [json.loads(line) for line in results_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    records, summary = records_from_results(repo_root, design_path, plan, cohort, rows)
    out_dir = args.out_dir if args.out_dir.is_absolute() else repo_root / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    for record in records:
        path = out_dir / f"{record['experiment_id']}.json"
        path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"RECORDS: {len(records)} invocations; matched_pairs={len(summary['matched_pairs'])}; winner=NOT_ESTABLISHED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
