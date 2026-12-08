import importlib.util
import json
import os
import subprocess
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "asd_ste100", ROOT / "scripts/linguist/asd_ste100.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
MATRICE_SPEC = importlib.util.spec_from_file_location(
    "matrice_search", ROOT / "scripts/linguist/matrice_search.py")
MATRICE = importlib.util.module_from_spec(MATRICE_SPEC)
MATRICE_SPEC.loader.exec_module(MATRICE)


class ASDSTE100ImporterTests(unittest.TestCase):
    def test_parse_approved_and_unapproved_rows(self):
        rows = [[
            ["AID (n)\nAIDS", "Help that is given", "GET MEDICAL AID.", ""],
            ["accuracy (n)", "PRECISION (n)", "THE PRECISION OF THE SETTING CAN CHANGE.", "The accuracy can vary."],
            ["", "APPROXIMATELY (adv)", "DRAIN APPROXIMATELY 2 LITERS.", "Drain about 2 liters."],
        ]]
        entries = MODULE.parse_tables(rows, 141, "2-1-1")
        self.assertEqual(2, len(entries))
        self.assertEqual("approved", entries[0]["status"])
        self.assertEqual("aid", entries[0]["term"])
        self.assertEqual(["AIDS"], entries[0]["forms"])
        self.assertEqual("Help that is given", entries[0]["approved_meaning"])
        self.assertEqual("unapproved", entries[1]["status"])
        self.assertEqual([
            {"term": "PRECISION", "part_of_speech": "n"},
            {"term": "APPROXIMATELY", "part_of_speech": "adv"},
        ], entries[1]["approved_alternatives"])
        self.assertEqual(
            {"pdf_page": 141, "page_label": "2-1-1"},
            entries[1]["source_page"],
        )

    def test_local_records_require_rights_basis_and_private_distribution(self):
        entries = MODULE.parse_tables([[
            ["START (v)", "Begin an operation", "START THE PUMP.", ""]
        ]], 142, "2-1-2")
        records = MODULE.make_records(
            entries, "university-research-education", None, "ASD-STE100_ISSUE9.pdf"
        )
        self.assertEqual([], MODULE.validate_records(records))
        self.assertEqual("local-only", records["rights"]["distribution"])
        self.assertEqual(1, records["counts"]["approved_words"])
        self.assertEqual(1, records["counts"]["entries"])

    def test_official_pdf_fetch_stores_pdf_bytes_locally(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b"%PDF-1.7 synthetic fixture"

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "official.pdf"
            with patch.object(MODULE.urllib.request, "urlopen", return_value=Response()):
                result = MODULE.fetch_official_pdf(output)
            self.assertEqual(output, result)
            self.assertTrue(output.read_bytes().startswith(b"%PDF-"))

    def test_official_fetch_rejects_html_response(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b"<html>request access</html>"

        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(MODULE.urllib.request, "urlopen", return_value=Response()):
                with self.assertRaisesRegex(RuntimeError, "non-PDF"):
                    MODULE.fetch_official_pdf(Path(tmp) / "official.pdf")

    def test_written_authority_requires_reference(self):
        with self.assertRaisesRegex(ValueError, "--authority-reference"):
            MODULE.make_records([], "written-asd-authority", None, "source.pdf")

    def test_local_corpus_searches_through_existing_matrice_cli(self):
        entries = MODULE.parse_tables([[
            ["START (v)", "Begin an operation", "START THE PUMP.", ""],
            ["commence (v)", "START (v)", "START THE TEST.", "Commence the test."],
        ]], 143, "2-1-3")
        records = MODULE.make_records(
            entries, "university-research-education", None, "ASD-STE100_ISSUE9.pdf"
        )
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp) / "asd-ste100.json"
            local.write_text(json.dumps(records), encoding="utf-8")
            database = Path(tmp) / "matrix.sqlite"
            matrix_counts = MATRICE.populate_matrix_db(
                records,
                ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json",
                ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql",
                database,
            )
            self.assertEqual(2, matrix_counts["vocabulary_entries"])
            with sqlite3.connect(database) as db:
                rows = db.execute(
                    "SELECT term, lexical_status FROM vocabulary_entries ORDER BY term"
                ).fetchall()
            self.assertEqual([("commence", "unapproved"), ("start", "approved")], rows)
            env = dict(
                os.environ,
                ASD_STE100_DATA=str(local),
                LINGUIST_MATRICE_DB=str(database),
            )
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/linguist/matrice_search.py"),
                 "search", "commence"],
                cwd=ROOT, env=env, capture_output=True, text=True,
            )
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("vocabulary_entry", result.stdout)
            self.assertIn("commence", result.stdout)
            stats = subprocess.run(
                [sys.executable, str(ROOT / "scripts/linguist/matrice_search.py"),
                 "vocabulary-stats"],
                cwd=ROOT, env=env, capture_output=True, text=True,
            )
            self.assertEqual(0, stats.returncode, stats.stderr)
            self.assertIn('"distribution": "local-only"', stats.stdout)
            self.assertIn('"matrix_db_entries": 2', stats.stdout)


if __name__ == "__main__":
    unittest.main()
