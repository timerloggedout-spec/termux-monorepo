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


-- External controlled-vocabulary layer. Lexical rows retain source status and
-- POS separately from concepts; Linguist review governs every semantic-equivalence assertion.
CREATE TABLE IF NOT EXISTS external_vocabularies (
  vocabulary_id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL REFERENCES sources(source_id),
  title TEXT NOT NULL,
  source_issue INTEGER NOT NULL CHECK(source_issue > 0),
  source_date TEXT NOT NULL,
  source_url TEXT NOT NULL,
  distribution TEXT NOT NULL CHECK(distribution = 'local-only'),
  record_count INTEGER NOT NULL CHECK(record_count >= 0)
);
CREATE TABLE IF NOT EXISTS external_vocabulary_entries (
  entry_id TEXT PRIMARY KEY,
  vocabulary_id TEXT NOT NULL REFERENCES external_vocabularies(vocabulary_id),
  term TEXT NOT NULL,
  lexical_status TEXT NOT NULL CHECK(lexical_status IN ('approved','unapproved')),
  part_of_speech TEXT NOT NULL,
  approved_meaning TEXT,
  approved_alternatives_json TEXT NOT NULL,
  example_ste TEXT,
  example_non_ste TEXT,
  source_page TEXT,
  UNIQUE(vocabulary_id, term, lexical_status, part_of_speech)
);
CREATE INDEX IF NOT EXISTS idx_external_vocabulary_term
  ON external_vocabulary_entries(term);
CREATE INDEX IF NOT EXISTS idx_external_vocabulary_status
  ON external_vocabulary_entries(vocabulary_id, lexical_status);
