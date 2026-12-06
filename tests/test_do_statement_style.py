#!/usr/bin/env python3
"""Regression tests for the action-first commit-subject vocabulary."""
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ci" / "check_do_statement_style.py"
SPEC = importlib.util.spec_from_file_location("check_do_statement_style", SCRIPT)
STYLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STYLE)


class ImperativeVocabularyTests(unittest.TestCase):
    def test_existing_action_subject_verbs_are_recognized(self):
        verbs = {
            "encode", "scope", "structure", "point", "exercise",
            "distinguish", "declare", "phrase", "explain", "qualify", "model", "watch", "match", "resolve",
        }
        self.assertTrue(verbs.issubset(STYLE.IMPERATIVE))


if __name__ == "__main__":
    unittest.main()
