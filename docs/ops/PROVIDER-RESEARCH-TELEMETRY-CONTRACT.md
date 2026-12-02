# Provider-research telemetry contract

This contract describes the bounded provider-research contribution path (`MSM-012`) and how one attempt is folded into existing evidence surfaces. It documents an existing fan-out; it does **not** create a new ledger, grant provider admission, change routing, or authorize dispatch.

## One attempt, one canonical stamp

The canonical, redacted attempt record is written to `experiments/doe/routed-dispatch/stamps/<safe-dispatch-id>.json` by [`scripts/ops/provider_research_contribution.py`](../../scripts/ops/provider_research_contribution.py) through [`scripts/dispatch/stamp_fanout.py`](../../scripts/dispatch/stamp_fanout.py). The stamp is the replayable source for the fan-out. The 3L0, MoneyBall, EXPERIMENT, and desk-feed records are separate projections with their own identifiers and purposes; a shared `dispatch_id` is a join key, not a unified ledger.

A call event is `provider-observation/v1`. The fan-out validates and rebuilds it from an allowlist; fields outside that contract are discarded.

## `provider-observation/v1` fields

| Field | Shape and meaning |
|---|---|
| `schema` | Required fixed value `provider-observation/v1`. |
| `event_id` | Required lowercase SHA-256 hex ID; deterministically binds task, attempt, stage, provider, and model. |
| `provider_id`, `model_id` | Required non-empty identities; each must match the outer stamp. Model identity is retained verbatim. |
| `request_id` | Required nullable, scrubbed provider request/response ID; unsafe values become `null`. |
| `started_at`, `ended_at` | Required timezone-aware timestamps normalized to UTC. `ended_at` is also the stamp time. |
| `latency_ms` | Required non-negative integer measured locally around the provider call. |
| `http_status` | Nullable integer from 100–599; missing or invalid remains `null`. |
| `outcome` | Required `success` or `failure`. |
| `error_class` | Nullable fixed classification: `provider_not_admitted`, `provider_policy_invalid`, `provider_gate_blocked`, `provider_unconfigured`, `upstream_rate_limited`, `upstream_auth_error`, `upstream_redirect`, `upstream_error`, `upstream_unreachable`, `upstream_invalid_response`, `upstream_model_mismatch`, `invalid_research_output`, `verification_rejected`, `reported_nonzero_cost`, `contribution_output_unavailable`, or `invoke_failed`. Arbitrary provider error text is not retained. |
| `retry_count` | Required integer from 0–10. This controller currently makes no automatic retries, so its emitted value is 0. |
| `retry_after_seconds` | Optional integer from 0–86,400, retained only when valid. It is evidence, not an instruction to retry. |
| `input_tokens`, `output_tokens`, `total_tokens`, `quota_tokens` | Optional non-negative integers. Missing or invalid readings are omitted; they are never replaced with zero. The current producer normalizes input, output, and total tokens; it does not establish account quota tokens. |
| `usage_cost` | Optional finite non-negative number. An explicit zero remains zero; missing or invalid cost remains unknown. |
| `cost_currency`, `cost_source` | Optional with a valid cost. Currency must be a three-letter uppercase code; source is `provider_reported`, `independently_priced`, or `unknown`. |
| `provider_metrics` | Optional map of safe metric names to `{value, provenance: "provider_reported"}`. Non-numeric values and names indicating prompts, completions, headers, credentials, or secrets are discarded. The current producer does not populate this map. |
| `quota` | Required status (`observed`, `documented`, `unknown`, `stale`, or `error`) plus `remaining`, `unit`, and `reset_at`. The shared sanitizer always sets those three sensitive/bucket-specific values to `null` and labels the source `private_or_not_observed`. |

The validator lives in `_safe_provider_observation()` in `scripts/dispatch/stamp_fanout.py`; this is the executable allowlist. The provider-research call path itself is in `_usage_from_response()` and `_call()` in `scripts/ops/provider_research_contribution.py`.

## `provider-research-contribution/v1` evidence

The canonical stamp retains a bounded structured contribution envelope:

| Field | Meaning and bounds |
|---|---|
| `schema` | Fixed value `provider-research-contribution/v1`. |
| `task_id`, `attempt_id` | Task identity and per-run attempt identity. The attempt ID is a random UUID-hex value. |
| `source_bundle_sha256` | SHA-256 of the pinned public-source bundle. |
| `writer_candidate_id`, `verifier_candidate_id` | Exact planner-selected candidates; the verifier must be a different independently admitted provider. |
| `stage` | `author` or `verifier`; each stage is one provider call. |
| `stage_status` | `completed` or `failed`. |
| `verification_status` | `not_started`, `needs_review`, or `cross_provider_supported`. |
| `contribution_id`, `parent_contribution_id` | Nullable SHA-256 identifiers. A contribution ID is issued only for fully supported cross-provider results; a parent ID links a permitted follow-up. |
| `reference_only` | Boolean evidence designation preserved from the candidate catalog. `true` remains research-only and does not imply an executable endpoint. |
| `claim_ids` | At most 12 bounded claim identifiers. |
| `claims` | At most 12 normalized claim objects `{claim_id, text, source_ids, redactions}`; text is scrubbed and bounded, and only supported verifier-stage claims are retained in the canonical stamp. The author stage retains IDs, not raw completion text. |
| `verification` | `null` or a bounded `{overall, claims}` result; each claim verdict is `supported`, `contradicted`, or `insufficient`. |
| `output_attestation` | Explicitly states that cross-provider review is not a cryptographic signature. |

The canonical stamp also carries the stable dispatch key, event time, provider/model/role, request reference, workflow run ID **and attempt** when available, exact baseline/candidate HEAD SHA, outcome, quota cost class, compact usage summary, and selection basis. It stores no raw prompt, completion, arbitrary response body, or private credential.

