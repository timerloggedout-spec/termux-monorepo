#!/usr/bin/env python3
"""Validate the typed refTemplates registry and its record set (stdlib only)."""
from __future__ import annotations

import json
import re
from datetime import datetime
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / "config" / "ref_templates" / "registry.json"
SCHEMA_PATH = ROOT / "docs" / "schemas" / "REF-TEMPLATES.schema.json"
RECORDS_PATH = ROOT / "config" / "ref_templates" / "records"
STATUSES = {"draft", "active", "superseded", "archived", "pending", "blocked"}
EVIDENCE_STATES = {"verified", "candidate", "disputed", "unverified"}
SENSITIVITY = {"public", "internal", "restricted"}
CONFIDENCE = {"high", "medium", "low", "unknown"}
ENVELOPE_FIELDS = {"schema", "ref_id", "ref_type", "title", "status", "provenance", "relationships", "classification", "version", "metadata"}
RELATIONSHIP_TARGET_STATES = {"internal", "external", "unresolved"}
ORIGIN_TYPES = {"repository_file", "github_issue", "github_pr", "workflow_run", "external_source", "manual_review", "generated_artifact"}
SECRET_KEYS = {"token", "accesstoken", "refreshtoken", "apikey", "secret", "secretvalue", "password", "authorization", "cookie", "privatekey", "sessionstore", "credential", "credentialvalue", "clientsecret"}
SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _walk_secret_keys(value: Any, path: str = "") -> list[str]:
    findings: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else key
            normalized_key = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if normalized_key in SECRET_KEYS:
                findings.append(child_path)
            findings.extend(_walk_secret_keys(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            findings.extend(_walk_secret_keys(child, f"{path}[{index}]"))
    return findings


def validate_registry(registry: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(registry, dict):
        return ["registry root must be an object"]
    if registry.get("schema_version") != "refTemplates/v1":
        errors.append("schema_version must equal refTemplates/v1")
    if registry.get("schema_path") != "docs/schemas/REF-TEMPLATES.schema.json":
        errors.append("schema_path must point to the canonical record schema")
    if registry.get("record_directory") != "config/ref_templates/records":
        errors.append("record_directory must point to the canonical records directory")
    if registry.get("id_format") != "<PREFIX>-<STABLE-ID>":
        errors.append("id_format must use the canonical prefix and stable-ID form")
    if registry.get("hash_algorithm") != "sha256":
        errors.append("hash_algorithm must equal sha256")
    for field, expected in (("statuses", STATUSES), ("evidence_states", EVIDENCE_STATES), ("relationship_target_states", RELATIONSHIP_TARGET_STATES)):
        values = registry.get(field)
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values) or set(values) != expected:
            errors.append(f"{field} must match the validator vocabulary")
    templates = registry.get("templates")
    if not isinstance(templates, list) or not templates:
        return errors + ["templates must be a non-empty array"]
    seen_ids: set[str] = set()
    seen_types: set[str] = set()
    seen_prefixes: set[str] = set()
    for index, template in enumerate(templates):
        label = f"templates[{index}]"
        if not isinstance(template, dict):
            errors.append(f"{label} must be an object")
            continue
        template_id = template.get("template_id")
        ref_type = template.get("ref_type")
        prefix = template.get("prefix")
        required = template.get("required_metadata")
        if not isinstance(template_id, str) or not re.fullmatch(r"RT-[A-Z0-9]+-[0-9]{3}", template_id):
            errors.append(f"{label}.template_id must match RT-<TYPE>-<3-digit-version>")
        elif template_id in seen_ids:
            errors.append(f"duplicate template_id: {template_id}")
        else:
            seen_ids.add(template_id)
        if not isinstance(ref_type, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", ref_type):
            errors.append(f"{label}.ref_type must be a snake_case identifier")
        elif ref_type in seen_types:
            errors.append(f"duplicate ref_type: {ref_type}")
        else:
            seen_types.add(ref_type)
        if not isinstance(prefix, str) or not re.fullmatch(r"[A-Z][A-Z0-9]{1,7}", prefix):
            errors.append(f"{label}.prefix must be an uppercase reference prefix")
        elif prefix in seen_prefixes:
            errors.append(f"duplicate prefix: {prefix}")
        else:
            seen_prefixes.add(prefix)
        if not isinstance(required, list) or any(not isinstance(item, str) for item in required):
            errors.append(f"{label}.required_metadata must be an array of strings")
        elif len(required) != len(set(required)):
            errors.append(f"{label}.required_metadata contains duplicates")
    return errors


def validate_schema(schema: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(schema, dict):
        return ["record schema root must be an object"]
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append("record schema must declare JSON Schema draft 2020-12")
    if schema.get("type") != "object":
        errors.append("record schema root type must be object")
    if schema.get("additionalProperties") is not False:
        errors.append("record schema must close the top-level envelope")
    required = schema.get("required")
    if not isinstance(required, list) or set(required) != ENVELOPE_FIELDS or len(required) != len(ENVELOPE_FIELDS):
        errors.append("record schema required fields must match the canonical envelope")
    properties = schema.get("properties")
    if not isinstance(properties, dict) or not ENVELOPE_FIELDS.issubset(properties):
        errors.append("record schema properties must define every canonical envelope field")
    elif not isinstance(properties.get("schema"), dict) or properties["schema"].get("const") != "refTemplates/v1":
        errors.append("record schema must pin schema to refTemplates/v1")
    return errors


def _template_map(registry: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        item["ref_type"]: item
        for item in registry.get("templates", [])
        if isinstance(item, dict)
        and isinstance(item.get("ref_type"), str)
        and isinstance(item.get("prefix"), str)
        and isinstance(item.get("required_metadata"), list)
    }


def validate_record(record: Any, registry: dict[str, Any], known_refs: set[str] | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(registry, dict):
        return ["registry root must be an object"]
    if not isinstance(record, dict):
        return ["record root must be an object"]
    required_top = {"schema", "ref_id", "ref_type", "title", "status", "provenance", "relationships", "classification", "version", "metadata"}
    missing = sorted(required_top - set(record))
    if missing:
        errors.append(f"missing envelope fields: {', '.join(missing)}")
    if record.get("schema") != registry.get("schema_version"):
        errors.append("record schema does not match registry schema_version")
    ref_type = record.get("ref_type")
    template = _template_map(registry).get(ref_type) if isinstance(ref_type, str) else None
    if template is None:
        errors.append(f"unknown ref_type: {record.get('ref_type')!r}")
    else:
        prefix = template["prefix"]
        ref_id = record.get("ref_id")
        if not isinstance(ref_id, str) or not re.fullmatch(re.escape(prefix) + r"-[A-Z0-9][A-Z0-9._-]*", ref_id):
            errors.append(f"ref_id must use the {prefix}- prefix")
        metadata = record.get("metadata")
        if not isinstance(metadata, dict):
            errors.append("metadata must be an object")
        else:
            missing_metadata = sorted(set(template["required_metadata"]) - set(metadata))
            if missing_metadata:
                errors.append(f"missing metadata fields: {', '.join(missing_metadata)}")
            for hash_key in ("source_hash", "configuration_hash", "input_hash", "output_hash", "content_hash"):
                if hash_key in metadata and (not isinstance(metadata[hash_key], str) or not SHA256.fullmatch(metadata[hash_key])):
                    errors.append(f"metadata.{hash_key} must be a lowercase SHA-256 digest")
    if not isinstance(record.get("title"), str) or not record["title"].strip():
        errors.append("title must be a non-empty string")
    if not isinstance(record.get("status"), str) or record["status"] not in STATUSES:
        errors.append(f"invalid status: {record.get('status')!r}")
    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("provenance must be an object")
    else:
        for key in ("origin_type", "origin_uri", "captured_at"):
            if not isinstance(provenance.get(key), str) or not provenance[key].strip():
                errors.append(f"provenance.{key} must be a non-empty string")
        captured_at = provenance.get("captured_at")
        if isinstance(captured_at, str):
            try:
                parsed_time = datetime.fromisoformat(captured_at.replace("Z", "+00:00"))
                if parsed_time.tzinfo is None:
                    errors.append("provenance.captured_at must include a timezone")
            except ValueError:
                errors.append("provenance.captured_at must be ISO-8601 date-time")
        if not isinstance(provenance.get("origin_type"), str) or provenance["origin_type"] not in ORIGIN_TYPES:
            errors.append("provenance.origin_type is invalid")
        content_hash = provenance.get("content_hash")
        if content_hash is not None and (not isinstance(content_hash, str) or not SHA256.fullmatch(content_hash)):
            errors.append("provenance.content_hash must be a lowercase SHA-256 digest or null")
    classification = record.get("classification")
    if not isinstance(classification, dict):
        errors.append("classification must be an object")
    else:
        if not isinstance(classification.get("evidence_state"), str) or classification["evidence_state"] not in EVIDENCE_STATES:
            errors.append("classification.evidence_state is invalid")
        if not isinstance(classification.get("sensitivity"), str) or classification["sensitivity"] not in SENSITIVITY:
            errors.append("classification.sensitivity is invalid")
        if not isinstance(classification.get("collection_scope"), str) or not classification["collection_scope"].strip():
            errors.append("classification.collection_scope must be a non-empty string")
    version = record.get("version")
    if not isinstance(version, dict) or not isinstance(version.get("template_version"), str) or not isinstance(version.get("record_version"), int) or isinstance(version.get("record_version"), bool) or version.get("record_version", 0) < 1:
        errors.append("version requires template_version and positive integer record_version")
    relationships = record.get("relationships")
    if not isinstance(relationships, list):
        errors.append("relationships must be an array")
    else:
        for index, relation in enumerate(relationships):
            label = f"relationships[{index}]"
            if not isinstance(relation, dict):
                errors.append(f"{label} must be an object")
                continue
            for key in ("target_ref", "relation", "confidence", "evidence_state", "target_state"):
                if key not in relation:
                    errors.append(f"{label}.{key} is required")
            for key in ("target_ref", "relation"):
                if key in relation and (not isinstance(relation[key], str) or not relation[key].strip()):
                    errors.append(f"{label}.{key} must be a non-empty string")
            if not isinstance(relation.get("confidence"), str) or relation["confidence"] not in CONFIDENCE:
                errors.append(f"{label}.confidence is invalid")
            if not isinstance(relation.get("evidence_state"), str) or relation["evidence_state"] not in EVIDENCE_STATES:
                errors.append(f"{label}.evidence_state is invalid")
            target_state = relation.get("target_state")
            if target_state == "internal" and known_refs is not None and relation.get("target_ref") not in known_refs:
                errors.append(f"{label} internal target does not resolve: {relation.get('target_ref')}")
            elif target_state == "external":
                if not isinstance(relation.get("external_uri"), str) or not relation["external_uri"].startswith(("https://", "http://")):
                    errors.append(f"{label} external target requires an HTTP(S) external_uri")
            elif target_state == "unresolved":
                if not isinstance(relation.get("resolution_note"), str) or not relation["resolution_note"].strip():
                    errors.append(f"{label} unresolved target requires resolution_note")
            elif not isinstance(target_state, str) or target_state not in {"internal", "external", "unresolved"}:
                errors.append(f"{label}.target_state is invalid")
            if relation.get("evidence_state") == "verified" and not isinstance(relation.get("evidence_ref"), str):
                errors.append(f"{label} verified relationship requires evidence_ref")
    for key_path in _walk_secret_keys(record):
        errors.append(f"sensitive field key excluded: {key_path}")
    return errors


def validate_records(records: list[Any], registry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    refs: set[str] = set()
    for record in records:
        if isinstance(record, dict) and isinstance(record.get("ref_id"), str):
            if record["ref_id"] in refs:
                errors.append(f"duplicate ref_id: {record['ref_id']}")
            refs.add(record["ref_id"])
    for record in records:
        ref_id = record.get("ref_id", "<unknown>") if isinstance(record, dict) else "<unknown>"
        errors.extend(f"{ref_id}: {error}" for error in validate_record(record, registry, refs))
    for record in records:
        if not isinstance(record, dict):
            continue
        relations = record.get("relationships", [])
        for relation in relations if isinstance(relations, list) else []:
            if not isinstance(relation, dict) or relation.get("evidence_state") != "verified":
                continue
            evidence_ref = relation.get("evidence_ref")
            evidence = next((item for item in records if isinstance(item, dict) and item.get("ref_id") == evidence_ref), None)
            evidence_state = evidence.get("classification", {}).get("evidence_state") if isinstance(evidence, dict) and isinstance(evidence.get("classification"), dict) else None
            if evidence is None or evidence.get("ref_type") != "evidence" or evidence_state != "verified":
                errors.append(f"{record.get('ref_id')}: verified relationship evidence_ref must resolve to verified evidence")
    return errors


def main() -> int:
    try:
        registry = _load_json(REGISTRY_PATH)
        schema = _load_json(SCHEMA_PATH)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: registry input error: {exc}", file=sys.stderr)
        return 2
    errors = validate_registry(registry)
    errors.extend(validate_schema(schema))
    records: list[Any] = []
    if RECORDS_PATH.exists():
        for path in sorted(RECORDS_PATH.glob("*.json")):
            try:
                records.append(_load_json(path))
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"{path.relative_to(ROOT)}: {exc}")
    errors.extend(validate_records(records, registry))
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(registry['templates'])} templates; {len(records)} records; schema {registry['schema_version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
