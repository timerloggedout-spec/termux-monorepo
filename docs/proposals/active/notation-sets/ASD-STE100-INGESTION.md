# ASD-STE100 → Linguist Notation Matrice

Status: programmatic ingestion adapter implemented; dictionary records are
generated from an authorized local source export and remain local-only.

## Source of record

- Standard: ASD-STE100 Simplified Technical English, Issue 9, January 2025.
- Publisher: AeroSpace and Defence Industries Association of Europe (ASD).
- Official PDF: https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf
- Dictionary contents: approved and unapproved vocabulary, part of speech,
  approved meaning/alternatives, and example usage where supplied by the
  authorized source export.

ASD's Issue 9 notice reserves reproduction/publication rights. Keep the
official source file and generated lexical records outside version control.
The repository contains the importer, SQLite Matrice builder, relational schema, tests, source citation, Matrice source/concept registration, and feed integration. Apply an applicable ASD usage right or written authority
before storing or distributing dictionary entries.

## Programmatic pipeline

1. Obtain the official Issue 9 dictionary through an authorized ASD access path.
2. Convert the dictionary to CSV, TSV, JSON, or JSONL while retaining source
   page locators and the original lexical fields.
3. Run:

   `python scripts/linguist/import_asd_ste100.py /path/to/authorized-export.csv --format csv`

4. The importer writes
   `data/private/asd-ste100-issue9.json` by default. Override with `--out`
   for a controlled local destination.
5. Populate the SQLite Matrice from the normalized local records:

   `python scripts/linguist/build_asd_ste100_matrix.py`

   This rebuilds the canonical concepts, labels, mappings, sources, and
   external vocabulary tables at
   `data/private/nomenclature-matrix-asd-ste100.sqlite`. Override paths with
   `--records` and `--out`.
6. The Linguist Panel feed discovers the normalized JSON and emits the
   `asd-ste100-vocabulary` family. When the local corpus is absent, the feed
   emits the family metadata with zero enumerated entries and an explicit
   source-locality note.

Input columns:

| Field | Meaning |
|---|---|
| `term` | Dictionary headword |
| `status` | `approved` or `unapproved` |
| `part_of_speech` | Source POS label |
| `approved_meaning` | Meaning supplied by the source |
| `approved_alternatives` | Approved alternatives for an unapproved term; separate with `;` or `|` |
| `example_ste` | STE example, when supplied |
| `example_non_ste` | Non-STE example, when supplied |
| `page` | PDF page or source locator |

JSON input accepts the same fields as an array of records or an object with
`entries[]`. JSONL accepts one record per line.

## Matrice semantics

- Approved and unapproved status remain explicit lexical attributes.
- Part of speech, approved meaning, approved alternatives, examples, and page
  locators remain separate fields.
- Unapproved entries require at least one approved alternative.
- Import validation checks unique term/POS/status records and reconciles counts.
- String similarity carries zero synonymy or semantic-equivalence authority.
- ASD vocabulary is a terminology reference layer. Linguist review governs
  crosswalks into repo concepts and labels.
- Linguist assigns ASD words to Siglary GLYPHS, CHORDS, or OPERATORS through a separate class review.
  Siglary class and accuracy rules remain independently enforced.

## Local output and privacy boundary

`data/private/asd-ste100-issue9.json` and `data/private/nomenclature-matrix-asd-ste100.sqlite` are ignored by Git. The importer marks
its output `distribution: local-only`; the feed reads it when available and
reports only count-level family metadata when present and zero-count family metadata when absent. Generated corpus entries,
source PDF extracts, and examples stay in the authorized local environment.
