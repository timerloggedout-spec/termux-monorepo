import importlib.util
import json
from collections import Counter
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

    def test_x86_field_evidence_is_complete_and_conservative(self):
        fields = {"definition", "encoding", "operands", "mode_validity", "feature_flags"}
        terms = [term for term in self.data["architecture_terms"] if term["term_record_id"].startswith("x86-instr-x86csv-c638bbba-")]
        term_ids = {term["term_record_id"] for term in terms}
        evidence = self.data["architecture_term_field_evidence"]
        self.assertEqual(2, self.data["schema_version"])
        self.assertEqual(6540, len(evidence))
        grouped = {}
        counts = Counter()
        for item in evidence:
            self.assertIn(item["term_record_id"], term_ids)
            self.assertIn(item["field"], fields)
            key = (item["term_record_id"], item["field"])
            self.assertNotIn(key, grouped)
            grouped[key] = item
            counts[(item["field"], item["verification_status"])] += 1
            self.assertTrue(item["evidence_note"].strip())
            if item["verification_status"] == "unverified":
                if item["source_id"] is None:
                    self.assertIsNone(item["source_locator"])
                    self.assertIsNone(item["observed_value"])
                else:
                    self.assertEqual("intel-sdm-vol2-2024-10", item["source_id"])
                    self.assertTrue(item["source_locator"])
                    self.assertIsNotNone(item["observed_value"])
            else:
                expected_source = ("amd-apm-vol3-r339-2026-10" if item["term_record_id"] == "x86-instr-x86csv-c638bbba-r0731" else "intel-sdm-vol2a-lahf-cpuid" if item["term_record_id"] == "x86-instr-x86csv-c638bbba-r0906" else "intel-sdm-vol2-2024-10")
                self.assertEqual(expected_source, item["source_id"])
                self.assertTrue(item["source_locator"])
                self.assertIsNotNone(item["observed_value"])
        expected = {
            "definition": {"verified": 1220, "partially_verified": 1, "unverified": 87},
            "encoding": {"verified": 847, "partially_verified": 457, "unverified": 4},
            "operands": {"verified": 1301, "partially_verified": 3, "unverified": 4},
            "mode_validity": {"verified": 0, "partially_verified": 1304, "unverified": 4},
            "feature_flags": {"verified": 669, "partially_verified": 4, "unverified": 635},
        }
        for field, statuses in expected.items():
            self.assertEqual(statuses, {status: counts[(field, status)] for status in ("verified", "partially_verified", "unverified")})
        self.assertEqual(0, sum(all(grouped[(term_id, field)]["verification_status"] == "verified" for field in fields) for term_id in term_ids))
        self.assertEqual(3, sum(all(grouped[(term_id, field)]["verification_status"] == "unverified" for field in fields) for term_id in term_ids))
        self.assertTrue(all(term["claim_status"] == "partially_verified" and term["mapping_status"] == "unmapped" and term["canonical_operation_concept_id"] is None for term in terms))

    def test_x86_supplemental_review_preserves_disagreements_and_open_rows(self):
        evidence = {(item["term_record_id"], item["field"]): item for item in self.data["architecture_term_field_evidence"]}
        expected = {
            ("x86-instr-x86csv-c638bbba-r0521", "feature_flags"): "verified",
            ("x86-instr-x86csv-c638bbba-r0534", "operands"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r0534", "feature_flags"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r0731", "definition"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r0731", "encoding"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r0731", "feature_flags"): "unverified",
            ("x86-instr-x86csv-c638bbba-r0906", "mode_validity"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r0906", "feature_flags"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r0948", "feature_flags"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r1133", "operands"): "partially_verified",
            ("x86-instr-x86csv-c638bbba-r1633", "encoding"): "partially_verified",
        }
        for key, status in expected.items():
            self.assertEqual(status, evidence[key]["verification_status"], key)
        self.assertEqual("m80bcd", evidence[("x86-instr-x86csv-c638bbba-r0534", "operands")]["observed_value"])
        self.assertIn("m80dec", evidence[("x86-instr-x86csv-c638bbba-r0534", "operands")]["evidence_note"])
        self.assertEqual("AVX512VL AVX512F", evidence[("x86-instr-x86csv-c638bbba-r1133", "feature_flags")]["observed_value"])
        self.assertIn("NDS", evidence[("x86-instr-x86csv-c638bbba-r1633", "encoding")]["evidence_note"])
        for field in ("mode_validity", "feature_flags"):
            self.assertEqual("intel-sdm-vol2a-lahf-cpuid", evidence[("x86-instr-x86csv-c638bbba-r0906", field)]["source_id"])
        wholly_open = {
            term_id for term_id in {key[0] for key in evidence}
            if all(evidence[(term_id, field)]["verification_status"] == "unverified"
                   for field in {"definition", "encoding", "operands", "mode_validity", "feature_flags"})
        }
        self.assertEqual({
            "x86-instr-x86csv-c638bbba-r1082",
            "x86-instr-x86csv-c638bbba-r1641",
            "x86-instr-x86csv-c638bbba-r3527",
        }, wholly_open)
        sources = {source["source_id"]: source for source in self.data["sources"]}
        self.assertEqual("verified", sources["amd-apm-vol3-r339-2026-10"]["verification_status"])
        self.assertEqual("https://cdrdv2-public.intel.com/774486/253666-sdm-vol-2a.pdf", sources["intel-sdm-vol2a-lahf-cpuid"]["url"])
        int_term = next(term for term in self.data["architecture_terms"] if term["term_record_id"] == "x86-instr-x86csv-c638bbba-r0731")
        int_concept = next(concept for concept in self.data["concepts"] if concept["concept_id"] == int_term["concept_id"])
        for record in (int_term, int_concept):
            self.assertIn("amd-apm-vol3-r339-2026-10", record["source_ids"])
            self.assertIn("intel-sdm-vol1-2024-06", record["source_ids"])
        self.assertIn("intel-sdm-vol2a-lahf-cpuid", next(term for term in self.data["architecture_terms"] if term["term_record_id"] == "x86-instr-x86csv-c638bbba-r0906")["source_ids"])
        self.assertTrue(all(term["mapping_status"] == "unmapped" and term["canonical_operation_concept_id"] is None
                            for term in self.data["architecture_terms"]
                            if term["term_record_id"].startswith("x86-instr-x86csv-c638bbba-")))

    def test_architecture_term_field_evidence_has_relational_schema(self):
        schema = (ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS architecture_term_field_evidence", schema)
        for column in ("field_name", "verification_status", "source_id", "source_locator", "observed_value_json", "evidence_note"):
            self.assertIn(column, schema)

    def test_x86_import_count_basis_is_documented(self):
        doc = (ROOT / "docs/proposals/active/notation-sets/NOMENCLATURE-EQUIVALENCY-MATRIX.md").read_text(encoding="utf-8")
        for evidence in ("`architecture_terms`", "1,308", "3,595", "1,309", "ARPL", "1,350", "Standard Engineering language"):
            self.assertIn(evidence, doc)

    def test_asd_ste100_sources_preserve_provenance(self):
        sources = {source["source_id"]: source for source in self.data["sources"]}
        self.assertEqual("verified", sources["asd-ste100-issue9-official-pdf-2025"]["verification_status"])
        for source_id in ("dfch-asdste100vocab-issue9-base-ed586df9", "dfch-asdste100vocab-issue9-technical-ed586df9"):
            self.assertEqual("partially_verified", sources[source_id]["verification_status"])
            self.assertIn("AGPL-3.0", sources[source_id]["source_note"])
            self.assertIn("ed586df95436388e9004740ba81de8cb038279bb", sources[source_id]["url"])
        ledger = (ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/RESEARCH-SOURCES.md").read_text(encoding="utf-8")
        self.assertIn("875-approved/1,274-unapproved", ledger)
        self.assertIn("2,979", ledger)

    def test_asd_ste100_imports_all_source_rows_and_preserves_statuses(self):
        terms = self.data["lexical_terms"]
        self.assertEqual(2979, len(terms))
        self.assertEqual({"asdste100_issue9_base.jsonl": 2200, "asdste100_issue9_technical_words.jsonl": 779}, dict(Counter(term["source_file"] for term in terms)))
        self.assertEqual({("asdste100_issue9_base.jsonl", "approved"): 881, ("asdste100_issue9_base.jsonl", "rejected"): 1319, ("asdste100_issue9_technical_words.jsonl", "approved"): 779}, dict(Counter((term["source_file"], term["source_status"]) for term in terms)))
        self.assertEqual({"preferred_plain_language": 881, "alternative_synonym": 1278, "related_term": 41, "jargon": 779}, dict(Counter(term["matrix_label_type"] for term in terms)))
        self.assertTrue(all(term["status"] == "candidate" for term in terms))
        self.assertTrue(all(term["source_status"] == term["source_record"]["status"] for term in terms))
        self.assertTrue(all(term["name"] == term["source_record"]["name"] for term in terms))

    def test_asd_ste100_alternative_mappings_remain_candidate_and_traceable(self):
        terms = {term["term_record_id"]: term for term in self.data["lexical_terms"]}
        mappings = self.data["lexical_mappings"]
        self.assertEqual(1847, len(mappings))
        self.assertEqual({"resolved_to_included_term": 1664, "unresolved_included_term_set": 183}, dict(Counter(mapping["target_resolution_status"] for mapping in mappings)))
        self.assertTrue(all(mapping["status"] == "candidate" and mapping["relation"] == "related_match" for mapping in mappings))
        for mapping in mappings:
            self.assertIn(mapping["source_term_record_id"], terms)
            source_term = terms[mapping["source_term_record_id"]]
            self.assertEqual("rejected", source_term["source_status"])
            self.assertIn(mapping["target_text"], {alternative["name"] for alternative in source_term["source_record"]["alternatives"]})
            if mapping["target_term_record_id"] is not None:
                target = terms[mapping["target_term_record_id"]]
                self.assertEqual("approved", target["source_status"])
                self.assertEqual(mapping["target_text"].casefold(), target["name"].casefold())

    def test_lexical_schema_has_term_and_mapping_tables(self):
        schema = (ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql").read_text(encoding="utf-8")
        for item in ("CREATE TABLE IF NOT EXISTS lexical_terms", "CREATE TABLE IF NOT EXISTS lexical_mappings", "source_payload_json", "matrix_label_type", "target_resolution_status", "target_term_record_id"):
            self.assertIn(item, schema)

    def test_architecture_schema_has_term_mapping_and_provenance_fields(self):
        schema = (ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql").read_text(encoding="utf-8")
        for field in ("architecture_layer", "mnemonic", "encoding", "operands", "source_version", "scheduling", "main_memory", "compute_primitive", "isa_size", "host_dependent", "canonical_operation_concept_id"):
            self.assertIn(field, schema)
        self.assertIn("discovered_via_source_id", schema)

    def test_expanded_seed_covers_colloquial_mapping_and_near_synonymy(self):
        concepts = {concept["concept_id"] for concept in self.data["concepts"]}
        self.assertIn("terminology.colloquial_to_formal_mapping", concepts)
        self.assertIn("linguistics.near_synonymy", concepts)
        self.assertGreaterEqual(len(self.data["sources"]), 8)

    def test_unknown_label_type_rejected(self):
        bad = json.loads(json.dumps(self.data))
        bad["labels"][0]["label_type"] = "just-a-synonym"
        self.assertTrue(any("invalid type/status" in error for error in MODULE.validate(bad)))


if __name__ == "__main__":
    unittest.main()
