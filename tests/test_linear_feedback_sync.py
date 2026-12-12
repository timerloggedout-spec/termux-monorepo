from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / ".github/scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import linear_feedback_sync as sync  # noqa: E402


class FakeGitHub:
    def __init__(self, pulls: dict[int, dict[str, Any]] | None = None):
        self.pulls = pulls or {}
        self.queue: list[dict[str, Any]] = []
        self.closed: list[int] = []

    def pull_request(self, number: int) -> dict[str, Any]:
        return self.pulls.get(number, {"merged_at": None})

    def pending_queue(self) -> list[dict[str, Any]]:
        return list(self.queue)

    def close_queue_issue(self, issue_number: int) -> None:
        self.closed.append(issue_number)
        self.queue = [item for item in self.queue if item.get("number") != issue_number]


class FakeLinear:
    def __init__(self, count: int = 0):
        self.count = count
        self.issues: list[dict[str, Any]] = []
        self.by_pr: dict[int, dict[str, Any]] = {}
        self.archived: list[str] = []
        self.state_changes: list[tuple[str, str]] = []
        self.comments: dict[str, list[str]] = {}
        self.created = 0

    def find_rollup(self, pr_number: int) -> dict[str, Any] | None:
        return self.by_pr.get(pr_number)

    def count_workspace_issues(self) -> int:
        return self.count

    def list_managed_rollups(self) -> list[dict[str, Any]]:
        return [issue for issue in self.issues if issue["id"] not in self.archived]

    def completed_state_id(self) -> str:
        return "state-completed"

    def set_state(self, issue_id: str, state_id: str) -> None:
        self.state_changes.append((issue_id, state_id))
        for issue in self.issues:
            if issue["id"] == issue_id:
                issue["state"] = {"id": state_id, "type": "completed"}

    def archive_issue(self, issue_id: str) -> None:
        self.archived.append(issue_id)
        self.count -= 1

    def create_rollup(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.created += 1
        self.count += 1
        issue = {
            "id": f"new-{self.created}",
            "identifier": f"TMR-{self.created}",
            "title": f"PR #{payload['pr_number']} agent feedback rollup",
            "description": sync.MANAGED_MARKER + f"\nPull request: {payload['pr_url']}",
            "createdAt": "2026-12-10T00:00:00Z",
            "state": {"id": "backlog", "type": "backlog"},
        }
        self.issues.append(issue)
        self.by_pr[int(payload["pr_number"])] = issue
        return issue

    def comments_have_marker(self, issue_id: str, marker: str) -> bool:
        return any(marker in body for body in self.comments.get(issue_id, []))

    def add_comment(self, issue_id: str, body: str) -> None:
        self.comments.setdefault(issue_id, []).append(body)


def managed_issue(issue_id: str, pr_number: int, state_type: str, created: str) -> dict[str, Any]:
    return {
        "id": issue_id,
        "identifier": issue_id.upper(),
        "title": f"PR #{pr_number} agent feedback rollup",
        "description": f"{sync.MANAGED_MARKER}\nPull request: https://github.com/acme/termux-monorepo/pull/{pr_number}",
        "createdAt": created,
        "state": {"id": f"state-{state_type}", "type": state_type},
    }


def test_feedback_parser_accepts_bot_feedback_and_skips_approvals_and_own_relays():
    event = {
        "pull_request": {"number": 42, "html_url": "https://github.com/acme/repo/pull/42"},
        "comment": {
            "id": 991,
            "html_url": "https://github.com/acme/repo/pull/42#discussion_r991",
            "path": "src/app.py",
            "body": "Review finding",
            "user": {"login": "coderabbitai[bot]", "type": "Bot"},
        },
    }
    parsed = sync.feedback_from_event("pull_request_review_comment", event, "acme/repo")
    assert parsed is not None
    assert parsed["pr_number"] == 42
    assert parsed["path"] == "src/app.py"
    assert parsed["event_marker"] == sync.event_marker("acme/repo", parsed["event_key"])

    own_relay = {**event, "comment": {**event["comment"], "body": "<!-- agent-auto-jules -->"}}
    assert sync.feedback_from_event("pull_request_review_comment", own_relay, "acme/repo") is None

    approval = {
        "pull_request": event["pull_request"],
        "review": {"id": 992, "state": "approved", "user": {"login": "reviewbot[bot]", "type": "Bot"}},
    }
    assert sync.feedback_from_event("pull_request_review", approval, "acme/repo") is None


def test_queue_payload_round_trips_and_source_text_stays_quoted():
    payload = {
        "repo": "acme/repo",
        "event_key": "review:7",
        "event_marker": "f" * 32,
        "event_kind": "review",
        "pr_number": 7,
        "pr_url": "https://github.com/acme/repo/pull/7",
        "bot": "reviewbot[bot]",
        "path": "src/main.py",
        "body": "first line\nsecond line",
        "source_url": "https://github.com/acme/repo/pull/7#review-7",
    }
    encoded = sync.encode_queue_body(payload)
    assert sync.decode_queue_body(encoded) == payload
    comment = sync.linear_comment_body(payload, 123)
    assert f"<!-- cue-linear-feedback-event:{payload['event_marker']} -->" in comment
    assert "> first line\n> second line" in comment
    assert "GitHub issue #123" in comment


def test_queue_worker_accepts_only_workflow_authored_issue_records():
    body = sync.QUEUE_VERSION_MARKER + "\n<!-- payload-b64:eyJvayI6dHJ1ZX0= -->"
    trusted = {"user": {"login": "github-actions[bot]"}, "body": body}
    human = {"user": {"login": "helpful-human"}, "body": body}
    pull_request = {**trusted, "pull_request": {"url": "https://api.github.com/repos/acme/repo/pulls/1"}}
    missing_version = {"user": {"login": "github-actions[bot]"}, "body": "payload only"}

    assert sync.is_queue_issue(trusted)
    assert not sync.is_queue_issue(human)
    assert not sync.is_queue_issue(pull_request)
    assert not sync.is_queue_issue(missing_version)


def test_drain_appends_one_idempotent_comment_and_closes_the_durable_record():
    payload = {
        "repo": "acme/repo",
        "event_key": "review-comment:55",
        "event_marker": sync.event_marker("acme/repo", "review-comment:55"),
        "event_kind": "review comment",
        "pr_number": 55,
        "pr_url": "https://github.com/acme/repo/pull/55",
        "bot": "reviewbot[bot]",
        "path": "app.py",
        "body": "A finding",
        "source_url": "https://github.com/acme/repo/pull/55#discussion_r55",
    }
    legacy_rollup = {
        "id": "legacy-55",
        "identifier": "TMR-55",
        "description": "Legacy rollup without management marker",
        "state": {"id": "triage", "type": "triage"},
    }
    github = FakeGitHub()
    github.queue = [{"number": 123, "body": sync.encode_queue_body(payload), "created_at": "2026-12-10T00:00:00Z"}]
    linear = FakeLinear()
    linear.by_pr[55] = legacy_rollup
    service = sync.FeedbackSynchronizer(github, linear, "acme/repo")

    assert service.drain() == (1, 0)
    assert github.closed == [123]
    assert len(linear.comments["legacy-55"]) == 1
    assert not linear.state_changes
    assert not linear.archived
    assert service.drain() == (0, 0)
    assert len(linear.comments["legacy-55"]) == 1


def test_rotation_archives_only_completed_managed_rollups_for_merged_prs():
    github = FakeGitHub(
        {
            10: {"merged_at": "2026-12-01T00:00:00Z"},
            11: {"merged_at": "2026-12-02T00:00:00Z"},
            12: {"merged_at": "2026-12-03T00:00:00Z"},
            13: {"merged_at": None},
            14: {"merged_at": "2026-12-04T00:00:00Z"},
            15: {"merged_at": "2026-12-05T00:00:00Z"},
        }
    )
    linear = FakeLinear(count=251)
    eligible_old = managed_issue("eligible-old", 10, "completed", "2026-01-01T00:00:00Z")
    eligible_new = managed_issue("eligible-new", 11, "completed", "2026-02-01T00:00:00Z")
    started = managed_issue("started", 12, "started", "2026-01-02T00:00:00Z")
    unmerged = managed_issue("unmerged", 13, "completed", "2026-01-03T00:00:00Z")
    protected = managed_issue("protected", 14, "completed", "2026-01-04T00:00:00Z")
    with_children = managed_issue("with-children", 15, "completed", "2025-01-01T00:00:00Z")
    with_children["children"] = {"nodes": [{"id": "owner-added-child"}]}
    legacy = {**managed_issue("legacy", 12, "completed", "2025-01-01T00:00:00Z"), "description": "Legacy issue"}
    linear.issues = [eligible_old, eligible_new, started, unmerged, protected, with_children, legacy]
    service = sync.FeedbackSynchronizer(github, linear, "acme/termux-monorepo")
    payload = {
        "pr_number": 99,
        "pr_url": "https://github.com/acme/termux-monorepo/pull/99",
    }

    issue = service._ensure_rollup(payload, protected_prs={14})

    assert issue is not None
    assert linear.archived == ["eligible-old", "eligible-new"]
    assert linear.count == 250
    assert linear.created == 1
    assert "started" not in linear.archived
    assert "unmerged" not in linear.archived
    assert "protected" not in linear.archived
    assert "with-children" not in linear.archived
    assert "legacy" not in linear.archived


def test_capacity_block_keeps_legacy_state_and_does_not_create_or_archive():
    github = FakeGitHub({10: {"merged_at": "2026-12-01T00:00:00Z"}})
    linear = FakeLinear(count=251)
    legacy = {"id": "legacy", "description": "Legacy", "state": {"id": "triage", "type": "triage"}}
    linear.issues = [legacy]
    service = sync.FeedbackSynchronizer(github, linear, "acme/repo")
    payload = {"pr_number": 99, "pr_url": "https://github.com/acme/repo/pull/99"}

    assert service._ensure_rollup(payload, protected_prs=set()) is None
    assert linear.created == 0
    assert linear.archived == []
    assert linear.state_changes == []
    assert legacy["state"] == {"id": "triage", "type": "triage"}


def test_reconcile_completes_only_managed_rollups_for_merged_pull_requests():
    github = FakeGitHub(
        {
            20: {"merged_at": "2026-12-01T00:00:00Z"},
            21: {"merged_at": None},
        }
    )
    linear = FakeLinear()
    merged = managed_issue("managed-merged", 20, "started", "2026-01-01T00:00:00Z")
    open_pr = managed_issue("managed-open", 21, "started", "2026-01-02T00:00:00Z")
    legacy = {**managed_issue("legacy", 22, "started", "2026-01-03T00:00:00Z"), "description": "Legacy"}
    linear.issues = [merged, open_pr, legacy]
    service = sync.FeedbackSynchronizer(github, linear, "acme/repo")

    service.reconcile_merged_rollups()

    assert linear.state_changes == [("managed-merged", "state-completed")]
    assert merged["state"]["type"] == "completed"
    assert open_pr["state"]["type"] == "started"
    assert legacy["state"]["type"] == "started"


def test_workflow_has_durable_intake_serialized_replay_and_minimal_permissions():
    workflow = yaml.load(
        (ROOT / ".github/workflows/agent-feedback-linear-sync.yml").read_text(encoding="utf-8"),
        Loader=yaml.BaseLoader,
    )
    triggers = workflow["on"]
    assert "pull_request_review" in triggers
    assert "pull_request_review_comment" in triggers
    assert "pull_request" in triggers
    assert "schedule" in triggers
    assert "workflow_dispatch" in triggers

    jobs = workflow["jobs"]
    assert jobs["drain_feedback"]["concurrency"]["group"] == "linear-feedback-drain"
    assert jobs["drain_feedback"]["concurrency"]["cancel-in-progress"] == "false"
    assert jobs["drain_feedback"]["needs"] == "enqueue_feedback"
    assert "issues: write" in (ROOT / ".github/workflows/agent-feedback-linear-sync.yml").read_text(encoding="utf-8")
    assert sync.LINEAR_ISSUE_CAP == 250
    assert sync.MANAGED_MARKER in (ROOT / ".github/scripts/linear_feedback_sync.py").read_text(encoding="utf-8")
