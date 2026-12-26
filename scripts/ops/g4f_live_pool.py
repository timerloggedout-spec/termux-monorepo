#!/usr/bin/env python3
"""Build a live G4F endpoint pool from runtime discovery, endpoints-db, and probes.

The output is diagnostic candidate data. It never changes production admission.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import importlib.metadata
import json
import os
import tempfile
from pathlib import Path
from typing import Any

UTC = dt.timezone.utc


def now_utc() -> dt.datetime:
    return dt.datetime.now(UTC)


def parse_time(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def iso(value: dt.datetime) -> str:
    return value.astimezone(UTC).isoformat()


def pair_key(provider: str, model: str) -> tuple[str, str]:
    return provider.strip().casefold(), model.strip()


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def runtime_version() -> str:
    try:
        return importlib.metadata.version("g4f")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


def discover_runtime_pairs() -> set[tuple[str, str]]:
    """Enumerate installed g4f providers and their declared model surfaces."""
    import g4f

    providers = getattr(g4f, "Provider", None)
    if providers is None:
        raise RuntimeError("installed g4f exposes no Provider namespace")

    found: set[tuple[str, str]] = set()
    for provider_name in dir(providers):
        if provider_name.startswith("_"):
            continue
        provider = getattr(providers, provider_name, None)
        if provider is None:
            continue
        values: list[Any] = []
        getter = getattr(provider, "get_models", None)
        if callable(getter):
            try:
                values.extend(getter() or [])
            except Exception:
                # A provider's optional discovery method cannot abort the full census.
                pass
        for attr in ("models", "model_aliases"):
            declared = getattr(provider, attr, None)
            if isinstance(declared, dict):
                values.extend(declared.keys())
                values.extend(value for value in declared.values() if isinstance(value, str))
            elif isinstance(declared, (list, tuple, set)):
                values.extend(declared)
        for model in values:
            if isinstance(model, str) and model.strip():
                found.add((provider_name, model.strip()))
    return found


def catalog_pairs(catalog_path: Path) -> set[tuple[str, str]]:
    doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    if doc.get("schema_version") != "g4f-working-catalog-v1":
        raise ValueError("unexpected fork catalog schema")
    pairs: set[tuple[str, str]] = set()
    for provider in doc.get("providers", []):
        provider_id = str(provider.get("id", "")).strip()
        if not provider_id:
            continue
        for model in provider.get("models", []):
            if isinstance(model, str) and model.strip():
                pairs.add((provider_id, model.strip()))
    return pairs


def refresh_universe(catalog_path: Path) -> dict[str, Any]:
    runtime = discover_runtime_pairs()
    fork = catalog_pairs(catalog_path)
    runtime_by_key = {pair_key(*pair): pair for pair in runtime}
    fork_by_key = {pair_key(*pair): pair for pair in fork}
    by_key: dict[tuple[str, str], dict[str, str]] = {}
    for key in runtime_by_key.keys() | fork_by_key.keys():
        provider, model = runtime_by_key.get(key, fork_by_key.get(key))
        source = "both" if key in runtime_by_key and key in fork_by_key else (
            "upstream-g4f" if key in runtime_by_key else "fork-catalog"
        )
        by_key[key] = {"provider": provider, "model": model, "source": source}
    pairs = sorted(by_key.values(), key=lambda p: (p["provider"].casefold(), p["model"]))
    counts: dict[str, int] = {}
    for pair in pairs:
        counts[pair["source"]] = counts.get(pair["source"], 0) + 1
    return {
        "schema": "g4f-endpoint-universe/v2",
        "generated_at": iso(now_utc()),
        "g4f_version": runtime_version(),
        "providers_total": len({p["provider"].casefold() for p in pairs}),
        "runtime_pairs": len(runtime),
        "fork_pairs_distinct": len(fork),
        "pairs_total": len(pairs),
        "counts_by_source": counts,
        "pairs": pairs,
    }


def load_endpoints_db(path: Path) -> tuple[dict[tuple[str, str], dict[str, str]], str]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    indexed: dict[tuple[str, str], dict[str, str]] = {}
    for row in rows:
        provider, model = row.get("provider", ""), row.get("model", "")
        if not provider.strip() or not model.strip():
            continue
        key = pair_key(provider, model)
        if key in indexed:
            raise ValueError(f"duplicate endpoints-db identity: {provider}/{model}")
        indexed[key] = row
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return indexed, digest


def merge_probe_receipt(state: dict[str, Any], receipt: dict[str, Any]) -> dict[str, Any]:
    if receipt.get("schema") != "g4f-inference-smoke/v1":
        raise ValueError("unexpected probe receipt schema")
    observed_at = receipt.get("observed_at")
    if parse_time(observed_at) is None:
        raise ValueError("probe receipt has invalid observed_at")
    endpoints = dict(state.get("endpoints", {}))
    for result in receipt.get("results", []):
        provider = str(result.get("provider", "")).strip()
        model = str(result.get("model", "")).strip()
        if not provider or not model:
            continue
        key = f"{provider.casefold()}::{model}"
        endpoints[key] = {
            "provider": provider,
            "model": model,
            "observed_at": observed_at,
            "inference_ok": bool(result.get("inference_ok", result.get("ok", False))),
            "error_class": result.get("error"),
        }
    return {
        "schema": "g4f-probe-state/v1",
        "updated_at": iso(now_utc()),
        "last_receipt_observed_at": observed_at,
        "next_offset": int(receipt.get("next_offset", state.get("next_offset", 0))),
        "endpoints": endpoints,
    }


def build_pool(
    universe: dict[str, Any],
    db_rows: dict[tuple[str, str], dict[str, str]],
    probe_state: dict[str, Any],
    db_digest: str,
    max_age_hours: float = 24,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    now = now or now_utc()
    universe_at = parse_time(universe.get("generated_at"))
    universe_age = (now - universe_at).total_seconds() if universe_at else None
    universe_fresh = bool(universe_age is not None and 0 <= universe_age <= max_age_hours * 3600)
    probe_rows = probe_state.get("endpoints", {})
    pairs = universe.get("pairs", [])
    pool_rows = []
    db_joined = 0
    probe_fresh_ok = 0
    probe_fresh_failed = 0
    probe_stale = 0
    probe_unknown = 0
    candidates = 0
    universe_keys = set()

    for pair in pairs:
        provider, model = str(pair.get("provider", "")), str(pair.get("model", ""))
        key = pair_key(provider, model)
        universe_keys.add(key)
        db_row = db_rows.get(key)
        if db_row is not None:
            db_joined += 1
        probe = probe_rows.get(f"{provider.casefold()}::{model}")
        observed_at = parse_time(probe.get("observed_at")) if probe else None
        probe_is_fresh = bool(
            observed_at and 0 <= (now - observed_at).total_seconds() <= max_age_hours * 3600
        )
        probe_ok = bool(probe and probe.get("inference_ok"))
        if not probe:
            probe_status = "unknown"
            probe_unknown += 1
        elif not probe_is_fresh:
            probe_status = "stale"
            probe_stale += 1
        elif probe_ok:
            probe_status = "fresh_ok"
            probe_fresh_ok += 1
        else:
            probe_status = "fresh_failed"
            probe_fresh_failed += 1
        candidate = bool(universe_fresh and db_row is not None and probe_status == "fresh_ok")
        candidates += int(candidate)
        pool_rows.append({
            "provider": provider,
            "model": model,
            "universe_source": pair.get("source"),
            "endpoints_db_joined": db_row is not None,
            "endpoints_db_record": db_row,
            "probe_status": probe_status,
            "probe_observed_at": probe.get("observed_at") if probe else None,
            "candidate": candidate,
            "admission": "requires_existing_gates",
        })

    db_only = len(set(db_rows) - universe_keys)
    fingerprint_universe = dict(universe)
    fingerprint_universe.pop("generated_at", None)
    fingerprint_probe_state = dict(probe_state)
    fingerprint_probe_state.pop("updated_at", None)
    fingerprint_input = {
        "universe": fingerprint_universe,
        "endpoints_db_sha256": db_digest,
        "probe_state": fingerprint_probe_state,
        "max_age_hours": max_age_hours,
    }
    canonical = json.dumps(fingerprint_input, sort_keys=True, separators=(",", ":")).encode()
    return {
        "schema": "g4f-live-pool/v1",
        "generated_at": iso(now),
        "fingerprint": hashlib.sha256(canonical).hexdigest(),
        "freshness": {
            "max_age_hours": max_age_hours,
            "universe_generated_at": universe.get("generated_at"),
            "universe_fresh": universe_fresh,
        },
        "counts": {
            "universe_pairs": len(pairs),
            "endpoints_db_rows": len(db_rows),
            "endpoints_db_joined": db_joined,
            "endpoints_db_unmatched": len(pairs) - db_joined,
            "endpoints_db_only": db_only,
            "probe_fresh_ok": probe_fresh_ok,
            "probe_fresh_failed": probe_fresh_failed,
            "probe_stale": probe_stale,
            "probe_unknown": probe_unknown,
            "candidates": candidates,
        },
        "production_admission_changed": False,
        "paid_fallback_allowed": False,
        "pairs": pool_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=Path("data/g4f-working/providers.json"))
    parser.add_argument("--endpoints-db", type=Path, default=Path("ops/quota/endpoints-db.csv"))
    parser.add_argument("--probe-state", type=Path, default=Path("data/g4f-working/probe-state.json"))
    parser.add_argument("--probe-receipt", type=Path)
    parser.add_argument("--universe-output", type=Path, default=Path("data/g4f-working/universe.json"))
    parser.add_argument("--output", type=Path, default=Path("data/g4f-working/live-pool.json"))
    parser.add_argument("--max-age-hours", type=float, default=24)
    args = parser.parse_args()
    if args.max_age_hours <= 0:
        parser.error("--max-age-hours must be positive")

    universe = refresh_universe(args.catalog)
    atomic_json(args.universe_output, universe)
    db_rows, db_digest = load_endpoints_db(args.endpoints_db)
    state = json.loads(args.probe_state.read_text()) if args.probe_state.exists() else {
        "schema": "g4f-probe-state/v1", "next_offset": 0, "endpoints": {}
    }
    if args.probe_receipt:
        receipt = json.loads(args.probe_receipt.read_text())
        state = merge_probe_receipt(state, receipt)
        atomic_json(args.probe_state, state)
    pool = build_pool(universe, db_rows, state, db_digest, args.max_age_hours)
    atomic_json(args.output, pool)
    print(json.dumps({"fingerprint": pool["fingerprint"], **pool["counts"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
