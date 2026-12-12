#!/usr/bin/env python3
"""Normalize an authorized ASD-STE100 dictionary export for the Linguist Matrice.

The official dictionary remains an externally supplied input. Generated lexical
records are local-only because ASD-STE100 Issue 9 carries reproduction limits.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

SCHEMA = "linguist-asd-ste100/v1"
ISSUE = "ASD-STE100 Issue 9 (January 2025)"
SOURCE_URL = "https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf"
DEFAULT_OUTPUT = "data/private/asd-ste100-issue9.json"
REQUIRED = ("term", "status", "part_of_speech")
STATUSES = {"approved", "unapproved"}


def split_alternatives(value):
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if not value:
        return []
    return [x.strip() for x in re.split(r"[;|]", str(value)) if x.strip()]


def normalize_record(row, row_number):
    record = {str(k).strip(): v for k, v in row.items()}
    missing = [key for key in REQUIRED if not str(record.get(key, "")).strip()]
    if missing:
        raise ValueError(f"row {row_number}: missing {', '.join(missing)}")
    status = str(record["status"]).strip().lower()
    if status not in STATUSES:
        raise ValueError(f"row {row_number}: status must be approved or unapproved")
    term = re.sub(r"\s+", " ", str(record["term"]).strip())
    pos = re.sub(r"\s+", " ", str(record["part_of_speech"]).strip())
    return {
        "entry_id": f"{status}:{re.sub(r'[^a-z0-9]+', '-', term.lower()).strip('-')}:{pos.lower()}",
        "term": term,
        "status": status,
        "part_of_speech": pos,
        "approved_meaning": str(record.get("approved_meaning") or "").strip() or None,
        "approved_alternatives": split_alternatives(record.get("approved_alternatives")),
        "example_ste": str(record.get("example_ste") or "").strip() or None,
        "example_non_ste": str(record.get("example_non_ste") or "").strip() or None,
        "page": str(record.get("page") or "").strip() or None,
    }


def load_rows(path: Path, input_format: str):
    if input_format == "json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("entries", [])
        if not isinstance(data, list):
            raise ValueError("JSON input must be an array or an object with entries[]")
        return data
    if input_format == "jsonl":
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    delimiter = "\t" if input_format == "tsv" else ","
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def build(input_path: Path, input_format: str) -> dict:
    rows = load_rows(input_path, input_format)
    entries = [normalize_record(row, i) for i, row in enumerate(rows, 2)]
    seen = set()
    for entry in entries:
        key = (entry["status"], entry["term"].casefold(), entry["part_of_speech"].casefold())
        if key in seen:
            raise ValueError(f"duplicate lexical record: {entry['status']} {entry['term']} ({entry['part_of_speech']})")
        seen.add(key)
    approved = sum(e["status"] == "approved" for e in entries)
    unapproved = len(entries) - approved
    return {
        "schema": SCHEMA,
        "source": {
            "title": ISSUE,
            "url": SOURCE_URL,
            "authority": "AeroSpace and Defence Industries Association of Europe (ASD)",
            "source_issue": 9,
            "source_date": "2025-01",
            "input_name": input_path.name,
            "input_format": input_format,
            "distribution": "local-only",
            "copyright_notice": "ASD 2025. Reproduction or publication requires written authority unless an applicable usage right applies.",
        },
        "counts": {"entries": len(entries), "approved": approved, "unapproved": unapproved},
        "entries": entries,
    }


def validate(data: dict) -> list[str]:
    errors = []
    if data.get("schema") != SCHEMA:
        errors.append("schema must be linguist-asd-ste100/v1")
    entries = data.get("entries")
    if not isinstance(entries, list):
        return errors + ["entries must be an array"]
    ids = [e.get("entry_id") for e in entries]
    if None in ids or len(ids) != len(set(ids)):
        errors.append("entry_id values must be present and unique")
    for e in entries:
        if e.get("status") not in STATUSES:
            errors.append(f"{e.get('entry_id')}: invalid status")
        if not all(e.get(k) for k in ("term", "part_of_speech")):
            errors.append(f"{e.get('entry_id')}: term and part_of_speech are required")
        if not isinstance(e.get("approved_alternatives"), list):
            errors.append(f"{e.get('entry_id')}: approved_alternatives must be an array")
        if e.get("status") == "unapproved" and not e.get("approved_alternatives"):
            errors.append(f"{e.get('entry_id')}: unapproved term requires approved alternatives")
    counts = data.get("counts", {})
    if counts.get("entries") != len(entries):
        errors.append("counts.entries does not match entries length")
    if counts.get("approved") != sum(e.get("status") == "approved" for e in entries):
        errors.append("counts.approved does not match records")
    if counts.get("unapproved") != sum(e.get("status") == "unapproved" for e in entries):
        errors.append("counts.unapproved does not match records")
    if data.get("source", {}).get("distribution") != "local-only":
        errors.append("generated dictionary distribution must remain local-only")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Authorized CSV, TSV, JSON, or JSONL dictionary export")
    parser.add_argument("--format", choices=("csv", "tsv", "json", "jsonl"), default="csv")
    parser.add_argument("--out", type=Path, default=Path(DEFAULT_OUTPUT))
    args = parser.parse_args()
    try:
        data = build(args.input, args.format)
        errors = validate(data)
        if errors:
            raise ValueError("; ".join(errors))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ASD-STE100 import failed: {exc}", file=sys.stderr)
        return 2
    print(f"{SCHEMA}: {data['counts']['entries']} records "
          f"({data['counts']['approved']} approved, {data['counts']['unapproved']} unapproved) -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
