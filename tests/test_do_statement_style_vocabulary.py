"""Regression contract for the DO-statement imperative vocabulary."""

from __future__ import annotations

import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ci" / "check_do_statement_style.py"


class ImperativeVocabularyTests(unittest.TestCase):
    def test_map_is_recognized_as_an_imperative_action(self) -> None:
        module = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        assignment = next(
            node
            for node in module.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "IMPERATIVE" for target in node.targets)
        )
        vocabulary = ast.literal_eval(assignment.value)
        self.assertIn("map", vocabulary)


if __name__ == "__main__":
    unittest.main()
