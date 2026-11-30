from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class ResearchAstuteBootstrapTests(unittest.TestCase):
    def test_bootstrap_targets_verified_owner_and_explicit_creation_gate(self) -> None:
        workflow = (ROOT / ".github/workflows/research-astute-organization-bootstrap.yml").read_text(encoding="utf-8")
        self.assertIn("TARGET_ORG: Research-Astute", workflow)
        self.assertIn("provision_missing", workflow)
        self.assertIn("default: false", workflow)
        self.assertIn("if: inputs.provision_missing", workflow)
        self.assertIn("RESEARCH_ASTUTE_GITHUB_TOKEN", workflow)
        self.assertIn("secrets.ARCHWIZ_GITHUB_TOKEN", workflow)
        provision_step = workflow.split("      - name: Provision approved research collections", 1)[1].split("      - name: Publish bootstrap receipt", 1)[0]
        self.assertIn("secrets.OPERATOR_GITHUB_TOKEN", provision_step)
        self.assertNotIn("ARCHWIZ_GITHUB_TOKEN", provision_step)
        self.assertNotIn("github.token", provision_step)
        self.assertIn("private: true", workflow)
        self.assertIn("bootstrap-results.tsv", workflow)
        self.assertIn("trap", provision_step)
        self.assertIn("failed-exit-%s", provision_step)
        self.assertIn("current_name", provision_step)
        self.assertIn("missing-provisioning-credential", provision_step)

    def test_collection_registry_uses_verified_owner_and_five_repositories(self) -> None:
        registry = json.loads((ROOT / "docs/research-astute/registry/collections.json").read_text(encoding="utf-8"))
        repositories = [item["repository"] for item in registry["collections"]]
        self.assertEqual(registry["domain_controller"], "Research-Astute")
        self.assertEqual(
            repositories,
            [
                "Research-Astute/research-astute-space-systems",
                "Research-Astute/research-astute-nasa-missions",
                "Research-Astute/research-astute-tesla-mobility-energy",
                "Research-Astute/research-astute-aerospace-energy-patents",
                "Research-Astute/research-astute-foss-research",
            ],
        )

    def test_registry_links_are_declared_by_request_schema(self) -> None:
        schema = json.loads((ROOT / "docs/research-astute/schemas/engineering-blueprint-request.schema.json").read_text(encoding="utf-8"))
        registry = json.loads((ROOT / "docs/research-astute/registry/engineering-blueprint-requests.json").read_text(encoding="utf-8"))
        self.assertIn("request_schema", schema["required"])
        self.assertIn("request_schema", schema["properties"])
        self.assertIn("request_schema", registry)

    def test_blueprint_accepts_requested_power_and_thermal_views(self) -> None:
        schema = json.loads((ROOT / "docs/research-astute/schemas/engineering-blueprint.schema.json").read_text(encoding="utf-8"))
        views = schema["properties"]["architecture"]["properties"]["views"]["items"]["enum"]
        self.assertIn("power", views)
        self.assertIn("thermal", views)

    def test_relationships_require_source_and_evidence_locator(self) -> None:
        schema = json.loads((ROOT / "docs/research-astute/schemas/research-entity.schema.json").read_text(encoding="utf-8"))
        relationship = schema["properties"]["relationships"]["items"]
        self.assertIn("source_ids", relationship["required"])
        self.assertIn("evidence_locator", relationship["required"])
        self.assertEqual(relationship["properties"]["source_ids"]["minItems"], 1)
        self.assertEqual(relationship["properties"]["evidence_locator"]["type"], "string")

    def test_research_schemas_use_valid_draft_2020_12_contracts(self) -> None:
        schema_dir = ROOT / "docs/research-astute/schemas"
        schemas = sorted(schema_dir.glob("*.schema.json"))
        self.assertGreaterEqual(len(schemas), 4)
        for path in schemas:
            schema = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema", path.name)
            Draft202012Validator.check_schema(schema)

    def test_blueprint_request_registry_validates_against_its_schema(self) -> None:
        schema = json.loads((ROOT / "docs/research-astute/schemas/engineering-blueprint-request.schema.json").read_text(encoding="utf-8"))
        registry = json.loads((ROOT / "docs/research-astute/registry/engineering-blueprint-requests.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(registry)

    def test_source_confirmed_components_require_nonempty_source_ids(self) -> None:
        schema = json.loads((ROOT / "docs/research-astute/schemas/engineering-blueprint.schema.json").read_text(encoding="utf-8"))
        component = schema["properties"]["architecture"]["properties"]["components"]["items"]
        validator = Draft202012Validator(component)
        valid = {"id": "component-1", "name": "Power unit", "role": "Provides electrical power", "evidence_state": "source-confirmed", "source_ids": ["source-1"]}
        validator.validate(valid)
        invalid_records = (
            {key: value for key, value in valid.items() if key != "source_ids"},
            {**valid, "source_ids": []},
            {**valid, "source_ids": [""]},
        )
        for invalid in invalid_records:
            with self.subTest(source_ids=invalid.get("source_ids")):
                with self.assertRaises(ValidationError):
                    validator.validate(invalid)

    def test_relationship_source_ids_reject_empty_identifiers(self) -> None:
        schema = json.loads((ROOT / "docs/research-astute/schemas/research-entity.schema.json").read_text(encoding="utf-8"))
        relationship = schema["properties"]["relationships"]["items"]
        validator = Draft202012Validator(relationship)
        valid = {"predicate": "REFERENCES", "target_entity_id": "entity-2", "source_ids": ["source-1"], "evidence_locator": "page 4"}
        validator.validate(valid)
        with self.assertRaises(ValidationError):
            validator.validate({**valid, "source_ids": [""]})

    def test_private_repository_visibility_requires_an_org_scoped_read_credential(self) -> None:
        workflow = (ROOT / ".github/workflows/research-astute-organization-bootstrap.yml").read_text(encoding="utf-8")
        verify_step = workflow.split("      - name: Verify organization access", 1)[1].split("      - name: Provision approved research collections", 1)[0]
        self.assertIn("ORG_READ_TOKEN", verify_step)
        self.assertIn("private_visibility=verified", verify_step)
        self.assertIn("private_visibility=limited", verify_step)
        self.assertIn("private_visibility=unavailable", verify_step)
        self.assertIn("steps.verify.outputs.private_visibility", workflow)

    def test_bootstrap_actions_usage_uses_the_existing_provisioning_quota_slice(self) -> None:
        allocations = json.loads((ROOT / "ops/quota/allocations.json").read_text(encoding="utf-8"))
        github = next(pool for pool in allocations["pools"] if pool["id"] == "github")
        provisioning = next(item for item in github["slices"] if item.get("lane") == "provisioning")
        self.assertIn("github.actions.minutes", provisioning["primary_services"])
        self.assertIn("research-astute-organization-bootstrap.yml", provisioning["reason"])
        self.assertIn("workflow_dispatch only", provisioning["reason"])

    def test_bootstrap_documentation_explains_credentials_and_partial_recovery(self) -> None:
        readme = (ROOT / "docs/research-astute/README.md").read_text(encoding="utf-8")
        self.assertIn("RESEARCH_ASTUTE_GITHUB_TOKEN", readme)
        self.assertIn("OPERATOR_GITHUB_TOKEN", readme)
        self.assertIn("Full private-repository inventory requires organization-scoped read access", readme)
        self.assertIn("public repository is recorded as a metadata rejection", readme)
        self.assertIn("earlier successful creations", readme)


if __name__ == "__main__":
    unittest.main()
