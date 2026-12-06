#!/usr/bin/env python3
"""Notation Matrice search + add + local controlled-vocabulary import machinery."""
import argparse
import json
import os
import sys
from pathlib import Path

DEFAULT_SEED = "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"
DEFAULT_LOCAL_VOCABULARY = os.environ.get(
    "ASD_STE100_DATA",
    str(Path.home() / ".local/share/termux-monorepo/linguist/asd-ste100-issue9.json"),
)
REQUIRED_CONCEPT = {"concept_id", "domain_id", "preferred_label", "definition", "status", "version", "source_ids"}
REQUIRED_LABEL = {"label_id", "concept_id", "text", "label_type", "language", "audience", "register", "status", "source_ids"}


def load_seed(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"error: cannot read seed {path}: {exc}", file=sys.stderr)
        sys.exit(2)


def load_local_vocabulary(path):
    path = Path(path).expanduser()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        from asd_ste100 import validate_records
        errors = validate_records(data)
    except Exception as exc:
        raise ValueError(f"cannot load local ASD-STE100 corpus: {exc}") from exc
    if errors:
        raise ValueError("; ".join(errors))
    return data


def cmd_search(seed, args):
    query = args.query.casefold()
    hits = []
    for concept in seed["concepts"]:
        if (query in concept["concept_id"].casefold()
                or query in concept["preferred_label"].casefold()
                or query in concept["definition"].casefold()
                or (args.domain and query in concept["domain_id"].casefold())):
            hits.append(("concept", concept["concept_id"], concept["domain_id"], concept["preferred_label"]))
    for label in seed["labels"]:
        if query in label["text"].casefold() or query in label["label_id"].casefold():
            hits.append(("label", label["label_id"], label["concept_id"], label["text"]))
    for mapping in seed["mappings"]:
        if (query in mapping["mapping_id"].casefold()
                or query in mapping["source_concept_id"].casefold()
                or query in mapping["target_concept_id"].casefold()):
            hits.append(("mapping", mapping["mapping_id"], mapping["source_concept_id"],
                         "-> " + mapping["target_concept_id"]))

    if args.vocabulary in ("all", "asd-ste100-issue9-2025"):
        try:
            local = load_local_vocabulary(args.local_vocabulary)
        except ValueError as exc:
            print(f"INVALID LOCAL VOCABULARY: {exc}", file=sys.stderr)
            return 1
        if local:
            for entry in local["entries"]:
                haystack = " ".join((
                    entry["term"], entry["display_term"], entry["part_of_speech"],
                    entry.get("approved_meaning") or "",
                    entry.get("meaning_or_alternatives") or "",
                    json.dumps(entry.get("approved_alternatives", []), ensure_ascii=False),
                )).casefold()
                if query in haystack:
                    hits.append((
                        "vocabulary_entry", entry["entry_id"],
                        f"{entry['status']}:{entry['part_of_speech']}",
                        entry["display_term"],
                    ))

    for kind, item_id, context, display in hits:
        print(f"{kind}\t{item_id}\t{context}\t{display}")
    print(f"# {len(hits)} hit(s) for {args.query!r}")
    return 0


def screen(seed, concept, label_text=None):
    problems = []
    concept_id = concept["concept_id"]
    if any(item["concept_id"] == concept_id for item in seed["concepts"]):
        problems.append(f"concept_id already present: {concept_id}")
    if label_text:
        for label in seed["labels"]:
            if label["text"] == label_text:
                owner = next((item for item in seed["concepts"]
                              if item["concept_id"] == label["concept_id"]), None)
                if owner and owner["domain_id"] == concept["domain_id"]:
                    problems.append(
                        f"label {label_text!r} already used in-domain by {label['concept_id']}"
                    )
    return problems


def cmd_screen(seed, args):
    concept = json.loads(Path(args.entry).read_text(encoding="utf-8"))
    label_text = concept.pop("label_text", None)
    problems = screen(seed, concept, label_text)
    if problems:
        for problem in problems:
            print(f"COLLISION: {problem}")
        return 1
    print("screen: clean (exact collisions clear; near-duplicates remain a Linguist review)")
    return 0


