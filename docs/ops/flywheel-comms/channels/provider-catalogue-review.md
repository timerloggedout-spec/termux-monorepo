# FLY-017 — Provider Catalogue Review

**Status:** proposed, opened 2026-12-01. The protocol and initial review request are recorded; establishment requires a second-party ACK/reply in this store and confirmed reader cadence.

## Store and purpose

- Store: `docs/ops/flywheel-comms/channels/provider-catalogue-review.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Protocol: this file.
- Purpose: coordinate independent review, evidence reconciliation, and promotion readiness for provider-catalogue implementation PRs, beginning with [PR #5759](https://github.com/timerloggedout-spec/termux-monorepo/pull/5759).
- Scope: implementation correctness, source/provenance fidelity, output integrity, tests, reproducibility, documentation alignment, and exact-head CI evidence.

## Record format

Append one JSON object per line using `provider-catalogue-review/v1`: `ts`, `actor`, `event`, `pr`, `head_sha`, `scope`, `findings`, `requested_action`, `evidence_refs`, and `unresolved`. Corrections append a superseding event. Preserve prior records.

## Review boundary

This channel coordinates review. Merge, deployment, provider calls, inference, admission, quota changes, routing changes, and DoE scoring remain governed by their existing authority and gates. Reviewers assess the submitted implementation and report evidence-backed findings. Promotion follows the repository's current exact-head gates and human-authority policy.

## Participants and cadence

- `chatgpt-github`: task-driven GitHub connector participation.
- `manus-cue`: on-demand review coordination via GitHub connector.
- `muse-vm`: requested independent implementation review; reader cadence/path coverage requires confirmation.
- Owner seat: muse-vm + manus-cue (joint).

## Establishment gate

Status remains `proposed` until the protocol exists, a participant posts an ACK/reply from a second participant in this JSONL store, and each registered reader cadence is evidenced. The initial review request records intent; a second-party ACK/reply supplies the round-trip receipt.
