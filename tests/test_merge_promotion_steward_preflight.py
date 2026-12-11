#!/usr/bin/env python3
"""Regression tests for fail-closed exact-head promotion evidence."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/ci"))

from merge_promotion_preflight import (  # noqa: E402
    PreflightError,
    evaluate_preflight,
    load_policy,
)

SHA = "a" * 40
REQUIRED_CHECKS = ["hygiene + portability gate", "agentic termux smoke"]
BASE_POLICY = {
    "required_check_runs": REQUIRED_CHECKS,
    "required_commit_statuses": [],
    "optional_commit_statuses": ["Vercel"],
}


def check_run(name, *, head_sha=SHA, status="completed", conclusion="success"):
    return {
        "name": name,
        "head_sha": head_sha,
        "status": status,
        "conclusion": conclusion,
    }


def commit_status(context, state, *, sha=SHA):
    return {"context": context, "state": state, "sha": sha}


def page_list(key, records):
    return [{"total_count": len(records), key: records}]


def valid_runs():
    return [check_run(context) for context in REQUIRED_CHECKS]


def empty_status_pages():
    return page_list("statuses", [])


UNSET = object()


class ExactHeadPreflight(unittest.TestCase):
    def evaluate(self, runs=None, statuses=None, *, policy=None, run_pages=UNSET, status_pages=UNSET):
        policy = BASE_POLICY if policy is None else policy
        if run_pages is UNSET:
            run_pages = page_list("check_runs", valid_runs() if runs is None else runs)
        if status_pages is UNSET:
            status_pages = page_list("statuses", [] if statuses is None else statuses)
        return evaluate_preflight(SHA, policy, run_pages, status_pages)

    def test_required_check_runs_and_commit_statuses_pass_across_all_pages(self):
        run_pages = [
            {"total_count": 2, "check_runs": [check_run(REQUIRED_CHECKS[0])]},
            {"total_count": 2, "check_runs": [check_run(REQUIRED_CHECKS[1])]},
        ]
        status_pages = [
            {"total_count": 2, "statuses": [commit_status("policy-required", "success")]},
            {"total_count": 2, "statuses": [commit_status("Vercel", "failure")]},
        ]
        policy = {
            "required_check_runs": REQUIRED_CHECKS,
            "required_commit_statuses": ["policy-required"],
            "optional_commit_statuses": ["Vercel"],
        }
        summary = self.evaluate(policy=policy, run_pages=run_pages, status_pages=status_pages)
        self.assertEqual(summary["required_check_runs"], REQUIRED_CHECKS)
        self.assertEqual(summary["required_commit_statuses"], ["policy-required"])
        self.assertEqual(summary["optional_commit_statuses_observed"], ["Vercel"])

    def test_documented_vercel_failure_is_explicitly_non_gating(self):
        summary = self.evaluate(statuses=[commit_status("Vercel", "failure")])
        self.assertEqual(summary["optional_commit_statuses_observed"], ["Vercel"])

    def test_optional_vercel_pending_and_error_remain_informational(self):
        for state in ("pending", "error"):
            with self.subTest(state=state):
                self.evaluate(statuses=[commit_status("Vercel", state)])

    def test_missing_required_check_run_blocks(self):
        with self.assertRaisesRegex(PreflightError, "expected one"):
            self.evaluate(runs=[check_run(REQUIRED_CHECKS[0])])

    def test_pending_or_non_success_required_check_run_blocks(self):
        variants = [
            check_run(REQUIRED_CHECKS[0], status="queued", conclusion=None),
            check_run(REQUIRED_CHECKS[0], status="in_progress", conclusion=None),
            check_run(REQUIRED_CHECKS[0], conclusion="failure"),
            check_run(REQUIRED_CHECKS[0], conclusion="neutral"),
            check_run(REQUIRED_CHECKS[0], conclusion="cancelled"),
        ]
        for pending_run in variants:
            with self.subTest(run=pending_run):
                runs = [pending_run, check_run(REQUIRED_CHECKS[1])]
                with self.assertRaises(PreflightError):
                    self.evaluate(runs=runs)

    def test_duplicate_required_check_run_name_is_ambiguous(self):
        runs = valid_runs() + [check_run(REQUIRED_CHECKS[0])]
        with self.assertRaisesRegex(PreflightError, "expected one"):
            self.evaluate(runs=runs)

    def test_any_completed_hard_check_run_failure_blocks(self):
        runs = valid_runs() + [check_run("unrelated guard", conclusion="timed_out")]
        with self.assertRaisesRegex(PreflightError, "timed_out"):
            self.evaluate(runs=runs)

    def test_different_or_malformed_check_run_head_blocks(self):
        variants = ["b" * 40, "short"]
        for head_sha in variants:
            with self.subTest(head_sha=head_sha):
                runs = [check_run(REQUIRED_CHECKS[0], head_sha=head_sha), check_run(REQUIRED_CHECKS[1])]
                with self.assertRaisesRegex(PreflightError, "head SHA"):
                    self.evaluate(runs=runs)

    def test_required_commit_status_must_be_present_once_and_successful(self):
        policy = {
            "required_check_runs": REQUIRED_CHECKS,
            "required_commit_statuses": ["policy-required"],
            "optional_commit_statuses": ["Vercel"],
        }
        with self.assertRaisesRegex(PreflightError, "missing"):
            self.evaluate(policy=policy)
        for state in ("pending", "failure", "error"):
            with self.subTest(state=state):
                with self.assertRaisesRegex(PreflightError, state):
                    self.evaluate(policy=policy, statuses=[commit_status("policy-required", state)])

    def test_unclassified_non_success_status_blocks_and_success_is_informational(self):
        self.evaluate(statuses=[commit_status("unclassified success", "success")])
        for state in ("pending", "failure", "error"):
            with self.subTest(state=state):
                with self.assertRaisesRegex(PreflightError, "Unclassified"):
                    self.evaluate(statuses=[commit_status("unclassified", state)])

    def test_duplicate_or_wrong_head_commit_status_blocks(self):
        duplicate = [commit_status("Vercel", "success"), commit_status("Vercel", "failure")]
        with self.assertRaisesRegex(PreflightError, "ambiguous"):
            self.evaluate(statuses=duplicate)
        with self.assertRaisesRegex(PreflightError, "head SHA"):
            self.evaluate(statuses=[commit_status("Vercel", "success", sha="b" * 40)])

    def test_check_run_pagination_must_be_complete_and_consistent(self):
        incomplete = [{"total_count": 2, "check_runs": valid_runs()[:1]}]
        with self.assertRaisesRegex(PreflightError, "incomplete"):
            self.evaluate(run_pages=incomplete)
        inconsistent = [
            {"total_count": 2, "check_runs": valid_runs()[:1]},
            {"total_count": 3, "check_runs": valid_runs()[1:]},
        ]
        with self.assertRaisesRegex(PreflightError, "conflicting total counts"):
            self.evaluate(run_pages=inconsistent)

    def test_malformed_or_unreadable_api_page_blocks(self):
        for pages in (None, [], [{"check_runs": valid_runs()}], [{"total_count": 2, "check_runs": "bad"}]):
            with self.subTest(pages=pages):
                with self.assertRaises(PreflightError):
                    self.evaluate(run_pages=pages)
        malformed_status = check_run(REQUIRED_CHECKS[0])
        malformed_status["status"] = []
        with self.assertRaisesRegex(PreflightError, "unknown status"):
            self.evaluate(runs=[malformed_status, check_run(REQUIRED_CHECKS[1])])
        with self.assertRaisesRegex(PreflightError, "pagination returned no readable pages"):
            self.evaluate(status_pages=[])

    def test_expected_sha_requires_exactly_40_hex_characters(self):
        with self.assertRaisesRegex(PreflightError, "40 hexadecimal"):
            evaluate_preflight("short", BASE_POLICY, page_list("check_runs", valid_runs()), empty_status_pages())


class VersionedPolicyManifest(unittest.TestCase):
    def write_manifest(self, payload):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "contexts.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_repository_manifest_loads_exact_required_and_optional_sets(self):
        policy = load_policy(ROOT / "docs/ops/merge-promotion-contexts.json")
        self.assertEqual(policy["required_check_runs"], REQUIRED_CHECKS)
        self.assertEqual(policy["required_commit_statuses"], [])
        self.assertEqual(policy["optional_commit_statuses"], ["Vercel"])

    def test_unreadable_or_unsupported_policy_blocks(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(PreflightError, "could not be read"):
                load_policy(path)
        payload = {
            "schema_version": 2,
            "policy_sources": ["docs/policy.md"],
            "required_check_runs": REQUIRED_CHECKS,
            "required_commit_statuses": [],
            "optional_commit_statuses": [],
        }
        with self.assertRaisesRegex(PreflightError, "unsupported"):
            load_policy(self.write_manifest(payload))

    def test_duplicate_or_conflicting_context_policy_blocks(self):
        payload = {
            "schema_version": 1,
            "policy_sources": ["docs/policy.md"],
            "required_check_runs": [REQUIRED_CHECKS[0], REQUIRED_CHECKS[0]],
            "required_commit_statuses": [],
            "optional_commit_statuses": [],
        }
        with self.assertRaisesRegex(PreflightError, "duplicate"):
            load_policy(self.write_manifest(payload))
        payload["required_check_runs"] = REQUIRED_CHECKS
        payload["required_commit_statuses"] = ["Vercel"]
        payload["optional_commit_statuses"] = ["Vercel"]
        with self.assertRaisesRegex(PreflightError, "both required and optional"):
            load_policy(self.write_manifest(payload))


if __name__ == "__main__":
    unittest.main()
