PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS sources (
  source_id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  url TEXT NOT NULL,
  source_type TEXT NOT NULL,
  authority TEXT NOT NULL,
  verification_status TEXT CHECK(verification_status IS NULL OR verification_status IN ('unverified','partially_verified','verified')),
  discovered_via_source_id TEXT REFERENCES sources(source_id),
  source_note TEXT
);
CREATE TABLE IF NOT EXISTS concepts (
  concept_id TEXT PRIMARY KEY,
  domain_id TEXT NOT NULL,
  preferred_label TEXT NOT NULL,
  definition TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('discovered','candidate','evidence_backed','reviewed','accepted','rejected','deprecated','superseded')),
  version INTEGER NOT NULL CHECK(version > 0)
);
CREATE TABLE IF NOT EXISTS concept_sources (
  concept_id TEXT NOT NULL REFERENCES concepts(concept_id),
  source_id TEXT NOT NULL REFERENCES sources(source_id),
  PRIMARY KEY(concept_id, source_id)
);
CREATE TABLE IF NOT EXISTS labels (
  label_id TEXT PRIMARY KEY,
  concept_id TEXT NOT NULL REFERENCES concepts(concept_id),
  text TEXT NOT NULL,
  label_type TEXT NOT NULL CHECK(label_type IN ('preferred_formal','preferred_plain_language','alternative_synonym','colloquial','ad_hoc','jargon','abbreviation','symbolic_notation','historical','deprecated','misspelling','translation','analogy','near_synonym','related_term','external_identifier','hidden_search_alias')),
  language TEXT NOT NULL,
  audience TEXT NOT NULL,
  register TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('discovered','candidate','evidence_backed','reviewed','accepted','rejected','deprecated','superseded'))
);
CREATE TABLE IF NOT EXISTS label_sources (
  label_id TEXT NOT NULL REFERENCES labels(label_id),
  source_id TEXT NOT NULL REFERENCES sources(source_id),
  PRIMARY KEY(label_id, source_id)
);
CREATE TABLE IF NOT EXISTS mappings (
  mapping_id TEXT PRIMARY KEY,
  source_concept_id TEXT NOT NULL REFERENCES concepts(concept_id),
  target_concept_id TEXT NOT NULL REFERENCES concepts(concept_id),
  relation TEXT NOT NULL CHECK(relation IN ('same_concept_label','exact_match','close_match','broad_match','narrow_match','related_match','explains','analogy_to','translates_to','supersedes','ambiguous_with','contradicts')),
  status TEXT NOT NULL CHECK(status IN ('discovered','candidate','evidence_backed','reviewed','accepted','rejected','deprecated','superseded')),
  confidence REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
  evidence_note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mapping_sources (
  mapping_id TEXT NOT NULL REFERENCES mappings(mapping_id),
  source_id TEXT NOT NULL REFERENCES sources(source_id),
  PRIMARY KEY(mapping_id, source_id)
);
CREATE TABLE IF NOT EXISTS architecture_terms (
  term_record_id TEXT PRIMARY KEY,
  concept_id TEXT NOT NULL REFERENCES concepts(concept_id),
  canonical_operation_concept_id TEXT REFERENCES concepts(concept_id),
  arch TEXT,
  architecture_layer TEXT NOT NULL CHECK(architecture_layer IN ('machine_isa','virtual_isa','compiler_ir','architecture_profile','architecture')),
  mnemonic TEXT,
  encoding TEXT,
  operands TEXT,
  category TEXT,
  source_version TEXT,
  scheduling TEXT,
  main_memory TEXT,
  compute_primitive TEXT,
  isa_size REAL CHECK(isa_size IS NULL OR isa_size >= 0),
  isa_size_unit TEXT,
  isa_size_basis TEXT,
  host_dependent INTEGER CHECK(host_dependent IS NULL OR host_dependent IN (0,1)),
  public_isa INTEGER CHECK(public_isa IS NULL OR public_isa IN (0,1)),
  public_isa_claim INTEGER CHECK(public_isa_claim IS NULL OR public_isa_claim IN (0,1)),
  claim_status TEXT NOT NULL CHECK(claim_status IN ('unverified','partially_verified','verified')),
  mapping_status TEXT NOT NULL CHECK(mapping_status IN ('unmapped','candidate','mapped')),
  status TEXT NOT NULL CHECK(status IN ('discovered','candidate','evidence_backed','reviewed','accepted','rejected','deprecated','superseded')),
  notes TEXT
);
CREATE TABLE IF NOT EXISTS architecture_term_sources (
  term_record_id TEXT NOT NULL REFERENCES architecture_terms(term_record_id),
  source_id TEXT NOT NULL REFERENCES sources(source_id),
  PRIMARY KEY(term_record_id, source_id)
);
CREATE TABLE IF NOT EXISTS architecture_term_field_evidence (
  term_record_id TEXT NOT NULL REFERENCES architecture_terms(term_record_id),
  field_name TEXT NOT NULL CHECK(field_name IN ('definition','encoding','operands','mode_validity','feature_flags')),
  verification_status TEXT NOT NULL CHECK(verification_status IN ('unverified','partially_verified','verified')),
  source_id TEXT REFERENCES sources(source_id),
  source_locator TEXT,
  observed_value_json TEXT,
  evidence_note TEXT NOT NULL CHECK(length(trim(evidence_note)) > 0),
  CHECK (
    (verification_status = 'unverified' AND ((source_id IS NULL AND source_locator IS NULL AND observed_value_json IS NULL) OR (source_id IS NOT NULL AND source_locator IS NOT NULL AND observed_value_json IS NOT NULL)))
    OR
    (verification_status IN ('partially_verified','verified') AND source_id IS NOT NULL AND source_locator IS NOT NULL AND observed_value_json IS NOT NULL)
  ),
  PRIMARY KEY(term_record_id, field_name)
);
CREATE TABLE IF NOT EXISTS lexical_terms (
  term_record_id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL REFERENCES sources(source_id),
  source_file TEXT NOT NULL CHECK(source_file IN ('asdste100_issue9_base.jsonl','asdste100_issue9_technical_words.jsonl')),
  source_row INTEGER NOT NULL CHECK(source_row > 0),
  name TEXT NOT NULL,
  source_status TEXT NOT NULL CHECK(source_status IN ('approved','rejected')),
  part_of_speech TEXT NOT NULL,
  category TEXT NOT NULL,
  matrix_label_type TEXT NOT NULL CHECK(matrix_label_type IN ('preferred_formal','preferred_plain_language','alternative_synonym','colloquial','ad_hoc','jargon','abbreviation','symbolic_notation','historical','deprecated','misspelling','translation','analogy','near_synonym','related_term','external_identifier','hidden_search_alias')),
  matrix_register TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('discovered','candidate','evidence_backed','reviewed','accepted','rejected','deprecated','superseded')),
  mapping_note TEXT NOT NULL,
  source_payload_json TEXT NOT NULL,
  UNIQUE(source_file, source_row)
);
CREATE TABLE IF NOT EXISTS lexical_mappings (
  mapping_id TEXT PRIMARY KEY,
  source_term_record_id TEXT NOT NULL REFERENCES lexical_terms(term_record_id),
  target_term_record_id TEXT REFERENCES lexical_terms(term_record_id),
  target_text TEXT NOT NULL,
  target_source_status TEXT NOT NULL CHECK(target_source_status IN ('approved','rejected')),
  target_part_of_speech TEXT NOT NULL,
  target_category TEXT NOT NULL,
  target_resolution_status TEXT NOT NULL CHECK(target_resolution_status IN ('resolved_to_included_term','unresolved_included_term_set')),
  target_match_basis TEXT NOT NULL CHECK(target_match_basis IN ('casefolded_name_type_category','casefolded_name_and_type','none')),
  relation TEXT NOT NULL CHECK(relation IN ('same_concept_label','exact_match','close_match','broad_match','narrow_match','related_match','explains','analogy_to','translates_to','supersedes','ambiguous_with','contradicts')),
  status TEXT NOT NULL CHECK(status IN ('discovered','candidate','evidence_backed','reviewed','accepted','rejected','deprecated','superseded')),
  confidence REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
  evidence_note TEXT NOT NULL,
  source_id TEXT NOT NULL REFERENCES sources(source_id)
);
CREATE INDEX IF NOT EXISTS idx_labels_concept ON labels(concept_id);
CREATE INDEX IF NOT EXISTS idx_labels_text ON labels(text);
CREATE INDEX IF NOT EXISTS idx_mappings_source ON mappings(source_concept_id);
CREATE INDEX IF NOT EXISTS idx_lexical_terms_name ON lexical_terms(name);
CREATE INDEX IF NOT EXISTS idx_lexical_terms_source ON lexical_terms(source_id, source_file, source_row);
CREATE INDEX IF NOT EXISTS idx_lexical_mappings_source ON lexical_mappings(source_term_record_id);
CREATE INDEX IF NOT EXISTS idx_lexical_mappings_target ON lexical_mappings(target_term_record_id);
CREATE INDEX IF NOT EXISTS idx_mappings_target ON mappings(target_concept_id);
CREATE INDEX IF NOT EXISTS idx_architecture_terms_arch ON architecture_terms(arch);
CREATE INDEX IF NOT EXISTS idx_architecture_terms_layer ON architecture_terms(architecture_layer);
CREATE INDEX IF NOT EXISTS idx_architecture_terms_operation ON architecture_terms(canonical_operation_concept_id);
