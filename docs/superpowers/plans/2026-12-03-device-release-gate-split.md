# Device-targeted release gate split

**Item:** THUB-018  
**Base:** `master`  
**Branch:** `feat/device-release-evidence-gates-20261203`

## Outcome

Separate portable repository/host checks from target-device release acceptance. Bind each device acceptance receipt to one exact source commit, one exact artifact digest, and one opaque registered device identity. Preserve the existing Termux device control plane and its approval boundaries.

## Verified baseline

- `scripts/ci/termux_smoke.py` runs on Ubuntu Actions and Termux; its current report records platform and `is_termux`, while its required checks are portable runtime checks.
- `.github/workflows/termux-smoke.yml` executes on `ubuntu-latest`; it is a hosted-runner check, not a physical-device check.
- `docs/ops/TERMUX-LIVE-BRIDGE.md` defines the bridge manifest; `ops/termux-bridge/current.json` currently reports `stale`, observed 2026-10-22.
- `ops/devices/registry.json` identifies opaque nodes; hardware fingerprints belong only in sealed private maps.
- `docs/ops/CONTEXT-RELATIONSHIP-REMOTE-PARITY.md` assigns reproducible builds and deterministic validation to remote CI; Termux remains failsafe and device-specific actuation.
- `docs/ops/termux-b160v-hub-runbook.md` defines local health checks and approval boundaries.
- Context Relationship Index manifest is stale (2026-10-26) and reports partial history; source files and GitHub state remain the evidence of record.

## Implementation sequence

1. Add a stdlib-only device evidence validator with explicit target, artifact, source SHA, opaque device ID, physical/emulator class, UTC observation time, and required check results.
2. Add tests for exact binding, invalid schema, missing checks, failed checks, stale/future timestamps, and emulator receipts presented as physical-device evidence.
3. Add a portable execution-plane marker to the existing smoke JSON/human output; keep its pass semantics unchanged.
4. Document the split in the gate spine and Termux smoke contract. State clearly that CI host success cannot satisfy device acceptance.
5. Run focused tests and available repository checks; record unavailable device proof as pending.
6. Review whether the release workflow can consume the evidence validator under the workflow-write permission boundary. Keep release publication behavior unchanged in this slice unless the existing authority explicitly admits the integration.

## Acceptance

- A physical-device receipt passes only for the requested device ID, artifact SHA-256, source SHA, freshness window, and all required checks.
- Emulator evidence is classified separately and cannot satisfy a physical-device target.
- Portable smoke reports its actual execution plane and never asserts physical-device validation.
- The validator is deterministic, offline, stdlib-only, and covered by regression tests.
- No model name, serial, IMEI, build fingerprint, credential, session, or endpoint enters public evidence.
- Existing QUE/QDesk dispatch, device pull queue, SSH pinning, device roles, and operator approvals remain unchanged.

## Explicit exclusions

- Live device commands, installation, package/service changes, tunnel restart, credential changes, or queue dispatch.
- Physical-device certification without a fresh receipt emitted from the target device.
- Changes to the current release workflow's publication behavior before exact workflow permission and integration review.
