#!/usr/bin/env python3
"""Durable GitHub-review feedback intake and guarded Linear rollup rotation.

Review events are first persisted as GitHub issues. A serialized worker drains
those records into one Linear rollup per PR, with event markers for idempotency.
Only rollups carrying this integration's marker can be completed or archived.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from typing import Any

LINEAR_URL = "https://api.linear.app/graphql"
LINEAR_TEAM_ID = "1e672463-31de-40b2-a378-3c03fd8f7e3b"
LINEAR_ISSUE_CAP = 250
QUEUE_LABEL = "linear-feedback-pending"
MANAGED_MARKER = "<!-- cue-linear-feedback-rollup:v1 -->"
QUEUE_VERSION_MARKER = "<!-- cue-linear-feedback-queue:v1 -->"
PR_URL_RE = re.compile(r"Pull request:\s*https://github\.com/[^/]+/[^/]+/pull/(\d+)", re.I)


class APIError(RuntimeError):
    pass


def _json_request(
    url: str,
    method: str,
    headers: dict[str, str],
    payload: dict[str, Any] | None = None,
) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise APIError(f"HTTP {exc.code} for {method} {url}: {detail[:1200]}") from exc
    except urllib.error.URLError as exc:
        raise APIError(f"Network error for {method} {url}: {exc}") from exc
    try:
        parsed = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise APIError(f"Invalid JSON from {method} {url}") from exc
    if not isinstance(parsed, (dict, list)):
        raise APIError(f"Unexpected JSON shape from {method} {url}")
    return parsed


def event_marker(repo: str, event_key: str) -> str:
    digest = hashlib.sha256(f"{repo}:{event_key}".encode("utf-8")).hexdigest()
    return digest[:32]


def feedback_from_event(event_name: str, event: dict[str, Any], repo: str) -> dict[str, Any] | None:
    """Return a normalized bot-review event, or None for unrelated feedback."""
    if event_name == "pull_request_review_comment":
        source = event.get("comment") or {}
        event_key = f"review-comment:{source.get('id', '')}"
        source_url = source.get("html_url") or ""
        body = source.get("body") or ""
        path = source.get("path") or ""
        actor = source.get("user") or {}
        pr = event.get("pull_request") or {}
        event_kind = "review comment"
    elif event_name == "pull_request_review":
        source = event.get("review") or {}
        if str(source.get("state", "")).lower() == "approved":
            return None
        event_key = f"review:{source.get('id', '')}"
        source_url = source.get("html_url") or ""
        body = source.get("body") or ""
        path = ""
        actor = source.get("user") or {}
        pr = event.get("pull_request") or {}
        event_kind = "review"
    else:
        return None

    actor_login = str(actor.get("login") or "bot")
    actor_type = str(actor.get("type") or "")
    bot_login = actor_login.lower()
    known_bot = any(name in bot_login for name in ("coderabbit", "devin", "copilot", "qodo"))
    if actor_type != "Bot" and not known_bot:
        return None
    if not event_key.rsplit(":", 1)[-1]:
        return None
    if "<!-- agent-auto-jules -->" in body or "<!-- agent-linear-synced -->" in body:
        return None

    number = pr.get("number")
    pr_url = pr.get("html_url")
    if not number or not pr_url:
        return None
    key = f"{event_kind}:{event_key}"
    return {
        "repo": repo,
        "event_key": key,
        "event_marker": event_marker(repo, key),
        "event_kind": event_kind,
        "pr_number": int(number),
        "pr_url": str(pr_url),
        "bot": actor_login,
        "path": str(path),
        "body": str(body)[:3500],
        "source_url": str(source_url or pr_url),
    }


def encode_queue_body(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    encoded = base64.urlsafe_b64encode(raw).decode("ascii")
    return "\n".join(
        (
            f"<!-- cue-linear-feedback-event:{payload['event_marker']} -->",
            QUEUE_VERSION_MARKER,
            f"<!-- payload-b64:{encoded} -->",
            "Persisted review-feedback event for the Linear rollup worker.",
        )
    )


def decode_queue_body(body: str) -> dict[str, Any]:
    if QUEUE_VERSION_MARKER not in body:
        raise ValueError("queue issue is missing the supported version marker")
    match = re.search(r"<!-- payload-b64:([A-Za-z0-9_=-]+) -->", body)
    if not match:
        raise ValueError("queue issue is missing its encoded payload")
    raw = base64.urlsafe_b64decode(match.group(1).encode("ascii"))
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("queue payload is not an object")
    return payload


def linear_comment_body(payload: dict[str, Any], queue_issue_number: int) -> str:
    marker = f"<!-- cue-linear-feedback-event:{payload['event_marker']} -->"
    lines = [
        marker,
        f"Automated {payload.get('event_kind', 'review feedback')} from `{payload.get('bot', 'bot')}`.",
        f"Source: {payload.get('source_url', payload.get('pr_url', ''))}",
        f"Pull request: {payload.get('pr_url', '')}",
    ]
    if payload.get("path"):
        lines.append(f"Path: `{payload['path']}`")
    lines.extend(("", "### Feedback (quoted source data)"))
    source_lines = str(payload.get("body", "")).splitlines() or ["(empty review body)"]
    lines.extend("> " + line for line in source_lines)
    lines.extend(("", f"Durable queue record: GitHub issue #{queue_issue_number}."))
    return "\n".join(lines)


def pull_number_from_description(description: str | None) -> int | None:
    match = PR_URL_RE.search(description or "")
    return int(match.group(1)) if match else None


def is_queue_issue(issue: dict[str, Any]) -> bool:
    """Accept only queue records created by this workflow's GitHub token."""
    if "pull_request" in issue:
        return False
    user = issue.get("user") or {}
    body = str(issue.get("body") or "")
    return user.get("login") == "github-actions[bot]" and QUEUE_VERSION_MARKER in body


