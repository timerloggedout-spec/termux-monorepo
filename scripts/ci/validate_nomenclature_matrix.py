#!/usr/bin/env python3
"""Validate the nomenclature equivalency seed without network access."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "docs/proposals/active/notation-sets/nomenclature-matrix/seed.json"
LABEL_TYPES = {
    "preferred_formal", "preferred_plain_language", "alternative_synonym",
    "colloquial", "ad_hoc", "jargon", "abbreviation", "symbolic_notation",
    "historical", "deprecated", "misspelling", "translation", "analogy",
    "near_synonym", "related_term", "external_identifier", "hidden_search_alias",
}
RELATIONS = {
    "same_concept_label", "exact_match", "close_match", "broad_match",
    "narrow_match", "related_match", "explains", "analogy_to",
    "translates_to", "supersedes", "ambiguous_with", "contradicts",
}
STATUSES = {"discovered", "candidate", "evidence_backed", "reviewed", "accepted", "rejected", "deprecated", "superseded"}
SOURCE_VERIFICATION_STATUSES = {"unverified", "partially_verified", "verified"}
ARCHITECTURE_LAYERS = {"machine_isa", "virtual_isa", "compiler_ir", "architecture_profile", "architecture"}
ARCHITECTURE_MAPPING_STATUSES = {"unmapped", "candidate", "mapped"}
LEXICAL_SOURCE_FILES = {"asdste100_issue9_base.jsonl", "asdste100_issue9_technical_words.jsonl"}
LEXICAL_SOURCE_STATUSES = {"approved", "rejected"}
LEXICAL_TARGET_RESOLUTION = {"resolved_to_included_term", "unresolved_included_term_set"}
LEXICAL_TARGET_MATCH_BASIS = {"casefolded_name_type_category", "casefolded_name_and_type", "none"}
X86_TERM_PREFIX = "x86-instr-x86csv-c638bbba-"
X86_EVIDENCE_FIELDS = {"definition", "encoding", "operands", "mode_validity", "feature_flags"}

def validate(data):
    errors = []
    if data.get("schema_version") != 2:
        errors.append("schema_version must be 2")
    sources = data.get("sources", [])
    concepts = data.get("concepts", [])
    labels = data.get("labels", [])
    mappings = data.get("mappings", [])
    architecture_terms = data.get("architecture_terms", [])
    architecture_term_field_evidence = data.get("architecture_term_field_evidence", [])
    lexical_terms = data.get("lexical_terms", [])
    lexical_mappings = data.get("lexical_mappings", [])
    if not isinstance(architecture_term_field_evidence, list):
        errors.append("architecture_term_field_evidence must be a list")
        architecture_term_field_evidence = []
    source_ids = [x.get("source_id") for x in sources]
    concept_ids = [x.get("concept_id") for x in concepts]
    label_ids = [x.get("label_id") for x in labels]
    mapping_ids = [x.get("mapping_id") for x in mappings]
    architecture_term_ids = [x.get("term_record_id") for x in architecture_terms]
    lexical_term_ids = [x.get("term_record_id") for x in lexical_terms]
    lexical_mapping_ids = [x.get("mapping_id") for x in lexical_mappings]
    for name, ids in (
        ("source", source_ids),
        ("concept", concept_ids),
        ("label", label_ids),
        ("mapping", mapping_ids),
        ("architecture term", architecture_term_ids),
        ("lexical term", lexical_term_ids),
        ("lexical mapping", lexical_mapping_ids),
    ):
        if None in ids or len(ids) != len(set(ids)):
            errors.append(f"{name} IDs must be present and unique")
    source_set, concept_set, lexical_term_set = set(source_ids), set(concept_ids), set(lexical_term_ids)
    for source in sources:
        if not all(source.get(key) for key in ("title", "url", "source_type", "authority")):
            errors.append(f"source {source.get('source_id')} missing required metadata")
        if source.get("verification_status") is not None and source.get("verification_status") not in SOURCE_VERIFICATION_STATUSES:
            errors.append(f"source {source.get('source_id')} has invalid verification_status")
        parent = source.get("discovered_via_source_id")
        if parent is not None and (parent not in source_set or parent == source.get("source_id")):
            errors.append(f"source {source.get('source_id')} references invalid discovery source")
    for concept in concepts:
        if not all(concept.get(key) for key in ("domain_id", "preferred_label", "definition")):
            errors.append(f"concept {concept.get('concept_id')} missing required fields")
        if concept.get("status") not in STATUSES or not isinstance(concept.get("version"), int) or concept.get("version", 0) < 1:
            errors.append(f"concept {concept.get('concept_id')} has invalid status/version")
        if not set(concept.get("source_ids", [])).issubset(source_set):
            errors.append(f"concept {concept.get('concept_id')} references unknown sources")
    for label in labels:
        if label.get("concept_id") not in concept_set:
            errors.append(f"label {label.get('label_id')} references unknown concept")
        if label.get("label_type") not in LABEL_TYPES or label.get("status") not in STATUSES:
            errors.append(f"label {label.get('label_id')} has invalid type/status")
        if not all(label.get(key) for key in ("text", "language", "audience", "register")):
            errors.append(f"label {label.get('label_id')} missing label metadata")
        if not set(label.get("source_ids", [])).issubset(source_set):
            errors.append(f"label {label.get('label_id')} references unknown sources")
    for mapping in mappings:
        if mapping.get("source_concept_id") not in concept_set or mapping.get("target_concept_id") not in concept_set:
            errors.append(f"mapping {mapping.get('mapping_id')} references unknown concept")
        if mapping.get("relation") not in RELATIONS or mapping.get("status") not in STATUSES:
            errors.append(f"mapping {mapping.get('mapping_id')} has invalid relation/status")
        if not isinstance(mapping.get("confidence"), (int, float)) or isinstance(mapping.get("confidence"), bool) or not 0 <= mapping.get("confidence", -1) <= 1:
            errors.append(f"mapping {mapping.get('mapping_id')} confidence must be within [0,1]")
        if not mapping.get("evidence_note") or not set(mapping.get("source_ids", [])).issubset(source_set):
            errors.append(f"mapping {mapping.get('mapping_id')} needs evidence note and valid sources")
        if mapping.get("relation") == "exact_match" and mapping.get("status") == "accepted" and not mapping.get("source_ids"):
            errors.append(f"accepted exact mapping {mapping.get('mapping_id')} requires evidence")
    for term in architecture_terms:
        term_id = term.get("term_record_id")
        if term.get("concept_id") not in concept_set:
            errors.append(f"architecture term {term_id} references unknown concept")
        operation_id = term.get("canonical_operation_concept_id")
        if operation_id is not None and operation_id not in concept_set:
            errors.append(f"architecture term {term_id} references unknown canonical operation concept")
        if term.get("architecture_layer") not in ARCHITECTURE_LAYERS:
            errors.append(f"architecture term {term_id} has invalid architecture_layer")
        if term.get("claim_status") not in SOURCE_VERIFICATION_STATUSES:
            errors.append(f"architecture term {term_id} has invalid claim_status")
        if term.get("mapping_status") not in ARCHITECTURE_MAPPING_STATUSES or term.get("status") not in STATUSES:
            errors.append(f"architecture term {term_id} has invalid mapping/status")
        size = term.get("isa_size")
        if size is not None and (not isinstance(size, (int, float)) or isinstance(size, bool) or size < 0):
            errors.append(f"architecture term {term_id} isa_size must be a non-negative number or null")
        for field in ("host_dependent", "public_isa", "public_isa_claim"):
            value = term.get(field)
            if value is not None and not isinstance(value, bool):
                errors.append(f"architecture term {term_id} {field} must be boolean or null")
        if not set(term.get("source_ids", [])).issubset(source_set):
            errors.append(f"architecture term {term_id} references unknown sources")

    x86_term_ids = {
        term.get("term_record_id") for term in architecture_terms
        if term.get("term_record_id", "").startswith(X86_TERM_PREFIX)
    }
    evidence_pairs = set()
    for assertion in architecture_term_field_evidence:
        if not isinstance(assertion, dict):
            errors.append("architecture-term field evidence entries must be objects")
            continue
        term_id = assertion.get("term_record_id")
        field = assertion.get("field")
        status = assertion.get("verification_status")
        source_id = assertion.get("source_id")
        locator = assertion.get("source_locator")
        observed = assertion.get("observed_value")
        pair = (term_id, field)
        if term_id not in x86_term_ids:
            errors.append(f"architecture-term field evidence references non-x86 or unknown term {term_id}")
        if field not in X86_EVIDENCE_FIELDS:
            errors.append(f"architecture-term field evidence for {term_id} has invalid field {field}")
        if pair in evidence_pairs:
            errors.append(f"architecture-term field evidence duplicates {term_id}/{field}")
        evidence_pairs.add(pair)
        if status not in SOURCE_VERIFICATION_STATUSES:
            errors.append(f"architecture-term field evidence for {term_id}/{field} has invalid status")
        if not isinstance(assertion.get("evidence_note"), str) or not assertion.get("evidence_note", "").strip():
            errors.append(f"architecture-term field evidence for {term_id}/{field} needs an evidence note")
        if status == "unverified":
            has_source = source_id is not None
            has_locator = locator is not None
            has_observation = observed is not None
            if not (has_source == has_locator == has_observation):
                errors.append(f"open architecture-term field evidence for {term_id}/{field} must keep source, locator, and observation together")
            if has_source and (source_id not in source_set or not isinstance(locator, str) or not locator.strip()):
                errors.append(f"open architecture-term field evidence for {term_id}/{field} has an invalid source or locator")
        elif status in {"verified", "partially_verified"}:
            if source_id not in source_set or not isinstance(locator, str) or not locator.strip() or observed is None:
                errors.append(f"supported architecture-term field evidence for {term_id}/{field} needs source, locator, and observed value")
    expected_evidence_pairs = {(term_id, field) for term_id in x86_term_ids for field in X86_EVIDENCE_FIELDS}
    if evidence_pairs != expected_evidence_pairs:
        errors.append(
            "architecture_term_field_evidence must contain exactly one assertion for each of the five fields on every x86 term "
            f"({len(expected_evidence_pairs - evidence_pairs)} missing, {len(evidence_pairs - expected_evidence_pairs)} unexpected)"
        )

    lexical_term_by_id = {term.get("term_record_id"): term for term in lexical_terms}
    source_rows = set()
    for term in lexical_terms:
        term_id = term.get("term_record_id")
        source_file = term.get("source_file")
        source_record = term.get("source_record")
        source_row = term.get("source_row")
        source_id = term.get("source_id")
        required = ("name", "source_status", "part_of_speech", "category", "matrix_label_type", "matrix_register", "mapping_note")
        if not all(term.get(key) not in (None, "") for key in required):
            errors.append(f"lexical term {term_id} missing required metadata")
        if source_file not in LEXICAL_SOURCE_FILES:
            errors.append(f"lexical term {term_id} has invalid source_file")
        if not isinstance(source_row, int) or isinstance(source_row, bool) or source_row < 1:
            errors.append(f"lexical term {term_id} source_row must be a positive integer")
        else:
            row_key = (source_file, source_row)
            if row_key in source_rows:
                errors.append(f"lexical term {term_id} duplicates a source row")
            source_rows.add(row_key)
        if source_id not in source_set or set(term.get("source_ids", [])) != {source_id}:
            errors.append(f"lexical term {term_id} must reference its source record")
        if term.get("source_status") not in LEXICAL_SOURCE_STATUSES:
            errors.append(f"lexical term {term_id} has invalid source_status")
        if term.get("matrix_label_type") not in LABEL_TYPES or term.get("status") not in STATUSES:
            errors.append(f"lexical term {term_id} has invalid matrix label/status")
        if term.get("status") != "candidate":
            errors.append(f"lexical term {term_id} must remain candidate")
        if not isinstance(source_record, dict):
            errors.append(f"lexical term {term_id} requires its source_record payload")
            continue
        for field, source_field in (("name", "name"), ("source_status", "status"), ("part_of_speech", "type_"), ("category", "category")):
            if term.get(field) != source_record.get(source_field):
                errors.append(f"lexical term {term_id} does not preserve source field {source_field}")
        if source_file == "asdste100_issue9_technical_words.jsonl":
            expected = ("jargon", "technical")
            if term.get("source_status") != "approved" or term.get("part_of_speech") not in {"TN", "TV"}:
                errors.append(f"lexical term {term_id} has inconsistent technical-word classification")
        elif term.get("source_status") == "approved":
            expected = ("preferred_plain_language", "plain_language")
        elif source_record.get("alternatives"):
            expected = ("alternative_synonym", "non_ste")
        else:
            expected = ("related_term", "non_ste")
        if (term.get("matrix_label_type"), term.get("matrix_register")) != expected:
            errors.append(f"lexical term {term_id} has inconsistent Matrice label/register mapping")

    for mapping in lexical_mappings:
        mapping_id = mapping.get("mapping_id")
        source_term_id = mapping.get("source_term_record_id")
        target_term_id = mapping.get("target_term_record_id")
        source_term = lexical_term_by_id.get(source_term_id)
        if source_term is None:
            errors.append(f"lexical mapping {mapping_id} references unknown source term")
            continue
        if source_term.get("source_file") != "asdste100_issue9_base.jsonl" or source_term.get("source_status") != "rejected":
            errors.append(f"lexical mapping {mapping_id} source must be a rejected base term")
        if mapping.get("relation") not in RELATIONS or mapping.get("status") not in STATUSES:
            errors.append(f"lexical mapping {mapping_id} has invalid relation/status")
        if mapping.get("status") != "candidate" or mapping.get("relation") != "related_match":
            errors.append(f"lexical mapping {mapping_id} must remain a candidate related_match")
        confidence = mapping.get("confidence")
        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
            errors.append(f"lexical mapping {mapping_id} confidence must be within [0,1]")
        if not mapping.get("evidence_note") or not set(mapping.get("source_ids", [])).issubset(source_set):
            errors.append(f"lexical mapping {mapping_id} needs evidence note and valid sources")
        if mapping.get("source_ids") != [source_term.get("source_id")]:
            errors.append(f"lexical mapping {mapping_id} must cite its source term's dataset")
        alternative = next((
            item for item in (source_term.get("source_record", {}).get("alternatives") or [])
            if item.get("name") == mapping.get("target_text")
            and item.get("status") == mapping.get("target_source_status")
            and item.get("type_") == mapping.get("target_part_of_speech")
            and item.get("category") == mapping.get("target_category")
        ), None)
        if alternative is None:
            errors.append(f"lexical mapping {mapping_id} is absent from the source alternatives")
        if mapping.get("target_source_status") != "approved":
            errors.append(f"lexical mapping {mapping_id} target must preserve approved source status")
        if target_term_id is None:
            if mapping.get("target_resolution_status") != "unresolved_included_term_set" or mapping.get("target_match_basis") != "none":
                errors.append(f"lexical mapping {mapping_id} has inconsistent unresolved-target metadata")
        else:
            target_term = lexical_term_by_id.get(target_term_id)
            if target_term is None:
                errors.append(f"lexical mapping {mapping_id} references unknown target term")
                continue
            if target_term.get("source_status") != "approved" or target_term.get("name", "").casefold() != mapping.get("target_text", "").casefold() or target_term.get("part_of_speech") != mapping.get("target_part_of_speech"):
                errors.append(f"lexical mapping {mapping_id} target does not match the source name/type")
            expected_basis = "casefolded_name_type_category" if target_term.get("category") == mapping.get("target_category") else "casefolded_name_and_type"
            if mapping.get("target_resolution_status") != "resolved_to_included_term" or mapping.get("target_match_basis") != expected_basis:
                errors.append(f"lexical mapping {mapping_id} has inconsistent resolved-target metadata")

    return errors


def main():
    try:
        data = json.loads(SEED.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot load seed: {exc}", file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    resolved = sum(mapping.get("target_term_record_id") is not None for mapping in data.get("lexical_mappings", []))
    print(
        f"OK: {len(data['concepts'])} concepts, {len(data['labels'])} labels, "
        f"{len(data['mappings'])} mappings, {len(data['architecture_terms'])} architecture terms, "
        f"{len(data.get('lexical_terms', []))} lexical terms, "
        f"{len(data.get('lexical_mappings', []))} lexical mappings ({resolved} resolved), "
        f"{len(data['sources'])} sources (lifecycle statuses preserved)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
