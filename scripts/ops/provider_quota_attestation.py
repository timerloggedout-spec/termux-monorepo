"""Fail-closed DSSE/in-toto verifier for exact provider quota evidence.

The verifier performs no network requests and never creates trust keys. Production
admission requires a configured public key in PROVIDER_QUOTA_PROOF_PUBLIC_KEY.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PAYLOAD_TYPE = "application/vnd.in-toto+json"
STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PREDICATE_TYPE = (
    "https://github.com/timerloggedout-spec/termux-monorepo/"
    "attestations/provider-quota-proof/v2"
)
PROOF_SCHEMA = "provider-quota-proof/v2"
COLLECTOR_ID = "witness.provider-quota-collector"
MAX_PAYLOAD_BYTES = 1_048_576
MAPPING_PATHS = {
    "registry": "ops/quota/registry.json",
    "endpoints_db": "ops/quota/endpoints-db.csv",
    "integration_index": "ops/telemetry/integration-observability-index.json",
}


def canonical_json(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def dsse_pae(payload_type: str, payload: bytes) -> bytes:
    """Return the DSSE v1 Pre-Authentication Encoding for a payload."""
    payload_type_bytes = payload_type.encode("utf-8")
    return (b"DSSEv1 " + str(len(payload_type_bytes)).encode("ascii") + b" "
            + payload_type_bytes + b" " + str(len(payload)).encode("ascii")
            + b" " + payload)


def mapping_sha256(root: Path = ROOT) -> dict[str, str]:
    result = {}
    for name, rel in MAPPING_PATHS.items():
        path = Path(root) / rel
        result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def verify_envelope(envelope: dict | None, *, root: Path = ROOT,
                    public_key_path: str | None = None):
    """Return verified statement metadata and records, or (None, hold_reason)."""
    if not isinstance(envelope, dict):
        return None, "quota_proof_missing"
    if (envelope.get("payloadType") != PAYLOAD_TYPE
            or not isinstance(envelope.get("payload"), str)
            or not isinstance(envelope.get("signatures"), list)
            or len(envelope["signatures"]) != 1):
        return None, "quota_proof_signature_missing"

    key_name = public_key_path or os.environ.get(
        "PROVIDER_QUOTA_PROOF_PUBLIC_KEY", "").strip()
    if not key_name:
        return None, "quota_proof_trust_key_missing"
    key_path = Path(key_name)
    if not key_path.is_file():
        return None, "quota_proof_trust_key_unavailable"
    openssl = shutil.which("openssl")
    if not openssl:
        return None, "quota_proof_signature_verifier_unavailable"

    signature_row = envelope["signatures"][0]
    if not isinstance(signature_row, dict) or not isinstance(
            signature_row.get("sig"), str):
        return None, "quota_proof_signature_invalid"
    try:
        payload = base64.b64decode(envelope["payload"], validate=True)
        signature = base64.b64decode(signature_row["sig"], validate=True)
    except (ValueError, TypeError):
        return None, "quota_proof_signature_invalid"
    if not payload or len(payload) > MAX_PAYLOAD_BYTES or not signature:
        return None, "quota_proof_signature_invalid"

    pae = dsse_pae(PAYLOAD_TYPE, payload)
    try:
        with tempfile.TemporaryDirectory(prefix="quota-proof-verify-") as temp:
            data_path = Path(temp) / "pae.bin"
            sig_path = Path(temp) / "signature.bin"
            data_path.write_bytes(pae)
            sig_path.write_bytes(signature)
            result = subprocess.run(
                [openssl, "pkeyutl", "-verify", "-pubin", "-inkey",
                 str(key_path), "-rawin", "-in", str(data_path),
                 "-sigfile", str(sig_path)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=8, check=False,
            )
    except (OSError, subprocess.SubprocessError):
        return None, "quota_proof_signature_verifier_unavailable"
    if result.returncode != 0:
        return None, "quota_proof_signature_invalid"

    try:
        statement = json.loads(payload.decode("utf-8"),
                               object_pairs_hook=_unique_object,
                               parse_constant=lambda _: (_ for _ in ()).throw(
                                   ValueError("nonfinite JSON")))
    except (UnicodeError, json.JSONDecodeError, ValueError):
        return None, "quota_proof_attestation_invalid"
    if (not isinstance(statement, dict)
            or statement.get("_type") != STATEMENT_TYPE
            or statement.get("predicateType") != PREDICATE_TYPE):
        return None, "quota_proof_attestation_invalid"
    predicate = statement.get("predicate")
    if (not isinstance(predicate, dict)
            or predicate.get("schema") != PROOF_SCHEMA
            or predicate.get("collector") != {
                "id": COLLECTOR_ID, "mode": "read-only"}
            or not isinstance(predicate.get("records"), list)):
        return None, "quota_proof_attestation_invalid"

    records = predicate["records"]
    subjects = statement.get("subject")
    records_hash = hashlib.sha256(canonical_json(records)).hexdigest()
    if (not isinstance(subjects, list) or len(subjects) != 1
            or not isinstance(subjects[0], dict)
            or not isinstance(subjects[0].get("digest"), dict)
            or subjects[0]["digest"].get("sha256") != records_hash):
        return None, "quota_proof_attestation_invalid"
    try:
        expected_mapping = mapping_sha256(Path(root))
    except OSError:
        return None, "quota_proof_mapping_unavailable"
    if predicate.get("mapping_sha256") != expected_mapping:
        return None, "quota_proof_mapping_mismatch"

    envelope_sha = hashlib.sha256(canonical_json(envelope)).hexdigest()
    payload_sha = hashlib.sha256(payload).hexdigest()
    try:
        key_sha = hashlib.sha256(key_path.read_bytes()).hexdigest()
    except OSError:
        return None, "quota_proof_trust_key_unavailable"
    metadata = {
        "records": records,
        "envelope_sha256": envelope_sha,
        "payload_sha256": payload_sha,
        "trust_key_sha256": key_sha,
        "signature_keyid": signature_row.get("keyid"),
    }
    return metadata, None


def validate_route_identity(provider: str, model: str, route_identity: dict,
                            *, root: Path = ROOT) -> str | None:
    """Bind an attested route to the current quota Registry and endpoint DB."""
    if not isinstance(route_identity, dict):
        return "quota_proof_route_identity_missing"
    record_id = route_identity.get("quota_record_id")
    if not isinstance(record_id, str) or not record_id.strip():
        return "quota_proof_route_identity_missing"
    try:
        registry = json.loads((Path(root) / MAPPING_PATHS["registry"]).read_text(
            encoding="utf-8"))
        services = [row for row in registry.get("services", [])
                    if isinstance(row, dict) and row.get("id") == record_id
                    and row.get("lane") == "model"]
        if len(services) != 1:
            return "quota_proof_route_unmapped"
        service_provider = services[0].get("provider")
        provider_tokens = {part.lower() for part in re.findall(
            r"[A-Za-z0-9]+", str(provider))}
        service_tokens = {part.lower() for part in re.findall(
            r"[A-Za-z0-9]+", str(service_provider))}
        route_family = record_id.split(".", 1)[0].lower()
        if (provider.lower() != str(service_provider).lower()
                and provider.lower() not in service_tokens
                and provider.lower() != route_family
                and not (provider_tokens & service_tokens)):
            return "quota_proof_route_provider_mismatch"
        with (Path(root) / MAPPING_PATHS["endpoints_db"]).open(
                newline="", encoding="utf-8") as handle:
            import csv
            mapped = any(
                row.get("quota_record", "").strip() == record_id
                and row.get("model", "").strip() == model
                for row in csv.DictReader(handle))
        if not mapped:
            return "quota_proof_route_unmapped"
        context = route_identity.get("context_systems", [])
        if not isinstance(context, list) or any(
                not isinstance(item, str) for item in context):
            return "quota_proof_route_context_unmapped"
        index = json.loads((Path(root) / MAPPING_PATHS[
            "integration_index"]).read_text(encoding="utf-8"))
        system_ids = {row.get("id") for row in index.get("systems", [])
                      if isinstance(row, dict) and isinstance(row.get("id"), str)}
        if any(item not in system_ids for item in context):
            return "quota_proof_route_context_unmapped"
    except (OSError, UnicodeError, json.JSONDecodeError):
        return "quota_proof_mapping_unavailable"
    return None


def _mapped_origin_hosts(record_id: str, model: str,
                         root: Path = ROOT) -> set[str]:
    """Resolve source hosts from the existing Registry and exact endpoint map."""
    try:
        registry = json.loads((Path(root) / MAPPING_PATHS["registry"]).read_text(
            encoding="utf-8"))
        records = [row for row in registry.get("services", [])
                   if isinstance(row, dict) and row.get("id") == record_id
                   and row.get("lane") == "model"]
        if len(records) != 1:
            return set()
        hosts = {str(host).lower().rstrip(".")
                 for host in records[0].get("quota_origin_hosts", [])
                 if isinstance(host, str) and host.strip()}
        with (Path(root) / MAPPING_PATHS["endpoints_db"]).open(
                newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if (row.get("quota_record", "").strip() != record_id
                        or row.get("model", "").strip() != model):
                    continue
                endpoint = row.get("endpoint_url", "").strip()
                parsed = urlsplit(endpoint)
                if (parsed.scheme == "https" and parsed.hostname
                        and not parsed.username and not parsed.password
                        and parsed.port in (None, 443)):
                    hosts.add(parsed.hostname.lower().rstrip("."))
        return hosts
    except (OSError, UnicodeError, json.JSONDecodeError, csv.Error, ValueError):
        return set()


def validate_provider_origin_source(source: dict, provider: str,
                                    model: str, record_id: str,
                                    *, root: Path = ROOT) -> str | None:
    if (not isinstance(source, dict)
            or source.get("type") != "provider-origin"
            or source.get("provider") != provider
            or source.get("method") != "GET"
            or source.get("read_only") is not True
            or source.get("status_code") != 200
            or not isinstance(source.get("response_sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", source["response_sha256"])):
        return "quota_proof_source_unverified"
    ref = source.get("ref")
    if not isinstance(ref, str):
        return "quota_proof_source_unverified"
    try:
        parsed = urlsplit(ref)
        port = parsed.port
    except ValueError:
        return "quota_proof_source_unverified"
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.password or parsed.fragment or parsed.query
            or port not in (None, 443)
            or source.get("origin_host") != parsed.hostname):
        return "quota_proof_source_unverified"
    if parsed.hostname.lower().rstrip(".") not in _mapped_origin_hosts(
            record_id, model, Path(root)):
        return "quota_proof_source_unmapped"
    return None
