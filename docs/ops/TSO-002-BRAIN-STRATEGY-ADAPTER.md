# TSO-002 — Brain Strategy-Stage Profile Adapter

**Status:** implementation prepared for Brain/QUE and DoE/Routing/Linguist review  
**Proposal:** `adaptive-thinking-style-orchestration`  
**Work item:** `TSO-002`  
**Dependency:** TSO-001, merged through PR #6033  
**Coordination:** FLY-021

## Objective

Provide a pure, deterministic adapter that resolves an exact registered thinking-style profile for Brain's Strategy stage and returns typed treatment metadata. The adapter defines a data contract; Brain remains provider-neutral and non-executing.

## Implemented surface

- `ThinkingStyle`: ten stable identifiers aligned with `THINKING-STYLE-TOURNAMENT.schema.json`.
- `ProfileReference`: exact `profile_id` + `profile_version` identity.
- `ReasoningProfile`: one primary style, up to two ordered secondary styles, and an explicit task-class scope.
- `resolve_strategy_profile`: pure resolver over a caller-supplied immutable catalog.
- `StrategyStageMetadata`: typed Strategy-stage identity, requested/resolved profile, task class, style composition, and resolution disposition.
- `ProfileResolution`: distinguishes a registered selection from a baseline fallback and preserves the fallback reason.

## Resolution contract

1. Validate the requested task-class identifier.
2. Reject duplicate profile references in the supplied catalog.
3. Resolve and validate the exact registered baseline profile.
4. Resolve the requested profile by exact ID and version.
5. Validate profile identifier/version, task-class scope, one-primary-plus-at-most-two-secondary composition, and style uniqueness.
6. Return the requested profile when all checks pass.
7. Select the exact registered baseline when the request is unknown, malformed, or outside its task-class scope.
8. Return a typed error when the baseline is absent, invalid, or outside the requested task class.

An explicit `*` task-class entry makes a profile scope-universal. A profile without a task-class scope is invalid. Profile versions are immutable cohort treatment identities; a changed version is a distinct treatment.

## Brain integration boundary

The standalone `termux-brain` crate exposes the module while preserving `Brain::run`, `BrainInput`, the seven-stage order, `StageBackend`, `PolicyGate`, QUE/QDesk admission, provider routing, and execution semantics. After owner approval, a future host may pass the resolved metadata to its Strategy-stage backend.

The adapter has zero provider, model, tool, network, filesystem, memory, scheduling, admission, or promotion side effects. It receives the profile catalog as an argument; registry loading and lifecycle ownership remain external.

## Validation plan

Run on the exact PR head:

```sh
cargo fmt --manifest-path brain/Cargo.toml -- --check
cargo check --manifest-path brain/Cargo.toml --all-targets
cargo test --manifest-path brain/Cargo.toml
cargo clippy --manifest-path brain/Cargo.toml --all-targets -- -D warnings
```

Eight focused tests cover exact version resolution, unknown-version fallback, task-class mismatch, invalid composition, duplicate catalog identity, invalid baseline, malformed version syntax, and wildcard baseline scope.

## Independent execution gates

Use [TSO Execution Gates](TSO-EXECUTION-GATES.md) as the cross-workstream contract. Brain crate checks and repository CI are device-independent. B160V availability is a separate gate for device-bound integration work; an unavailable device produces a blocked/deferred receipt, while pure adapter tests remain eligible to run.

## Owner review required

- Brain owner: confirm the public type surface and Strategy-stage integration seam.
- QUE/QDesk owner: confirm admission and lifecycle remain outside the adapter.
- DoE/Routing/Linguist owners: confirm style IDs, task-class scope, treatment identity, and metadata alignment.
- Reviewers: inspect the exact PR head and its focused Rust/Brain checks.

This PR is a review candidate. Runtime selection remains observational until the required owners accept the contract and a separately governed cohort is admitted.
