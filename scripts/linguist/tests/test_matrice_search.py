import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

TOOL = pathlib.Path(__file__).resolve().parents[1] / "matrice_search.py"


class MatriceSearchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.seed = self.root / "seed.json"
        fixture = {
            "schema_version": 1,
            "sources": [{"source_id": "s", "title": "source", "url": "https://example.org",
                         "source_type": "test", "authority": "fixture"}],
            "concepts": [{"concept_id": "demo.alpha", "domain_id": "demo", "preferred_label": "alpha",
                          "definition": "first", "status": "candidate", "version": 1, "source_ids": ["s"]}],
            "labels": [{"label_id": "lbl-alpha", "concept_id": "demo.alpha", "text": "alp",
                        "label_type": "symbolic_notation", "language": "en", "audience": "expert",
                        "register": "formal", "status": "candidate", "source_ids": ["s"]}],
            "mappings": []
        }
        self.seed.write_text(json.dumps(fixture), encoding="utf-8")

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(TOOL), "--seed", str(self.seed), *args],
                              capture_output=True, text=True)

    def test_search(self):
        result = self.run_cli("search", "alp")
        self.assertEqual(result.returncode, 0)
        self.assertIn("demo.alpha", result.stdout)

    def test_screen_collision(self):
        entry = self.root / "entry.json"
        entry.write_text(json.dumps({"concept_id": "demo.alpha", "domain_id": "demo"}), encoding="utf-8")
        self.assertEqual(self.run_cli("screen", str(entry)).returncode, 1)

    def test_add_and_validate(self):
        entry = self.root / "entry.json"
        entry.write_text(json.dumps({"concept": {"concept_id": "demo.beta", "domain_id": "demo",
                                                 "preferred_label": "beta", "definition": "second",
                                                 "version": 1, "source_ids": ["s"]}}), encoding="utf-8")
        self.assertEqual(self.run_cli("add", str(entry)).returncode, 0)
        self.assertEqual(self.run_cli("validate").returncode, 0)

    def test_batch_import_is_idempotent(self):
        catalog = self.root / "catalog.json"
        payload = {
            "catalog_version": 1,
            "sources": [{"source_id": "math-source", "title": "Math", "url": "https://example.org/math",
                         "source_type": "reference", "authority": "fixture"}],
            "entries": [{
                "concept": {"concept_id": "calculus.derivative", "domain_id": "calculus",
                            "preferred_label": "derivative", "definition": "rate of change",
                            "status": "candidate", "version": 1, "source_ids": ["math-source"]},
                "labels": [{"label_id": "lbl-derivative-symbol", "concept_id": "calculus.derivative",
                            "text": "f′(x)", "label_type": "symbolic_notation", "language": "en",
                            "audience": "expert", "register": "formal", "status": "candidate",
                            "source_ids": ["math-source"]}]
            }]
        }
        catalog.write_text(json.dumps(payload), encoding="utf-8")
        self.assertEqual(self.run_cli("import-catalog", str(catalog)).returncode, 0)
        first = json.loads(self.seed.read_text(encoding="utf-8"))
        self.assertEqual((len(first["concepts"]), len(first["labels"])), (2, 2))
        self.assertEqual(self.run_cli("import-catalog", str(catalog)).returncode, 0)
        self.assertEqual(json.loads(self.seed.read_text(encoding="utf-8")), first)

    def test_batch_import_rejects_in_domain_symbol_collision_atomically(self):
        catalog = self.root / "catalog.json"
        payload = {
            "catalog_version": 1,
            "sources": [],
            "entries": [{
                "concept": {"concept_id": "demo.beta", "domain_id": "demo",
                            "preferred_label": "beta", "definition": "second",
                            "status": "candidate", "version": 1, "source_ids": ["s"]},
                "labels": [{"label_id": "lbl-beta-symbol", "concept_id": "demo.beta",
                            "text": "alp", "label_type": "symbolic_notation", "language": "en",
                            "audience": "expert", "register": "formal", "status": "candidate",
                            "source_ids": ["s"]}]
            }]
        }
        catalog.write_text(json.dumps(payload), encoding="utf-8")
        original = self.seed.read_text(encoding="utf-8")
        self.assertEqual(self.run_cli("import-catalog", str(catalog)).returncode, 1)
        self.assertEqual(self.seed.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
