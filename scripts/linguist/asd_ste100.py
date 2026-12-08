#!/usr/bin/env python3
"""Import an authorized ASD-STE100 Issue 9 PDF into the Termux-local Matrice."""
from __future__ import annotations
import argparse, hashlib, json, re, sys, tempfile, urllib.request
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "linguist-asd-ste100/v1"
EDITION = "Issue 9"
RELEASE_DATE = "2025-01"
SOURCE_URL = "https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf"
EXPECTED_WORDS = {"approved": 875, "unapproved": 1274}
RIGHTS_BASES = {
    "asd-member-association", "aia-aiac-member", "iccaia-member",
    "customer-of-eligible-member", "defense-ministry", "airlines-for-america",
    "airworthiness-authority", "university-research-education",
    "written-asd-authority",
}
DEFAULT_OUTPUT = Path.home() / ".local/share/termux-monorepo/linguist/asd-ste100-issue9.json"
DEFAULT_PDF = Path.home() / ".local/share/termux-monorepo/linguist/source/ASD-STE100_ISSUE9.pdf"
HEADWORD = re.compile(r"^\s*(.+?)\s+\(([A-Za-z][A-Za-z /,.-]{0,30})\)\s*$")
ALTERNATIVE = re.compile(r"(?<![A-Za-z])([A-Z][A-Z'’\- ]+?)\s+\(([A-Za-z][A-Za-z /,.-]{0,30})\)")
PAGE_LABEL = re.compile(r"\bPage\s+(2-[0-9-]+)\b", re.IGNORECASE)


def clean_cell(value):
    if value is None:
        return ""
    return re.sub(r"[ \t]+", " ", str(value)).strip()


def append_cell(old, new):
    new = clean_cell(new)
    return old if not new else (old + "\n" + new if old else new)


def parse_headword(cell):
    lines = [line.strip() for line in str(cell or "").splitlines() if line.strip()]
    if not lines:
        return None
    match = HEADWORD.match(lines[0])
    if not match:
        return None
    term = match.group(1).strip()
    if not term or not re.search(r"[A-Za-z]", term):
        return None
    return term, match.group(2).strip().lower(), lines[1:]


def parse_alternatives(text):
    alternatives, seen = [], set()
    for match in ALTERNATIVE.finditer(str(text or "")):
        term, pos = match.group(1).strip(), match.group(2).strip().lower()
        key = (term.casefold(), pos)
        if key not in seen:
            seen.add(key)
            alternatives.append({"term": term, "part_of_speech": pos})
    return alternatives


def parse_tables(tables, page_number, page_label=None):
    """Normalize pdfplumber rows; blank headword cells continue prior rows."""
    entries, current = [], None

    def flush():
        if current is None:
            return
        term = current["display_term"]
        status = "approved" if term.isupper() else "unapproved"
        meaning = current["meaning_or_alternatives"].strip()
        entries.append({
            "term": term.casefold(),
            "display_term": term,
            "status": status,
            "part_of_speech": current["part_of_speech"],
            "forms": current["forms"],
            "approved_meaning": meaning if status == "approved" else None,
            "meaning_or_alternatives": meaning,
            "approved_alternatives": [] if status == "approved" else parse_alternatives(meaning),
            "example_ste": current["example_ste"].strip() or None,
            "example_non_ste": current["example_non_ste"].strip() or None,
            "source_page": {"pdf_page": page_number, "page_label": page_label},
        })

    for table in tables or []:
        for row in table or []:
            cells = [clean_cell(x) for x in (row or [])]
            cells += [""] * max(0, 4 - len(cells))
            cells = cells[:4]
            if "word" in cells[0].lower() and "part of speech" in cells[0].lower():
                continue
            parsed = parse_headword(cells[0])
            if parsed:
                flush()
                term, pos, forms = parsed
                current = {
                    "display_term": term, "part_of_speech": pos, "forms": forms,
                    "meaning_or_alternatives": cells[1],
                    "example_ste": cells[2], "example_non_ste": cells[3],
                }
            elif current is not None and any(cells):
                current["meaning_or_alternatives"] = append_cell(current["meaning_or_alternatives"], cells[1])
                current["example_ste"] = append_cell(current["example_ste"], cells[2])
                current["example_non_ste"] = append_cell(current["example_non_ste"], cells[3])
    flush()
    return entries


