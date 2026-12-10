"""Fail-closed DSSE/in-toto verifier for exact provider quota evidence.

The verifier performs no provider requests or signing. It supports the existing
static PEM trust path and an explicitly supplied local GitHub OIDC/Sigstore bundle.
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
MAX_ENVELOPE_BYTES = 1_500_000
KEYLESS_REPO = "timerloggedout-spec/termux-monorepo"
KEYLESS_SIGNER_WORKFLOW = (
    "github.com/timerloggedout-spec/termux-monorepo/"
    ".github/workflows/provider-batch.yml"
)
KEYLESS_SOURCE_REF = "refs/heads/master"
KEYLESS_OIDC_ISSUER = "https://token.actions.githubusercontent.com"
KEYLESS_PREDICATE_TYPE = "https://slsa.dev/provenance/v1"
OPENROUTER_KEY_SOURCE = "https://openrouter.ai/api/v1/key"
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


def _verify_keyless_bundle(envelope: dict, proof_path: str | None,
                           bundle_path: str | None):
    """Verify exact proof-file bytes against a pinned GitHub OIDC signer."""
    if not proof_path:
        return None, "quota_proof_sigstore_bundle_missing"
    proof_file = Path(proof_path)
    bundle_file = Path(bundle_path) if bundle_path else None
    if not proof_file.is_file() or (bundle_file and not bundle_file.is_file()):
        return None, "quota_proof_sigstore_bundle_missing"
    if bundle_file is None and not os.environ.get("GH_TOKEN"):
        return None, "quota_proof_sigstore_bundle_missing"
    try:
        raw = proof_file.read_bytes()
        if not raw or len(raw) > MAX_ENVELOPE_BYTES:
            return None, "quota_proof_attestation_invalid"
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                            parse_constant=lambda _: (_ for _ in ()).throw(
                                ValueError("nonfinite JSON")))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return None, "quota_proof_attestation_invalid"
    if parsed != envelope:
        return None, "quota_proof_attestation_invalid"
    gh = shutil.which("gh")
    if not gh:
        return None, "quota_proof_signature_verifier_unavailable"

    try:
        with tempfile.TemporaryDirectory(prefix="quota-proof-sigstore-") as temp:
            artifact = Path(temp) / "provider-quota-proof.json"
            artifact.write_bytes(raw)
            command = [gh, "attestation", "verify", str(artifact)]
            if bundle_file:
                command.extend(["--bundle", str(bundle_file)])
            command.extend([
                 "--repo", KEYLESS_REPO,
                 "--signer-workflow", KEYLESS_SIGNER_WORKFLOW,
                 "--source-ref", KEYLESS_SOURCE_REF,
                 "--cert-oidc-issuer", KEYLESS_OIDC_ISSUER,
                 "--predicate-type", KEYLESS_PREDICATE_TYPE,
                 "--deny-self-hosted-runners", "--format", "json"])
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, timeout=20, check=False,
            )
    except (OSError, subprocess.SubprocessError):
        return None, "quota_proof_signature_verifier_unavailable"
    if result.returncode != 0:
        return None, "quota_proof_signature_invalid"
    try:
        attestations = json.loads(result.stdout)
    except (TypeError, json.JSONDecodeError):
        return None, "quota_proof_attestation_invalid"
    if not isinstance(attestations, list):
        return None, "quota_proof_attestation_invalid"

    subject_sha = hashlib.sha256(raw).hexdigest()
    for row in attestations:
        verification = row.get("verificationResult") if isinstance(row, dict) else None
        statement = (verification.get("statement")
                     if isinstance(verification, dict) else None)
        subjects = statement.get("subject") if isinstance(statement, dict) else None
        cert = verification.get("signature", {}).get("certificate") if (
            isinstance(verification, dict)
            and isinstance(verification.get("signature"), dict)) else None
        timestamps = verification.get("verifiedTimestamps") if isinstance(
            verification, dict) else None
        if (isinstance(statement, dict)
                and statement.get("predicateType") == KEYLESS_PREDICATE_TYPE
                and isinstance(subjects, list) and len(subjects) == 1
                and isinstance(subjects[0], dict)
                and isinstance(subjects[0].get("digest"), dict)
                and subjects[0]["digest"].get("sha256") == subject_sha
                and isinstance(cert, dict) and cert
                and isinstance(timestamps, list) and timestamps):
            return {
                "subject_sha256": subject_sha,
                "signer_workflow": KEYLESS_SIGNER_WORKFLOW,
                "source_ref": KEYLESS_SOURCE_REF,
            }, None
    return None, "quota_proof_attestation_invalid"


def verify_envelope(envelope: dict | None, *, root: Path = ROOT,
                    public_key_path: str | None = None,
                    proof_path: str | None = None,
                    sigstore_bundle_path: str | None = None):
    """Return verified statement metadata and records, or (None, hold_reason)."""
    if not isinstance(envelope, dict):
        return None, "quota_proof_missing"
    if (envelope.get("payloadType") != PAYLOAD_TYPE
            or not isinstance(envelope.get("payload"), str)
            or not isinstance(envelope.get("signatures"), list)):
        return None, "quota_proof_signature_missing"

    signatures = envelope["signatures"]
    keyless_metadata = None
    signature_row = {}
    key_path = None
    if not signatures:
        if not proof_path:
            return None, "quota_proof_signature_missing"
        if not sigstore_bundle_path and not os.environ.get("GH_TOKEN"):
            return None, "quota_proof_sigstore_bundle_missing"
        keyless_metadata, keyless_error = _verify_keyless_bundle(
            envelope, proof_path, sigstore_bundle_path)
        if keyless_error:
            return None, keyless_error
    elif len(signatures) == 1:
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
        signature_row = signatures[0]
        if not isinstance(signature_row, dict) or not isinstance(
                signature_row.get("sig"), str):
            return None, "quota_proof_signature_invalid"
    else:
        return None, "quota_proof_signature_missing"

    try:
        payload = base64.b64decode(envelope["payload"], validate=True)
        signature = (base64.b64decode(signature_row["sig"], validate=True)
                     if key_path else b"")
    except (ValueError, TypeError):
        return None, "quota_proof_signature_invalid"
    if (not payload or len(payload) > MAX_PAYLOAD_BYTES
            or (key_path and not signature)):
        return None, "quota_proof_signature_invalid"

    if key_path:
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
    if key_path:
        try:
            key_sha = hashlib.sha256(key_path.read_bytes()).hexdigest()
        except OSError:
            return None, "quota_proof_trust_key_unavailable"
        signing_scheme = "dsse-ed25519-pem"
    else:
        key_sha = None
        signing_scheme = "github-oidc-sigstore"
    metadata = {
        "records": records,
        "envelope_sha256": envelope_sha,
        "payload_sha256": payload_sha,
        "trust_key_sha256": key_sha,
        "signature_keyid": signature_row.get("keyid"),
        "signing_scheme": signing_scheme,
        "sigstore_subject_sha256": (keyless_metadata or {}).get("subject_sha256"),
        "sigstore_signer_workflow": (keyless_metadata or {}).get("signer_workflow"),
        "sigstore_source_ref": (keyless_metadata or {}).get("source_ref"),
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


def validate_openrouter_key_source(record: dict, source: dict,
                                   *, root: Path = ROOT) -> str | None:
    """Validate a key-scoped counter without treating its key as an account."""
    if (not isinstance(record, dict)
            or record.get("record_type") != "provider-key-counter/v1"
            or record.get("provider") != "openrouter"
            or record.get("service_id") != "openrouter.key"):
        return "quota_proof_route_identity_missing"
    if (not isinstance(source, dict)
            or source.get("type") != "provider-origin"
            or source.get("provider") != "openrouter"
            or source.get("method") != "GET"
            or source.get("read_only") is not True
            or source.get("status_code") != 200
            or not isinstance(source.get("response_sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", source["response_sha256"])):
        return "quota_proof_source_unverified"
    try:
        registry = json.loads((Path(root) / MAPPING_PATHS["registry"]).read_text(
            encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return "quota_proof_mapping_unavailable"
    rows = [row for row in registry.get("services", [])
            if isinstance(row, dict) and row.get("id") == "openrouter.key"
            and row.get("lane") == "model-observation"
            and row.get("provider") == "openrouter"]
    if len(rows) != 1 or f"GET {OPENROUTER_KEY_SOURCE}" not in rows[0].get("live", ""):
        return "quota_proof_route_unmapped"
    ref = source.get("ref")
    if ref != OPENROUTER_KEY_SOURCE or source.get("origin_host") != "openrouter.ai":
        return "quota_proof_source_unverified"
    try:
        parsed = urlsplit(ref)
        port = parsed.port
    except (TypeError, ValueError):
        return "quota_proof_source_unverified"
    if (parsed.scheme != "https" or parsed.hostname != "openrouter.ai"
            or parsed.path != "/api/v1/key" or parsed.query or parsed.fragment
            or parsed.username or parsed.password or port not in (None, 443)):
        return "quota_proof_source_unverified"
    return None
