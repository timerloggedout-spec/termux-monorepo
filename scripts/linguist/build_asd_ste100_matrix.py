#!/usr/bin/env python3
"""Build the local SQLite Linguist Matrice with authorized ASD-STE100 records."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RECORDS = ROOT / "data/private/asd-ste100-issue9.json"
DEFAULT_DB = ROOT / "data/private/nomenclature-matrix-asd-ste100.sqlite"
SEED = ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"
SCHEMA = ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/schema.sql"


def build(records_path: Path, db_path: Path) -> dict:
    data = json.loads(records_path.read_text(encoding="utf-8"))
    if data.get("schema") != "linguist-asd-ste100/v1":
        raise ValueError("unsupported ASD-STE100 record schema")
    if data.get("source", {}).get("distribution") != "local-only":
        raise ValueError("ASD-STE100 records must remain local-only")
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    if "asd-ste100-issue9" not in {s["source_id"] for s in seed["sources"]}:
        raise ValueError("ASD-STE100 source is absent from the canonical Matrice seed")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
        db.executemany(
            "INSERT INTO sources VALUES(?,?,?,?,?)",
            [(s["source_id"], s["title"], s["url"], s["source_type"], s["authority"])
             for s in seed["sources"]])
        db.executemany(
            "INSERT INTO concepts VALUES(?,?,?,?,?,?)",
            [(c["concept_id"], c["domain_id"], c["preferred_label"], c["definition"], c["status"], c["version"])
             for c in seed["concepts"]])
        db.executemany(
            "INSERT INTO concept_sources VALUES(?,?)",
            [(c["concept_id"], sid) for c in seed["concepts"] for sid in c.get("source_ids", [])])
        db.executemany(
            "INSERT INTO labels VALUES(?,?,?,?,?,?,?,?)",
            [(x["label_id"], x["concept_id"], x["text"], x["label_type"], x["language"], x["audience"], x["register"], x["status"])
             for x in seed["labels"]])
        db.executemany(
            "INSERT INTO label_sources VALUES(?,?)",
            [(x["label_id"], sid) for x in seed["labels"] for sid in x.get("source_ids", [])])
        db.executemany(
            "INSERT INTO mappings VALUES(?,?,?,?,?,?,?)",
            [(x["mapping_id"], x["source_concept_id"], x["target_concept_id"], x["relation"], x["status"], x["confidence"], x["evidence_note"])
             for x in seed["mappings"]])
        db.executemany(
            "INSERT INTO mapping_sources VALUES(?,?)",
            [(x["mapping_id"], sid) for x in seed["mappings"] for sid in x.get("source_ids", [])])
        db.execute(
            "INSERT INTO external_vocabularies VALUES(?,?,?,?,?,?,?,?)",
            ("asd-ste100-issue9", "asd-ste100-issue9",
             "ASD-STE100 Simplified Technical English, Issue 9", 9, "2025-01",
             "https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf",
             "local-only", len(data["entries"])))
        db.executemany(
            """INSERT INTO external_vocabulary_entries(
                entry_id,vocabulary_id,term,lexical_status,part_of_speech,
                approved_meaning,approved_alternatives_json,example_ste,
                example_non_ste,source_page) VALUES(?,?,?,?,?,?,?,?,?,?)""",
            [(x["entry_id"], "asd-ste100-issue9", x["term"], x["status"],
              x["part_of_speech"], x.get("approved_meaning"),
              json.dumps(x.get("approved_alternatives", []), ensure_ascii=False),
              x.get("example_ste"), x.get("example_non_ste"), x.get("page"))
             for x in data["entries"]])
        counts = {
            "sources": db.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
            "concepts": db.execute("SELECT COUNT(*) FROM concepts").fetchone()[0],
            "labels": db.execute("SELECT COUNT(*) FROM labels").fetchone()[0],
            "mappings": db.execute("SELECT COUNT(*) FROM mappings").fetchone()[0],
            "asd_ste100_entries": db.execute(
                "SELECT COUNT(*) FROM external_vocabulary_entries").fetchone()[0],
        }
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path, default=DEFAULT_RECORDS)
    parser.add_argument("--out", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    counts = build(args.records, args.out)
    print(f"SQLite Matrice populated: {counts}; database={args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