Stable identities are implemented in the controller: `event_id` is the SHA-256 of canonical task/attempt/stage/provider/model identity; `dispatch_id` is derived from the contribution key, attempt ID, and stage; the contribution key binds task, source-bundle hash, writer, and verifier. Preserve the generated IDs rather than reconstructing them from display labels. Run ID and attempt are distinct because workflow reruns can reuse a run ID.

## Projection map

| Surface | Record grain and mapping | Boundary |
|---|---|---|
| Canonical stamp | One redacted stamp per author or verifier attempt in `experiments/doe/routed-dispatch/stamps/`. It retains the full allowlisted observation and the bounded contribution evidence. | Replayable fan-out source; not an account-quota ledger. |
| 3L0 | One append-only `3l0-intake/v1` dispatch row in `ops/3l0/intake.jsonl`. Carries provider/model, dispatch/run/request/outcome/selection, `usage{tokens_in,tokens_out,latency_ms,retries}`, quota pool/slice/cost class, the full safe `provider_observation`, and a compact `provider_research` reference. | A dispatch-evidence intake; scoring remains governed by the 3L0 fold rules. |
| MoneyBall | One `moneyball-plane/v2` record in `ops/moneyball/routed-dispatch/`. It adds the same full safe observation and compact research reference to the declared deterministic score. The five axes are the existing routing rubric, not provider-quality measurements; unidentified quantities remain `null`. | A decision score, not a usage ledger, wallet, or provider entitlement. |
| DoE EXPERIMENT | One `schema_version: "1.0"` record in `experiments/doe/routed-dispatch/records/`. It records the treatment/run/evidence summary, maps `completed` to `passed` and `failed` to `failed`, and carries the full safe observation plus compact research reference. | The strict [`EXPERIMENT.schema.json`](corpus/EXPERIMENT.schema.json) now explicitly declares the emitted routed-dispatch context and telemetry extension; the record version remains `1.0`. |
| Desk-feed carrier | One `provider_usage[]` row under the `routed-dispatch` traversal in `ops/challenge/desk-feed.json`. Carries provider/model/workflow/session/state, a compact usage summary, and the same safe observation and compact research reference. | A feed carrier/projection; it is not an additional source ledger. |

For 3L0, MoneyBall, EXPERIMENT, and the desk-feed row, `provider_research` is a compact reference: schema, task/attempt/source hash, candidate IDs, stage/verification state, contribution/parent IDs, and `reference_only`. Claim text and detailed verification stay in the canonical redacted stamp rather than being copied to every surface.

MoneyBall v2 remains open to unrelated additional properties, but explicitly types both telemetry fields with the same `$defs` used by EXPERIMENT. The sanitizing allowlist is implemented in `stamp_fanout.py`; the focused regression test validates emitted MoneyBall and EXPERIMENT records against those schemas. 3L0 and the desk-feed carrier have no separate JSON Schema in this repository; their executable projection shapes are in `stamp_fanout.py` and their plane contracts.

## Usage and quota semantics

The controller's initial stamp envelope marks `usage.status` `measured` when any input/output/total token count is present, but `usage.value` is specifically `total_tokens`. The sanitized canonical stamp currently marks its summary measured only when `total_tokens` exists; otherwise it says `not_established`. Input/output counts remain in the observation and 3L0 row, where the consumption builder can sum numeric sides per dispatch. A valid explicit zero cost is preserved and classified `free-tier`; a positive reported cost is `metered` and stops the author/verifier chain; absent or invalid cost stays `unknown`.

When `total_tokens` is present, the provider-research summary labels its `usage.source` `provider_reported`. The quota consumption series can count numeric 3L0 token fields as per-call consumption and deduplicates rows by `dispatch_id`; this does not turn them into an account balance or prove an entitlement. The top-level stamp quota pool label and cost class are not a reservation. No private account balance, reset, unit, pool/slice headroom, or atomic reservation is emitted; no probe ledger or quota entitlement is updated by this path. See the [quota usage contract](QUOTA-USAGE-RECORDS.md) and [quota registry contract](QUOTA-REGISTRY.md) for separate source semantics.

## Privacy and evidence limits

- Raw prompts, completions, arbitrary provider errors, API headers, credentials, and response bodies are not persisted.
- Request IDs are scrubbed and nulled if they fail the safe allowlist; provider error text is replaced by a fixed class.
- Per-account quota remaining, reset, unit, and private account/project references are nulled at the shared boundary. A quota status alone is not a balance.
- Provider-reported cost and tokens are observations, not independently verified billing data. Unknown stays unknown; zero is asserted only when explicitly returned as valid zero.
- A hash proves identity/integrity of the local evidence bundle, not truth of a provider claim. A cross-provider verifier is not a signature or ground truth.
- `REFERENCE_ONLY` remains eligible as a pinned research source to harvest, but never becomes runtime-eligible by being copied into telemetry.

## Validation and live status

`tests/test_provider_research_contribution.py` exercises planning, mocked provider responses, stop conditions, concurrency, and sanitized stamp construction. `tests/test_stamp_fanout.py` exercises temporary-directory fan-out, idempotency, redaction, and projection fields; `tests/test_experiment_schema_extension.py` checks schema compatibility. These are offline contract tests, not provider calls.

The current repository state does **not** prove an MSM-012 live provider call, production dispatch, or persisted provider-research telemetry fold. The path remains fail-closed while exact-policy admission has zero candidates and its release-receipt provenance gate is not trusted; no task manifest is present in `docs/ops/provider-research/tasks/` in this checkout. Existing catalog-refresh workflow runs are separate evidence and do not establish live inference for this controller. Any future live pilot requires the existing admission/provenance gates and its own attributable run/attempt artifact.