def fetch_official_pdf(output_path=DEFAULT_PDF):
    """Fetch the official Issue 9 PDF into Termux-local application data."""
    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "termux-monorepo-linguist/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = response.read()
    except Exception as exc:
        raise RuntimeError(f"official ASD-STE100 PDF fetch failed: {exc}") from exc
    if not payload.startswith(b"%PDF-"):
        raise RuntimeError(
            "official source returned a non-PDF response; request the official copy "
            "through the ASD downloads page and pass its local path with --pdf"
        )
    output_path = Path(output_path).expanduser()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("wb", dir=output_path.parent, delete=False) as handle:
        handle.write(payload)
        temp_path = Path(handle.name)
    temp_path.replace(output_path)
    return output_path


def extract_pdf(pdf_path):
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError(
            "PDF extraction requires pdfplumber; install scripts/linguist/requirements-asd-ste100.txt"
        ) from exc
    entries = []
    settings = {
        "vertical_strategy": "lines", "horizontal_strategy": "lines",
        "snap_tolerance": 3, "join_tolerance": 3, "intersection_tolerance": 5,
    }
    with pdfplumber.open(str(pdf_path)) as document:
        front_matter = "\n".join(
            (page.extract_text() or "") for page in document.pages[:8]
        )
        if not re.search(r"ASD-STE100", front_matter, re.IGNORECASE):
            raise ValueError("source PDF title does not identify ASD-STE100")
        if not re.search(r"Issue\s*9", front_matter, re.IGNORECASE):
            raise ValueError("source PDF front matter does not identify Issue 9")
        if not re.search(r"January\s+2025", front_matter, re.IGNORECASE):
            raise ValueError("source PDF front matter does not identify January 2025")
        for page_number, page in enumerate(document.pages, 1):
            text = page.extract_text() or ""
            label_match = PAGE_LABEL.search(text)
            if not label_match and (
                "dictionary" not in text.lower()
                or not re.search(r"\bpart\s*2\b", text, re.IGNORECASE)
            ):
                continue
            page_label = label_match.group(1) if label_match else None
            tables = page.extract_tables(table_settings=settings)
            if not tables:
                text_settings = {
                    "vertical_strategy": "text",
                    "horizontal_strategy": "text",
                    "text_x_tolerance": 2,
                    "text_y_tolerance": 3,
                    "intersection_tolerance": 5,
                }
                tables = page.extract_tables(table_settings=text_settings)
            entries.extend(parse_tables(tables, page_number, page_label))
    if not entries:
        raise ValueError("zero dictionary rows extracted; check the official ASD-STE100 Issue 9 PDF and table layout")
    return entries


def word_counts(entries):
    return {
        status: len({row["term"].casefold() for row in entries if row["status"] == status})
        for status in ("approved", "unapproved")
    }


def validate_records(data):
    errors = []
    if data.get("schema") != SCHEMA:
        errors.append("unsupported ASD-STE100 local corpus schema")
    if data.get("edition") != EDITION or data.get("release_date") != RELEASE_DATE:
        errors.append("edition metadata mismatch")
    rights = data.get("rights", {})
    if rights.get("basis") not in RIGHTS_BASES:
        errors.append("rights basis is absent or unsupported")
    if rights.get("distribution") != "local-only":
        errors.append("dictionary corpus distribution must be local-only")
    if rights.get("basis") == "written-asd-authority" and not rights.get("authority_reference"):
        errors.append("written ASD authority requires an authority reference")
    entries = data.get("entries")
    if not isinstance(entries, list):
        errors.append("entries must be a list")
        return errors
    ids = []
    for entry in entries:
        if not all(entry.get(k) for k in ("entry_id", "term", "display_term", "status", "part_of_speech")):
            errors.append("entry is missing its stable ID or lexical fields")
            continue
        ids.append(entry["entry_id"])
        if entry["status"] not in ("approved", "unapproved"):
            errors.append(f"{entry['entry_id']}: invalid lexical status")
        if not isinstance(entry.get("approved_alternatives", []), list):
            errors.append(f"{entry['entry_id']}: alternatives must be a list")
        if not isinstance(entry.get("source_page"), dict):
            errors.append(f"{entry['entry_id']}: source page provenance is required")
    if len(ids) != len(set(ids)):
        errors.append("entry IDs must be unique")
    counts = data.get("counts", {})
    actual_words = word_counts(entries)
    if counts.get("entries") != len(entries):
        errors.append("entry count metadata differs from local lexical rows")
    if counts.get("approved_entries") != sum(x.get("status") == "approved" for x in entries):
        errors.append("approved entry count metadata differs from local lexical rows")
    if counts.get("unapproved_entries") != sum(x.get("status") == "unapproved" for x in entries):
        errors.append("unapproved entry count metadata differs from local lexical rows")
    if counts.get("expected_words") != EXPECTED_WORDS:
        errors.append("expected Issue 9 word-count metadata differs from the registered edition")
    if counts.get("count_check") not in (None, "passed", "diagnostic"):
        errors.append("count-check state is invalid")
    if counts.get("approved_words") != actual_words["approved"]:
        errors.append("approved word count metadata differs from local lexical rows")
    if counts.get("unapproved_words") != actual_words["unapproved"]:
        errors.append("unapproved word count metadata differs from local lexical rows")
    if counts.get("count_check") == "passed" and actual_words != EXPECTED_WORDS:
        errors.append("passed count check conflicts with the Issue 9 expected word counts")
    return errors


