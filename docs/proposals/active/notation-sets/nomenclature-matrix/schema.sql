PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS sources (
  source_id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  url TEXT NOT NULL,
  source_type TEXT NOT NULL,
  authority TEXT NOT NULL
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
CREATE INDEX IF NOT EXISTS idx_labels_concept ON labels(concept_id);
CREATE INDEX IF NOT EXISTS idx_labels_text ON labels(text);
CREATE INDEX IF NOT EXISTS idx_mappings_source ON mappings(source_concept_id);
CREATE INDEX IF NOT EXISTS idx_mappings_target ON mappings(target_concept_id);


-- External controlled vocabulary layer. The canonical seed owns metadata;
-- the lexical payload is imported into Termux-local storage under its rights record.
CREATE TABLE IF NOT EXISTS vocabularies (
  vocabulary_id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL REFERENCES sources(source_id),
  concept_id TEXT NOT NULL REFERENCES concepts(concept_id),
  title TEXT NOT NULL,
  edition TEXT NOT NULL,
  release_date TEXT NOT NULL,
  language TEXT NOT NULL,
  source_pdf_sha256 TEXT,
  source_pdf_size_bytes INTEGER CHECK(source_pdf_size_bytes IS NULL OR source_pdf_size_bytes >= 0),
  count_check TEXT CHECK(count_check IN ('passed','diagnostic')),
  expected_approved_words INTEGER NOT NULL CHECK(expected_approved_words >= 0),
  expected_unapproved_words INTEGER NOT NULL CHECK(expected_unapproved_words >= 0),
  local_store TEXT NOT NULL,
  distribution TEXT NOT NULL CHECK(distribution = 'local-only'),
  rights_record TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vocabulary_entries (
  entry_id TEXT PRIMARY KEY,
  vocabulary_id TEXT NOT NULL REFERENCES vocabularies(vocabulary_id),
  term TEXT NOT NULL,
  display_term TEXT NOT NULL,
  lexical_status TEXT NOT NULL CHECK(lexical_status IN ('approved','unapproved')),
  part_of_speech TEXT NOT NULL,
  approved_meaning TEXT,
  meaning_or_alternatives TEXT,
  approved_alternatives_json TEXT NOT NULL,
  example_ste TEXT,
  example_non_ste TEXT,
  pdf_page INTEGER,
  page_label TEXT,
  rights_basis TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_vocabulary_entries_term
  ON vocabulary_entries(term);
CREATE INDEX IF NOT EXISTS idx_vocabulary_entries_status
  ON vocabulary_entries(vocabulary_id, lexical_status);
