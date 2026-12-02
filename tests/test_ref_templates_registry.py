"""Contract tests for the typed refTemplates registry."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ci"))
import validate_ref_templates as validator  # noqa: E402


class RefTemplatesRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads((ROOT / "config/ref_templates/registry.json").read_text(encoding="utf-8"))

    def source_record(self):
        return {
            "schema": "refTemplates/v1",
            "ref_id": "SRC-000001",
            "ref_type": "source",
            "title": "Benchmark source item",
            "status": "active",
            "provenance": {
                "origin_type": "repository_file",
                "origin_uri": "docs/example.md",
                "repository": "timerloggedout-spec/termux-monorepo",
                "revision": "a" * 40,
                "content_hash": "b" * 64,
                "captured_at": "2026-11-29T00:00:00Z",
            },
            "relationships": [],
            "classification": {"evidence_state": "verified", "sensitivity": "public", "collection_scope": "hy-mt3-pilot"},
            "version": {"template_version": "1.0.0", "record_version": 1},
            "metadata": {
                "source_language": "en", "target_languages": ["es"], "content_format": "markdown",
                "corpus_class": "technical-documentation", "source_path": "docs/example.md",
                "source_revision": "a" * 40, "source_hash": "b" * 64,
            },
        }

    def test_non_object_registry_is_rejected_without_crashing(self):
        self.assertTrue(any("registry root must be an object" in error for error in validator.validate_record(self.source_record(), [])))

    def test_repository_registry_and_schema_are_valid_json(self):
        schema = json.loads((ROOT / "docs/schemas/REF-TEMPLATES.schema.json").read_text(encoding="utf-8"))
        self.assertEqual([], validator.validate_registry(self.registry))
        self.assertEqual([], validator.validate_schema(schema))
        self.assertIn("ref_id", schema["required"])

    def test_malformed_json_values_return_errors_without_crashing(self):
        record = self.source_record()
        record["ref_type"] = {"unexpected": "object"}
        record["status"] = ["active"]
        record["relationships"] = [{"target_ref": "SRC-000001", "relation": "links", "confidence": [], "evidence_state": {}, "target_state": []}]
        errors = validator.validate_record(record, self.registry, {"SRC-000001"})
        self.assertTrue(any("unknown ref_type" in error for error in errors))
        self.assertTrue(any("invalid status" in error for error in errors))
        self.assertTrue(any("confidence is invalid" in error for error in errors))

    def test_boolean_record_version_is_rejected(self):
        record = self.source_record()
        record["version"]["record_version"] = True
        self.assertTrue(any("positive integer record_version" in error for error in validator.validate_record(record, self.registry)))

    def test_schema_missing_envelope_field_is_rejected(self):
        schema = json.loads((ROOT / "docs/schemas/REF-TEMPLATES.schema.json").read_text(encoding="utf-8"))
        schema["required"].remove("metadata")
        self.assertTrue(any("required fields must match" in error for error in validator.validate_schema(schema)))

    def test_registry_vocabularies_match_validator(self):
        registry = json.loads(json.dumps(self.registry))
        registry["statuses"].remove("blocked")
        self.assertTrue(any("statuses must match" in error for error in validator.validate_registry(registry)))

    def test_invalid_capture_timestamp_is_rejected(self):
        record = self.source_record()
        record["provenance"]["captured_at"] = "yesterday"
        self.assertTrue(any("ISO-8601 date-time" in error for error in validator.validate_record(record, self.registry)))

    def test_metadata_hash_must_be_sha256(self):
        record = self.source_record()
        record["metadata"]["source_hash"] = "short"
        self.assertTrue(any("metadata.source_hash" in error for error in validator.validate_record(record, self.registry)))

    def test_valid_source_record_passes(self):
        self.assertEqual([], validator.validate_record(self.source_record(), self.registry, {"SRC-000001"}))

    def test_malformed_template_prefix_returns_validation_error(self):
        registry = json.loads(json.dumps(self.registry))
        del registry["templates"][0]["prefix"]
        errors = validator.validate_registry(registry)
        self.assertTrue(any("prefix" in error for error in errors))
        self.assertTrue(any("unknown ref_type" in error for error in validator.validate_record(self.source_record(), registry)))

    def test_duplicate_prefix_is_rejected(self):
        registry = json.loads(json.dumps(self.registry))
        registry["templates"][1]["prefix"] = registry["templates"][0]["prefix"]
        self.assertTrue(any("duplicate prefix" in error for error in validator.validate_registry(registry)))

    def test_reference_id_must_match_registered_prefix(self):
        record = self.source_record()
        record["ref_id"] = "ART-000001"
        self.assertTrue(any("must use the SRC- prefix" in error for error in validator.validate_record(record, self.registry)))

    def test_required_metadata_is_enforced(self):
        record = self.source_record()
        del record["metadata"]["source_hash"]
        self.assertTrue(any("source_hash" in error for error in validator.validate_record(record, self.registry)))

    def test_internal_relationship_target_must_resolve(self):
        record = self.source_record()
        record["relationships"] = [{"target_ref": "EXP-404", "relation": "included_in", "confidence": "high", "evidence_state": "candidate", "target_state": "internal"}]
        self.assertTrue(any("internal target does not resolve" in error for error in validator.validate_record(record, self.registry, {"SRC-000001"})))

    def test_verified_relationship_accepts_verified_evidence_record(self):
        source = self.source_record()
        source["relationships"] = [{"target_ref": "EVD-000001", "relation": "supported_by", "confidence": "high", "evidence_state": "verified", "target_state": "internal", "evidence_ref": "EVD-000001"}]
        evidence = {
            "schema": "refTemplates/v1", "ref_id": "EVD-000001", "ref_type": "evidence", "title": "Verified evidence", "status": "active",
            "provenance": {"origin_type": "manual_review", "origin_uri": "review://fixture", "captured_at": "2026-11-29T00:00:00Z"},
            "relationships": [], "classification": {"evidence_state": "verified", "sensitivity": "public", "collection_scope": "hy-mt3-pilot"},
            "version": {"template_version": "1.0.0", "record_version": 1},
            "metadata": {"evidence_kind": "review", "observation": "Direct reviewer confirmation", "source_ref": "SRC-000001", "observed_at": "2026-11-29T00:00:00Z", "evidence_location": "review://fixture", "confidence": "high"}
        }
        self.assertEqual([], validator.validate_records([source, evidence], self.registry))

    def test_verified_relationship_requires_evidence_record(self):
        record = self.source_record()
        record["relationships"] = [{"target_ref": "EXP-000001", "relation": "included_in", "confidence": "high", "evidence_state": "verified", "target_state": "internal", "evidence_ref": "EVD-404"}]
        errors = validator.validate_records([record], self.registry)
        self.assertTrue(any("evidence_ref must resolve to verified evidence" in error for error in errors))

    def test_sensitive_field_keys_are_rejected(self):
        record = self.source_record()
        record["metadata"]["api_key"] = "fixture-secret"
        self.assertTrue(any("sensitive field key excluded" in error for error in validator.validate_record(record, self.registry)))

    def test_camel_case_secret_keys_are_rejected(self):
        record = self.source_record()
        record["metadata"]["apiKey"] = "fixture-secret"
        self.assertTrue(any("sensitive field key excluded" in error for error in validator.validate_record(record, self.registry)))

    def test_duplicate_record_ids_are_rejected(self):
        record = self.source_record()
        errors = validator.validate_records([record, record], self.registry)
        self.assertTrue(any("duplicate ref_id" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
