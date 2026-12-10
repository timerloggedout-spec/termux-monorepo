#!/usr/bin/env python3
"""Regression checks for the steward's per-reviewer formal review state."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/merge-promotion-steward.yml"


def step_block(workflow, name):
    lines = workflow.splitlines()
    marker = f"      - name: {name}"
    start = next((i for i, line in enumerate(lines) if line == marker), None)
    if start is None:
        raise AssertionError(f"workflow step missing: {name}")
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("      - ")), len(lines))
    return "\n".join(lines[start:end])


def review(review_id, reviewer, state, submitted_at):
    return {
        "id": review_id,
        "user": {"login": reviewer},
        "state": state,
        "submitted_at": submitted_at,
    }


class LatestFormalReviewDecisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which("jq") is None:
            raise unittest.SkipTest("jq is required by the steward workflow")
        workflow = WORKFLOW.read_text(encoding="utf-8")
        block = step_block(workflow, "Evaluate latest formal review decisions")
        start_marker = "latest_reviews=\"$(jq -c '"
        end_marker = "' <<<\"$reviews\")\""
        start = block.index(start_marker) + len(start_marker)
        end = block.index(end_marker, start)
        cls.review_filter = block[start:end]

    def resolve(self, reviews):
        result = subprocess.run(
            ["jq", "-c", self.review_filter],
            input=json.dumps(reviews),
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip())
        return json.loads(result.stdout)

    def blockers(self, latest):
        return {
            item["reviewer"]
            for item in latest
            if item["state"] == "CHANGES_REQUESTED"
        }

    def test_later_approval_supersedes_same_reviewers_change_request(self):
        latest = self.resolve([
            review(101, "CodeRabbitAI[bot]", "CHANGES_REQUESTED", "2026-12-10T17:00:00Z"),
            review(102, "coderabbitai[bot]", "APPROVED", "2026-12-10T18:00:00Z"),
        ])
        self.assertEqual(len(latest), 1)
        self.assertEqual(latest[0]["reviewer"], "coderabbitai[bot]")
        self.assertEqual(latest[0]["state"], "APPROVED")
        self.assertEqual(self.blockers(latest), set())

    def test_later_dismissal_clears_only_its_reviewers_older_request(self):
        latest = self.resolve([
            review(201, "reviewer-a", "CHANGES_REQUESTED", "2026-12-10T17:00:00Z"),
            review(202, "reviewer-b", "CHANGES_REQUESTED", "2026-12-10T17:30:00Z"),
            review(203, "reviewer-a", "DISMISSED", "2026-12-10T18:00:00Z"),
            review(204, "reviewer-c", "APPROVED", "2026-12-10T18:15:00Z"),
        ])
        states = {item["reviewer"]: item["state"] for item in latest}
        self.assertEqual(states, {
            "reviewer-a": "DISMISSED",
            "reviewer-b": "CHANGES_REQUESTED",
            "reviewer-c": "APPROVED",
        })
        self.assertEqual(self.blockers(latest), {"reviewer-b"})

    def test_latest_change_request_stays_blocking_despite_other_approval(self):
        latest = self.resolve([
            review(301, "reviewer-a", "APPROVED", "2026-12-10T17:00:00Z"),
            review(302, "reviewer-a", "CHANGES_REQUESTED", "2026-12-10T18:00:00Z"),
            review(303, "reviewer-b", "APPROVED", "2026-12-10T18:10:00Z"),
        ])
        self.assertEqual(self.blockers(latest), {"reviewer-a"})

    def test_comment_and_pending_records_leave_formal_state_unchanged(self):
        latest = self.resolve([
            review(401, "reviewer-a", "CHANGES_REQUESTED", "2026-12-10T17:00:00Z"),
            review(402, "reviewer-a", "COMMENTED", "2026-12-10T18:00:00Z"),
            review(403, "reviewer-a", "PENDING", "2026-12-10T18:30:00Z"),
        ])
        self.assertEqual(self.blockers(latest), {"reviewer-a"})

    def test_review_id_breaks_timestamp_ties_deterministically(self):
        latest = self.resolve([
            review(501, "reviewer-a", "CHANGES_REQUESTED", "2026-12-10T18:00:00Z"),
            review(502, "reviewer-a", "APPROVED", "2026-12-10T18:00:00Z"),
        ])
        self.assertEqual(latest[0]["state"], "APPROVED")

    def test_formal_review_metadata_is_required(self):
        malformed = [{
            "id": 601,
            "user": {"login": "reviewer-a"},
            "state": "CHANGES_REQUESTED",
            "submitted_at": None,
        }]
        result = subprocess.run(
            ["jq", "-c", self.review_filter],
            input=json.dumps(malformed),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Formal review record requires reviewer", result.stderr)


if __name__ == "__main__":
    unittest.main()
