import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "asd_ste100_import", ROOT / "scripts/linguist/import_asd_ste100.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ASDSTE100ImportTests(unittest.TestCase):
    def test_normalizes_approved_and_unapproved_terms(self):
        data = MODULE.build_from_rows if hasattr(MODULE, "build_from_rows") else None
        approved = MODULE.normalize_record({
            "term": "  start  ", "status": "approved", "part_of_speech": "verb",
            "approved_meaning": "begin an operation"
        }, 2)
        unapproved = MODULE.normalize_record({
            "term": "commence", "status": "unapproved", "part_of_speech": "verb",
            "approved_alternatives": "start; begin"
        }, 3)
        self.assertEqual("start", approved["term"])
        self.assertEqual(["start", "begin"], unapproved["approved_alternatives"])

    def test_rejects_missing_fields_and_invalid_status(self):
        with self.assertRaises(ValueError):
            MODULE.normalize_record({"term": "word"}, 2)
        with self.assertRaises(ValueError):
            MODULE.normalize_record({"term": "word", "status": "maybe",
                                      "part_of_speech": "noun"}, 2)

    def test_validation_requires_alternatives_for_unapproved_terms(self):
        data = {
            "schema": MODULE.SCHEMA,
            "source": {"distribution": "local-only"},
            "counts": {"entries": 1, "approved": 0, "unapproved": 1},
            "entries": [{
                "entry_id": "unapproved:term:verb", "term": "term",
                "status": "unapproved", "part_of_speech": "verb",
                "approved_alternatives": []
            }]
        }
        self.assertTrue(any("requires approved alternatives" in e
                            for e in MODULE.validate(data)))

    def test_csv_import_builds_deterministic_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "terms.csv"
            source.write_text(
                "term,status,part_of_speech,approved_alternatives\n"
                "start,approved,verb,\n"
                "commence,unapproved,verb,start|begin\n",
                encoding="utf-8")
            data = MODULE.build(source, "csv")
            self.assertEqual({"entries": 2, "approved": 1, "unapproved": 1},
                             data["counts"])
            self.assertEqual([], MODULE.validate(data))


if __name__ == "__main__":
    unittest.main()
