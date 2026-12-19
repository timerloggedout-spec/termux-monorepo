# Research execution contract — THUB-017

This implementation is opt-in and unmerged/undeployed, stacked on PR #1470 at `d2778bcc25966533ccd2f5bc1991aab672fb9cbe`. #1531 is proposal history. Live provider requests, paid fallback, new remote service, native Android validation, and deployment require separate evidence.

## One shared admission boundary

Every inference dispatched by `POST /v1/chat/completions`, including Python/Rust Swarms, traverses `server/admission.py`. Configure `LLM_API_HUB_QUOTA_RECORDS` and optionally `LLM_API_HUB_QUOTA_DB` before starting the hub. Missing, malformed, stale, unverified, exhausted, reset-expired, or cooling-down evidence denies inference. Existing native-provider terms/free-account policy is an additional requirement. Provider fallback remains disabled.

The private JSON source is `{"schema_version": 1, "records": [...]}`. Rows bind exact hub `provider/model`, provider, authenticated account alias, explicit shared scope, `free_account_verified: true`, `evidence_status: "confirmed"`, `horizon: "H0"`, timezone-aware `observed_at`/`reset_at`, and integer `remaining` request units. Optional `remaining_tokens` and `cooldown_until` constrain the same bucket. Money, percentages, public advertisements and trial balances lack request-entitlement status.

`server/quota_observations.publish_observation()` atomically publishes mode-0600 records from existing `scripts.provider_quota_managers.normalize_observation()` output. The credential-owning caller must explicitly verify the authenticated account/free entitlement and exact provider/model binding. A passive unverified scope alone cannot authorize inference. This API leaves provider polling, key loading, and real-account verification to its caller; tests use synthetic verified fixture bindings.

SQLite transactions share allowance by account/provider/scope across agents and models. Durable window identity prevents refreshed or drifting reset timestamps from creating another allowance; a genuinely expired window needs a newly observed record. Unique attempt IDs prevent repeat dispatch. Durable send intent precedes inference. Known unsent failures can release; timeout, crash, cancellation after send, and unknown usage retain conservative charges. Actual integer token usage reconciles when available. HTTP 429 persists cooldown across callers/restarts. Conservative under-admission is preferable to guessed capacity.

## Correlation and existing 3L0 evidence

Top-level JSON or matching `X-Termux-*` headers accept `run_id`, `job_id`, `request_id`, `attempt_id`, `parent_id`, `adapter`, and `source_revision`. Conflicting body/header identifiers are rejected. These are bounded ASCII identifiers; prompt/task content is excluded. Each outbound call uses unique request/attempt IDs, common run/job IDs, parent ancestry and the immutable adapter pin. The hub emits admission and terminal lifecycle events with exact model/provider through existing `TermuxTelemetryLogger`.

Python uses the existing hub client. Rust uses a temporary bounded loopback bridge to the configured hub endpoint alone, preserving hub authorization and adding per-call lineage. Provider routing and independent service execution remain outside the bridge. AdvancedResearch executes genuine hash-verified orchestration in a killable temporary worker with bounded injected dependency facades; upstream SDK parity remains partial.

`scripts/telemetry/research_evidence.py` projects terminal events into the existing `PerformanceLedger`. Sanitized lineage remains in provenance; repeated adapter/hub observations of one attempt are deduplicated. Task dimensions remain null, task outcome `UNKNOWN`, confidence zero, and routing weights unchanged. HTTP 200 confirms transport only; task success requires its own evidence.

## Disable, recover, validate

Preserve the shared database when recovering allowance. Reconcile known unsent reservations with `reconcile(token, actual=0)`; keep sent/ambiguous reservations charged until verified reset evidence. Retry behavior remains explicit, and releases require verified send state.

`research-paper-validation.yml` checks the exact candidate SHA, genuine-source fake-backed hub tests, both repository gates, and a locked Rust-worker/fake-hub job. Receipts bind candidate/workflow revisions, source/fixture hashes and artifact SHA-256 hashes. Linux evidence covers the host; native Android evidence requires its own run. Native issues remain open for implementation/evidence review; generated receipts attest revisions and artifacts, while task correctness, merge and deployment require their own evidence.
