#!/usr/bin/env python3
"""Notation Matrice search + add machinery (Linguist lane).

The Matrice of record is the nomenclature seed
(docs/proposals/active/notation-sets/nomenclature-matrix/seed.json).
This tool is the automated search 🔎 + add surface over it:

  search  — query concepts/labels/mappings by text, id, domain
            or label text; prints hits with their class context.
  screen  — collision screen for a candidate entry (exact id,
            exact label text in-domain, near-duplicate label):
            run BEFORE adding; exit 1 on a hard collision.
  add     — append a candidate concept (+ optional label) to
            the seed after screening; status is forced to
            "candidate" (issuance is a separate act).
  validate— schema sanity over the whole seed (ids unique,
            label->concept refs resolve, required keys).
  sync-lean— reconcile LEAN/Batteries chord dictionaries + the graded
              Lean/Mathlib matrices/vector-stores crosswalk into the seed.

Stdlib only. Exit codes: 0 ok · 1 collision/validation failure ·
2 usage/IO error.
"""
import argparse, json, os, re, sys, tempfile
from pathlib import Path

DEFAULT_LEAN_DICTIONARY = (
    "docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md"
)
DEFAULT_LEAN_MAPPING = (
    "docs/proposals/active/notation-sets/LEAN-NOTATION-MAPPING.md"
)
LEAN_DOMAIN = "shorthand_lean"
BATTERIES_REVISION = "36cc05ca2d0e469bfbeea9437f460e19238e885e"
LEAN_DICTIONARY_SOURCE = {
    "source_id": "siglary-lean-batteries-dictionaries",
    "title": "Siglary LEAN and Lean Batteries shorthand dictionaries",
    "url": DEFAULT_LEAN_DICTIONARY,
    "source_type": "repository_document",
    "authority": "termux-monorepo Linguist/Siglary dictionary",
}
LEAN_MAPPING_SOURCE = {
    "source_id": "lean-notation-mapping",
    "title": "Lean ⇔ Fleet Notation Mapping — Matrices & Vector Stores",
    "url": DEFAULT_LEAN_MAPPING,
    "source_type": "repository_document",
    "authority": "termux-monorepo Linguist lane",
}
MATHLIB_PIN = "cc8b65263ab8ef05dd813bccd999400f0303fdcc"
MATHLIB_PIN_SOURCE = {
    "source_id": "mathlib-pin-cc8b6526",
    "title": "Lean Mathlib pinned dependency for NSE-023",
    "url": "https://github.com/leanprover-community/mathlib4/tree/" + MATHLIB_PIN,
    "source_type": "pinned_repository_dependency",
    "authority": "leanprover-community/mathlib4 @ " + MATHLIB_PIN,
}
BATTERIES_PIN_SOURCE = {
    "source_id": "batteries-fork-pin-36cc05ca",
    "title": "Lean Batteries fork at the NSE-023 pinned revision",
    "url": "https://github.com/timerloggedout-spec/batteries_fork/tree/" + BATTERIES_REVISION,
    "source_type": "pinned_repository_dependency",
    "authority": "timerloggedout-spec/batteries_fork @ " + BATTERIES_REVISION,
}
LEAN_CHORD_CONCEPTS = {
    "bat": "batteries", "thm": "theorem", "lem": "lemma",
    "axm": "axiom", "krn": "kernel", "orc": "oracle",
    "adp": "adapter", "prop": "proposition", "cmpl": "compile",
    "dcd": "decide", "sry": "sorry", "tch": "toolchain",
    "ntc": "notation_declaration", "mcr": "macro",
    "tsx": "tactic_syntax", "bcn": "by_contra",
    "abs": "absurd_tac", "spa": "split_ands",
}

DEFAULT_SEED = "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"
REQUIRED_CONCEPT = {"concept_id", "domain_id", "preferred_label", "definition", "status", "version", "source_ids"}
REQUIRED_LABEL = {"label_id", "concept_id", "text", "label_type", "language", "audience", "register", "status", "source_ids"}