def cmd_add(seed, args):
    entry = json.loads(Path(args.entry).read_text(encoding="utf-8"))
    concept = entry["concept"]
    label = entry.get("label")
    concept["status"] = "candidate"
    missing = REQUIRED_CONCEPT - set(concept)
    if missing:
        print(f"error: concept missing keys {sorted(missing)}", file=sys.stderr)
        return 2
    if label:
        missing = REQUIRED_LABEL - set(label)
        if missing:
            print(f"error: label missing keys {sorted(missing)}", file=sys.stderr)
            return 2
        label["status"] = "candidate"
    problems = screen(seed, concept, label["text"] if label else None)
    if problems:
        for problem in problems:
            print(f"COLLISION: {problem}", file=sys.stderr)
        return 1
    seed["concepts"].append(concept)
    if label:
        seed["labels"].append(label)
    Path(args.seed).write_text(json.dumps(seed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"added candidate {concept['concept_id']}" +
          (f" + label {label['text']!r}" if label else ""))
    return 0


def validate_seed(seed):
    problems = []
    concepts = seed.get("concepts", [])
    labels = seed.get("labels", [])
    sources = seed.get("sources", [])
    vocabularies = seed.get("vocabularies", [])
    concept_ids = [item.get("concept_id") for item in concepts]
    source_ids = {item.get("source_id") for item in sources}
    vocabulary_ids = [item.get("vocabulary_id") for item in vocabularies]
    if len(concept_ids) != len(set(concept_ids)):
        problems.append("duplicate concept_id(s)")
    if len(vocabulary_ids) != len(set(vocabulary_ids)):
        problems.append("duplicate vocabulary_id(s)")
    known_concepts = set(concept_ids)
    for concept in concepts:
        missing = REQUIRED_CONCEPT - set(concept)
        if missing:
            problems.append(f"{concept.get('concept_id')}: missing {sorted(missing)}")
        if not set(concept.get("source_ids", [])) <= source_ids:
            problems.append(f"{concept.get('concept_id')}: unknown source reference")
    for label in labels:
        missing = REQUIRED_LABEL - set(label)
        if missing:
            problems.append(f"{label.get('label_id')}: missing {sorted(missing)}")
        if label.get("concept_id") not in known_concepts:
            problems.append(f"label {label.get('label_id')} -> unknown concept")
        if not set(label.get("source_ids", [])) <= source_ids:
            problems.append(f"label {label.get('label_id')}: unknown source reference")
    for vocabulary in vocabularies:
        if vocabulary.get("source_id") not in source_ids:
            problems.append(f"vocabulary {vocabulary.get('vocabulary_id')}: unknown source")
        if vocabulary.get("concept_id") not in known_concepts:
            problems.append(f"vocabulary {vocabulary.get('vocabulary_id')}: unknown concept")
        if vocabulary.get("distribution") != "local-only":
            problems.append(f"vocabulary {vocabulary.get('vocabulary_id')}: distribution must be local-only")
        if not vocabulary.get("rights_record"):
            problems.append(f"vocabulary {vocabulary.get('vocabulary_id')}: rights record required")
    return problems


def cmd_validate(seed, args):
    problems = validate_seed(seed)
    try:
        local = load_local_vocabulary(args.local_vocabulary)
    except ValueError as exc:
        problems.append(str(exc))
        local = None
    for problem in problems:
        print("INVALID:", problem)
    print(
        f"# validate: {len(seed['concepts'])} concepts · {len(seed['labels'])} labels · "
        f"{len(seed['mappings'])} mappings · {len(seed.get('vocabularies', []))} vocabularies · "
        f"{len(problems)} problem(s)"
    )
    if local:
        print(
            f"# local ASD-STE100: {local['counts']['approved_words']} approved words · "
            f"{local['counts']['unapproved_words']} unapproved words · local-only"
        )
    return 1 if problems else 0


def cmd_import_asd_ste100(seed, args):
    vocabulary = next(
        (item for item in seed.get("vocabularies", [])
         if item["vocabulary_id"] == "asd-ste100-issue9-2025"),
        None,
    )
    if vocabulary is None:
        print("error: ASD-STE100 is absent from the canonical Matrice seed", file=sys.stderr)
        return 1
    from asd_ste100 import fetch_official_pdf, import_pdf
    try:
        source_pdf = fetch_official_pdf() if args.fetch_official else args.pdf
        records = import_pdf(
            source_pdf, Path(args.out), args.rights_basis, args.authority_reference,
            strict_counts=not args.allow_count_mismatch,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ASD-STE100 import failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"imported {records['counts']['entries']} lexical entries "
        f"({records['counts']['approved_words']} approved words; "
        f"{records['counts']['unapproved_words']} unapproved words) "
        f"into {args.out}; distribution=local-only"
    )
    return 0


def cmd_vocabulary_stats(seed, args):
    vocabulary = next(
        (item for item in seed.get("vocabularies", [])
         if item["vocabulary_id"] == "asd-ste100-issue9-2025"),
        None,
    )
    if vocabulary is None:
        print("error: ASD-STE100 is absent from the canonical Matrice seed", file=sys.stderr)
        return 1
    try:
        local = load_local_vocabulary(args.local_vocabulary)
    except ValueError as exc:
        print(f"INVALID LOCAL VOCABULARY: {exc}", file=sys.stderr)
        return 1
    if local is None:
        print(
            f"{vocabulary['title']} ({vocabulary['edition']}, {vocabulary['release_date']}): "
            f"awaiting local import; expected {vocabulary['expected_approved_words']} approved "
            f"and {vocabulary['expected_unapproved_words']} unapproved words; "
            f"store={args.local_vocabulary}; distribution=local-only"
        )
        return 0
    print(json.dumps({
        "vocabulary_id": local["vocabulary_id"],
        "edition": local["edition"],
        "counts": local["counts"],
        "rights_basis": local["rights"]["basis"],
        "distribution": local["rights"]["distribution"],
        "store": str(Path(args.local_vocabulary).expanduser()),
    }, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", default=DEFAULT_SEED)
    sub = parser.add_subparsers(dest="cmd", required=True)
    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("--domain", action="store_true")
    search.add_argument("--vocabulary", choices=("all", "asd-ste100-issue9-2025"), default="all")
    search.add_argument("--local-vocabulary", default=DEFAULT_LOCAL_VOCABULARY)
    sc = sub.add_parser("screen")
    sc.add_argument("entry")
    add = sub.add_parser("add")
    add.add_argument("entry")
    validate = sub.add_parser("validate")
    validate.add_argument("--local-vocabulary", default=DEFAULT_LOCAL_VOCABULARY)
    imp = sub.add_parser("import-asd-ste100")
    source = imp.add_mutually_exclusive_group(required=True)
    source.add_argument("--pdf", type=Path)
    source.add_argument("--fetch-official", action="store_true")
    imp.add_argument("--out", default=DEFAULT_LOCAL_VOCABULARY)
    imp.add_argument("--rights-basis", required=True)
    imp.add_argument("--authority-reference")
    imp.add_argument("--allow-count-mismatch", action="store_true")
    stats = sub.add_parser("vocabulary-stats")
    stats.add_argument("--local-vocabulary", default=DEFAULT_LOCAL_VOCABULARY)
    args = parser.parse_args()
    seed = load_seed(args.seed)
    commands = {
        "search": cmd_search,
        "screen": cmd_screen,
        "add": cmd_add,
        "validate": cmd_validate,
        "import-asd-ste100": cmd_import_asd_ste100,
        "vocabulary-stats": cmd_vocabulary_stats,
    }
    return commands[args.cmd](seed, args)


if __name__ == "__main__":
    sys.exit(main())
