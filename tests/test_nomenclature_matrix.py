import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("nomenclature_validator", ROOT / "scripts/ci/validate_nomenclature_matrix.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
SEED = ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"

class NomenclatureMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(SEED.read_text(encoding="utf-8"))

    def test_seed_validates(self):
        self.assertEqual([], MODULE.validate(self.data))

    def test_monomials_and_mappings_resolve(self):
        concepts = {c["concept_id"] for c in self.data["concepts"]}
        sources = {s["source_id"] for s in self.data["sources"]}
        for label in self.data["labels"]:
            self.assertIn(label["concept_id"], concepts)
            self.assertTrue(set(label["source_ids"]) <= sources)
        for mapping in self.data["mappings"]:
            self.assertIn(mapping["source_concept_id"], concepts)
            self.assertIn(mapping["target_concept_id"], concepts)

    def test_exact_match_cannot_be_accepted_without_sources(self):
        bad = json.loads(json.dumps(self.data))
        bad["mappings"][0].update(relation="exact_match", status="accepted", source_ids=[])
        self.assertTrue(any("requires evidence" in e for e in MODULE.validate(bad)))

    def test_hidden_search_alias_is_a_supported_label_type(self):
        data = json.loads(json.dumps(self.data))
        data["labels"][0]["label_type"] = "hidden_search_alias"
        self.assertEqual([], MODULE.validate(data))

    def test_schema_and_validator_agree_on_hidden_search_alias(self):
        schema = (ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql").read_text(encoding="utf-8")
        self.assertIn("hidden_search_alias", schema)
        self.assertIn("hidden_search_alias", MODULE.LABEL_TYPES)

    def test_architecture_terms_keep_provisional_candidates_and_broad_rows_unmapped(self):
        terms = self.data["architecture_terms"]
        self.assertGreaterEqual(len(terms), 1)
        x86_prefix = "x86-instr-x86csv-c638bbba-"
        x86_terms = [term for term in terms if term["term_record_id"].startswith(x86_prefix)]
        self.assertEqual(1308, len(x86_terms))
        self.assertTrue(all(term["status"] == "candidate" for term in terms if not term["term_record_id"].startswith(x86_prefix)))
        self.assertTrue(all("source_ids" in term and term["source_ids"] for term in terms))
        broad = [term for term in terms if term["term_record_id"].startswith("arch-term-")]
        candidates = [term for term in terms if term["term_record_id"].startswith("arch-op-")]
        self.assertEqual(13, len(broad))
        self.assertTrue(all(term["claim_status"] == "unverified" for term in broad))
        self.assertTrue(all(term["mapping_status"] == "unmapped" for term in broad))
        self.assertTrue(all(term["canonical_operation_concept_id"] is None for term in broad))
        self.assertEqual(29, len(candidates))
        self.assertTrue(all(term["claim_status"] == "partially_verified" for term in candidates))
        self.assertTrue(all(term["mapping_status"] == "candidate" for term in candidates))
        concept_ids = {concept["concept_id"] for concept in self.data["concepts"]}
        source_ids = {source["source_id"] for source in self.data["sources"]}
        self.assertTrue(all(term["canonical_operation_concept_id"] in concept_ids for term in candidates))
        self.assertTrue(all(set(term["source_ids"]) <= source_ids for term in candidates))

    def test_x86_64_to_x86_family_uses_broad_match_direction(self):
        mapping = next(m for m in self.data["mappings"] if m["mapping_id"] == "map-x86-64-narrower-than-x86")
        self.assertEqual("isa.x86_64", mapping["source_concept_id"])
        self.assertEqual("isa.x86_family", mapping["target_concept_id"])
        self.assertEqual("broad_match", mapping["relation"])

    def test_x86_instruction_catalog_has_exact_count_and_pinned_mnemonic_evidence(self):
        terms = [term for term in self.data["architecture_terms"] if term["term_record_id"].startswith("x86-instr-x86csv-c638bbba-")]
        concepts = {concept["concept_id"]: concept for concept in self.data["concepts"]}
        sources = {source["source_id"]: source for source in self.data["sources"]}
        self.assertEqual(1308, len(terms))
        self.assertEqual(1308, len({term["mnemonic"] for term in terms}))
        self.assertEqual(1308, len({term["concept_id"] for term in terms}))
        self.assertEqual("verified", sources["intel-sdm-vol2-2024-10"]["verification_status"])
        self.assertEqual("unverified", sources["intel-sdm-vol2-upstream-x86csv"]["verification_status"])
        for term in terms:
            concept = concepts[term["concept_id"]]
            self.assertEqual("x86_isa", concept["domain_id"])
            self.assertTrue(concept["definition"].strip())
            representative_form = term["notes"].split("; source CSV data row ", 1)[0].removeprefix("Representative source form: ")
            self.assertEqual(representative_form, concept["preferred_label"])
            self.assertTrue(term["encoding"])
            self.assertTrue(term["source_version"].startswith("x86-csv commit c638bbbaa17f0c81abaa7e84a968335c985542fa"))
            self.assertIn("325383-085US", term["source_version"])
            self.assertEqual("evidence_backed", concept["status"])
            self.assertEqual("evidence_backed", term["status"])
            self.assertEqual("partially_verified", term["claim_status"])
            self.assertEqual("unmapped", term["mapping_status"])
            self.assertIsNone(term["canonical_operation_concept_id"])
            self.assertIn("gregorycomer-x86-csv-c638bbba", term["source_ids"])
            self.assertIn("intel-sdm-vol2-2024-10", term["source_ids"])
            self.assertNotIn("intel-sdm-vol2-upstream-x86csv", term["source_ids"])
            self.assertIn("intel-sdm-vol2-2024-10", concept["source_ids"])
            self.assertIn("Intel SDM mnemonic attestation:", term["notes"])
            self.assertRegex(term["notes"], r"printed page [3-8]-\d+")

    def test_x86_import_count_basis_is_documented(self):
        doc = (ROOT / "docs/proposals/active/notation-sets/NOMENCLATURE-EQUIVALENCY-MATRIX.md").read_text(encoding="utf-8")
        for evidence in ("`architecture_terms`", "1,308", "3,595", "1,309", "ARPL", "1,350", "Standard Engineering language"):
            self.assertIn(evidence, doc)

    def test_architecture_schema_has_term_mapping_and_provenance_fields(self):
        schema = (ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql").read_text(encoding="utf-8")
        for field in ("architecture_layer", "mnemonic", "encoding", "operands", "source_version", "scheduling", "main_memory", "compute_primitive", "isa_size", "host_dependent", "canonical_operation_concept_id"):
            self.assertIn(field, schema)
        self.assertIn("discovered_via_source_id", schema)

    def test_expanded_seed_covers_colloquial_mapping_and_near_synonymy(self):
        concepts = {c["concept_id"] for c in self.data["concepts"]}
        self.assertIn("terminology.colloquial_to_formal_mapping", concepts)
        self.assertIn("linguistics.near_synonymy", concepts)
        self.assertGreaterEqual(len(self.data["sources"]), 8)

    def test_unknown_label_type_rejected(self):
        bad = json.loads(json.dumps(self.data))
        bad["labels"][0]["label_type"] = "just-a-synonym"
        self.assertTrue(any("invalid type/status" in e for e in MODULE.validate(bad)))

if __name__ == "__main__":
    unittest.main()
