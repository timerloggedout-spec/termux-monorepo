#!/usr/bin/env python3
"""Regression checks for the Merge Promotion Steward trust and promotion contract."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/merge-promotion-steward.yml"
CATALOG_WORKFLOW = ROOT / ".github/workflows/automation-catalog-refresh.yml"
DOC = ROOT / "docs/ops/MERGE-PROMOTION-STEWARD.md"
MATRIX_DOC = ROOT / "docs/ops/ACTIONS-MATRIX-UPGRADE-PLAN.md"
MANIFEST = ROOT / "docs/ops/merge-promotion-contexts.json"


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
    def test_privileged_writer_uses_default_branch_repository_dispatch(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        trigger = workflow.split("permissions:", 1)[0]
        self.assertIn("repository_dispatch:", trigger)
        self.assertIn("types: [merge_promotion_request]", trigger)
        self.assertNotIn("workflow_dispatch:", trigger)
        self.assertNotIn("pull_request:", trigger)
        self.assertIn("if: github.ref == 'refs/heads/master'", workflow)
        self.assertEqual(workflow.count("ref: ${{ github.sha }}"), 2)
        self.assertIn("permissions: {}", workflow)

    def test_read_only_validator_precedes_the_limited_writer_job(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        validator, writer = workflow.split("  promote:", 1)
        self.assertLess(validator.index("validate_request:"), len(validator))
        self.assertIn("contents: read", validator)
        self.assertIn("Validate request payload", validator)
        self.assertIn("contents: write", writer)
        self.assertIn("pull-requests: write", writer)
        self.assertIn("checks: read", writer)
        self.assertIn("statuses: read", writer)
        self.assertIn("validate_request", writer)

    def test_catalog_refresh_has_its_own_push_only_workflow(self):
        catalog = CATALOG_WORKFLOW.read_text(encoding="utf-8")
        trigger = catalog.split("permissions:", 1)[0]
        self.assertIn("push:", trigger)
        self.assertIn("branches: [ops/merge-promotion-steward]", trigger)
        self.assertNotIn("pull_request", trigger)
        self.assertNotIn("workflow_dispatch", trigger)
        self.assertIn("contents: write", catalog)
        self.assertIn("automation_docs.py --write", catalog)
        self.assertNotIn("refresh_catalog:", WORKFLOW.read_text(encoding="utf-8"))

    def test_required_contexts_match_the_versioned_policy_and_live_names(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        doc = DOC.read_text(encoding="utf-8")
        matrix_doc = MATRIX_DOC.read_text(encoding="utf-8")
        policy = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(policy["required_check_runs"], [
            "hygiene + portability gate", "agentic termux smoke"
        ])
        self.assertEqual(policy["required_commit_statuses"], [])
        self.assertEqual(policy["optional_commit_statuses"], ["Vercel"])
        self.assertIn("`hygiene + portability gate`", doc)
        self.assertIn("`agentic termux smoke`", doc)
        self.assertIn("`Vercel` commit-status context", matrix_doc)
        self.assertIn("merge-promotion-contexts.json", workflow)
        self.assertIn("/check-runs?per_page=100", workflow)
        self.assertIn("/status?per_page=100", workflow)
        self.assertGreaterEqual(workflow.count("gh api --paginate --slurp"), 2)

    def test_review_gate_keeps_latest_formal_decision_per_reviewer(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        doc = DOC.read_text(encoding="utf-8")
        review_gate = step_block(workflow, "Evaluate latest formal review decisions")
        self.assertIn("gh api --paginate", review_gate)
        self.assertIn("jq -s 'add // []'", review_gate)
        self.assertIn('state == "APPROVED" or .state == "CHANGES_REQUESTED" or .state == "DISMISSED"', review_gate)
        self.assertIn("sort_by(.reviewer, .submitted_at, .id)", review_gate)
        self.assertIn("group_by(.reviewer)", review_gate)
        self.assertIn("`COMMENTED` and `PENDING` reviews leave formal state unchanged", doc)
        self.assertIn("supersedes only that reviewer’s earlier decision", doc)

    def test_exact_head_and_current_base_are_rechecked_at_merge(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        doc = DOC.read_text(encoding="utf-8")
        merge = step_block(workflow, "Merge exact verified head")
        self.assertIn("gh api \"repos/${GITHUB_REPOSITORY}/pulls/${PR_NUMBER}\"", merge)
        self.assertIn("head_sha=\"$(jq -r '.head.sha'", merge)
        self.assertIn('[[ "$head_sha" == "$EXPECTED_HEAD_SHA" ]] ||', merge)
        self.assertIn("compare/${master_sha}...${head_sha}", merge)
        self.assertIn("merge_base_commit.sha", merge)
        self.assertIn('[[ "$merge_base_sha" == "$master_sha" ]] ||', merge)
        self.assertIn("--match-head-commit \"$EXPECTED_HEAD_SHA\"", merge)
        self.assertIn("--match-head-commit", doc)

    def test_preflight_checks_head_before_and_after_api_reads(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        preflight = step_block(workflow, "Require exact-head required contexts")
        self.assertGreaterEqual(preflight.count("pulls/${PR_NUMBER}"), 2)
        self.assertIn("--paginate --slurp", preflight)
        self.assertIn("merge_promotion_preflight.py", preflight)
        self.assertIn("EXPECTED_HEAD_SHA", preflight)


if __name__ == "__main__":
    unittest.main()
