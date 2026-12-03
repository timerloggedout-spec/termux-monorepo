"""Dispatch — run one observatory trial from the command line.

Entry point for .github/workflows/classifier-trial-dispatch.yml
(workflow_dispatch). Reads no credentials itself: adapters read their
provider keys from the environment and trial.py reads the HindSight env.

Free-only policy (owner rule): by default only approved free routes may
run — the gemini free tier and OpenRouter free models. --allow-paid is
the explicit escape hatch and is owner-gated at the workflow layer.

Exit code is non-zero when the policy refuses a route or when the trial
produced no winning artifact, so a green workflow run means a real trial
executed end to end (Mev -> Jev -> Kev -> Laya).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from .decide import decide_check
from .trial import run_trial

FREE_PROVIDERS = {"gemini", "openrouter"}
GEMINI_FREE_MODEL_CANDIDATES = {"gemini-2.5-flash", "gemini-2.0-flash"}


def assert_decision_free_only(provider: str, model: str,
                              base_url: str, allow_paid: bool) -> None:
    if allow_paid:
        return
    if provider != "gemini":
        raise SystemExit(
            f"free_only: decision provider {provider!r} is outside the "
            "approved free-tier decision routes (gemini); use --allow-paid "
            "only with explicit owner approval")
    if base_url:
        raise SystemExit(
            "free_only: custom decision endpoints require explicit owner "
            "approval through --allow-paid")
    selected = model or "gemini-2.5-flash"
    if selected not in GEMINI_FREE_MODEL_CANDIDATES:
        raise SystemExit(
            f"free_only: Gemini decision model {selected!r} is outside "
            f"the repository's free-tier candidate allowlist "
            f"{sorted(GEMINI_FREE_MODEL_CANDIDATES)}; use --allow-paid only "
            "with explicit owner approval")
DEFAULT_RUBRIC = {
    "quality": "0..1 overall quality of the response",
    "grounding": "0..1 factual grounding; penalize fabrication",
}


def parse_endpoint(spec: str) -> tuple[str, str]:
    prov, sep, model = spec.partition(":")
    if not sep or not prov or not model:
        raise ValueError(f"endpoint must be prov:model, got {spec!r}")
    return prov, model


def assert_free_only(providers: list, judge: tuple, allow_paid: bool) -> None:
    if allow_paid:
        return
    for prov, model in list(providers) + [judge]:
        if prov not in FREE_PROVIDERS:
            raise SystemExit(
                f"free_only: provider {prov!r} is not an approved free route "
                f"(allowed: {sorted(FREE_PROVIDERS)}); use --allow-paid only "
                "with explicit owner approval")
        if prov == "openrouter" and not (
                model == "openrouter/free" or model.endswith(":free")):
            raise SystemExit(
                f"free_only: openrouter model {model!r} is not a free model "
                "(use openrouter/free or a *:free model)")


def _esc(s: str) -> str:
    """Escape a string for a GitHub Actions annotation message."""
    return (s.replace("%", "%25").replace("\r", "%0D")
             .replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C"))


def failure_annotations(record: dict) -> list[str]:
    """One ::error annotation per failed stage, so a failed dispatch is
    diagnosable from the run's annotations (the trial record itself is an
    artifact; annotations are the API-readable surface)."""
    out = []
    for a in record.get("artifacts", []):
        if not a.get("ok"):
            out.append(
                f"::error title=producer failed::{_esc(str(a.get('provider')))}"
                f"/{_esc(str(a.get('model')))}: "
                f"{_esc(str(a.get('error', 'unknown error'))[:280])}")
    for j in record.get("jevs", []):
        if not j.get("ok"):
            out.append(
                f"::error title=judge failed::{_esc(str(j.get('rationale', 'unknown error'))[:280])}")
    if not (record.get("winner") or {}):
        out.append("::error title=no winner::trial produced no winning "
                   "artifact (see producer/judge annotations above)")
    dec = record.get("decide")
    if isinstance(dec, dict) and not dec.get("ok"):
        out.append(
            f"::error title=decision stage failed::"
            f"{_esc(str(dec.get('provider', dec.get('role', 'unknown'))))}: "
            f"{_esc(str(dec.get('error', 'empty answer set returned'))[:280])}")
    return out


async def _run(args) -> dict:
    rubric = json.loads(args.rubric) if args.rubric else DEFAULT_RUBRIC
    if args.decide or args.decide_only:
        assert_decision_free_only(
            args.decide_provider, args.decide_model, args.decide_url, args.allow_paid)

    if args.decide_only:
        dec = await decide_check(args.prompt, rubric,
                                 base_url=args.decide_url,
                                 model=args.decide_model,
                                 provider=args.decide_provider)
        return {"task": args.task, "artifacts": [], "jevs": [],
                "kevs": [], "winner": {}, "decide": dec}
    providers = [parse_endpoint(s) for s in args.provider]
    judge = parse_endpoint(args.judge)
    assert_free_only(providers, judge, args.allow_paid)
    reference = {"text": args.reference} if args.reference else None
    record = await run_trial(args.prompt, providers, rubric, judge,
                             reference=reference, task=args.task)
    if args.decide_url or args.decide:
        winner = record.get("winner") or {}
        state = (record.get("laya", {}).get("synthesis")
                 or winner.get("preview") or args.prompt)
        record["decide"] = await decide_check(
            state, rubric, base_url=args.decide_url,
            model=args.decide_model, provider=args.decide_provider)
    return record


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="deepcli.observatory.dispatch")
    p.add_argument("--prompt", required=True)
    p.add_argument("--provider", action="append", default=[],
                   help="producer endpoint prov:model (repeatable)")
    p.add_argument("--judge", default="",
                   help="judge endpoint prov:model; must differ from producers")
    p.add_argument("--rubric", default="",
                   help="rubric JSON object (default: quality + grounding)")
    p.add_argument("--reference", default="",
                   help="optional reference text for Kev token-F1 verification")
    p.add_argument("--task", default="classifier-smoke")
    p.add_argument("--out", default="trial-record.json")
    p.add_argument("--allow-paid", action="store_true",
                   help="allow non-free routes (owner-gated; default free-only)")
    p.add_argument("--decide", action="store_true",
                   help="also verify the winning text with a System One "
                        "decide_check (endpoint from --decide-url or the "
                        "SYSTEMONE_BASE_URL env / local default)")
    p.add_argument("--decide-url", default="",
                   help="System One server base URL (overrides env)")
    p.add_argument("--decide-model", default="",
                   help="Decision model id (provider default when empty)")
    p.add_argument("--decide-provider", choices=("systemone", "gemini"),
                   default="systemone",
                   help="Typed-decision provider (Gemini JSON adapter or native System One)")
    p.add_argument("--decide-only", action="store_true",
                   help="run only the typed-decision check on the "
                        "prompt (provider/judge not required)")
    args = p.parse_args(argv)

    if not args.decide_only and (not args.provider or not args.judge):
        p.error("--provider and --judge are required unless --decide-only")
    record = asyncio.run(_run(args))
    Path(args.out).write_text(json.dumps(record, indent=2, default=str))
    dec = record.get("decide")
    if args.decide_only:
        print(f"task={record['task']} decide_ok={bool(dec and dec.get('ok'))} "
              f"scores={(dec or {}).get('scores')} "
              f"supported={(dec or {}).get('supported')}")
        if not (dec and dec.get("ok")):
            for line in failure_annotations(record):
                print(line)
            print("FAIL: typed-decision stage returned an empty answer set",
                  file=sys.stderr)
            return 1
        return 0
    ok_artifacts = [a for a in record["artifacts"] if a.get("ok")]
    winner = record.get("winner") or {}
    print(f"task={record['task']} "
          f"artifacts_ok={len(ok_artifacts)}/{len(record['artifacts'])} "
          f"winner={winner.get('provider')}/{winner.get('model')} "
          f"composite={winner.get('composite')}")
    if not ok_artifacts or not winner:
        for line in failure_annotations(record):
            print(line)
        print("FAIL: trial produced no winning artifact", file=sys.stderr)
        return 1
    if isinstance(dec, dict) and not dec.get("ok"):
        for line in failure_annotations(record):
            print(line)
        print("FAIL: typed-decision stage failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