def load_seed(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"error: cannot read seed {path}: {e}", file=sys.stderr); sys.exit(2)


def cmd_search(seed, args):
    q = args.query.lower()
    hits = []
    for c in seed["concepts"]:
        if q in c["concept_id"].lower() or q in c["preferred_label"].lower() or q in c["definition"].lower() or (args.domain and q in c["domain_id"].lower()):
            hits.append(("concept", c["concept_id"], c["domain_id"], c["preferred_label"]))
    for l in seed["labels"]:
        if q in l["text"].lower() or q in l["label_id"].lower():
            hits.append(("label", l["label_id"], l["concept_id"], l["text"]))
    for m in seed["mappings"]:
        if q in m["mapping_id"].lower() or q in m["source_concept_id"].lower() or q in m["target_concept_id"].lower():
            hits.append(("mapping", m["mapping_id"], m["source_concept_id"], "-> " + m["target_concept_id"]))
    for kind, a, b, ctext in hits:
        print(f"{kind}\t{a}\t{b}\t{ctext}")
    print(f"# {len(hits)} hit(s) for {args.query!r}")
    return 0


def screen(seed, concept, label_text=None):
    problems = []
    cid = concept["concept_id"]
    if any(c["concept_id"] == cid for c in seed["concepts"]):
        problems.append(f"concept_id already present: {cid}")
    if label_text:
        for l in seed["labels"]:
            if l["text"] == label_text:
                owner = next((c for c in seed["concepts"] if c["concept_id"] == l["concept_id"]), None)
                if owner and owner["domain_id"] == concept["domain_id"]:
                    problems.append(f"label {label_text!r} already used in-domain by {l['concept_id']}")
    return problems


def cmd_screen(seed, args):
    concept = json.loads(Path(args.entry).read_text(encoding="utf-8"))
    label_text = concept.pop("label_text", None)
    problems = screen(seed, concept, label_text)
    if problems:
        for p in problems: print(f"COLLISION: {p}")
        return 1
    print("screen: clean (no exact in-domain collision; near-duplicates are a human screen)")
    return 0


