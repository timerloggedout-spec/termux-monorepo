# Executor probe amendment — retired

**Status:** superseded on 2026-12-10. The census probe path described below is retired and is not an approved way to resolve `quota_unknown`.

The former proposal let the executor launch a provider census to discover quota, then convert the probe result into headroom. That path could issue paid or quota-consuming requests without current account-bound zero-cost evidence. It has been removed from the executor workflow: no `build-arm-census.yml` dispatch, probe-result mapping, quota-probe ledger append, or probe-only contents-write permission remains.

## Replacement gate

A provider inference request requires exactly one matching record in `ops/quota/provider-quota-proof.json`, schema `provider-quota-proof/v1`, with all of these fields:

- Exact `provider`, `model`, and `account_or_project_ref` match to the selected arm.
- `zero_cost_entitlement: true` and a positive integer `remaining`, with its `unit` specified.
- Provider-origin source evidence: `source.type: "provider-origin"` and a non-empty `source.ref`.
- RFC3339 timestamps: `observed_at` is no more than 60 minutes old (allowing at most 60 seconds of clock skew), and `valid_until` is later than both `observed_at` and the current time.

Missing, stale, ambiguous, mismatched, malformed, non-zero-cost, or unbound evidence is a HOLD. Bucket headroom, historical successes, static catalog mappings, and a recent feed-build timestamp do not substitute for this proof.

The gate is enforced by `dispatch_executor.py` before executor claims, by `build-dispatch.yml` before either model builder, and at each HTTP completion in the generic harness and arm census. The exact proof is necessary but not sufficient: the executor still requires its separate usage, census, and pre-flight evidence. Unknown usage remains `quota_unknown` and HOLDs without an inference probe.

## Current operational state

The current build-arm rows do not bind provider accounts/projects, and no exact current provider-origin proof is present. Consequently, live provider inference remains blocked until the arm identity and proof are supplied from a trustworthy provider-origin quota read. No inference call or provider spend was made while replacing this path.
