#!/usr/bin/env python3
"""Regression checks for the Merge Promotion Steward’s promotion contract."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/merge-promotion-steward.yml"
DOC = ROOT / "docs/ops/MERGE-PROMOTION-STEWARD.md"


class MergePromotionStewardContract(unittest.TestCase):
    def test_lookup_reads_the_pull_request_resource(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('pulls/${PR_NUMBER}"', workflow)
        self.assertNotIn('pulls/${PR_NUMBER}/head', workflow)

    def test_live_core_gate_name_is_consistent(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        doc = DOC.read_text(encoding="utf-8")
        self.assertIn('"hygiene + portability gate"', workflow)
        self.assertIn('`hygiene + portability gate`', doc)
        self.assertNotIn('`repo gate`', doc)

    def test_merge_command_is_bound_to_verified_head(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        doc = DOC.read_text(encoding="utf-8")
        self.assertRegex(
            workflow,
            r'gh pr merge .*--match-head-commit "\$EXPECTED_HEAD_SHA"',
        )
        self.assertIn("`--match-head-commit`", doc)


if __name__ == "__main__":
    unittest.main()
