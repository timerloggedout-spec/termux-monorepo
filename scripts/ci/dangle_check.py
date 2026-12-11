#!/usr/bin/env python3
"""dangle_check.py — repo-side adaptive variant of archwiz/dangle_detector.py.

Original (archwiz/dangle_detector.py @2ca24a24): device-home universe only
(run_history/master_tasks/llm_map files under $HOME), SyntaxError at L64/65
(does not compile), interactive input() auto-prune that MUTATES
task_files_index.json. This variant keeps the concept — dangling-reference
detection — and rebuilds it for the repo universe:

  * input  = a checked-out git tree (CI checkout or local clone), never
             device state;
  * checks = workflow trigger surfaces, internal links/anchors, committed
             JSON feed path references, symlink resolution, and (rename
             mode) residual references to a given old-identifier set;
  * output = machine-readable JSON report + exit code;
  * strictly read-only and non-interactive: no prune, no mutation class.

Stdlib only, per the repo-gate pattern (scripts/ci/repo_gate.py): the YAML
handling is a targeted indentation extractor for the trigger-surface keys,
not a full YAML parser.

Modes:
  census (default)  all reference checks; findings compared against an
                    optional --baseline file (ratchet: gate on NEW only).
  rename            --old-ids FILE.json [{old, new?, kind?}, ...]: report
                    every residual reference to each old identifier across
                    workflow surfaces + scripts/docs/apps pointers.

Exit codes: 0 = no (new) findings, 1 = (new) findings, 2 = usage/io error.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

# .jsonl ∈ scan sources since the #3751 amendment: series/record files
# (commit-replay.jsonl class) carried residuals the pointer scan missed.
TEXT_EXTS = {".py", ".sh", ".md", ".yml", ".yaml", ".json", ".jsonl",
             ".html", ".js", ".ts", ".txt", ".toml", ".cfg", ".ini"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
# Pointer roots for rename mode: every root where a residual old identifier
# was observed in the Bundle A qualification run (2026-11-01, vs Docs sweep
# of record) — the original four plus the log/evidence/skill/test roots the
# run proved residual-bearing. The differ classifies hits; coverage first.
POINTER_ROOTS = ("scripts/", "docs/", "apps/", ".github/", ".agents/",
                 "tests/", "ops/", "archwiz/", "workspace/",
                 ".deepseek-logs/")
FEED_PREFIXES = ("apps/", "docs/", "scripts/", "ops/", ".github/",
                 "workspace/", "tests/")
MAX_FILE_BYTES = 2_000_000


def finding(kind, path, line, ref, surface=""):
    return {"kind": kind, "path": path, "line": line, "ref": ref,
            "surface": surface}


def iter_files(root, sub=""):
    base = root / sub if sub else root
    if not base.exists():
        return
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            yield Path(dirpath) / name


def rel(root, p):
    return str(p.relative_to(root))


def read_text(p):
    try:
        if p.stat().st_size > MAX_FILE_BYTES:
            return None
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


# ---------------------------------------------------------------- workflows
def workflow_surfaces(text):
    """Targeted extractor: yields (surface, value, lineno) for the trigger
    surfaces a rename can silently break. Indentation-tracked, stdlib only.
    Surfaces: name, repository_dispatch types, workflow_run workflows,
    paths entries, local uses, concurrency groups."""
    out = []
    lines = text.splitlines()
    # context stack: list of (indent, key) for mapping keys on the path
    stack = []
    list_ctx = None  # (key_indent, key) when inside a block sequence
    for i, raw in enumerate(lines, 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        # pop stack to current indent
        while stack and stack[-1][0] >= indent and not stripped.startswith("- "):
            stack.pop()
        if list_ctx and indent <= list_ctx[0] and not stripped.startswith("- "):
            list_ctx = None
        m = re.match(r"^-\s+(.*)$", stripped)
        if m and list_ctx:
            val = m.group(1).strip().strip("'\"")
            key, ctx = list_ctx[1], list_ctx[2]
            if key == "types":
                out.append((f"{ctx}.types" if ctx else "types", val, i))
            elif key == "workflows":
                out.append(("workflow_run.workflows", val, i))
            elif key == "paths":
                out.append(("paths", val, i))
            continue
        if m and re.match(r"^[A-Za-z_][\w-]*:", m.group(1)):
            # sequence item that opens a mapping, e.g. "- uses: ./x" or
            # "- run: ..." under steps: — re-parse as a key at deeper indent
            stripped = m.group(1)
            indent += 2
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", stripped)
        if m:
            key, val = m.group(1), m.group(2).strip()
            keys = [k for _, k in stack]
            ctx = next((k for k in reversed(keys)
                        if k in ("repository_dispatch", "workflow_run")), "")
            if key == "name" and not stack:
                out.append(("name", val.strip("'\""), i))
            if key in ("types", "workflows", "paths") and not val:
                list_ctx = (indent, key, ctx)
            elif key in ("types", "workflows") and val.startswith("["):
                for v in val.strip("[]").split(","):
                    v = v.strip().strip("'\"")
                    if v:
                        surf = (f"{ctx}.types" if key == "types"
                                else "workflow_run.workflows")
                        out.append((surf, v, i))
            if key == "uses" and val.startswith("./"):
                out.append(("uses.local", val, i))
            if key == "group" and "concurrency" in keys:
                out.append(("concurrency.group", val, i))
            if key == "run":
                for sm in re.finditer(
                        r"(?<![$\w./-])(?:[\w.-]+/)*scripts/[\w./-]+",
                        val):
                    out.append(("run.script", sm.group(0), i))
            stack.append((indent, key))
    return out


def _strip_yaml_comment(value):
    """Remove an inline YAML comment while preserving quoted hash characters."""
    quote = None
    index = 0
    while index < len(value):
        char = value[index]
        if quote == "'":
            if char == "'" and index + 1 < len(value) and value[index + 1] == "'":
                index += 2
                continue
            if char == "'":
                quote = None
        elif quote == '"':
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quote = None
        elif char in ("'", '"'):
            quote = char
        elif char == "#" and (index == 0 or value[index - 1].isspace()):
            return value[:index]
        index += 1
    return value


def workflow_run_directories(text):
    """Map run-command line numbers to their effective static working directory.

    The supported subset covers workflow defaults, job defaults, and step
    overrides. A dynamic directory is represented by False so callers can
    skip a path check that cannot be resolved statically.
    """
    stack = []
    workflow_default = "."
    job_defaults = {}
    step_directories = {}
    run_steps = {}
    steps_indent = None
    steps_job = None
    step_item_indent = None
    current_step = None
    step_number = 0

    def static_directory(value):
        value = _strip_yaml_comment(value).strip().strip("'\"")
        return False if not value or "$" in value else value

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        sequence_item = stripped.startswith("- ")
        if steps_indent is not None and not sequence_item and indent <= steps_indent:
            steps_indent = None
            steps_job = None
            step_item_indent = None
            current_step = None
        while stack and stack[-1][0] >= indent:
            if (sequence_item and steps_indent is not None
                    and indent == steps_indent
                    and stack[-1] == (steps_indent, "steps")):
                break
            stack.pop()
        parent = [key for _, key in stack]

        item = re.match(r"^-\s+(.*)$", stripped)
        key_line = item.group(1).strip() if item else stripped
        key_indent = indent + 2 if item else indent
        match = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", key_line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()

        if steps_indent is not None and sequence_item and indent >= steps_indent:
            if step_item_indent is None:
                step_item_indent = indent
            if indent == step_item_indent:
                step_number += 1
                current_step = (steps_job, step_number)

        if key == "working-directory":
            directory = static_directory(value)
            if parent == ["defaults", "run"]:
                workflow_default = directory
            elif (len(parent) >= 4 and parent[0] == "jobs"
                  and parent[2:] == ["defaults", "run"]):
                job_defaults[parent[1]] = directory
            elif (len(parent) >= 3 and parent[0] == "jobs"
                  and parent[2] == "steps" and current_step
                  and current_step[0] == parent[1]):
                step_directories[current_step] = directory

        if key == "steps" and len(parent) >= 2 and parent[0] == "jobs":
            steps_indent = key_indent
            steps_job = parent[1]
            step_item_indent = None
            current_step = None
        elif (key == "run" and len(parent) >= 3 and parent[0] == "jobs"
              and parent[2] == "steps" and current_step
              and current_step[0] == parent[1]):
            run_steps[lineno] = current_step

        stack.append((key_indent, key))

    directories = {}
    for lineno, (job, step) in run_steps.items():
        if (job, step) in step_directories:
            directory = step_directories[(job, step)]
        elif job in job_defaults:
            directory = job_defaults[job]
        else:
            directory = workflow_default
        directories[lineno] = directory
    return directories


def check_workflows(root, old_ids=None):
    findings = []
    wf_dir = root / ".github" / "workflows"
    # Incoming PRs can supply valid targets for GitHub path filters.
    # Keep path values in workflow_surfaces for rename-mode residual checks.
    for p in iter_files(root, ".github/workflows"):
        if p.suffix not in (".yml", ".yaml"):
            continue
        rp = rel(root, p)
        text = read_text(p)
        if text is None:
            continue
        surfaces = workflow_surfaces(text)
        run_directories = workflow_run_directories(text)
        for surface, val, line in surfaces:
            if surface == "uses.local":
                target = val.split("@")[0].strip()
                if target.startswith("./") and not (root / target[2:]).exists():
                    findings.append(finding("dangling-local-uses", rp, line,
                                            target, surface))
            if surface == "run.script":
                run_directory = run_directories.get(line, ".")
                if run_directory is False:
                    continue
                try:
                    run_root = (root / run_directory).resolve()
                    target = (run_root / val).resolve()
                    target.relative_to(root.resolve())
                    target_exists = target.exists()
                except ValueError:
                    continue
                except (OSError, RuntimeError):
                    findings.append(finding("dangling-run-script", rp, line,
                                            val, surface))
                    continue
                if not target_exists:
                    findings.append(finding("dangling-run-script", rp, line,
                                            val, surface))
        if old_ids:
            for entry in old_ids:
                old = entry["old"]
                if old in p.name:
                    findings.append(finding("residual-old-id", rp, 0, old,
                                            "filename"))
                for surface, val, line in surfaces:
                    if old in val:
                        findings.append(finding("residual-old-id", rp, line,
                                                old, surface))
    return findings


# -------------------------------------------------------------------- links
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_REF = re.compile(r"(?:href|src)\s*=\s*\"([^\"]+)\"")
HTML_ID = re.compile(r"id\s*=\s*\"([^\"]+)\"")
HTML_DYNAMIC_REF = re.compile(r"\$\{|[\"']\s*\+\s*(?:[A-Za-z_$]|\()")


def is_dynamic_ref(refv):
    """Return true when an HTML attribute holds a JavaScript expression fragment."""
    return bool(HTML_DYNAMIC_REF.search(refv))


def slugify(heading):
    s = heading.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"\s+", "-", s)


def check_links(root):
    findings = []
    ids_cache = {}

    def html_ids(p):
        if p not in ids_cache:
            text = read_text(p) or ""
            ids_cache[p] = set(HTML_ID.findall(text))
        return ids_cache[p]

    def md_slugs(p):
        if p not in ids_cache:
            text = read_text(p) or ""
            slugs = set()
            for line in text.splitlines():
                m = re.match(r"^#{1,6}\s+(.*)$", line)
                if m:
                    slugs.add(slugify(m.group(1)))
            ids_cache[p] = slugs
        return ids_cache[p]

    for p in iter_files(root):
        if p.suffix not in (".md", ".html"):
            continue
        rp = rel(root, p)
        text = read_text(p)
        if text is None:
            continue
        refs = []
        if p.suffix == ".md":
            refs = [(m.group(1), text[:m.start()].count("\n") + 1)
                    for m in MD_LINK.finditer(text)]
        else:
            refs = [(m.group(1), text[:m.start()].count("\n") + 1)
                    for m in HTML_REF.finditer(text)]
        for refv, line in refs:
            if re.match(r"^(https?:|mailto:|tel:|data:)", refv):
                continue
            if refv.startswith("#"):
                anchor = refv[1:]
                if anchor == "" or is_dynamic_ref(anchor):
                    continue
                anchors = (html_ids(p) if p.suffix == ".html"
                           else md_slugs(p))
                if anchor not in anchors:
                    findings.append(finding("dangling-anchor", rp, line,
                                            refv, "link"))
                continue
            path_query, _, anchor = refv.partition("#")
            target = path_query.split("?", 1)[0]
            if target == "" or is_dynamic_ref(target):
                continue
            tp = (p.parent / target).resolve()
            try:
                tp.relative_to(root.resolve())
            except ValueError:
                continue  # outside tree: not this checker's universe
            if not tp.exists():
                findings.append(finding("dangling-link", rp, line, refv,
                                        "link"))
            elif anchor and not is_dynamic_ref(anchor):
                anchors = None
                if tp.suffix == ".html":
                    anchors = html_ids(tp)
                elif tp.suffix == ".md":
                    anchors = md_slugs(tp)
                if anchors is not None and anchor not in anchors:
                    findings.append(finding("dangling-anchor", rp, line,
                                            refv, "link"))
    return findings


# -------------------------------------------------------------------- feeds
def feed_refs(obj, out):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            feed_refs(v, out)
    elif isinstance(obj, list):
        for v in obj:
            feed_refs(v, out)


def _feed_path_candidate(part):
    value = part.strip().lstrip("- ").strip("'\"` ")
    value = re.split(r"[?#]", value, maxsplit=1)[0].strip()
    if not value or any(ch in value for ch in "*?["):
        return None
    if not re.fullmatch(r"[\w.+ -]+(?:/[\w.+ -]+)+/?", value):
        return None
    if not value.startswith(FEED_PREFIXES):
        return None
    if not re.search(r"\.[\w]{1,6}$", value):
        return None
    return value


def check_feeds(root):
    findings = []
    for p in iter_files(root):
        if p.suffix != ".json":
            continue
        rp = rel(root, p)
        if not (rp.startswith("apps/") or rp.startswith("ops/")
                or rp.startswith("docs/ops/generated/")):
            continue
        text = read_text(p)
        if text is None:
            continue
        try:
            data = json.loads(text)
        except (ValueError, UnicodeDecodeError):
            continue
        strings = []
        feed_refs(data, strings)
        seen = set()
        for s in strings:
            for part in re.split(r"\s+\+\s+|\n\s*-\s*", s):
                # Check the complete literal target first so spaces inside a
                # filename stay intact; strip only recognized annotations.
                cand = _feed_path_candidate(part)
                if cand and (root / cand).exists():
                    continue
                annotated = part.strip()
                while True:
                    stripped = re.sub(
                        r"\s+(?:—|–|via)\s+.*$|\s+\([^)]*\)\s*$",
                        "", annotated, flags=re.IGNORECASE)
                    if stripped == annotated:
                        break
                    annotated = stripped.strip()
                cand = _feed_path_candidate(annotated)
                if not cand:
                    continue  # prose or a glob, not a literal file reference
                if cand in seen:
                    continue
                seen.add(cand)
                if (cand.startswith(FEED_PREFIXES) and "/" in cand
                        and re.search(r"\.[\w]{1,6}$", cand)
                        and not (root / cand).exists()):
                    findings.append(finding("dangling-feed-ref", rp, 0, cand,
                                            "feed"))
    return findings


# ----------------------------------------------------------------- symlinks
def check_symlinks(root):
    findings = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames + dirnames:
            p = Path(dirpath) / name
            if p.is_symlink() and not p.exists():
                findings.append(finding("dangling-symlink", rel(root, p), 0,
                                        os.readlink(p), "symlink"))
    return findings


# ------------------------------------------------------------------ rename
def check_pointers(root, old_ids, self_exclude):
    findings = []
    for sub in POINTER_ROOTS:
        for p in iter_files(root, sub.rstrip("/")):
            rp = rel(root, p)
            if rp in self_exclude or p.suffix not in TEXT_EXTS:
                continue
            text = read_text(p)
            if text is None:
                continue
            for i, line in enumerate(text.splitlines(), 1):
                for entry in old_ids:
                    old = entry["old"]
                    if old in line:
                        findings.append(finding("residual-old-id", rp, i,
                                                old, "pointer"))
                    elif old.lower() in line.lower():
                        findings.append(finding("residual-old-id-case", rp, i,
                                                old, "pointer"))
    return findings


# --------------------------------------------------------------------- main
def key(f):
    return (f["kind"], f["path"], f["ref"], f["surface"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".", help="tree root (default: cwd)")
    ap.add_argument("--mode", choices=("census", "rename"), default="census")
    ap.add_argument("--old-ids", help="JSON file: [{old, new?, kind?}]")
    ap.add_argument("--baseline", help="JSON report whose findings are known")
    ap.add_argument("--scope", action="append", default=[],
                    help="restrict findings to this path prefix (repeatable)")
    ap.add_argument("--write-baseline", help="write findings as baseline JSON")
    ap.add_argument("--out", help="write JSON report here")
    ap.add_argument("--report-only", action="store_true",
                    help="exit 0 regardless of findings")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root not a directory: {root}", file=sys.stderr)
        return 2

    old_ids = None
    self_exclude = set()
    if args.mode == "rename":
        if not args.old_ids:
            print("error: rename mode requires --old-ids", file=sys.stderr)
            return 2
        try:
            old_ids = json.loads(Path(args.old_ids).read_text())
        except (OSError, ValueError) as e:
            print(f"error: cannot read old-ids: {e}", file=sys.stderr)
            return 2
        self_exclude.add(rel(root, Path(args.old_ids).resolve())
                         if Path(args.old_ids).resolve().is_relative_to(root)
                         else "")

    findings = []
    findings += check_workflows(root, old_ids)
    findings += check_symlinks(root)
    if args.mode == "rename":
        findings += check_pointers(root, old_ids, self_exclude)
    else:
        findings += check_links(root)
        findings += check_feeds(root)
    if args.scope:
        findings = [f for f in findings
                    if any(f["path"].startswith(s) for s in args.scope)]
    findings.sort(key=lambda f: (f["kind"], f["path"], f["line"], f["ref"]))

    known = set()
    if args.baseline:
        try:
            base = json.loads(Path(args.baseline).read_text())
            known = {tuple(x) for x in
                     (key(f) for f in base.get("findings", []))}
        except (OSError, ValueError) as e:
            print(f"error: cannot read baseline: {e}", file=sys.stderr)
            return 2
    new = [f for f in findings if key(f) not in known]

    report = {
        "tool": "dangle_check",
        "mode": args.mode,
        "root": str(root),
        "findings": findings,
        "counts": {
            "total": len(findings),
            "new": len(new),
            "known": len(findings) - len(new),
            "by_kind": {},
        },
    }
    for f in findings:
        by = report["counts"]["by_kind"]
        by[f["kind"]] = by.get(f["kind"], 0) + 1

    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(payload + "\n")
    if args.write_baseline:
        base = dict(report)
        base["root"] = "."
        base["scope"] = args.scope
        Path(args.write_baseline).write_text(
            json.dumps(base, indent=2, ensure_ascii=False) + "\n")
    print(payload)
    if args.report_only:
        return 0
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
