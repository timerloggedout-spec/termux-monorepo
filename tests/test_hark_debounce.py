#!/usr/bin/env python3
"""Execute the actual enqueue workflow shell with isolated gh/jq fixtures."""
import hashlib
import json
import os
import subprocess
import tempfile
import textwrap
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/hark-enqueue.yml"


def workflow_script():
    text = WORKFLOW.read_text()
    start = text.index("        run: |\n") + len("        run: |\n")
    lines = []
    for line in text[start:].splitlines():
        if line.startswith("          "):
            lines.append(line[10:])
        elif not line.strip():
            lines.append("")
        else:
            break
    return "\n".join(lines) + "\n"


class WorkflowShellTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hark-debounce-")
        self.root = Path(self.tmp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.output = self.root / "github-output"
        self.output.touch()
        self.script = self.root / "workflow.sh"
        self.script.write_text(workflow_script())
        gh = self.bin / "gh"
        gh.write_text(textwrap.dedent("""\
            #!/usr/bin/env python3
            import json, os, pathlib, sys
            args = sys.argv[1:]
            mode = os.environ.get("GH_MODE", "existing")
            if args[:2] == ["label", "create"]:
                sys.exit(0)
            if args[:2] == ["issue", "list"]:
                print(json.dumps([] if mode == "create" else [{"number": 5083, "body": "<!-- hark-key: test-key -->"}]))
            elif args[:1] == ["api"]:
                if mode == "api-failure":
                    print("API error", file=sys.stderr); sys.exit(1)
                if mode == "malformed-api":
                    print("{not json"); sys.exit(0)
                for page in json.loads(pathlib.Path(os.environ["PAGES_FILE"]).read_text()):
                    print(page if isinstance(page, str) else json.dumps(page))
            elif args[:2] == ["issue", "comment"]:
                pathlib.Path(os.environ["COMMENT_FILE"]).write_text(pathlib.Path(args[args.index("--body-file") + 1]).read_text())
            elif args[:2] == ["issue", "create"]:
                print("https://github.test/issues/5099")
            else:
                print("unexpected gh args: " + repr(args), file=sys.stderr); sys.exit(2)
        """))
        gh.chmod(0o755)
        jq = self.bin / "jq"
        jq.write_text("#!/bin/sh\necho \"$*\" >> \"$JQ_LOG\"\nexec /usr/bin/jq \"$@\"\n")
        jq.chmod(0o755)
        self.env = os.environ.copy()
        self.env.update({
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "GITHUB_OUTPUT": str(self.output), "REPO": "owner/repo",
            "J_TITLE": "title", "J_KEY": "test-key", "J_PROJECT": "project",
            "J_PRIORITY": "P1", "J_INPUTS": "workflow: smoke\nrun_id: 1",
            "J_DONE": "done", "J_SOURCE": "https://example/run/1",
            "J_WORKFLOW": "workflow", "GH_MODE": "existing",
            "PAGES_FILE": str(self.root / "pages.json"),
            "COMMENT_FILE": str(self.root / "comment.md"),
            "JQ_LOG": str(self.root / "jq.log"),
        })
        self.now = datetime.now(timezone.utc).replace(microsecond=0)

    def tearDown(self):
        self.tmp.cleanup()

    def stamp(self, delta_minutes=0):
        return (self.now - timedelta(minutes=delta_minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def run_workflow(self, pages=None, debounce="true", mode="existing", malformed_jq=None):
        self.env["GH_MODE"] = mode
        if debounce is None:
            self.env.pop("J_FAILURE_DEBOUNCE", None)
        else:
            self.env["J_FAILURE_DEBOUNCE"] = debounce
        (self.root / "pages.json").write_text(json.dumps(pages or []))
        (self.root / "comment.md").unlink(missing_ok=True)
        if malformed_jq:
            jq = self.bin / "jq"
            if malformed_jq == "output":
                jq.write_text("#!/bin/sh\nif [ \"$1\" = \"-er\" ]; then echo not-json; exit 0; fi\nexec /usr/bin/jq \"$@\"\n")
            else:
                jq.write_text("#!/bin/sh\nif [ \"$1\" = \"-er\" ]; then echo parse-error >&2; exit 4; fi\nexec /usr/bin/jq \"$@\"\n")
            jq.chmod(0o755)
        else:
            jq = self.bin / "jq"
            jq.write_text("#!/bin/sh\necho \"$*\" >> \"$JQ_LOG\"\nexec /usr/bin/jq \"$@\"\n")
            jq.chmod(0o755)
        return subprocess.run(["bash", str(self.script)], env=self.env, text=True, capture_output=True, cwd=self.root)

    def marker(self):
        stable = "workflow: smoke"
        # Match the workflow signature using actual NUL bytes.
        payload = b"\0".join(part.encode() for part in ("title", "project", "P1", stable, "done"))
        return hashlib.sha256(payload).hexdigest()

    def test_more_than_one_page_latest_marker_on_last_page_suppresses(self):
        old = [{"body": "ordinary comment", "created_at": self.stamp(60)} for _ in range(101)]
        latest = {"body": f"<!-- hark-debounce:{self.marker()} -->", "created_at": self.stamp(1)}
        result = self.run_workflow([old, [latest]])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(Path(self.env["COMMENT_FILE"]).exists())
        self.assertEqual(self.output.read_text(), "issue_number=5083\naction=suppressed\n")
        self.assertIn("-se", Path(self.env["JQ_LOG"]).read_text())

    def test_no_existing_issue_creates(self):
        result = self.run_workflow(mode="create")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("issue_number=5099", self.output.read_text())
        self.assertIn("action=created", self.output.read_text())
        self.assertFalse(Path(self.env["COMMENT_FILE"]).exists())

    def test_matching_recent_marker_suppresses(self):
        page = [{"body": f"<!-- hark-debounce:{self.marker()} -->", "created_at": self.stamp(1)}]
        result = self.run_workflow([page])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(Path(self.env["COMMENT_FILE"]).exists())

    def test_cooldown_expiration_appends(self):
        page = [[{"body": f"<!-- hark-debounce:{self.marker()} -->", "created_at": self.stamp(121)}]]
        result = self.run_workflow(page)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(Path(self.env["COMMENT_FILE"]).exists())

    def test_changed_semantic_payload_appends(self):
        page = [[{"body": "<!-- hark-debounce:" + "0" * 64 + " -->", "created_at": self.stamp(1)}]]
        result = self.run_workflow(page)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(Path(self.env["COMMENT_FILE"]).exists())

    def test_malformed_marker_api_json_api_failure_bad_timestamp_fail_open(self):
        cases = [
            ( [[{"body": "<!-- hark-debounce:broken -->", "created_at": self.stamp(1)}]], "existing", None),
            ([], "malformed-api", None),
            ([], "api-failure", None),
            ( [[{"body": f"<!-- hark-debounce:{self.marker()} -->", "created_at": "not-a-timestamp"}]], "existing", None),
        ]
        for pages, mode, badjq in cases:
            with self.subTest(mode=mode, pages=pages):
                result = self.run_workflow(pages, mode=mode, malformed_jq=badjq)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(Path(self.env["COMMENT_FILE"]).exists())

    def test_malformed_jq_output_and_nonzero_decision_fail_open_under_set_e(self):
        page = [[{"body": f"<!-- hark-debounce:{self.marker()} -->", "created_at": self.stamp(1)}]]
        for mode in ("output", "exit"):
            with self.subTest(mode=mode):
                result = self.run_workflow(page, malformed_jq=mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(Path(self.env["COMMENT_FILE"]).exists())
                self.assertIn("failing open", result.stdout)

    def test_default_false_and_omitted_dispatch_input_append_normally(self):
        workflow = WORKFLOW.read_text()
        self.assertIn("default: false", workflow)
        page = [[{"body": f"<!-- hark-debounce:{self.marker()} -->", "created_at": self.stamp(1)}]]
        for value in ("false", None):
            with self.subTest(value=value):
                result = self.run_workflow(page, debounce=value)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(Path(self.env["COMMENT_FILE"]).exists())

    def test_actual_extracted_shell_passes_bash_n(self):
        result = subprocess.run(["bash", "-n", str(self.script)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
