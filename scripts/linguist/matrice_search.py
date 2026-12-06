#!/usr/bin/env python3
"""Search, screen, add, and batch-import records in the Linguist Notation Matrice."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

DEFAULT_SEED = "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"
REQUIRED_CONCEPT = {"concept_id", "domain_id", "preferred_label", "definition", "status", "version", "source_ids"}
REQUIRED_LABEL = {"label_id", "concept_id", "text", "label_type", "language", "audience", "register", "status", "source_ids"}


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        raise SystemExit(2)


def load_seed(path):
    seed = load_json(path)
    for key in ("sources", "concepts", "labels", "mappings"):
        seed.setdefault(key, [])
    return seed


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
            hits.append(("mapping", mapping["mapping_id"], mapping["source_concept_id"], "-> " + mapping["target_concept_id"]))
    for kind, first, second, value in hits:
        print(f"{kind}\t{first}\t{second}\t{value}")
    print(f"# {len(hits)} hit(s) for {args.query!r}")
    return 0


def screen(seed, concept, label_text=None):
    problems = []
    if any(item["concept_id"] == concept["concept_id"] for item in seed["concepts"]):
        problems.append(f"concept_id already present: {concept['concept_id']}")
    if label_text:
        owners = {item["concept_id"]: item["domain_id"] for item in seed["concepts"]}
        for label in seed["labels"]:
            if (label["text"] == label_text
                    and owners.get(label["concept_id"]) == concept["domain_id"]
                    and label["concept_id"] != concept["concept_id"]):
                problems.append(f"label {label_text!r} already used in-domain by {label['concept_id']}")
    return problems


def cmd_screen(seed, args):
    entry = load_json(args.entry)
    concept = entry.get("concept", entry)
    problems = screen(seed, concept, entry.get("label_text"))
    if problems:
        for problem in problems:
            print(f"COLLISION: {problem}")
        return 1
    print("screen: clean (exact in-domain checks passed; near-duplicates require domain review)")
    return 0


def import_catalog(seed, seed_path, catalog):
    if catalog.get("catalog_version") != 1 or not isinstance(catalog.get("entries"), list):
        print("error: catalog_version 1 and entries[] are required", file=sys.stderr)
        return 2
    source_by_id = {item["source_id"]: item for item in seed["sources"]}
    concept_by_id = {item["concept_id"]: item for item in seed["concepts"]}
    label_by_id = {item["label_id"]: item for item in seed["labels"]}
    additions = {"sources": [], "concepts": [], "labels": []}

    for source in catalog.get("sources", []):
        source_id = source.get("source_id")
        if not source_id or not all(source.get(key) for key in ("title", "url", "source_type", "authority")):
            print(f"error: malformed source {source_id!r}", file=sys.stderr)
            return 2
        if source_id in source_by_id:
            if source_by_id[source_id] != source:
                print(f"collision: source id {source_id}", file=sys.stderr)
                return 1
        else:
            source_by_id[source_id] = source
            additions["sources"].append(source)

    pending_concepts = {}
    pending_labels = {}
    domain_labels = {}
    for label in seed["labels"]:
        owner = concept_by_id.get(label["concept_id"])
        if owner:
            domain_labels[(owner["domain_id"], label["text"])] = owner["concept_id"]

    for item in catalog["entries"]:
        concept = dict(item.get("concept", {}))
        concept["status"] = "candidate"
        missing = REQUIRED_CONCEPT - set(concept)
        if missing:
            print(f"error: {concept.get('concept_id')} missing {sorted(missing)}", file=sys.stderr)
            return 2
        concept_id = concept["concept_id"]
        if not set(concept["source_ids"]).issubset(source_by_id):
            print(f"error: {concept_id} references unknown source", file=sys.stderr)
            return 2
        if concept_id in concept_by_id:
            if concept_by_id[concept_id] != concept:
                print(f"collision: concept id {concept_id}", file=sys.stderr)
                return 1
        elif concept_id in pending_concepts:
            if pending_concepts[concept_id] != concept:
                print(f"collision: duplicate catalog concept {concept_id}", file=sys.stderr)
                return 1
        else:
            pending_concepts[concept_id] = concept
            additions["concepts"].append(concept)

        for raw_label in item.get("labels", []):
            label = dict(raw_label)
            label["status"] = "candidate"
            missing = REQUIRED_LABEL - set(label)
            if missing:
                print(f"error: {label.get('label_id')} missing {sorted(missing)}", file=sys.stderr)
                return 2
            if label["concept_id"] != concept_id or not set(label["source_ids"]).issubset(source_by_id):
                print(f"error: {label['label_id']} has invalid concept/source reference", file=sys.stderr)
                return 2
            label_id = label["label_id"]
            if label_id in label_by_id:
                if label_by_id[label_id] != label:
                    print(f"collision: label id {label_id}", file=sys.stderr)
                    return 1
                continue
            if label_id in pending_labels:
                if pending_labels[label_id] != label:
                    print(f"collision: duplicate catalog label {label_id}", file=sys.stderr)
                    return 1
                continue
            key = (concept["domain_id"], label["text"])
            owner = domain_labels.get(key)
            if owner and owner != concept_id:
                print(f"collision: {label['text']!r} in domain {concept['domain_id']} ({owner} / {concept_id})", file=sys.stderr)
                return 1
            domain_labels[key] = concept_id
            pending_labels[label_id] = label
            additions["labels"].append(label)

    if any(additions.values()):
        updated = dict(seed)
        for key, records in additions.items():
            updated[key] = seed[key] + records
        path = Path(seed_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(updated, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            os.replace(temp_name, path)
        except Exception:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise
    print("import: " + ", ".join(f"{len(records)} {key}" for key, records in additions.items()))
    print(f"totals: {len(seed['concepts']) + len(additions['concepts'])} concepts · {len(seed['labels']) + len(additions['labels'])} labels")
    return 0


def cmd_add(seed, args):
    entry = load_json(args.entry)
    catalog = {"catalog_version": 1, "sources": [], "entries": [{
        "concept": entry["concept"],
        "labels": [entry["label"]] if entry.get("label") else []
    }]}
    return import_catalog(seed, args.seed, catalog)


def cmd_import(seed, args):
    return import_catalog(seed, args.seed, load_json(args.catalog))


def cmd_validate(seed, args):
    problems = []
    for kind, key in (("concept", "concept_id"), ("label", "label_id"), ("source", "source_id"), ("mapping", "mapping_id")):
        values = [item.get(key) for item in seed[kind + "s"]]
        if None in values or len(values) != len(set(values)):
            problems.append(f"{kind} IDs must be present and unique")
    concepts = {item["concept_id"]: item for item in seed["concepts"]}
    sources = {item["source_id"] for item in seed["sources"]}
    for concept in seed["concepts"]:
        missing = REQUIRED_CONCEPT - set(concept)
        if missing:
            problems.append(f"{concept.get('concept_id')}: missing {sorted(missing)}")
        if not set(concept.get("source_ids", [])).issubset(sources):
            problems.append(f"{concept.get('concept_id')}: unknown source reference")
    for label in seed["labels"]:
        missing = REQUIRED_LABEL - set(label)
        if missing:
            problems.append(f"{label.get('label_id')}: missing {sorted(missing)}")
        if label.get("concept_id") not in concepts:
            problems.append(f"{label.get('label_id')}: unknown concept")
        if not set(label.get("source_ids", [])).issubset(sources):
            problems.append(f"{label.get('label_id')}: unknown source reference")
    for mapping in seed["mappings"]:
        if mapping.get("source_concept_id") not in concepts or mapping.get("target_concept_id") not in concepts:
            problems.append(f"{mapping.get('mapping_id')}: unknown concept reference")
    for problem in problems:
        print("INVALID:", problem)
    print(f"# validate: {len(seed['concepts'])} concepts · {len(seed['labels'])} labels · {len(seed['mappings'])} mappings · {len(problems)} problem(s)")
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", default=DEFAULT_SEED)
    sub = parser.add_subparsers(dest="cmd", required=True)
    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("--domain", action="store_true")
    screen_parser = sub.add_parser("screen")
    screen_parser.add_argument("entry")
    add_parser = sub.add_parser("add")
    add_parser.add_argument("entry")
    import_parser = sub.add_parser("import-catalog")
    import_parser.add_argument("catalog")
    sub.add_parser("validate")
    args = parser.parse_args()
    seed = load_seed(args.seed)
    return {"search": cmd_search, "screen": cmd_screen, "add": cmd_add,
            "import-catalog": cmd_import, "validate": cmd_validate}[args.cmd](seed, args)


if __name__ == "__main__":
    sys.exit(main())
