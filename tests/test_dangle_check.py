#!/usr/bin/env python3
"""Tests for scripts/ci/dangle_check.py — seeded-fixture qualification.

Fixtures plant one dangling reference of every class plus clean controls;
the checker must return exactly the planted set (precision = recall = 1 on
the fixture universe). Rename fixtures model a workflow rename: old display
name, filename, dispatch type and workflow_run subscription must ALL be
caught, since those are the surfaces that break silently.
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "ci"))
import dangle_check as dc  # noqa: E402


def write(root, relpath, text):
    p = root / relpath
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


class CensusFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write(self.root, "docs/page.md",
              "# Title\n\n[ok](../scripts/tool.py)\n[bad](../scripts/gone.py)\n"
              "[anchor](#title)\n[badanchor](#nope)\n")
        write(self.root, "scripts/tool.py", "print('ok')\n")
        write(self.root, "apps/site/index.html",
              '<a href="missing.html">x</a><a href="ok.html">y</a>'
              '<h1 id="top">t</h1><a href="#top">top</a>\n')
        write(self.root, "apps/site/ok.html", "<p>ok</p>\n")
        write(self.root, "apps/site/data/feed.json",
              json.dumps({"good": "scripts/tool.py",
                          "bad": "scripts/vanished.py",
                          "url": "https://example.com/x.py",
                          "num": 3}))
        write(self.root, ".github/workflows/clean.yml",
              "name: clean flow\non:\n  workflow_dispatch:\njobs:\n"
              "  run:\n    steps:\n      - run: python3 scripts/tool.py\n")
        write(self.root, ".github/workflows/broken.yml",
              "name: broken flow\non:\n  workflow_dispatch:\njobs:\n"
              "  run:\n    steps:\n      - uses: ./actions/nope\n"
              "      - run: python3 scripts/absent.py\n")
        (self.root / "docs/deadlink.md").symlink_to("no-such-target.md")

    def tearDown(self):
        self.tmp.cleanup()

    def test_exact_planted_set(self):
        got = {(f["kind"], f["path"]) for f in
               dc.check_links(self.root) + dc.check_feeds(self.root)
               + dc.check_workflows(self.root) + dc.check_symlinks(self.root)}
        want = {
            ("dangling-link", "docs/page.md"),
            ("dangling-anchor", "docs/page.md"),
            ("dangling-link", "apps/site/index.html"),
            ("dangling-feed-ref", "apps/site/data/feed.json"),
            ("dangling-local-uses", ".github/workflows/broken.yml"),
            ("dangling-run-script", ".github/workflows/broken.yml"),
            ("dangling-symlink", "docs/deadlink.md"),
        }
        self.assertEqual(got, want)


class ScannerTriageRegressions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dynamic_html_parts_preserve_static_targets(self):
        write(self.root, "apps/site/index.html",
              '<a href="${base}/generated.html">templated</a>\n'
              '<a href="\' + route + \'">joined</a>\n'
              '<a href="missing.html">static missing</a>\n'
              '<a href="missing.html?x=${value}">dynamic query</a>\n'
              '<a href="missing.html#${anchor}">dynamic fragment</a>\n'
              '<a href="ok.html#${anchor}">dynamic existing fragment</a>\n'
              '<a href="ok.html?x=${value}#top">dynamic query and static anchor</a>\n'
              '<a href="#${anchor}">dynamic current fragment</a>\n')
        write(self.root, "apps/site/ok.html", '<h1 id="top">ok</h1>\n')
        got = dc.check_links(self.root)
        self.assertEqual([(f["kind"], f["ref"]) for f in got],
                         [("dangling-link", "missing.html"),
                          ("dangling-link", "missing.html?x=${value}"),
                          ("dangling-link", "missing.html#${anchor}")])

    def test_joined_feed_paths_and_globs_are_not_missing_files(self):
        write(self.root, "apps/feed.json",
              json.dumps({"joined": "apps/a.json + apps/b.json (legacy)",
                          "bullet_list": "- docs/ops/guide.md — source notes\n"
                                         "- scripts/tracking/collector.py via collector.yml",
                          "glob": "apps/generated/*.json",
                          "missing": "apps/actually-missing.json"}))
        write(self.root, "apps/a.json", "{}\n")
        write(self.root, "apps/b.json", "{}\n")
        write(self.root, "docs/ops/guide.md", "# Guide\n")
        write(self.root, "scripts/tracking/collector.py", "pass\n")
        got = dc.check_feeds(self.root)
        self.assertEqual([(f["kind"], f["ref"]) for f in got],
                         [("dangling-feed-ref", "apps/actually-missing.json")])

    def test_spaced_feed_filenames_preserve_literals_and_annotations(self):
        write(self.root, "apps/feed.json",
              json.dumps({
                  "existing_spaced": "apps/data/a.json backup.json",
                  "missing_spaced": "apps/data/release notes.json",
                  "annotated_missing": "apps/data/missing annotated.json — generated",
                  "joined_spaced": "apps/data/missing left.json + apps/data/missing right.json",
                  "existing_annotated": "apps/data/guide notes.md — source notes",
                  "parenthetical": "apps/data/guide notes.md (legacy)",
              }))
        write(self.root, "apps/data/a.json backup.json", "{}\n")
        write(self.root, "apps/data/guide notes.md", "# Guide\n")

        refs = sorted(f["ref"] for f in dc.check_feeds(self.root))
        self.assertEqual(refs, [
            "apps/data/missing annotated.json",
            "apps/data/missing left.json",
            "apps/data/missing right.json",
            "apps/data/release notes.json",
        ])

    def test_feed_paths_preserve_plus_and_unicode_filenames(self):
        write(self.root, "apps/feed.json",
              json.dumps({
                  "literal_plus": "apps/a.json+b.json",
                  "joined_missing": "apps/missing-a.json + apps/missing-b.json",
                  "existing_unicode": "apps/café.json",
                  "missing_unicode": "apps/cafè-missing.json",
              }))
        write(self.root, "apps/a.json+b.json", "{}\n")
        write(self.root, "apps/café.json", "{}\n")

        refs = [f["ref"] for f in dc.check_feeds(self.root)]
        self.assertEqual(sorted(refs), sorted([
            "apps/cafè-missing.json",
            "apps/missing-a.json",
            "apps/missing-b.json",
        ]))

    def test_future_path_filters_are_valid_and_nested_script_paths_stay_whole(self):
        write(self.root, ".github/workflows/paths.yml",
              "name: future path filter\non:\n  push:\n    paths:\n"
              "      - 'apps/added-by-the-pr/**'\n")
        write(self.root, "experiments/doe/scripts/backfill_compare.py", "pass\n")
        write(self.root, "scripts/build.sh", "echo ready\n")
        write(self.root, ".github/workflows/nested-scripts.yml",
              "name: nested scripts\non:\n  workflow_dispatch:\njobs:\n"
              "  run:\n    steps:\n"
              "      - run: python experiments/doe/scripts/backfill_compare.py\n"
              "      - run: bash $GITHUB_WORKSPACE/scripts/build.sh\n"
              "      - run: bash ${GITHUB_WORKSPACE}/scripts/build.sh\n"
              "      - run: python experiments/doe/scripts/missing_auditor.py\n")
        got = dc.check_workflows(self.root)
        self.assertEqual([(f["kind"], f["ref"]) for f in got],
                         [("dangling-run-script",
                           "experiments/doe/scripts/missing_auditor.py")])

    def test_run_scripts_resolve_effective_working_directory(self):
        write(self.root, "scripts/root-build.sh", "echo ready\n")
        write(self.root, "apps/sub/scripts/job_default.py", "pass\n")
        write(self.root, "apps/scripts/step_before.py", "pass\n")
        write(self.root, "apps/scripts/step_after.py", "pass\n")
        write(self.root, "apps/scripts/workflow_default.py", "pass\n")
        write(self.root, ".github/workflows/effective-directory.yml",
              "defaults:\n  run:\n    working-directory: apps\n"
              "jobs:\n  build:\n    defaults:\n      run:\n"
              "        working-directory: apps/sub\n    steps:\n"
              "      - name: job default\n"
              "        run: python scripts/job_default.py\n"
              "      - name: step override before run\n"
              "        working-directory: apps\n"
              "        run: python scripts/step_before.py\n"
              "      - name: step override after run\n"
              "        run: python scripts/step_after.py\n"
              "        working-directory: apps\n"
              "      - name: parent path\n"
              "        working-directory: apps\n"
              "        run: bash ../scripts/root-build.sh\n"
              "  inherited:\n    steps:\n"
              "      - run: python scripts/workflow_default.py\n"
              "      - name: missing under workflow default\n"
              "        run: python scripts/missing.py\n")

        got = dc.check_workflows(self.root)
        self.assertEqual([(f["kind"], f["ref"]) for f in got],
                         [("dangling-run-script", "scripts/missing.py")])

    def test_working_directory_comments_and_quoted_hash_paths(self):
        write(self.root, "apps/scripts/build.sh", "echo ready\n")
        write(self.root, "apps/#literal/scripts/build.sh", "echo ready\n")
        write(self.root, ".github/workflows/directory-comments.yml",
              "jobs:\n  comment:\n    steps:\n"
              "      - working-directory: apps # repository root\n"
              "        run: bash scripts/build.sh\n"
              "  quoted:\n    steps:\n"
              "      - working-directory: 'apps/#literal'\n"
              "        run: bash scripts/build.sh\n")

        self.assertEqual(dc.check_workflows(self.root), [])

    def test_indentless_step_sequences_use_effective_working_directory(self):
        write(self.root, "scripts/build.sh", "echo ready\n")
        write(self.root, ".github/workflows/indentless-steps.yml",
              "defaults:\n  run:\n    working-directory: apps\n"
              "jobs:\n  indentless:\n    steps:\n"
              "    - run: bash ../scripts/build.sh\n"
              "    - run: bash ../scripts/missing-indentless.sh\n"
              "  indented:\n    steps:\n"
              "      - run: bash ../scripts/build.sh\n"
              "      - run: bash ../scripts/missing-indented.sh\n")

        self.assertEqual(
            {(f["kind"], f["ref"]) for f in dc.check_workflows(self.root)},
            {("dangling-run-script", "../scripts/missing-indentless.sh"),
             ("dangling-run-script", "../scripts/missing-indented.sh")},
        )

    def test_feed_paths_strip_consecutive_trailing_annotations(self):
        write(self.root, "apps/feed.json",
              json.dumps({
                  "missing": "scripts/missing.py (blob abc) (+ tests)",
                  "existing": "scripts/existing.py (blob abc) (+ tests)",
              }))
        write(self.root, "scripts/existing.py", "pass\n")

        self.assertEqual(
            [f["ref"] for f in dc.check_feeds(self.root)],
            ["scripts/missing.py"],
        )

    def test_script_symlink_loop_writes_report_and_continues(self):
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "scripts/loop.sh").symlink_to("loop.sh")
        write(self.root, ".github/workflows/loop-script.yml",
              "jobs:\n  build:\n    steps:\n"
              "      - run: bash scripts/loop.sh\n"
              "      - run: bash scripts/missing-after-loop.sh\n")
        output = self.root / "dangle-report.json"

        with contextlib.redirect_stdout(io.StringIO()):
            status = dc.main(["--root", str(self.root), "--out", str(output)])

        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(status, 1)
        self.assertEqual(
            {(f["kind"], f["ref"]) for f in report["findings"]
             if f["kind"] == "dangling-run-script"},
            {("dangling-run-script", "scripts/loop.sh"),
             ("dangling-run-script", "scripts/missing-after-loop.sh")},
        )


class RenameFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write(self.root, ".github/workflows/old-flow.yml",
              "name: Old Flow\n"
              "on:\n"
              "  repository_dispatch:\n"
              "    types: [old-flow-run]\n"
              "  workflow_run:\n"
              "    workflows: [\"Old Flow\", \"Other Flow\"]\n"
              "    types: [completed]\n"
              "  push:\n"
              "    paths:\n"
              "      - 'scripts/old_flow.py'\n"
              "concurrency:\n"
              "  group: old-flow-${{ github.ref }}\n"
              "jobs:\n  run:\n    steps:\n      - run: echo ok\n")
        write(self.root, "scripts/caller.py",
              "# dispatches old-flow-run to Old Flow\nprint('x')\n")
        write(self.root, "docs/note.md", "See the Old Flow docs.\n")
        write(self.root, "ops/series.jsonl",
              '{"lane": "old-flow"}\n{"lane": "new-flow"}\n')
        self.old_ids = [{"old": "Old Flow"}, {"old": "old-flow"},
                        {"old": "old_flow"}]

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_trigger_surfaces_caught(self):
        got = {(f["ref"], f["surface"]) for f in
               dc.check_workflows(self.root, self.old_ids)
               if f["kind"] == "residual-old-id"}
        want = {
            ("old-flow", "filename"),
            ("Old Flow", "name"),
            ("old-flow", "repository_dispatch.types"),
            ("Old Flow", "workflow_run.workflows"),
            ("old_flow", "paths"),
            ("old-flow", "concurrency.group"),
        }
        self.assertEqual(got, want)

    def test_pointers_caught(self):
        got = {(f["path"], f["ref"]) for f in
               dc.check_pointers(self.root, self.old_ids, set())}
        self.assertIn(("scripts/caller.py", "old-flow"), got)
        self.assertIn(("docs/note.md", "Old Flow"), got)
        # #3751: .jsonl series files are pointer-scan sources.
        self.assertIn(("ops/series.jsonl", "old-flow"), got)


class BaselineRatchet(unittest.TestCase):
    def test_known_findings_do_not_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "docs/a.md", "[x](gone.md)\n")
            out = root / "r1.json"
            rc = dc.main(["--root", str(root), "--out", str(out)])
            self.assertEqual(rc, 1)
            base = root / "base.json"
            dc.main(["--root", str(root), "--write-baseline", str(base),
                     "--report-only"])
            rc2 = dc.main(["--root", str(root), "--baseline", str(base)])
            self.assertEqual(rc2, 0)


if __name__ == "__main__":
    unittest.main()
