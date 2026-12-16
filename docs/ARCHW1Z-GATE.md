# ArchW1z Gate Spine

> **Status:** LIVE
> **Repository promotion authority:** `repo-gate` plus Siglary validation
> **Release validation:** Termux runtime smoke

## Repository promotion gate

Run against the exact candidate checkout:

```bash
python3 scripts/ci/repo_gate.py
python3 scripts/ci/validate_siglary_mandate.py --base origin/master
```

Workflow: `.github/workflows/repo-gate.yml`
Required check: `hygiene + portability gate`

The repository gate includes the Siglary mandate tests, paired-agent document parity, index-scope checks, syntax/security checks, and the repository's ratchet contracts. Promotion evidence binds to the immutable candidate SHA. Promotion evidence binds to the immutable candidate SHA; aggregate rollups and checks from other SHAs remain supplemental.

## Termux release/runtime validation

```bash
python3 scripts/ci/termux_smoke.py
python3 scripts/ci/termux_smoke.py --with-optional
python3 scripts/ci/termux_smoke.py --json
```

Workflow: `.github/workflows/termux-smoke.yml`
Full guide: [`docs/TERMUX-SMOKE.md`](TERMUX-SMOKE.md)

This lane validates the Termux runtime surface for Termux release work. Its hosted Ubuntu run validates the harness and its CI behavior; actual Android/Termux readiness requires execution on the target Termux runtime. The Termux smoke result is separate from ordinary repository promotion authority.

## Branch selection

- Default integration target: `master`.
- Use `master-staging` only when an active work item explicitly names it and a fresh ancestry comparison confirms currency.
- The observed `master-staging` / `termux-smoke` branches were diverged from `master` on 2026-12-16. Re-fetch branch tips before selecting either lane.
- Keep release/runtime validation evidence separate from repository hygiene evidence.

## Promotion sequence

1. Establish the candidate SHA from current `master`.
2. Run `repo-gate` plus Siglary validation on that exact SHA.
3. Run task-specific tests and acceptance checks.
4. Record review disposition, workflow URLs, and candidate SHA.
5. Promote only after every required repository gate and task acceptance criterion is verified.

## Design rules

- **stdlib only** for the core repository gate.
- **index-based** checks read `git ls-files`, not the working tree.
- **changed-file scope** applies to hard hygiene checks.
- **whole-repository ratchets** may only improve.
- **device claims** require actual target-device evidence.
