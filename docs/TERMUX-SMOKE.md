# Termux Smoke — Release/Runtime Validation

> **Script:** `scripts/ci/termux_smoke.py`
> **Workflow:** `.github/workflows/termux-smoke.yml`
> **Purpose:** Termux release/runtime validation

## Scope

Use this smoke suite when preparing or validating a Termux release or a change to the Termux runtime surface. It is a release-specific validation lane; it is separate from the ordinary repository promotion gate.

The GitHub-hosted workflow runs on `ubuntu-latest`. Its result verifies the script harness and hosted CI behavior. It does not establish Android/Termux device readiness. Record a target-device run when release acceptance requires real Termux evidence.

## How to run on the target Termux runtime

```bash
python3 scripts/ci/termux_smoke.py
python3 scripts/ci/termux_smoke.py --with-optional
python3 scripts/ci/termux_smoke.py --json --with-optional
```

## What it checks

| Check | Required |
|---|---|
| Python version ≥ 3.9 | yes |
| Repository layout and gate scripts | yes |
| Smoke self-compilation | yes |
| git on PATH | yes |
| bash on Termux | yes |
| Writable TMPDIR | yes |
| deepcli / multi-ai / archwiz compile probes | optional |

## Promotion boundary

Ordinary repository promotion uses `repo-gate` plus Siglary validation on the exact candidate SHA. Termux smoke contributes release/runtime evidence only when the work item targets the Termux runtime. A hosted Ubuntu pass is harness evidence; target-device validation is the release evidence.