class GitHubAPI:
    def __init__(self, token: str, repo: str):
        if not token or not repo or "/" not in repo:
            raise APIError("GITHUB_TOKEN and GITHUB_REPOSITORY are required")
        self.repo = repo
        self.base = f"https://api.github.com/repos/{repo}"
        self.headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "cue-linear-feedback-sync",
            "Content-Type": "application/json",
        }

    def request(self, path: str, method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
        return _json_request(self.base + path, method, self.headers, payload)

    def ensure_queue_label(self) -> None:
        encoded = urllib.parse.quote(QUEUE_LABEL, safe="")
        try:
            self.request(f"/labels/{encoded}")
            return
        except APIError as exc:
            if "HTTP 404" not in str(exc):
                raise
        try:
            self.request(
                "/labels",
                "POST",
                {"name": QUEUE_LABEL, "color": "6f42c1", "description": "Durable queue for bot review feedback awaiting Linear sync."},
            )
        except APIError as exc:
            # Concurrent first-time intake can race to create the same label.
            if "HTTP 422" not in str(exc):
                raise
            self.request(f"/labels/{encoded}")

    def _list_queue_issues(self, state: str) -> list[dict[str, Any]]:
        page = 1
        results: list[dict[str, Any]] = []
        while True:
            query = urllib.parse.urlencode(
                {"state": state, "labels": QUEUE_LABEL, "per_page": 100, "page": page}
            )
            response = self.request(f"/issues?{query}")
            items = response if isinstance(response, list) else []
            results.extend(item for item in items if is_queue_issue(item))
            if len(items) < 100:
                return results
            page += 1

    def enqueue(self, payload: dict[str, Any]) -> bool:
        marker = f"<!-- cue-linear-feedback-event:{payload['event_marker']} -->"
        for issue in self._list_queue_issues("all"):
            if marker in str(issue.get("body") or ""):
                print(f"Queue event already recorded in GitHub issue #{issue.get('number')}")
                return False
        self.ensure_queue_label()
        title = f"Linear feedback queue · PR #{payload['pr_number']} · {payload['event_marker'][:12]}"
        issue = self.request(
            "/issues",
            "POST",
            {"title": title, "body": encode_queue_body(payload), "labels": [QUEUE_LABEL]},
        )
        print(f"Persisted feedback event in GitHub issue #{issue.get('number')}")
        return True

    def pending_queue(self) -> list[dict[str, Any]]:
        items = self._list_queue_issues("open")
        return sorted(items, key=lambda item: (item.get("created_at") or "", item.get("number", 0)))

    def close_queue_issue(self, issue_number: int) -> None:
        self.request(f"/issues/{issue_number}", "PATCH", {"state": "closed"})

    def pull_request(self, number: int) -> dict[str, Any]:
        return self.request(f"/pulls/{number}")


class LinearAPI:
    def __init__(self, api_key: str):
        if not api_key:
            raise APIError("LINEAR_API_KEY is required")
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": api_key,
            "User-Agent": "cue-linear-feedback-sync",
        }

    def graphql(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            response = _json_request(
                LINEAR_URL,
                "POST",
                self.headers,
                {"query": query, "variables": variables or {}},
            )
        except APIError:
            raise
        errors = response.get("errors") or []
        if errors:
            messages = "; ".join(str(item.get("message", item)) for item in errors)
            raise APIError(f"Linear GraphQL error: {messages}")
        data = response.get("data")
        if not isinstance(data, dict):
            raise APIError("Linear GraphQL response did not contain data")
        return data

    def count_workspace_issues(self) -> int:
        query = """
        query WorkspaceIssuePage($first: Int!, $after: String) {
          issues(first: $first, after: $after) {
            nodes { id }
            pageInfo { hasNextPage endCursor }
          }
        }
        """
        after = None
        count = 0
        while True:
            result = self.graphql(query, {"first": 250, "after": after})["issues"]
            count += len(result.get("nodes") or [])
            page = result.get("pageInfo") or {}
            if not page.get("hasNextPage"):
                return count
            after = page.get("endCursor")
            if not after:
                raise APIError("Linear issue pagination reported another page without a cursor")

    def find_rollup(self, pr_number: int) -> dict[str, Any] | None:
        title = f"PR #{pr_number} agent feedback rollup"
        query = """
        query FindFeedbackRollup($teamId: String!, $title: String!) {
          issues(filter: { team: { id: { eq: $teamId } }, title: { eq: $title } }, first: 20) {
            nodes { id identifier title description url createdAt updatedAt state { id name type } }
          }
        }
        """
        nodes = self.graphql(query, {"teamId": LINEAR_TEAM_ID, "title": title}).get("issues", {}).get("nodes", [])
        if not nodes:
            return None
        # Prefer a rollup created by this version; otherwise reuse the first
        # existing same-PR parent without changing its legacy state or marker.
        nodes.sort(key=lambda node: (MANAGED_MARKER not in (node.get("description") or ""), node.get("createdAt") or ""))
        return nodes[0]

    def list_managed_rollups(self) -> list[dict[str, Any]]:
        query = """
        query ManagedFeedbackRollups($teamId: String!, $first: Int!, $after: String) {
          issues(
            filter: { team: { id: { eq: $teamId } }, title: { containsIgnoreCase: "agent feedback rollup" } }
            first: $first
            after: $after
          ) {
            nodes { id identifier title description createdAt updatedAt state { id name type } children(first: 1) { nodes { id } } }
            pageInfo { hasNextPage endCursor }
          }
        }
        """
        after = None
        collected: list[dict[str, Any]] = []
        while True:
            result = self.graphql(query, {"teamId": LINEAR_TEAM_ID, "first": 100, "after": after}).get("issues", {})
            collected.extend(result.get("nodes") or [])
            page = result.get("pageInfo") or {}
            if not page.get("hasNextPage"):
                return collected
            after = page.get("endCursor")
            if not after:
                raise APIError("Linear rollup pagination reported another page without a cursor")

    def completed_state_id(self) -> str | None:
        query = """
        query TeamCompletedStates($teamId: String!) {
          workflowStates(filter: { team: { id: { eq: $teamId } } }) {
            nodes { id name type }
          }
        }
        """
        nodes = self.graphql(query, {"teamId": LINEAR_TEAM_ID}).get("workflowStates", {}).get("nodes", [])
        return next((node["id"] for node in nodes if node.get("type") == "completed"), None)

    def set_state(self, issue_id: str, state_id: str) -> None:
        mutation = """
        mutation CompleteManagedRollup($id: String!, $stateId: String!) {
          issueUpdate(id: $id, input: { stateId: $stateId }) { success issue { id } }
        }
        """
        result = self.graphql(mutation, {"id": issue_id, "stateId": state_id}).get("issueUpdate") or {}
        if not result.get("success"):
            raise APIError(f"Linear did not update managed rollup {issue_id} to completed")

    def archive_issue(self, issue_id: str) -> None:
        mutation = """
        mutation ArchiveManagedRollup($id: String!) {
          issueArchive(id: $id) { success }
        }
        """
        result = self.graphql(mutation, {"id": issue_id}).get("issueArchive") or {}
        if not result.get("success"):
            raise APIError(f"Linear did not archive managed rollup {issue_id}")

    def _feedback_label_id(self) -> str | None:
        query = """
        query FeedbackLabel {
          issueLabels(filter: { name: { eq: "agent-feedback" } }) { nodes { id } }
        }
        """
        nodes = self.graphql(query).get("issueLabels", {}).get("nodes", [])
        return nodes[0]["id"] if nodes else None

    def create_rollup(self, payload: dict[str, Any]) -> dict[str, Any]:
        pr_number = int(payload["pr_number"])
        title = f"PR #{pr_number} agent feedback rollup"
        description = "\n".join(
            (
                MANAGED_MARKER,
                "",
                f"Integration-managed rollup for {payload['pr_url']}",
                f"Pull request: {payload['pr_url']}",
                "",
                "Bot review events are appended as idempotent comments.",
                "This issue may be completed and archived only after its PR is merged.",
            )
        )
        label_id = self._feedback_label_id()
        issue_input: dict[str, Any] = {
            "teamId": LINEAR_TEAM_ID,
            "title": title,
            "description": description,
        }
        if label_id:
            issue_input["labelIds"] = [label_id]
        mutation = """
        mutation CreateFeedbackRollup($input: IssueCreateInput!) {
          issueCreate(input: $input) { success issue { id identifier title description url createdAt updatedAt state { id name type } } }
        }
        """
        try:
            result = self.graphql(mutation, {"input": issue_input}).get("issueCreate") or {}
        except APIError as exc:
            if "usage limit exceeded" in str(exc).lower() or "usage_limit_exceeded" in str(exc).lower():
                raise
            raise
        if not result.get("success") or not result.get("issue"):
            raise APIError("Linear issueCreate returned success=false or no issue")
        return result["issue"]

    def comments_have_marker(self, issue_id: str, marker: str) -> bool:
        query = """
        query FeedbackCommentPage($id: String!, $first: Int!, $after: String) {
          issue(id: $id) {
            comments(first: $first, after: $after) {
              nodes { body }
              pageInfo { hasNextPage endCursor }
            }
          }
        }
        """
        after = None
        while True:
            issue = self.graphql(query, {"id": issue_id, "first": 100, "after": after}).get("issue") or {}
            result = issue.get("comments") or {}
            if any(marker in (comment.get("body") or "") for comment in result.get("nodes") or []):
                return True
            page = result.get("pageInfo") or {}
            if not page.get("hasNextPage"):
                return False
            after = page.get("endCursor")
            if not after:
                raise APIError("Linear comment pagination reported another page without a cursor")

    def add_comment(self, issue_id: str, body: str) -> None:
        mutation = """
        mutation AddFeedbackComment($input: CommentCreateInput!) {
          commentCreate(input: $input) { success comment { id } }
        }
        """
        result = self.graphql(mutation, {"input": {"issueId": issue_id, "body": body}}).get("commentCreate") or {}
        if not result.get("success"):
            raise APIError(f"Linear did not append feedback comment to {issue_id}")


class FeedbackSynchronizer:
    def __init__(self, github: GitHubAPI, linear: LinearAPI, repo: str):
        self.github = github
        self.linear = linear
        self.repo = repo

    def reconcile_merged_rollups(self) -> None:
        """Complete only managed rollups after verifying their PR is merged."""
        state_id: str | None = None
        for issue in self.linear.list_managed_rollups():
            description = issue.get("description") or ""
            if MANAGED_MARKER not in description:
                continue
            pr_number = pull_number_from_description(description)
            if not pr_number:
                continue
            state = issue.get("state") or {}
            state_type = state.get("type")
            if state_type in ("completed", "canceled"):
                continue
            pr = self.github.pull_request(pr_number)
            if not pr.get("merged_at"):
                continue
            if state_id is None:
                state_id = self.linear.completed_state_id()
            if not state_id:
                print("No completed Linear workflow state is configured; managed rollup remains unchanged")
                return
            self.linear.set_state(issue["id"], state_id)
            print(f"Marked managed rollup {issue.get('identifier', issue['id'])} completed for merged PR #{pr_number}")

    def _rotation_candidate(self, protected_prs: set[int]) -> dict[str, Any] | None:
        candidates: list[tuple[str, dict[str, Any]]] = []
        for issue in self.linear.list_managed_rollups():
            description = issue.get("description") or ""
            if MANAGED_MARKER not in description:
                continue
            if (issue.get("state") or {}).get("type") != "completed":
                continue
            if (issue.get("children") or {}).get("nodes"):
                continue
            pr_number = pull_number_from_description(description)
            if not pr_number or pr_number in protected_prs:
                continue
            pr = self.github.pull_request(pr_number)
            if not pr.get("merged_at"):
                continue
            candidates.append((issue.get("createdAt") or "9999", issue))
        candidates.sort(key=lambda pair: pair[0])
        return candidates[0][1] if candidates else None

    def _ensure_rollup(self, payload: dict[str, Any], protected_prs: set[int]) -> dict[str, Any] | None:
        pr_number = int(payload["pr_number"])
        existing = self.linear.find_rollup(pr_number)
        if existing:
            return existing

        count = self.linear.count_workspace_issues()
        while count >= LINEAR_ISSUE_CAP:
            candidate = self._rotation_candidate(protected_prs)
            if not candidate:
                print(
                    f"Linear has {count} non-archived issues and no eligible managed completed rollup; "
                    f"feedback for PR #{pr_number} remains queued"
                )
                return None
            self.linear.archive_issue(candidate["id"])
            print(f"Archived eligible managed rollup {candidate.get('identifier', candidate['id'])}")
            count = self.linear.count_workspace_issues()

        try:
            issue = self.linear.create_rollup(payload)
        except APIError as exc:
            if "usage limit exceeded" in str(exc).lower() or "usage_limit_exceeded" in str(exc).lower():
                print(f"Linear rejected issue creation at its usage limit; queue record retained: {exc}")
                return None
            raise
        print(f"Created managed Linear rollup {issue.get('identifier', issue['id'])} for PR #{pr_number}")
        return issue

    def drain(self) -> tuple[int, int]:
        pending = self.github.pending_queue()
        if not pending:
            print("No pending Linear feedback queue records")
            self.reconcile_merged_rollups()
            return (0, 0)

        counts: Counter[int] = Counter()
        payloads: dict[int, dict[str, Any]] = {}
        for record in pending:
            try:
                payload = decode_queue_body(str(record.get("body") or ""))
                if payload.get("repo") != self.repo:
                    raise ValueError("queue record repository does not match this worker")
                expected_marker = event_marker(self.repo, str(payload.get("event_key") or ""))
                if payload.get("event_marker") != expected_marker:
                    raise ValueError("queue event marker does not match its event key")
                if f"<!-- cue-linear-feedback-event:{expected_marker} -->" not in str(record.get("body") or ""):
                    raise ValueError("queue marker does not match the encoded payload")
                number = int(payload["pr_number"])
                if number < 1 or payload.get("pr_url") != f"https://github.com/{self.repo}/pull/{number}":
                    raise ValueError("queue pull-request identity does not match this repository")
            except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                print(f"Keeping malformed queue issue #{record.get('number')} open: {exc}")
                continue
            payloads[int(record["number"])] = payload
            counts[number] += 1

        self.reconcile_merged_rollups()
        processed = 0
        blocked = 0
        for record in pending:
            queue_number = int(record.get("number", 0))
            payload = payloads.get(queue_number)
            if payload is None:
                continue
            pr_number = int(payload["pr_number"])
            protected_prs = {number for number, count in counts.items() if count > 0}
            rollup = self._ensure_rollup(payload, protected_prs)
            if rollup is None:
                blocked += 1
                continue

            marker = f"<!-- cue-linear-feedback-event:{payload['event_marker']} -->"
            if not self.linear.comments_have_marker(rollup["id"], marker):
                self.linear.add_comment(
                    rollup["id"], linear_comment_body(payload, queue_number)
                )
            self.github.close_queue_issue(queue_number)
            processed += 1
            counts[pr_number] -= 1
            print(f"Processed GitHub queue issue #{queue_number} into {rollup.get('identifier', rollup['id'])}")

        # A rollup created for an already-merged PR can be completed only after
        # its queued feedback has landed in Linear.
        self.reconcile_merged_rollups()
        remaining = sum(1 for count in counts.values() if count > 0)
        print(f"Drain complete: {processed} event(s) synced; {blocked} capacity-blocked; {remaining} PR(s) still represented in queue")
        return processed, blocked


def _load_event() -> dict[str, Any]:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        raise APIError("GITHUB_EVENT_PATH is required")
    with open(event_path, encoding="utf-8") as handle:
        event = json.load(handle)
    if not isinstance(event, dict):
        raise APIError("GitHub event payload must be a JSON object")
    return event


def _make_github() -> GitHubAPI:
    return GitHubAPI(os.environ.get("GITHUB_TOKEN", ""), os.environ.get("GITHUB_REPOSITORY", ""))


def run_enqueue() -> int:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    event_name = os.environ.get("GITHUB_EVENT_NAME", "")
    github = _make_github()
    payload = feedback_from_event(event_name, _load_event(), repo)
    if payload is None:
        print(f"No eligible bot-review feedback to enqueue for {event_name}")
        return 0
    github.enqueue(payload)
    return 0


def run_drain() -> int:
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    linear_key = os.environ.get("LINEAR_API_KEY", "")
    github = GitHubAPI(token, repo)
    if not linear_key:
        print("LINEAR_API_KEY is unavailable; durable GitHub queue records remain open for a later run")
        return 0
    linear = LinearAPI(linear_key)
    synchronizer = FeedbackSynchronizer(github, linear, repo)
    synchronizer.drain()
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in {"enqueue", "drain"}:
        print("Usage: linear_feedback_sync.py {enqueue|drain}", file=sys.stderr)
        return 2
    try:
        return run_enqueue() if argv[1] == "enqueue" else run_drain()
    except (APIError, OSError, json.JSONDecodeError) as exc:
        print(f"Linear feedback sync failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
