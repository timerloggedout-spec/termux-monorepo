"""Regression tests for source-driven LEAN/Batteries Matrice ingestion."""
import importlib.util
import json
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRICE = ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"
DICTIONARY_REL = Path("docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md")
MAPPING_REL = Path("docs/proposals/active/notation-sets/LEAN-NOTATION-MAPPING.md")
DICTIONARY = ROOT / DICTIONARY_REL


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


matrice = _load("matrice_search", "scripts/linguist/matrice_search.py")
panel = _load("linguist_panel_feed", "scripts/linguist/linguist_panel_feed.py")


def test_parser_extracts_both_chord_dictionaries_with_lineage():
    rows = matrice.parse_lean_dictionary(DICTIONARY_REL)
    counts = Counter(row["dictionary_class"] for row in rows)
    assert len(rows) == 18
    assert counts == {
        "lean-vocabulary": 12,
        "batteries-compression-device": 6,
    }
    assert len({row["chord"] for row in rows}) == 18
    assert len({row["concept_id"] for row in rows}) == 18
    assert all(row["source_path"] == str(DICTIONARY_REL) for row in rows)
    assert all(row["source_line"] > 0 for row in rows)
    assert all(row["dependency_revision"] for row in rows
               if row["dictionary_class"] == "batteries-compression-device")


def test_parser_preserves_graded_lean_notation_crosswalk():
    rows = matrice.parse_lean_notation_mapping(MAPPING_REL)
    counts = Counter(row["mapping_class"] for row in rows)
    grades = Counter(row["equivalence_grade"] for row in rows)
    assert len(rows) == 22
    assert counts == {"matrices": 12, "vector_stores": 10}
    assert grades == {"approximate": 11, "exact": 6, "ungraded": 5}
    assert sum(row["lean_notation"].startswith("—") for row in rows) == 3
    assert all(row["dictionary_source_line"] > 0 for row in rows)
    assert all(row["dictionary_row"].startswith("|") for row in rows)


def test_sync_is_idempotent_and_preserves_candidate_lifecycle():
    seed = json.loads(MATRICE.read_text(encoding="utf-8"))
    chords = matrice.sync_lean_dictionary(seed, DICTIONARY_REL)
    mappings = matrice.sync_lean_notation_mapping(seed, MAPPING_REL)
    first = json.dumps(seed, ensure_ascii=False, sort_keys=True)
    chords_again = matrice.sync_lean_dictionary(seed, DICTIONARY_REL)
    mappings_again = matrice.sync_lean_notation_mapping(seed, MAPPING_REL)
    second = json.dumps(seed, ensure_ascii=False, sort_keys=True)
    assert first == second
    assert len(chords) == len(chords_again) == 18
    assert len(mappings) == len(mappings_again) == 22

    concepts = {item["concept_id"]: item for item in seed["concepts"]}
    shorthand_labels = {
        item["concept_id"]: item for item in seed["labels"]
        if item.get("label_type") == "symbolic_notation"
        and item["concept_id"].startswith("shorthand_lean.")
    }
    assert len([key for key in concepts if key.startswith("shorthand_lean.")]) == 18
    assert len(shorthand_labels) == 18
    mapping_concepts = [item for item in seed["concepts"]
                        if item["domain_id"] == "lean_notation_mapping"]
    mapping_labels = [item for item in seed["labels"]
                      if item.get("concept_id", "").startswith("lean_notation_mapping.")]
    assert len(mapping_concepts) == 22
    assert len(mapping_labels) == 19
    assert all(item["status"] == "candidate" for item in mapping_concepts)
    for row in chords:
        concept = concepts[row["concept_id"]]
        label = shorthand_labels[row["concept_id"]]
        assert concept["status"] == label["status"] == "candidate"
        assert label["text"] == row["chord"]
        assert label["dictionary_source_path"] == row["source_path"]
        assert label["dictionary_source_line"] == row["source_line"]
    for row in mappings:
        concept = concepts[row["concept_id"]]
        assert concept["grade"] == row["grade"]
        assert concept["equivalence_grade"] == row["equivalence_grade"]
        assert concept["kernel_loss"] == row["kernel_loss"]


def test_duplicate_chord_fails_closed():
    source = DICTIONARY.read_text(encoding="utf-8")
    source = source.replace(
        "| `spa` | split_ands (tactic, Init.lean) |",
        "| `bcn` | split_ands (tactic, Init.lean) |",
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "dictionary.md"
        path.write_text(source, encoding="utf-8")
        try:
            matrice.parse_lean_dictionary(path)
        except ValueError as exc:
            assert "duplicate LEAN dictionary chord" in str(exc)
        else:
            raise AssertionError("duplicate chord was accepted")


def test_panel_feed_exposes_both_lean_dictionaries_with_provenance():
    feed = panel.build(ROOT)

    chord_entries = [entry for entry in feed["entries"]
                     if entry["family"] == "shorthand-lean-dictionary"]
    chord_counts = Counter(entry["dictionary_class"] for entry in chord_entries)
    assert len(chord_entries) == 18
    assert chord_counts == {
        "lean-vocabulary": 12,
        "batteries-compression-device": 6,
    }
    chord_family = next(item for item in feed["families"]
                        if item["id"] == "shorthand-lean-dictionary")
    assert chord_family["entry_count"] == 18
    assert chord_family["entries_included"] is True
    for entry in chord_entries:
        path = ROOT / entry["provenance"]["path"]
        line = path.read_text(encoding="utf-8").splitlines()[
            entry["provenance"]["line"] - 1
        ]
        assert entry["variants"][0] in line
        assert entry["dictionary_term"] in line
        assert entry["round_trip_verified"] is None
        assert entry["status"] == "candidate"

    mapping_entries = [entry for entry in feed["entries"]
                       if entry["family"] == "lean-notation-mapping"]
    mapping_counts = Counter(entry["mapping_class"] for entry in mapping_entries)
    grade_counts = Counter(entry["equivalence_grade"] for entry in mapping_entries)
    assert len(mapping_entries) == 22
    assert mapping_counts == {"matrices": 12, "vector_stores": 10}
    assert grade_counts == {"approximate": 11, "exact": 6, "ungraded": 5}
    mapping_family = next(item for item in feed["families"]
                          if item["id"] == "lean-notation-mapping")
    assert mapping_family["entry_count"] == 22
    assert mapping_family["entries_included"] is True
    assert sum(not entry["variants"] for entry in mapping_entries) == 3
    for entry in mapping_entries:
        path = ROOT / entry["provenance"]["path"]
        line = path.read_text(encoding="utf-8").splitlines()[
            entry["provenance"]["line"] - 1
        ]
        assert entry["dictionary_row"] == line.strip()
        assert entry["round_trip_verified"] is None
        assert entry["status"] == "candidate"
