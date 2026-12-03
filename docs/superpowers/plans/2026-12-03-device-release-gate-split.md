# Device-targeted release gate split

**Item:** THUB-018  
**Base:** `master`  
**Branch:** `feat/device-release-evidence-gates-20261203`

## Outcome

Separate portable repository/host checks from target-device release acceptance. Bind each device acceptance receipt to one exact source commit, one exact artifact digest, and one opaque registered device identity. Preserve the existing Termux device control plane and its approval boundaries.

## Verified baseline

- `scripts/ci/termux_smoke.py` runs on Ubuntu Actions and Termux; its report records platform, execution plane, and `is_termux`, while its required checks are portable runtime checks.
- `.github/workflows/termux-smoke.yml` executes on `ubuntu-latest`; its result represents hosted-runner validation.
- `docs/ops/TERMUX-LIVE-BRIDGE.md` defines the bridge manifest; `ops/termux-bridge/current.json` currently reports `stale`, observed 2026-10-22.
- `ops/devices/registry.json` identifies opaque nodes; hardware fingerprints belong in sealed private maps.
- `docs/ops/CONTEXT-RELATIONSHIP-REMOTE-PARITY.md` assigns reproducible builds and deterministic validation to remote CI; Termux is the device-specific failsafe and actuation plane.
- `docs/ops/termux-b160v-hub-runbook.md` defines local health checks and approval boundaries.
- Context Relationship Index manifest is stale (2026-10-26) and reports partial history; source files and GitHub state remain the evidence of record.

## Implementation sequence

1. Add a stdlib-only device evidence validator with explicit target, artifact, source SHA, opaque device ID, physical/emulator class, UTC observation time, and required check results.
2. Add tests for exact binding, invalid schema, missing checks, failed checks, stale/future timestamps, and emulator-vs-physical classification.
3. Add a portable execution-plane marker to the existing smoke JSON/human output; preserve its pass semantics.
4. Document the split in the gate spine and Termux smoke contract. Mark device validation as unperformed by portable smoke.
5. Add a reusable/manual workflow that validates an exact receipt and retains a sanitized verdict.
6. Run focused tests and available repository checks; record physical-device proof as pending until a fresh receipt arrives.
7. Add a device-certified APK promotion caller that validates the exact prerelease asset and evidence archive before publication; retain the reusable workflow for other release callers.

## Acceptance

- A physical-device receipt passes only for the requested device ID, artifact SHA-256, source SHA, freshness window, and all required checks.
- Emulator evidence is classified separately and satisfies emulator targets only.
- Portable smoke reports its actual execution plane and identifies device-release validation as unperformed.
- The validator is deterministic, offline, stdlib-only, and covered by regression tests.
- Public evidence contains opaque device IDs and runtime compatibility fields; private hardware identity remains sealed.
- Existing QUE/QDesk dispatch, device pull queue, SSH pinning, device roles, and operator approvals remain unchanged.

## Explicit exclusions

- Live device commands, installation, package/service changes, tunnel restart, credential changes, or queue dispatch.
- Physical-device certification without a fresh receipt emitted from the target device.
- Release publication changes before caller-specific integration review.
