import importlib.util
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "asd_ste100_matrix_builder", ROOT / "scripts/linguist/build_asd_ste100_matrix.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ASDSTE100MatrixBuilderTests(unittest.TestCase):
    def test_populates_seed_and_external_vocabulary_tables(self):
        records = {
            "schema": "linguist-asd-ste100/v1",
            "source": {"distribution": "local-only"},
            "entries": [{
                "entry_id": "approved:start:verb", "term": "start",
                "status": "approved", "part_of_speech": "verb",
                "approved_meaning": "begin an operation",
                "approved_alternatives": [], "example_ste": None,
                "example_non_ste": None, "page": "42"
            }]
        }
        with tempfile.TemporaryDirectory() as tmp:
            records_path = Path(tmp) / "records.json"
            db_path = Path(tmp) / "matrix.sqlite"
            records_path.write_text(json.dumps(records), encoding="utf-8")
            counts = MODULE.build(records_path, db_path)
            self.assertEqual(1, counts["asd_ste100_entries"])
            with sqlite3.connect(db_path) as db:
                term = db.execute(
                    "SELECT term, lexical_status, part_of_speech, source_page "
                    "FROM external_vocabulary_entries").fetchone()
                concept_count = db.execute(
                    "SELECT COUNT(*) FROM concepts WHERE concept_id=?",
                    ("technical_communication.simplified_technical_english",)).fetchone()[0]
            self.assertEqual(("start", "approved", "verb", "42"), term)
            self.assertEqual(1, concept_count)

    def test_requires_local_only_corpus(self):
        records = {"schema": "linguist-asd-ste100/v1",
                   "source": {"distribution": "public"}, "entries": []}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.json"
            path.write_text(json.dumps(records), encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.build(path, Path(tmp) / "matrix.sqlite")


if __name__ == "__main__":
    unittest.main()
