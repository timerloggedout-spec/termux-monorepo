# Typed reference registry

registry.json is the canonical template catalogue for experiment, evidence, source, and decision references. docs/schemas/REF-TEMPLATES.schema.json defines the shared record envelope. Each template declares its stable prefix and required metadata keys.

Store records as one versioned JSON object per file under records/. Use stable IDs, SHA-256 content hashes, explicit provenance, and versioned templates. Resolve internal relationships against records in the same registry set. Mark externally resolved targets with an HTTP(S) URI and unresolved targets with a concise resolution note.

The root refTemplates/ directory remains the repository's metadata-first external reference-input lane. This operational record registry is separate by design and lives under config/ref_templates/.

Run python3 scripts/ci/validate_ref_templates.py to validate the catalogue, record envelope, metadata requirements, relationship endpoints, evidence references, and sensitive-field-key exclusions. The validator uses Python's standard library.
