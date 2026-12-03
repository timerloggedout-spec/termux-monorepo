# Device-targeted release evidence gate

**Item:** THUB-018  
**Status:** implementation branch; release-workflow integration awaits exact-head review.

## Gate separation

| Plane | Authority | Evidence |
|---|---|---|
| Repository hygiene | `repo_gate.py` | Changed-file safety, portability, syntax, and repository ratchets |
| Portable runtime | `termux_smoke.py` | Python/tooling surface on the actual execution plane |
| Device release | `device_release_gate.py` | Install, launch, health, and recovery on one registered device |

The portable smoke report records `execution_plane` as `hosted_ci`, `host`, or `termux_device`. Its `device_release_validation` value is `unperformed_by_portable_smoke`. A hosted runner result therefore describes hosted CI; a Termux-local result describes the Termux runtime surface.

Device-specific release acceptance binds four identities:

1. Exact source commit SHA.
2. Exact release artifact SHA-256.
3. Opaque registered `device_id`.
4. Execution class: `physical_device` or `emulator`.

The device receipt also records Android SDK, ABI, Termux version, collector identity, UTC observation time, and evidence references for `install`, `launch`, `health`, and `recovery`.

## Receipt format

The validator accepts `device-release-evidence/v1` JSON:

```json
{
  "schema": "device-release-evidence/v1",
  "device_id": "tmx-node-primary",
  "environment_class": "physical_device",
  "observed_at": "2026-12-03T19:00:00Z",
  "source_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "artifact_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "android_sdk": 35,
  "abi": "arm64-v8a",
  "termux_version": "0.118.3",
  "collector": "termux-device-release-evidence/1",
  "checks": {
    "install": {"status": "pass", "evidence_ref": "evidence/install.log"},
    "launch": {"status": "pass", "evidence_ref": "evidence/launch.log"},
    "health": {"status": "pass", "evidence_ref": "evidence/health.json"},
    "recovery": {"status": "pass", "evidence_ref": "evidence/recovery.log"}
  }
}
```

The example values are fixture values. Replace them with the exact release source, artifact digest, registered device ID, and collected evidence.

## Run

```bash
python3 scripts/ci/device_release_gate.py \
  --receipt /path/to/device-release-evidence.json \
  --target-device-id tmx-node-primary \
  --artifact-sha256 <release-artifact-sha256> \
  --source-sha <release-source-commit-sha> \
  --environment-class physical_device \
  --json
```

The default freshness window is 72 hours. The validator checks the target binding, digest binding, timezone-aware observation time, Android runtime metadata, privacy field exclusions, safe relative evidence references, and all four required checks.

An emulator receipt passes only when the requested target class is `emulator`. A physical-device target requires `physical_device` evidence.

## Privacy and provenance

Use opaque device IDs from `ops/devices/registry.json`. Keep model, serial, IMEI, MAC, Android ID, build fingerprint, account data, credentials, and private session material in their existing sealed/local authorities. The public receipt schema carries the opaque ID and runtime compatibility fields only.

The validator establishes structural validity and exact receipt binding. Trusted on-device collection and the retained evidence archive establish the provenance of the observations. Physical-device observations originate from trusted on-device collection.

## Release interpretation

- `repo_gate` PASS: repository change satisfies source hygiene.
- `termux_smoke` PASS: portable runtime checks pass on the recorded execution plane.
- `device_release_gate` PASS: the supplied receipt matches the exact release source, artifact, target device, execution class, freshness window, and required checks.
- Missing or stale device evidence remains `PENDING`; a mismatched or failed receipt is `FAIL`.

Remote CI remains the reproducible build and deterministic validation plane. Termux remains the controlled local failsafe and device-specific actuation plane, consistent with `docs/ops/CONTEXT-RELATIONSHIP-REMOTE-PARITY.md`.

## Integration boundary

This slice adds the receipt validator and portable-plane reporting. Existing release publication workflows retain their current behavior until the exact-head review authorizes a caller-specific integration. The next integration step is a reusable evidence job consumed by device-certified release workflows after the artifact digest is known and before publication.
