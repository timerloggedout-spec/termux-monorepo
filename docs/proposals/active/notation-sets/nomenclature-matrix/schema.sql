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
CREATE INDEX IF NOT EXISTS idx_labels_concept ON labels(concept_id);
CREATE INDEX IF NOT EXISTS idx_labels_text ON labels(text);
CREATE INDEX IF NOT EXISTS idx_mappings_source ON mappings(source_concept_id);
CREATE INDEX IF NOT EXISTS idx_mappings_target ON mappings(target_concept_id);
CREATE INDEX IF NOT EXISTS idx_architecture_terms_arch ON architecture_terms(arch);
CREATE INDEX IF NOT EXISTS idx_architecture_terms_layer ON architecture_terms(architecture_layer);
CREATE INDEX IF NOT EXISTS idx_architecture_terms_operation ON architecture_terms(canonical_operation_concept_id);
