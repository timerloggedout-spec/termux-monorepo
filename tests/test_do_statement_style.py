from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "scripts/ci/check_do_statement_style.py"


def git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def commit_file(cwd: Path, relative: str, content: str, subject: str) -> str:
    path = cwd / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    git(cwd, "add", relative)
    git(cwd, "commit", "-q", "-m", subject)
    return git(cwd, "rev-parse", "HEAD")


class DoStatementStyleBaseTests(unittest.TestCase):
    def test_push_and_pull_request_ranges_exclude_default_branch_commits(self) -> None:
        with tempfile.TemporaryDirectory(prefix="do-style-base-") as directory:
            root = Path(directory)
            remote = root / "origin.git"
            repo = root / "repo"
            other = root / "other"
            repo.mkdir()
            git(root, "init", "--bare", "-q", "--initial-branch=master", str(remote))
            git(repo, "init", "-q", "--initial-branch=master")
            for key, value in (
                ("user.name", "Style Test"),
                ("user.email", "style-test@example.com"),
            ):
                git(repo, "config", key, value)

            base = commit_file(
                repo, "docs/ops/base.md", "Record the baseline.\n", "fix: initialize baseline"
            )
            git(repo, "remote", "add", "origin", str(remote))
            git(repo, "push", "-q", "-u", "origin", "master")
            git(repo, "update-ref", "refs/remotes/origin/master", base)
            git(repo, "checkout", "-q", "-b", "topic")
            before = commit_file(
                repo,
                "docs/ops/topic.md",
                "Record the branch contribution.\n",
                "fix: record branch contribution",
            )
            git(repo, "push", "-q", "-u", "origin", "topic")

            git(root, "clone", "-q", str(remote), str(other))
            for key, value in (
                ("user.name", "Style Test"),
                ("user.email", "style-test@example.com"),
            ):
                git(other, "config", key, value)
            upstream = commit_file(
                other,
                "docs/ops/upstream.md",
                "Record the upstream ledger.\n",
                "ops: materialize upstream ledger",
            )
            git(other, "push", "-q", "origin", "master")

            # Recreate a PR branch sync while the local origin/master ref remains stale.
            git(repo, "fetch", "origin", "master")
            git(repo, "update-ref", "refs/remotes/origin/master", base)
            self.assertEqual(git(repo, "rev-parse", "refs/remotes/origin/master"), base)
            git(repo, "merge", "-q", "--no-edit", "FETCH_HEAD")
            after = git(repo, "rev-parse", "HEAD")
            event_path = root / "push-event.json"
            event_path.write_text(
                json.dumps(
                    {
                        "before": before,
                        "after": after,
                        "ref": "refs/heads/topic",
                        "repository": {"default_branch": "master"},
                    }
                ),
                encoding="utf-8",
            )

            push_result = subprocess.run(
                [sys.executable, str(CHECKER)],
                cwd=repo,
                env={
                    **os.environ,
                    "GITHUB_EVENT_NAME": "push",
                    "GITHUB_EVENT_PATH": str(event_path),
                    "GITHUB_BASE_REF": "",
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(push_result.returncode, 0, push_result.stdout + push_result.stderr)
            self.assertIn("DO-statement style: PASS", push_result.stdout)
            self.assertEqual(git(repo, "rev-parse", "refs/remotes/origin/master"), upstream)

            # Pull-request events use the same refreshed base contract.
            git(repo, "update-ref", "refs/remotes/origin/master", base)
            pr_result = subprocess.run(
                [sys.executable, str(CHECKER)],
                cwd=repo,
                env={
                    **os.environ,
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_EVENT_PATH": "",
                    "GITHUB_BASE_REF": "master",
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(pr_result.returncode, 0, pr_result.stdout + pr_result.stderr)
            self.assertIn("DO-statement style: PASS", pr_result.stdout)
            self.assertEqual(git(repo, "rev-parse", "refs/remotes/origin/master"), upstream)

    def test_push_to_orphan_branch_uses_before_after_range(self) -> None:
        with tempfile.TemporaryDirectory(prefix="do-style-orphan-") as directory:
            root = Path(directory)
            remote = root / "origin.git"
            repo = root / "repo"
            repo.mkdir()
            git(root, "init", "--bare", "-q", "--initial-branch=master", str(remote))
            git(repo, "init", "-q", "--initial-branch=master")
            for key, value in (
                ("user.name", "Style Test"),
                ("user.email", "style-test@example.com"),
            ):
                git(repo, "config", key, value)

            commit_file(
                repo, "README.md", "Default history.\n",
                "fix: initialize default history",
            )
            git(repo, "remote", "add", "origin", str(remote))
            git(repo, "push", "-q", "-u", "origin", "master")
            git(repo, "checkout", "-q", "--orphan", "orphan-topic")
            git(repo, "rm", "-q", "-rf", ".")
            before = commit_file(
                repo,
                "docs/ops/orphan.md",
                "Record the orphan baseline.\n",
                "fix: initialize orphan branch",
            )
            git(repo, "push", "-q", "-u", "origin", "orphan-topic")
            after = commit_file(
                repo,
                "docs/ops/orphan.md",
                "Record the orphan tip.\n",
                "fix: no action on orphan history",
            )
            git(repo, "push", "-q", "origin", "orphan-topic")
            event_path = root / "push-event.json"
            event_path.write_text(
                json.dumps(
                    {
                        "before": before,
                        "after": after,
                        "ref": "refs/heads/orphan-topic",
                        "repository": {"default_branch": "master"},
                    }
                ),
                encoding="utf-8",
            )

            result = subprocess.run(
                [sys.executable, str(CHECKER)],
                cwd=repo,
                env={
                    **os.environ,
                    "GITHUB_EVENT_NAME": "push",
                    "GITHUB_EVENT_PATH": str(event_path),
                    "GITHUB_BASE_REF": "",
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn(
                "commit subject requires an imperative action verb after its scope",
                result.stdout,
            )
            self.assertIn("fix: no action on orphan history", result.stdout)

    def test_fetch_refreshes_rewritten_remote_tracking_ref(self) -> None:
        with tempfile.TemporaryDirectory(prefix="do-style-rewrite-") as directory:
            root = Path(directory)
            remote = root / "origin.git"
            repo = root / "repo"
            rewrite = root / "rewrite"
            repo.mkdir()
            git(root, "init", "--bare", "-q", "--initial-branch=master", str(remote))
            git(repo, "init", "-q", "--initial-branch=master")
            for key, value in (
                ("user.name", "Style Test"),
                ("user.email", "style-test@example.com"),
            ):
                git(repo, "config", key, value)

            base = commit_file(repo, "README.md", "Base.\n", "fix: initialize base")
            git(repo, "remote", "add", "origin", str(remote))
            git(repo, "push", "-q", "-u", "origin", "master")
            old_master = commit_file(
                repo, "docs/ops/old.md", "Old branch.\n", "fix: record old base"
            )
            git(repo, "push", "-q", "origin", "master")
            git(repo, "checkout", "-q", "-b", "topic")
            commit_file(
                repo, "docs/ops/topic.md", "Topic branch.\n", "fix: record topic change"
            )
            git(repo, "push", "-q", "-u", "origin", "topic")

            git(root, "clone", "-q", str(remote), str(rewrite))
            for key, value in (
                ("user.name", "Style Test"),
                ("user.email", "style-test@example.com"),
            ):
                git(rewrite, "config", key, value)
            git(rewrite, "reset", "-q", "--hard", base)
            rewritten_master = commit_file(
                rewrite,
                "docs/ops/current.md",
                "Current branch.\n",
                "fix: record rewritten base",
            )
            git(rewrite, "push", "-q", "--force", "origin", "master")
            git(repo, "update-ref", "refs/remotes/origin/master", old_master)

            result = subprocess.run(
                [sys.executable, str(CHECKER)],
                cwd=repo,
                env={
                    **os.environ,
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_EVENT_PATH": "",
                    "GITHUB_BASE_REF": "master",
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("DO-statement style: PASS", result.stdout)
            self.assertEqual(
                git(repo, "rev-parse", "refs/remotes/origin/master"), rewritten_master
            )


if __name__ == "__main__":
    unittest.main()
