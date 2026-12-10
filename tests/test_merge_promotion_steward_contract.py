#!/usr/bin/env python3
"""Regression checks for the Merge Promotion Steward’s promotion contract."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/merge-promotion-steward.yml"
DOC = ROOT / "docs/ops/MERGE-PROMOTION-STEWARD.md"


def step_block(workflow, name):
    lines = workflow.splitlines()
    marker = f"      - name: {name}"
    start = next((i for i, line in enumerate(lines) if line == marker), None)
    if start is None:
        raise AssertionError(f"workflow step missing: {name}")
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("      - ")), len(lines))
    return "\n".join(lines[start:end])


class MergePromotionStewardContract(unittest.TestCase):
    def test_lookup_reads_the_pull_request_resource(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        lookup = step_block(workflow, "Verify exact PR identity and mergeability")
        self.assertRegex(
            lookup,
            r'(?m)^\s*pr_json="\$\(gh api "repos/\$\{GITHUB_REPOSITORY\}/pulls/\$\{PR_NUMBER\}"\)"$',
        )
        self.assertRegex(
            lookup,
            r'''(?m)^\s*head_sha="\$\(jq -r '\.head\.sha' <<<"\$pr_json"\)"$''',
        )

    def test_live_core_gate_name_is_consistent(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        doc = DOC.read_text(encoding="utf-8")
        self.assertIn('"hygiene + portability gate"', workflow)
        self.assertIn('`hygiene + portability gate`', doc)
        self.assertNotIn('`repo gate`', doc)

    def test_merge_command_is_bound_to_verified_head(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        doc = DOC.read_text(encoding="utf-8")
        merge = step_block(workflow, "Merge exact verified head")
        self.assertRegex(
            merge,
            r'(?m)^\s*gh pr merge "\$PR_NUMBER" --repo "\$GITHUB_REPOSITORY" --"\$MERGE_METHOD" --delete-branch=false --match-head-commit "\$EXPECTED_HEAD_SHA"$',
        )
        self.assertIn("`--match-head-commit`", doc)


if __name__ == "__main__":
    unittest.main()
