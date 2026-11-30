from __future__ import annotations

import json
import unittest
from pathlib import Path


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


if __name__ == "__main__":
    unittest.main()
