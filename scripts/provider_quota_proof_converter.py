#!/usr/bin/env python3
"""Convert a private OpenRouter service observation into an unsigned v2 proof subject.

The proof subject is signed by the narrowly scoped GitHub OIDC/Sigstore job. This
converter never calls providers, emits output, or promotes credential identity to
an account or model-level zero-cost entitlement.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ops import provider_quota_attestation as attestation
from scripts.provider_quota_scope import (
    credential_scope_ref,
    valid_credential_scope_ref,
)
from scripts.quota_counter_reconciliation import local_ledger_coverage

OBSERVATION_SCHEMA = "provider-quota-service-observation/v1"
COUNTER_KEY = "free_model_daily_requests"
MAX_OBSERVATION_BYTES = 131_072
MAX_FRESHNESS_SECONDS = 60


class ConversionError(ValueError):
    """Raised when an input cannot support a private v2 key-counter proof."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ConversionError("duplicate JSON member")
        result[key] = value
    return result


def _parse_ts(value):
    if not isinstance(value, str) or not value.strip():
        raise ConversionError("timestamp missing")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ConversionError("timestamp invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ConversionError("timestamp timezone missing")
    return parsed.astimezone(timezone.utc)


def _iso(value):
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def convert_observation(observation: dict, *, api_key: str,
                        root: Path = ROOT,
                        now: datetime | None = None) -> dict:
    """Return a v2 DSSE envelope subject after validating every source field."""
    root = Path(root)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ConversionError("timezone-aware conversion time required")
    now = now.astimezone(timezone.utc)

    if (not isinstance(observation, dict)
            or observation.get("schema") != OBSERVATION_SCHEMA
            or observation.get("service_id") != "openrouter.key"
            or observation.get("provider_family") != "openrouter"
            or observation.get("source") != attestation.OPENROUTER_KEY_SOURCE
            or observation.get("scope_status")
            != "credential_selected_key_account_identity_unverified"
            or observation.get("status") != "observed"
            or observation.get("request_quota") != "observed"
            or observation.get("entitlement") != "unknown"
            or observation.get("runtime_admission") != "unchanged"):
        raise ConversionError("input is not a valid observed OpenRouter key record")

    scope = observation.get("credential_scope")
    if (not isinstance(scope, dict)
            or scope.get("algorithm") != "hmac-sha256-v1"
            or not valid_credential_scope_ref(scope.get("ref"))):
        raise ConversionError("credential-scope fingerprint missing")
    expected_ref = credential_scope_ref(api_key)
    if expected_ref is None or scope["ref"] != expected_ref:
        raise ConversionError("credential-scope fingerprint mismatch")

    signals = observation.get("signals")
    if not isinstance(signals, dict):
        raise ConversionError("counter signals missing")
    used = signals.get("free_model_daily_used")
    limit = signals.get("free_model_daily_limit")
    remaining = signals.get("free_model_daily_remaining")
    if (type(used) is not int or type(limit) is not int
            or type(remaining) is not int or min(used, limit, remaining) < 0
            or used + remaining != limit):
        raise ConversionError("daily request counter invalid")

    observed = _parse_ts(observation.get("observed_at"))
    valid_until = _parse_ts(observation.get("valid_until"))
    age_seconds = (now - observed).total_seconds()
    validity_seconds = (valid_until - observed).total_seconds()
    if (age_seconds < -1 or age_seconds > MAX_FRESHNESS_SECONDS
            or valid_until <= now or validity_seconds <= 0
            or validity_seconds > MAX_FRESHNESS_SECONDS):
        raise ConversionError("observation is stale or outside its validity window")

    window_start = datetime(observed.year, observed.month, observed.day,
                            tzinfo=timezone.utc)
    window_end = window_start + timedelta(days=1)
    if not window_start <= observed < window_end or valid_until > window_end:
        raise ConversionError("daily counter window is invalid")

    record = {
        "record_type": "provider-key-counter/v1",
        "provider": "openrouter",
        "service_id": "openrouter.key",
        "account_identity_status": "unverified",
        "account_or_project_ref": None,
        "credential_scope_algorithm": "hmac-sha256-v1",
        "credential_scope_ref": expected_ref,
        "observed_at": _iso(observed),
        "valid_until": _iso(valid_until),
        "source": observation.get("source_provenance"),
        "counter_observation": {
            "key": COUNTER_KEY,
            "used": used,
            "limit": limit,
            "remaining": remaining,
            "unit": "requests",
            "scope": "credential-key-daily",
            "window_start": _iso(window_start),
            "window_end": _iso(window_end),
            "local_ledger": local_ledger_coverage(
                root, expected_ref, _iso(window_start), _iso(observed)),
        },
    }
    source_error = attestation.validate_openrouter_key_source(
        record, record["source"], root=root)
    if source_error:
        raise ConversionError(source_error)

    records = [record]
    statement = {
        "_type": attestation.STATEMENT_TYPE,
        "subject": [{
            "name": "provider-quota-records",
            "digest": {"sha256": hashlib.sha256(
                attestation.canonical_json(records)).hexdigest()},
        }],
        "predicateType": attestation.PREDICATE_TYPE,
        "predicate": {
            "schema": attestation.PROOF_SCHEMA,
            "collector": {
                "id": attestation.COLLECTOR_ID,
                "mode": "read-only",
            },
            "mapping_sha256": attestation.mapping_sha256(root),
            "records": records,
        },
    }
    payload = attestation.canonical_json(statement)
    envelope = {
        "payloadType": attestation.PAYLOAD_TYPE,
        "payload": base64.b64encode(payload).decode("ascii"),
        "signatures": [],
    }
    return envelope


def read_private_observation(path: Path) -> dict:
    """Read a bounded, owned, mode-0600 private collector file."""
    path = Path(path)
    try:
        info = path.stat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_size > MAX_OBSERVATION_BYTES):
            raise ConversionError("input is not an owned private observation")
        raw = path.read_bytes()
        return json.loads(
            raw.decode("utf-8"), object_pairs_hook=_unique_object,
            parse_constant=lambda _: (_ for _ in ()).throw(
                ConversionError("nonfinite JSON value")),
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ConversionError("private observation is unreadable") from exc


def write_private_proof(path: Path, envelope: dict) -> None:
    """Create a new mode-0600 proof in an owned mode-0700 directory outside Git."""
    target = Path(path)
    parent = target.parent.resolve(strict=True)
    info = parent.stat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700
            or any((ancestor / ".git").exists()
                   for ancestor in (parent, *parent.parents))):
        raise ConversionError("private proof output directory is invalid")
    fd = os.open(parent / target.name,
                  os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                  0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(attestation.canonical_json(envelope) + b"\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observation", required=True)
    parser.add_argument("--proof", required=True)
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)
    try:
        observation = read_private_observation(Path(args.observation))
        proof = convert_observation(
            observation, api_key=os.environ.get("OPENROUTER_API_KEY", ""),
            root=Path(args.root))
        write_private_proof(Path(args.proof), proof)
    except (ConversionError, OSError, ValueError):
        parser.error("private OpenRouter proof conversion failed validation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
