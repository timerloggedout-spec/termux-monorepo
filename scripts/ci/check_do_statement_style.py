#!/usr/bin/env python3
"""Check action-first wording in changed repository instructions and collaboration text."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

EVENT_PATH = os.environ.get("GITHUB_EVENT_PATH", "")
EVENT_NAME = os.environ.get("GITHUB_EVENT_NAME", "")
BASE_REF = os.environ.get("GITHUB_BASE_REF", "")
NEGATIVE_FIRST = re.compile(
    r"^\s*(?:(?:[-*]\s*)|(?:#+\s*))?(?:do not|don't|never|no\b|not\b|avoid\b)",
    re.IGNORECASE,
)
IMPERATIVE = {
    "accept", "account", "allow", "add", "align", "apply", "assert", "audit", "bind", "build", "bump", "check", "clarify", "close",
    "correct", "cover", "centralize", "export", "format", "implement", "initialize", "invoke", "isolate", "link", "normalize",
    "parse", "pin", "rank", "recognize", "reject", "sort", "specify", "affirm",
    "compare", "create", "define", "deploy", "document", "enforce", "expand", "fix", "gate",
    "include", "inspect", "keep", "measure", "migrate", "move", "open", "preserve", "guard",
    "publish", "record", "reconcile", "refresh", "refine", "register", "remove", "rename", "repair",
    "replace", "require", "restore", "route", "run", "set", "snapshot", "split", "sync",
    "test", "update", "use", "validate", "verify", "wire", "collect", "generate", "regenerate", "rebuild",
}
STYLE_PATHS = [
    "AGENTS.md", "moniker.md", "CLAUDE.md", "GEMINI.md", "SKILLS.md",
    ".agents/skills", ".github/skills", ".github/workflows",
    "docs/ops", "docs/proposals",
]

errors: list[str] = []


def inspect_text(label: str, value: str) -> None:
    for number, line in enumerate(value.splitlines(), 1):
        if NEGATIVE_FIRST.match(line):
            errors.append(f"{label}:{number}: lead with the intended DO action")


def inspect_git_range(base: str, head: str) -> None:
    diff = subprocess.run(
        ["git", "diff", "--unified=0", f"{base}...{head}", "--", *STYLE_PATHS],
        check=True, capture_output=True, text=True,
    ).stdout
    current_path = "changed-file"
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current_path = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            added = line[1:]
            if NEGATIVE_FIRST.match(added):
                errors.append(
                    f"{current_path}: lead with the intended DO action: {added.strip()}"
                )

    subjects = subprocess.run(
        ["git", "log", "--no-merges", f"{base}..{head}", "--format=%s"],
        check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    bodies = subprocess.run(
        ["git", "log", "--no-merges", f"{base}..{head}", "--format=%b"],
        check=True, capture_output=True, text=True,
    ).stdout
    inspect_text("commit.body", bodies)
    for subject in subjects:
        scoped = re.match(r"^[a-z][a-z0-9-]*(?:\([^)]+\))?:\s*(.+)$", subject)
        description = scoped.group(1) if scoped else subject
        first = description.split(maxsplit=1)
        verb = first[0].lower() if first else ""
        if verb not in IMPERATIVE:
            errors.append(
                f"commit subject requires an imperative action verb after its scope: {subject}"
            )


def fetch_remote_branch(branch: str) -> str:
    remote_ref = f"refs/heads/{branch}"
    tracking_ref = f"refs/remotes/origin/{branch}"
    subprocess.run(["git", "check-ref-format", remote_ref], check=True)
    subprocess.run(
        ["git", "fetch", "--no-tags", "origin", f"+{remote_ref}:{tracking_ref}"],
        check=True,
    )
    return tracking_ref


def inspect_pr_commits() -> None:
    if EVENT_NAME != "pull_request" or not BASE_REF:
        return
    base_ref = fetch_remote_branch(BASE_REF)
    inspect_git_range(base_ref, "HEAD")


def inspect_push_commits(event: dict) -> None:
    if EVENT_NAME != "push":
        return
    before = event.get("before") or ""
    after = event.get("after") or "HEAD"
    if not before or set(before) == {"0"}:
        return
    default_branch = (event.get("repository") or {}).get("default_branch") or ""
    ref = event.get("ref") or ""
    if default_branch and ref != f"refs/heads/{default_branch}":
        base_ref = fetch_remote_branch(default_branch)
        merge_base = subprocess.run(
            ["git", "merge-base", base_ref, after],
            check=False,
            capture_output=True,
            text=True,
        )
        if merge_base.returncode == 0:
            inspect_git_range(base_ref, after)
        elif merge_base.returncode == 1:
            inspect_git_range(before, after)
        else:
            raise subprocess.CalledProcessError(
                merge_base.returncode,
                merge_base.args,
                output=merge_base.stdout,
                stderr=merge_base.stderr,
            )
        return
    inspect_git_range(before, after)


def inspect_event() -> None:
    if not EVENT_PATH or not Path(EVENT_PATH).is_file():
        return
    event = json.loads(Path(EVENT_PATH).read_text(encoding="utf-8"))
    if EVENT_NAME == "pull_request":
        inspect_text("pull_request.title", event.get("pull_request", {}).get("title") or "")
        inspect_text("pull_request.body", event.get("pull_request", {}).get("body") or "")
    elif EVENT_NAME == "issues":
        inspect_text("issue.title", event.get("issue", {}).get("title") or "")
        inspect_text("issue.body", event.get("issue", {}).get("body") or "")
    elif EVENT_NAME == "discussion":
        inspect_text("discussion.title", event.get("discussion", {}).get("title") or "")
        inspect_text("discussion.body", event.get("discussion", {}).get("body") or "")
    elif EVENT_NAME in {"issue_comment", "pull_request_review_comment", "discussion_comment", "commit_comment"}:
        inspect_text("comment.body", event.get("comment", {}).get("body") or "")


event = {}
if EVENT_PATH and Path(EVENT_PATH).is_file():
    event = json.loads(Path(EVENT_PATH).read_text(encoding="utf-8"))

inspect_pr_commits()
inspect_push_commits(event)
inspect_event()

if errors:
    print("DO-statement style: FAIL")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print("DO-statement style: PASS")