def make_records(entries, rights_basis, authority_reference, source_name,
                 source_sha256=None, source_size_bytes=None):
    if rights_basis not in RIGHTS_BASES:
        raise ValueError("select a rights basis recorded in docs/legal/licenses/")
    if rights_basis == "written-asd-authority" and not authority_reference:
        raise ValueError("written-asd-authority requires --authority-reference")
    used, normalized = {}, []
    for row in entries:
        slug = re.sub(r"[^a-z0-9]+", "-", row["term"].casefold()).strip("-") or "term"
        base_id = f"asd-ste100-issue9:{row['status']}:{slug}:{row['part_of_speech']}"
        used[base_id] = used.get(base_id, 0) + 1
        entry = dict(row)
        entry["entry_id"] = base_id if used[base_id] == 1 else f"{base_id}:{used[base_id]}"
        normalized.append(entry)
    counts = word_counts(normalized)
    return {
        "schema": SCHEMA,
        "vocabulary_id": "asd-ste100-issue9-2025",
        "title": "ASD-STE100 Simplified Technical English",
        "edition": EDITION,
        "release_date": RELEASE_DATE,
        "source_url": SOURCE_URL,
        "source_file_name": Path(source_name).name,
        "source_pdf_sha256": source_sha256,
        "source_pdf_size_bytes": source_size_bytes,
        "language": "en-US",
        "rights": {
            "basis": rights_basis, "authority_reference": authority_reference,
            "distribution": "local-only",
            "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "license_record": "docs/legal/licenses/ASD-STE100-ISSUE-9-2025.md",
        },
        "counts": {
            "entries": len(normalized),
            "approved_entries": sum(x["status"] == "approved" for x in normalized),
            "unapproved_entries": sum(x["status"] == "unapproved" for x in normalized),
            "approved_words": counts["approved"], "unapproved_words": counts["unapproved"],
            "expected_words": EXPECTED_WORDS,
        },
        "entries": normalized,
    }


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        temp_path = Path(handle.name)
    temp_path.replace(path)


def import_pdf(pdf_path, output_path, rights_basis, authority_reference=None, strict_counts=True):
    pdf_path = pdf_path.expanduser().resolve(strict=True)
    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise ValueError("source must be a readable PDF file")
    entries = extract_pdf(pdf_path)
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    records = make_records(
        entries, rights_basis, authority_reference, pdf_path.name,
        source_sha256=digest, source_size_bytes=pdf_path.stat().st_size,
    )
    actual = {
        "approved": records["counts"]["approved_words"],
        "unapproved": records["counts"]["unapproved_words"],
    }
    if strict_counts and actual != EXPECTED_WORDS:
        raise ValueError(
            f"dictionary count check failed: {actual}; expected {EXPECTED_WORDS}. "
            "Use --allow-count-mismatch for a diagnostic local corpus."
        )
    records["counts"]["count_check"] = "passed" if actual == EXPECTED_WORDS else "diagnostic"
    errors = validate_records(records)
    if errors:
        raise ValueError("; ".join(errors))
    write_atomic(output_path.expanduser(), records)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    imp = sub.add_parser("import")
    source = imp.add_mutually_exclusive_group(required=True)
    source.add_argument("--pdf", type=Path)
    source.add_argument("--fetch-official", action="store_true")
    imp.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    imp.add_argument("--rights-basis", required=True, choices=sorted(RIGHTS_BASES))
    imp.add_argument("--authority-reference")
    imp.add_argument("--allow-count-mismatch", action="store_true")
    args = parser.parse_args()
    try:
        source_pdf = fetch_official_pdf() if args.fetch_official else args.pdf
        records = import_pdf(source_pdf, args.out, args.rights_basis, args.authority_reference,
                             strict_counts=not args.allow_count_mismatch)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ASD-STE100 import failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "vocabulary_id": records["vocabulary_id"], "edition": records["edition"],
        "counts": records["counts"], "output": str(args.out.expanduser()),
        "distribution": records["rights"]["distribution"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
