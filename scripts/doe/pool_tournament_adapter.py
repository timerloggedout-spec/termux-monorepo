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
