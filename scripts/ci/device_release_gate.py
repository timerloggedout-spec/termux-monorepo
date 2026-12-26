#!/usr/bin/env python3
"""Validate a device-targeted release evidence receipt (stdlib only)."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import stat
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA = "device-release-evidence/v1"
DEVICE_ID_RE = re.compile(r"^tmx-node-[a-z0-9][a-z0-9-]{3,31}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
GIT_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REQUIRED_CHECKS = ("install", "launch", "health", "recovery")
TOP_LEVEL_KEYS = {
    "schema", "device_id", "environment_class", "observed_at",
    "source_sha", "artifact_sha256", "evidence_bundle_sha256", "android_sdk", "abi",
    "termux_version", "collector", "checks",
}
CHECK_KEYS = {"status", "evidence_ref"}
SENSITIVE_KEYS = {
    "serial", "serial_number", "imei", "imsi", "mac", "mac_address",
    "fingerprint", "build_fingerprint", "device_model", "model",
    "hardware", "android_id", "account", "email", "token", "secret",
    "private_key", "credential",
}


class ReceiptError(ValueError):
    """Raised when a receipt fails its evidence contract."""


def _parse_timestamp(value: Any) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ReceiptError("observed_at must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ReceiptError("observed_at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ReceiptError("observed_at must include a timezone")
    return parsed.astimezone(timezone.utc)


def _check_sensitive_keys(value: Any, path: str = "receipt") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower()
            sensitive_fragment = any(
                token in normalized
                for token in ("fingerprint", "serial", "imei", "imsi", "mac_address", "android_id", "private_key", "token", "secret", "credential")
            )
            if normalized in SENSITIVE_KEYS or sensitive_fragment:
                raise ReceiptError(f"sensitive field excluded: {path}.{key}")
            _check_sensitive_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _check_sensitive_keys(child, f"{path}[{index}]")


def _validate_evidence_ref(value: Any, check_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ReceiptError(f"checks.{check_name}.evidence_ref is required")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ReceiptError(f"checks.{check_name}.evidence_ref must be a safe relative path")


def read_evidence_bundle(path: Path) -> tuple[str, set[str]]:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    members: set[str] = set()
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        for info in infos:
            if info.is_dir():
                continue
            _validate_evidence_ref(info.filename, "bundle")
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise ReceiptError(f"evidence bundle symlink excluded: {info.filename}")
            if info.filename in members:
                raise ReceiptError(f"duplicate evidence bundle member: {info.filename}")
            members.add(info.filename)
    if not members:
        raise ReceiptError("evidence bundle must contain files")
    return digest.hexdigest(), members


def validate_receipt(
    receipt: dict[str, Any],
    *,
    target_device_id: str,
    artifact_sha256: str,
    evidence_bundle_sha256: str,
    evidence_bundle_members: set[str],
    source_sha: str,
    environment_class: str = "physical_device",
    max_age_hours: float = 72.0,
    registered_device_status: str | None = "active",
    now: datetime | None = None,
) -> list[str]:
    """Return validation errors; an empty list represents a passing receipt."""
    errors: list[str] = []
    if not isinstance(max_age_hours, (int, float)) or isinstance(max_age_hours, bool) or not math.isfinite(max_age_hours) or max_age_hours <= 0:
        errors.append("max_age_hours must be finite and positive")
    if registered_device_status != "active":
        errors.append("target device registry status must equal active")
    if not isinstance(receipt, dict):
        return ["receipt root must be an object"]

    try:
        _check_sensitive_keys(receipt)
    except ReceiptError as exc:
        errors.append(str(exc))

    unknown = sorted(set(receipt) - TOP_LEVEL_KEYS)
    missing = sorted(TOP_LEVEL_KEYS - set(receipt))
    if unknown:
        errors.append(f"unknown top-level fields: {', '.join(unknown)}")
    if missing:
        errors.append(f"missing top-level fields: {', '.join(missing)}")

    if receipt.get("schema") != SCHEMA:
        errors.append(f"schema must equal {SCHEMA}")
    device_id = receipt.get("device_id")
    if not isinstance(device_id, str) or not DEVICE_ID_RE.fullmatch(device_id):
        errors.append("device_id must use the registered opaque device-id format")
    elif device_id != target_device_id:
        errors.append("device_id target mismatch")

    if receipt.get("environment_class") != environment_class:
        errors.append(f"environment_class must equal {environment_class}")
    if environment_class not in {"physical_device", "emulator"}:
        errors.append("requested environment_class must be physical_device or emulator")

    if not isinstance(artifact_sha256, str) or not SHA256_RE.fullmatch(artifact_sha256):
        errors.append("expected artifact SHA-256 must contain 64 lowercase hex characters")
    elif receipt.get("artifact_sha256") != artifact_sha256:
        errors.append("artifact_sha256 release mismatch")

    if not isinstance(evidence_bundle_sha256, str) or not SHA256_RE.fullmatch(evidence_bundle_sha256):
        errors.append("evidence bundle SHA-256 must contain 64 lowercase hex characters")
    elif receipt.get("evidence_bundle_sha256") != evidence_bundle_sha256:
        errors.append("evidence bundle digest mismatch")

    if not isinstance(source_sha, str) or not GIT_SHA_RE.fullmatch(source_sha):
        errors.append("expected source SHA must contain 40 lowercase hex characters")
    elif receipt.get("source_sha") != source_sha:
        errors.append("source_sha release mismatch")

    observed: datetime | None = None
    try:
        observed = _parse_timestamp(receipt.get("observed_at"))
    except ReceiptError as exc:
        errors.append(str(exc))
    if observed is not None:
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must include a timezone")
        age = current.astimezone(timezone.utc) - observed
        if age < timedelta(minutes=-5):
            errors.append("observed_at is more than five minutes in the future")
        elif age > timedelta(hours=max_age_hours):
            errors.append("device evidence receipt is stale")

    sdk = receipt.get("android_sdk")
    if not isinstance(sdk, int) or isinstance(sdk, bool) or sdk < 1:
        errors.append("android_sdk must be a positive integer")
    for key in ("abi", "collector", "termux_version"):
        value = receipt.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._/-]{0,79}", value):
            errors.append(f"{key} must be a lowercase identifier or version string")

    checks = receipt.get("checks")
    if not isinstance(checks, dict):
        errors.append("checks must be an object")
    else:
        for name in REQUIRED_CHECKS:
            result = checks.get(name)
            if not isinstance(result, dict):
                errors.append(f"checks.{name} is required")
                continue
            extra = sorted(set(result) - CHECK_KEYS)
            absent = sorted(CHECK_KEYS - set(result))
            if extra:
                errors.append(f"checks.{name} has unknown fields: {', '.join(extra)}")
            if absent:
                errors.append(f"checks.{name} is missing fields: {', '.join(absent)}")
            if result.get("status") != "pass":
                errors.append(f"checks.{name}.status must equal pass")
            try:
                evidence_ref = result.get("evidence_ref")
                _validate_evidence_ref(evidence_ref, name)
                if evidence_ref not in evidence_bundle_members:
                    errors.append(f"checks.{name}.evidence_ref absent from evidence bundle")
            except ReceiptError as exc:
                errors.append(str(exc))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--evidence-bundle", required=True, type=Path)
    parser.add_argument("--device-registry", type=Path, default=Path("ops/devices/registry.json"))
    parser.add_argument("--target-device-id", required=True)
    parser.add_argument("--artifact-sha256", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--environment-class", choices=("physical_device", "emulator"), default="physical_device")
    parser.add_argument("--max-age-hours", type=float, default=72.0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
        registry = json.loads(args.device_registry.read_text(encoding="utf-8"))
        nodes = registry.get("nodes")
        if not isinstance(nodes, list):
            raise ValueError("device registry nodes must be an array")
        target = next((node for node in nodes if node.get("device_id") == args.target_device_id), None)
        registry_status = target.get("status") if isinstance(target, dict) else None
        bundle_sha256, bundle_members = read_evidence_bundle(args.evidence_bundle)
    except (OSError, json.JSONDecodeError, ValueError, zipfile.BadZipFile, ReceiptError) as exc:
        errors = [f"unable to read device receipt, registry, or evidence bundle: {exc}"]
    else:
        errors = validate_receipt(
            receipt,
            target_device_id=args.target_device_id,
            artifact_sha256=args.artifact_sha256,
            evidence_bundle_sha256=bundle_sha256,
            evidence_bundle_members=bundle_members,
            source_sha=args.source_sha,
            environment_class=args.environment_class,
            max_age_hours=args.max_age_hours,
            registered_device_status=registry_status,
        )

    payload = {"schema": SCHEMA, "ok": not errors, "errors": errors}
    if args.json:
        print(json.dumps(payload, indent=2))
    elif errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
    else:
        print("PASS: device release evidence matches target, artifact, source, freshness, and required checks")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