def cmd_add(seed, args):
    entry = json.loads(Path(args.entry).read_text(encoding="utf-8"))
    concept = entry["concept"]; label = entry.get("label")
    concept["status"] = "candidate"  # adds are always candidates; issuance is separate
    missing = REQUIRED_CONCEPT - set(concept)
    if missing:
        print(f"error: concept missing keys {sorted(missing)}", file=sys.stderr); return 2
    if label:
        missing = REQUIRED_LABEL - set(label)
        if missing:
            print(f"error: label missing keys {sorted(missing)}", file=sys.stderr); return 2
        label["status"] = "candidate"
    problems = screen(seed, concept, label["text"] if label else None)
    if problems:
        for p in problems: print(f"COLLISION: {p}", file=sys.stderr)
        return 1
    seed["concepts"].append(concept)
    if label: seed["labels"].append(label)
    Path(args.seed).write_text(json.dumps(seed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"added candidate {concept['concept_id']}" + (f" + label {label['text']!r}" if label else ""))
    return 0


def cmd_validate(seed, args):
    problems = []
    cids = [c["concept_id"] for c in seed["concepts"]]
    if len(cids) != len(set(cids)): problems.append("duplicate concept_id(s)")
    for c in seed["concepts"]:
        missing = REQUIRED_CONCEPT - set(c)
        if missing: problems.append(f"{c.get('concept_id')}: missing {sorted(missing)}")
    known = set(cids)
    for l in seed["labels"]:
        if l["concept_id"] not in known: problems.append(f"label {l['label_id']} -> unknown concept {l['concept_id']}")
    for p in problems: print("INVALID:", p)
    print(f"# validate: {len(seed['concepts'])} concepts · {len(seed['labels'])} labels · {len(seed['mappings'])} mappings · {len(problems)} problem(s)")
    return 1 if problems else 0



def parse_lean_dictionary(path):
    """Parse the two source-owned LEAN/Batteries chord tables with line provenance."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    in_domain = False
    dictionary_class = "lean-vocabulary"
    rows = []
    seen_chords = set()
    seen_concepts = set()
    for line_no, line in enumerate(lines, 1):
        if "### LEAN Batteries — formal domain (\x60shorthand_lean\x60)" in line:
            in_domain = True
            continue
        if in_domain and line.startswith("## "):
            break
        if not in_domain:
            continue
        if line.startswith("**Mined compression devices"):
            dictionary_class = "batteries-compression-device"
        match = re.match(r"^\|\s*\x60([^ \x60|]+)\x60\s*\|\s*(.*?)\s*\|\s*$", line)
        if not match:
            continue
        chord, term = match.group(1).strip(), match.group(2).strip()
        if chord == "Chord":
            continue
        if chord in seen_chords:
            raise ValueError(f"duplicate LEAN dictionary chord {chord!r} at line {line_no}")
        suffix = LEAN_CHORD_CONCEPTS.get(chord)
        if suffix is None:
            raise ValueError(f"unregistered LEAN dictionary chord {chord!r} at line {line_no}")
        concept_id = f"{LEAN_DOMAIN}.{suffix}"
        if concept_id in seen_concepts:
            raise ValueError(f"duplicate LEAN dictionary concept {concept_id!r}")
        seen_chords.add(chord)
        seen_concepts.add(concept_id)
        source_ids = [LEAN_DICTIONARY_SOURCE["source_id"]]
        if dictionary_class == "batteries-compression-device" or chord == "bat":
            source_ids.append(BATTERIES_PIN_SOURCE["source_id"])
        rows.append({
            "chord": chord,
            "term": term,
            "concept_id": concept_id,
            "dictionary_class": dictionary_class,
            "source_path": str(path).replace("\\", "/"),
            "source_line": line_no,
            "dependency_revision": (
                BATTERIES_REVISION
                if dictionary_class == "batteries-compression-device" or chord == "bat"
                else None
            ),
            "source_ids": source_ids,
        })
    if not rows:
        raise ValueError(f"LEAN dictionary section is empty or missing: {path}")
    classes = {row["dictionary_class"] for row in rows}
    if classes != {"lean-vocabulary", "batteries-compression-device"}:
        raise ValueError("expected both LEAN vocabulary and Batteries compression-device tables")
    return rows


def _append_unique(values, additions):
    result = list(values or [])
    for value in additions:
        if value not in result:
            result.append(value)
    return result


def sync_lean_dictionary(seed, dictionary_path):
    """Idempotently reconcile the source dictionaries into the Matrice seed."""
    rows = parse_lean_dictionary(dictionary_path)
    sources = {item["source_id"]: item for item in seed["sources"]}
    for source in (LEAN_DICTIONARY_SOURCE, BATTERIES_PIN_SOURCE):
        prior = sources.get(source["source_id"])
        if prior and prior != source:
            raise ValueError(f"source registry conflict: {source['source_id']}")
        if not prior:
            seed["sources"].append(dict(source))
            sources[source["source_id"]] = source

    concepts = {item["concept_id"]: item for item in seed["concepts"]}
    labels = {
        item["concept_id"]: item for item in seed["labels"]
        if item.get("label_type") == "symbolic_notation"
        and item.get("concept_id", "").startswith(LEAN_DOMAIN + ".")
    }
    domain_labels = {
        item["text"]: item["concept_id"] for item in seed["labels"]
        if item.get("concept_id", "").startswith(LEAN_DOMAIN + ".")
    }

    for row in rows:
        concept_id = row["concept_id"]
        concept = concepts.get(concept_id)
        if concept is None:
            preferred = concept_id.rsplit(".", 1)[-1].replace("_", " ")
            concept = {
                "concept_id": concept_id,
                "domain_id": LEAN_DOMAIN,
                "preferred_label": preferred,
                "definition": (
                    "Source-dictionary entry in the LEAN/Batteries formal domain; "
                    "detailed semantics pending domain review."
                ),
                "status": "candidate",
                "version": 1,
                "source_ids": [],
            }
            seed["concepts"].append(concept)
            concepts[concept_id] = concept
        if concept.get("domain_id") != LEAN_DOMAIN:
            raise ValueError(f"domain collision for {concept_id}")
        concept["source_ids"] = _append_unique(concept.get("source_ids"), row["source_ids"])
        concept["dictionary_source_path"] = row["source_path"]
        concept["dictionary_source_line"] = row["source_line"]
        concept["dictionary_class"] = row["dictionary_class"]
        concept["dictionary_term"] = row["term"]
        if row["dependency_revision"]:
            concept["dependency_revision"] = row["dependency_revision"]
        else:
            concept.pop("dependency_revision", None)

        label = labels.get(concept_id)
        if label is None:
            label_id = "lbl-sh-" + concept_id.replace(".", "-")
            label = {
                "label_id": label_id,
                "concept_id": concept_id,
                "text": row["chord"],
                "label_type": "symbolic_notation",
                "language": "en",
                "audience": "expert",
                "register": "formal",
                "status": "candidate",
                "source_ids": [],
            }
            seed["labels"].append(label)
            labels[concept_id] = label
        prior_owner = domain_labels.get(row["chord"])
        if prior_owner and prior_owner != concept_id:
            raise ValueError(
                f"symbolic chord collision {row['chord']!r}: {prior_owner} vs {concept_id}"
            )
        label["text"] = row["chord"]
        label["source_ids"] = _append_unique(label.get("source_ids"), row["source_ids"])
        label["dictionary_source_path"] = row["source_path"]
        label["dictionary_source_line"] = row["source_line"]
        label["dictionary_class"] = row["dictionary_class"]
        label["dictionary_term"] = row["term"]
        if row["dependency_revision"]:
            label["dependency_revision"] = row["dependency_revision"]
        else:
            label.pop("dependency_revision", None)
        domain_labels[row["chord"]] = concept_id
    return rows



def _clean_markdown_cell(value):
    return value.replace("`", "").replace("**", "").strip()


def _mapping_slug(value):
    value = _clean_markdown_cell(value).lower()
    return re.sub(r"[^a-z0-9]+", "_", value).strip("_")[:96]


def parse_lean_notation_mapping(path):
    """Parse the two graded Lean/Mathlib crosswalk tables, retaining raw rows."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    section = None
    rows = []
    seen = set()
    for line_no, line in enumerate(lines, 1):
        if line.startswith("## Class 1 — MATRICES"):
            section = "matrices"
            continue
        if line.startswith("## Class 2 — VECTOR STORES"):
            section = "vector_stores"
            continue
        if line.startswith("## "):
            section = None
            continue
        if section is None or not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 4 or cells[0].lower() in (
            "fleet term/symbol", "store/fleet term"
        ) or all(set(cell) <= {"-", ":"} for cell in cells):
            continue
        fleet_term, notation, grade, kernel_loss = cells
        fleet_label = _clean_markdown_cell(fleet_term)
        notation_label = _clean_markdown_cell(notation)
        suffix = _mapping_slug(fleet_label)
        if not suffix:
            raise ValueError(f"empty Lean mapping term at line {line_no}")
        concept_id = f"lean_notation_mapping.{section}.{suffix}"
        if concept_id in seen:
            raise ValueError(f"duplicate Lean notation mapping key {concept_id}")
        seen.add(concept_id)
        grade_lower = grade.lower()
        if grade_lower.startswith("exact"):
            grade_class = "exact"
        elif "≈" in grade:
            grade_class = "approximate"
        else:
            grade_class = "ungraded"
        source_ids = [LEAN_MAPPING_SOURCE["source_id"]]
        if section == "matrices" and suffix in (
            "cell_access_m_i_j", "vector_literal"
        ):
            source_ids.append(BATTERIES_PIN_SOURCE["source_id"])
        elif section == "matrices" and suffix not in (
            "notation_label_registry_seed_json", "proof_gated_else"
        ):
            source_ids.append(MATHLIB_PIN_SOURCE["source_id"])
        elif section == "vector_stores" and any(
            marker in notation_label
            for marker in ("Matrix", "Fin n", "EuclideanSpace",
                            "InnerProductSpace", "Finset")
        ):
            source_ids.append(MATHLIB_PIN_SOURCE["source_id"])
        rows.append({
            "concept_id": concept_id,
            "domain_id": "lean_notation_mapping",
            "mapping_class": section,
            "fleet_term": fleet_label,
            "lean_notation": notation_label,
            "grade": grade,
            "equivalence_grade": grade_class,
            "kernel_loss": _clean_markdown_cell(kernel_loss),
            "dictionary_class": "lean-mathlib-crosswalk",
            "dictionary_source_path": str(path).replace("\\", "/"),
            "dictionary_source_line": line_no,
            "dictionary_row": line.strip(),
            "source_ids": source_ids,
            "dependency_revision": (
                BATTERIES_REVISION
                if BATTERIES_PIN_SOURCE["source_id"] in source_ids
                else MATHLIB_PIN if MATHLIB_PIN_SOURCE["source_id"] in source_ids
                else None
            ),
        })
    if len(rows) != 22:
        raise ValueError(
            f"expected 22 Lean/Mathlib crosswalk rows across both classes; found {len(rows)}"
        )
    classes = {row["mapping_class"] for row in rows}
    if classes != {"matrices", "vector_stores"}:
        raise ValueError("expected both MATRICES and VECTOR STORES crosswalk classes")
    return rows


def sync_lean_notation_mapping(seed, mapping_path):
    """Import graded Lean/Mathlib matrix + vector-store crosswalk records."""
    rows = parse_lean_notation_mapping(mapping_path)
    sources = {item["source_id"]: item for item in seed["sources"]}
    required_sources = (LEAN_MAPPING_SOURCE, MATHLIB_PIN_SOURCE)
    for source in required_sources:
        prior = sources.get(source["source_id"])
        if prior and prior != source:
            raise ValueError(f"source registry conflict: {source['source_id']}")
        if not prior:
            seed["sources"].append(dict(source))
            sources[source["source_id"]] = source
    concepts = {item["concept_id"]: item for item in seed["concepts"]}
    labels = {item["concept_id"]: item for item in seed["labels"]
              if item.get("concept_id", "").startswith("lean_notation_mapping.")}

    for row in rows:
        concept = concepts.get(row["concept_id"])
        if concept is None:
            concept = {
                "concept_id": row["concept_id"],
                "domain_id": row["domain_id"],
                "preferred_label": row["fleet_term"],
                "definition": (
                    f"Fleet-to-Lean crosswalk: {row['fleet_term']} maps to "
                    f"{row['lean_notation']} (grade {row['grade']}); "
                    f"kernel/loss: {row['kernel_loss']}"
                ),
                "status": "candidate",
                "version": 1,
                "source_ids": [],
            }
            seed["concepts"].append(concept)
            concepts[row["concept_id"]] = concept
        if concept.get("domain_id") != row["domain_id"]:
            raise ValueError(f"domain collision for {row['concept_id']}")
        concept["preferred_label"] = row["fleet_term"]
        concept["source_ids"] = _append_unique(
            concept.get("source_ids"), row["source_ids"]
        )
        for key in (
            "mapping_class", "lean_notation", "grade",
            "equivalence_grade", "kernel_loss", "dictionary_class",
            "dictionary_source_path", "dictionary_source_line",
            "dictionary_row",
        ):
            concept[key] = row[key]
        if row["dependency_revision"]:
            concept["dependency_revision"] = row["dependency_revision"]
        else:
            concept.pop("dependency_revision", None)

        if row["lean_notation"].startswith("—"):
            continue
        label = labels.get(row["concept_id"])
        if label is None:
            label = {
                "label_id": "lbl-lean-map-" + row["concept_id"].split(".", 1)[1].replace(".", "-"),
                "concept_id": row["concept_id"],
                "text": row["lean_notation"],
                "label_type": "related_term",
                "language": "en",
                "audience": "expert",
                "register": "formal",
                "status": "candidate",
                "source_ids": [],
            }
            seed["labels"].append(label)
            labels[row["concept_id"]] = label
        label["text"] = row["lean_notation"]
        label["source_ids"] = _append_unique(
            label.get("source_ids"), row["source_ids"]
        )
        for key in (
            "mapping_class", "grade", "equivalence_grade", "kernel_loss",
            "dictionary_class", "dictionary_source_path",
            "dictionary_source_line", "dictionary_row",
        ):
            label[key] = row[key]
        if row["dependency_revision"]:
            label["dependency_revision"] = row["dependency_revision"]
        else:
            label.pop("dependency_revision", None)
    return rows



def cmd_sync_lean(seed, args):
    before = json.dumps(seed, ensure_ascii=False, sort_keys=True)
    try:
        chord_rows = sync_lean_dictionary(seed, args.dictionary)
        mapping_rows = sync_lean_notation_mapping(seed, args.notation_mapping)
    except (OSError, ValueError) as exc:
        print(f"error: LEAN dictionary sync failed: {exc}", file=sys.stderr)
        return 2
    after = json.dumps(seed, ensure_ascii=False, sort_keys=True)
    if args.check:
        if before != after:
            print("drift: run matrice_search.py sync-lean to reconcile the Matrice")
            return 1
        print(f"OK: {len(chord_rows)} LEAN/Batteries chords + {len(mapping_rows)} graded Lean/Mathlib crosswalk rows synchronized (check-only)")
        return 0
    target = Path(args.seed)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=target.parent,
        prefix=target.name + ".", suffix=".tmp", delete=False
    )
    try:
        with handle:
            json.dump(seed, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(handle.name, target)
    except Exception:
        try:
            os.unlink(handle.name)
        except OSError:
            pass
        raise
    counts = {}
    for row in chord_rows:
        counts[row["dictionary_class"]] = counts.get(row["dictionary_class"], 0) + 1
    print(
        f"synced {len(chord_rows)} LEAN/Batteries chord rows + "
        f"{len(mapping_rows)} graded Lean/Mathlib crosswalk rows "
        f"({counts.get('lean-vocabulary', 0)} LEAN · "
        f"{counts.get('batteries-compression-device', 0)} Batteries); "
        f"{len(seed['concepts'])} concepts · {len(seed['labels'])} labels"
    )
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", default=DEFAULT_SEED)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--domain", action="store_true")
    sc = sub.add_parser("screen"); sc.add_argument("entry")
    a = sub.add_parser("add"); a.add_argument("entry")
    sub.add_parser("validate")
    sy = sub.add_parser("sync-lean")
    sy.add_argument("--dictionary", default=DEFAULT_LEAN_DICTIONARY)
    sy.add_argument("--notation-mapping", default=DEFAULT_LEAN_MAPPING)
    sy.add_argument("--check", action="store_true")
    args = ap.parse_args()
    seed = load_seed(args.seed)
    return {
        "search": cmd_search, "screen": cmd_screen, "add": cmd_add,
        "validate": cmd_validate, "sync-lean": cmd_sync_lean,
    }[args.cmd](seed, args)


if __name__ == "__main__":
    sys.exit(main())
