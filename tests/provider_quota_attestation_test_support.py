"""Test-only ephemeral signer and Registry-backed quota proof fixtures."""
from __future__ import annotations

import atexit
import base64
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

from scripts.ops.provider_quota_attestation import (
    COLLECTOR_ID, PAYLOAD_TYPE, PREDICATE_TYPE, PROOF_SCHEMA,
    STATEMENT_TYPE, canonical_json, dsse_pae, mapping_sha256,
)

ROOT = Path(__file__).resolve().parents[1]
OPENROUTER_MODEL = "liquid/lfm-2.5-2.6b:free"
GEMINI_MODEL = "gemini-3.5-flash-lite"
_KEY_DIR = None
_PRIVATE_KEY = None
_PUBLIC_KEY = None


def _ensure_test_key():
    global _KEY_DIR, _PRIVATE_KEY, _PUBLIC_KEY
    if _KEY_DIR is None:
        _KEY_DIR = tempfile.mkdtemp(prefix="provider-quota-test-key-")
        _PRIVATE_KEY = str(Path(_KEY_DIR) / "test-private.pem")
        _PUBLIC_KEY = str(Path(_KEY_DIR) / "test-public.pem")
        subprocess.run(["openssl", "genpkey", "-algorithm", "Ed25519",
                        "-out", _PRIVATE_KEY], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["openssl", "pkey", "-in", _PRIVATE_KEY,
                        "-pubout", "-out", _PUBLIC_KEY], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        atexit.register(shutil.rmtree, _KEY_DIR, ignore_errors=True)
    os.environ["PROVIDER_QUOTA_PROOF_PUBLIC_KEY"] = _PUBLIC_KEY


def route_record_id(provider: str, model: str) -> str:
    registry = json.loads((ROOT / "ops/quota/registry.json").read_text(
        encoding="utf-8"))
    services = {row["id"]: row for row in registry.get("services", [])
                if isinstance(row, dict) and row.get("lane") == "model"}
    provider_lower = provider.lower()
    candidates = []
    with (ROOT / "ops/quota/endpoints-db.csv").open(
            newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            record_id = row.get("quota_record", "").strip()
            service = services.get(record_id, {})
            service_provider = str(service.get("provider", ""))
            tokens = {part.lower() for part in re.findall(
                r"[A-Za-z0-9]+", service_provider)}
            if (row.get("model", "").strip() == model
                    and (provider_lower == service_provider.lower()
                         or provider_lower in tokens
                         or record_id.split(".", 1)[0].lower() == provider_lower)):
                candidates.append(record_id)
    if not candidates:
        raise ValueError(f"no mapped test route for {provider}/{model}")
    return sorted(set(candidates))[0]


def route_origin_host(record_id: str, model: str) -> str:
    registry = json.loads((ROOT / "ops/quota/registry.json").read_text(
        encoding="utf-8"))
    services = [row for row in registry.get("services", [])
                if isinstance(row, dict) and row.get("id") == record_id
                and row.get("lane") == "model"]
    if len(services) != 1:
        raise ValueError(f"no unique Registry record for {record_id}")
    hosts = services[0].get("quota_origin_hosts", [])
    if hosts:
        return hosts[0]
    with (ROOT / "ops/quota/endpoints-db.csv").open(
            newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if (row.get("quota_record", "").strip() == record_id
                    and row.get("model", "").strip() == model):
                parsed = urlsplit(row.get("endpoint_url", "").strip())
                if parsed.scheme == "https" and parsed.hostname:
                    return parsed.hostname
    raise ValueError(f"no mapped quota origin for {record_id}/{model}")


def make_record(provider="openrouter", model=OPENROUTER_MODEL,
                account="acct-1", *, route_id=None, remaining=7,
                zero_cost_entitlement=True, unit="requests",
                observed_at=None, valid_until=None, source=None,
                context_systems=None):
    now = datetime.now(timezone.utc)
    observed_at = observed_at or (now - timedelta(minutes=2)).isoformat()
    valid_until = valid_until or (now + timedelta(minutes=10)).isoformat()
    route_id = route_id or route_record_id(provider, model)
    if source is None:
        host = route_origin_host(route_id, model)
        path = "/api/v1/key" if route_id == "openrouter.free_models" else "/quota"
        source = {
            "type": "provider-origin", "provider": provider,
            "ref": f"https://{host}{path}", "origin_host": host,
            "method": "GET", "read_only": True, "status_code": 200,
            "response_sha256": "a" * 64,
        }
    return {
        "provider": provider,
        "model": model,
        "account_or_project_ref": account,
        "zero_cost_entitlement": zero_cost_entitlement,
        "remaining": remaining,
        "unit": unit,
        "observed_at": observed_at,
        "valid_until": valid_until,
        "source": source,
        "route_identity": {
            "quota_record_id": route_id,
            "context_systems": list(context_systems or ["bifrost", "temporal", "witness"]),
        },
    }


def sign_records(records, *, mapping_digests=None):
    _ensure_test_key()
    records = list(records)
    statement = {
        "_type": STATEMENT_TYPE,
        "subject": [{
            "name": "provider-quota-records",
            "digest": {"sha256": hashlib.sha256(
                canonical_json(records)).hexdigest()},
        }],
        "predicateType": PREDICATE_TYPE,
        "predicate": {
            "schema": PROOF_SCHEMA,
            "collector": {"id": COLLECTOR_ID, "mode": "read-only"},
            "mapping_sha256": mapping_digests or mapping_sha256(ROOT),
            "records": records,
        },
    }
    payload = canonical_json(statement)
    pae = dsse_pae(PAYLOAD_TYPE, payload)
    with tempfile.TemporaryDirectory(prefix="provider-quota-test-sign-") as temp:
        input_path = Path(temp) / "pae.bin"
        sig_path = Path(temp) / "signature.bin"
        input_path.write_bytes(pae)
        subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey",
                        _PRIVATE_KEY, "-rawin", "-in", str(input_path),
                        "-out", str(sig_path)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        signature = base64.b64encode(sig_path.read_bytes()).decode("ascii")
    return {
        "payloadType": PAYLOAD_TYPE,
        "payload": base64.b64encode(payload).decode("ascii"),
        "signatures": [{"keyid": "test-ed25519", "sig": signature}],
    }


def signed_proof(provider="openrouter", model=OPENROUTER_MODEL,
                 account="acct-1", **record_changes):
    return sign_records([make_record(provider, model, account,
                                     **record_changes)])
