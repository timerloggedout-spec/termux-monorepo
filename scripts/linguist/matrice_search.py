#!/usr/bin/env python3
"""Notation Matrice search + add + local controlled-vocabulary import machinery."""
import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

DEFAULT_SEED = "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"
DEFAULT_LOCAL_VOCABULARY = os.environ.get(
    "ASD_STE100_DATA",
    str(Path.home() / ".local/share/termux-monorepo/linguist/asd-ste100-issue9.json"),
)
DEFAULT_LOCAL_MATRIX_DB = os.environ.get(
    "LINGUIST_MATRICE_DB",
    str(Path.home() / ".local/share/termux-monorepo/linguist/nomenclature-matrix.sqlite"),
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
        database = Path(args.matrix_db).expanduser()
        if database.is_file():
            try:
                with sqlite3.connect(database) as db:
                    entries = db.execute(
                        """SELECT entry_id,term,display_term,part_of_speech,
                                  lexical_status,approved_meaning,
                                  meaning_or_alternatives,approved_alternatives_json
                           FROM vocabulary_entries WHERE vocabulary_id=?""",
                        ("asd-ste100-issue9-2025",),
                    ).fetchall()
            except sqlite3.Error as exc:
                print(f"INVALID LOCAL MATRICE DATABASE: {exc}", file=sys.stderr)
                return 1
            for entry_id, term, display, pos, status, meaning, alternatives, alternatives_json in entries:
                haystack = " ".join((
                    term, display, pos, meaning or "", alternatives or "",
                    alternatives_json or "[]",
                )).casefold()
                if query in haystack:
                    hits.append(("vocabulary_entry", entry_id, f"{status}:{pos}", display))
        else:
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


def populate_matrix_db(data, seed_path, schema_path, db_path):
    """Materialize the canonical nomenclature seed and local ASD lexical rows."""
    if data.get("rights", {}).get("distribution") != "local-only":
        raise ValueError("ASD-STE100 lexical data must remain local-only")
    seed = json.loads(Path(seed_path).read_text(encoding="utf-8"))
    vocabulary = next(
        (item for item in seed.get("vocabularies", [])
         if item["vocabulary_id"] == data.get("vocabulary_id")),
        None,
    )
    if vocabulary is None:
        raise ValueError("ASD-STE100 vocabulary metadata is absent from the canonical seed")

    db_path = Path(db_path).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = db_path.with_name(db_path.name + ".tmp")
    if temp_path.exists():
        temp_path.unlink()
    try:
        with sqlite3.connect(temp_path) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(Path(schema_path).read_text(encoding="utf-8"))
            db.executemany(
                "INSERT INTO sources(source_id,title,url,source_type,authority) VALUES(?,?,?,?,?)",
                [(x["source_id"], x["title"], x["url"], x["source_type"], x["authority"])
                 for x in seed["sources"]],
            )
            db.executemany(
                "INSERT INTO concepts(concept_id,domain_id,preferred_label,definition,status,version) VALUES(?,?,?,?,?,?)",
                [(x["concept_id"], x["domain_id"], x["preferred_label"], x["definition"], x["status"], x["version"])
                 for x in seed["concepts"]],
            )
            db.executemany(
                "INSERT INTO concept_sources(concept_id,source_id) VALUES(?,?)",
                [(x["concept_id"], source_id) for x in seed["concepts"]
                 for source_id in x.get("source_ids", [])],
            )
            db.executemany(
                "INSERT INTO labels(label_id,concept_id,text,label_type,language,audience,register,status) VALUES(?,?,?,?,?,?,?,?)",
                [(x["label_id"], x["concept_id"], x["text"], x["label_type"], x["language"],
                  x["audience"], x["register"], x["status"]) for x in seed["labels"]],
            )
            db.executemany(
                "INSERT INTO label_sources(label_id,source_id) VALUES(?,?)",
                [(x["label_id"], source_id) for x in seed["labels"]
                 for source_id in x.get("source_ids", [])],
            )
            db.executemany(
                "INSERT INTO mappings(mapping_id,source_concept_id,target_concept_id,relation,status,confidence,evidence_note) VALUES(?,?,?,?,?,?,?)",
                [(x["mapping_id"], x["source_concept_id"], x["target_concept_id"],
                  x["relation"], x["status"], x["confidence"], x["evidence_note"])
                 for x in seed["mappings"]],
            )
            db.executemany(
                "INSERT INTO mapping_sources(mapping_id,source_id) VALUES(?,?)",
                [(x["mapping_id"], source_id) for x in seed["mappings"]
                 for source_id in x.get("source_ids", [])],
            )
            counts = data["counts"]
            db.execute(
                """INSERT INTO vocabularies(
                    vocabulary_id,source_id,concept_id,title,edition,release_date,
                    language,source_pdf_sha256,source_pdf_size_bytes,count_check,
                    expected_approved_words,expected_unapproved_words,local_store,
                    distribution,rights_record) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    vocabulary["vocabulary_id"], vocabulary["source_id"],
                    vocabulary["concept_id"], vocabulary["title"],
                    vocabulary["edition"], vocabulary["release_date"],
                    vocabulary["language"], data.get("source_pdf_sha256"),
                    data.get("source_pdf_size_bytes"), counts.get("count_check"),
                    vocabulary["expected_approved_words"],
                    vocabulary["expected_unapproved_words"],
                    vocabulary["local_store"], "local-only", vocabulary["rights_record"],
                ),
            )
            db.executemany(
                """INSERT INTO vocabulary_entries(
                    entry_id,vocabulary_id,term,display_term,lexical_status,
                    part_of_speech,approved_meaning,meaning_or_alternatives,
                    approved_alternatives_json,example_ste,example_non_ste,
                    pdf_page,page_label,rights_basis) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                [
                    (
                        x["entry_id"], vocabulary["vocabulary_id"], x["term"],
                        x["display_term"], x["status"], x["part_of_speech"],
                        x.get("approved_meaning"), x.get("meaning_or_alternatives"),
                        json.dumps(x.get("approved_alternatives", []), ensure_ascii=False),
                        x.get("example_ste"), x.get("example_non_ste"),
                        x.get("source_page", {}).get("pdf_page"),
                        x.get("source_page", {}).get("page_label"),
                        data["rights"]["basis"],
                    )
                    for x in data["entries"]
                ],
            )
            foreign_key_errors = db.execute("PRAGMA foreign_key_check").fetchall()
            if foreign_key_errors:
                raise ValueError(f"Matrice foreign-key validation failed: {foreign_key_errors[:3]}")
            result = {
                "sources": db.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
                "concepts": db.execute("SELECT COUNT(*) FROM concepts").fetchone()[0],
                "labels": db.execute("SELECT COUNT(*) FROM labels").fetchone()[0],
                "mappings": db.execute("SELECT COUNT(*) FROM mappings").fetchone()[0],
                "vocabulary_entries": db.execute(
                    "SELECT COUNT(*) FROM vocabulary_entries").fetchone()[0],
            }
        os.chmod(temp_path, 0o600)
        temp_path.replace(db_path)
        return result
    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise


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
    seed_path = Path(args.seed)
    root = Path(__file__).resolve().parents[2]
    schema_path = root / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql"
    try:
        source_pdf = fetch_official_pdf() if args.fetch_official else args.pdf
        records = import_pdf(
            source_pdf, Path(args.out), args.rights_basis, args.authority_reference,
            strict_counts=not args.allow_count_mismatch,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ASD-STE100 import failed: {exc}", file=sys.stderr)
        return 1
    try:
        db_counts = populate_matrix_db(
            records, seed_path, schema_path, Path(args.matrix_db)
        )
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(f"ASD-STE100 Matrice database build failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"imported {records['counts']['entries']} lexical entries "
        f"({records['counts']['approved_words']} approved words; "
        f"{records['counts']['unapproved_words']} unapproved words) "
        f"into {args.out}; Matrice DB={args.matrix_db}; "
        f"database counts={db_counts}; distribution=local-only"
    )
    return 0


def cmd_matrix_rebuild(seed, args):
    try:
        local = load_local_vocabulary(args.local_vocabulary)
        if local is None:
            raise ValueError("local ASD-STE100 corpus is awaiting import")
        root = Path(__file__).resolve().parents[2]
        counts = populate_matrix_db(
            local,
            Path(args.seed),
            root / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql",
            Path(args.out),
        )
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(f"Matrice rebuild failed: {exc}", file=sys.stderr)
        return 1
    print(f"local Matrice rebuilt: {counts}; database={args.out}")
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
    database = Path(args.matrix_db).expanduser()
    database_entries = None
    if database.is_file():
        with sqlite3.connect(database) as db:
            database_entries = db.execute(
                "SELECT COUNT(*) FROM vocabulary_entries WHERE vocabulary_id=?",
                (local["vocabulary_id"],),
            ).fetchone()[0]
    print(json.dumps({
        "vocabulary_id": local["vocabulary_id"],
        "edition": local["edition"],
        "counts": local["counts"],
        "rights_basis": local["rights"]["basis"],
        "distribution": local["rights"]["distribution"],
        "store": str(Path(args.local_vocabulary).expanduser()),
        "matrix_db": str(database),
        "matrix_db_entries": database_entries,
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
    search.add_argument("--matrix-db", default=DEFAULT_LOCAL_MATRIX_DB)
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
    imp.add_argument("--matrix-db", default=DEFAULT_LOCAL_MATRIX_DB)
    imp.add_argument("--rights-basis", required=True)
    imp.add_argument("--authority-reference")
    imp.add_argument("--allow-count-mismatch", action="store_true")
    rebuild = sub.add_parser("matrix-rebuild")
    rebuild.add_argument("--local-vocabulary", default=DEFAULT_LOCAL_VOCABULARY)
    rebuild.add_argument("--out", default=DEFAULT_LOCAL_MATRIX_DB)
    stats = sub.add_parser("vocabulary-stats")
    stats.add_argument("--local-vocabulary", default=DEFAULT_LOCAL_VOCABULARY)
    stats.add_argument("--matrix-db", default=DEFAULT_LOCAL_MATRIX_DB)
    args = parser.parse_args()
    seed = load_seed(args.seed)
    commands = {
        "search": cmd_search,
        "screen": cmd_screen,
        "add": cmd_add,
        "validate": cmd_validate,
        "import-asd-ste100": cmd_import_asd_ste100,
        "matrix-rebuild": cmd_matrix_rebuild,
        "vocabulary-stats": cmd_vocabulary_stats,
    }
    return commands[args.cmd](seed, args)


if __name__ == "__main__":
    sys.exit(main())
