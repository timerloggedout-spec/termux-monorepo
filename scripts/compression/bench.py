#!/usr/bin/env python3
"""Deterministic lossless-compression experiment planner and runner.

The runner invokes configured argv arrays directly, records separate
compression/decompression evidence, and verifies byte-exact reconstruction.
It uses only the Python standard library and keeps benchmark datasets outside
version control.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

try:
    import resource
except ImportError:  # Windows and restricted Python builds
    resource = None


class BenchmarkError(ValueError):
    """A benchmark configuration or execution contract failed validation."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_size(path: Path) -> int:
    return path.stat().st_size


def _required_text(data: Mapping[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise BenchmarkError("{} must be a non-empty string".format(key))
    return value


def _safe_name(value: Any, key: str) -> str:
    name = _required_text({key: value}, key)
    if Path(name).name != name or name in {".", ".."}:
        raise BenchmarkError("{} must be a plain file name".format(key))
    return name


def _load_json(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BenchmarkError("could not read JSON at {}: {}".format(path, exc))
    if not isinstance(value, dict):
        raise BenchmarkError("JSON root must be an object")
    return value


def _validate_factors(factors: Any) -> Dict[str, List[Any]]:
    if not isinstance(factors, dict) or not factors:
        raise BenchmarkError("factors must be a non-empty object")
    clean: Dict[str, List[Any]] = {}
    for name, levels in factors.items():
        if not isinstance(name, str) or not name:
            raise BenchmarkError("factor names must be non-empty strings")
        if not isinstance(levels, list) or not levels:
            raise BenchmarkError("factor {} requires at least one level".format(name))
        clean[name] = levels
    return clean


def build_plan(design: Mapping[str, Any]) -> Dict[str, Any]:
    """Build a stable full-factorial plan with candidate and replicate rows."""
    if design.get("schema_version") != "compression-doe/v1":
        raise BenchmarkError("schema_version must equal compression-doe/v1")
    campaign_id = _required_text(design, "campaign_id")
    dataset_id = _required_text(design, "dataset_id")
    candidates = design.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise BenchmarkError("candidates must be a non-empty list")
    if any(not isinstance(item, str) or not item for item in candidates):
        raise BenchmarkError("candidate identifiers must be non-empty strings")
    replicates = design.get("replicates", 1)
    if not isinstance(replicates, int) or isinstance(replicates, bool) or replicates < 1:
        raise BenchmarkError("replicates must be a positive integer")
    factors = _validate_factors(design.get("factors"))
    factor_names = list(factors)
    cells = [dict(zip(factor_names, values))
             for values in itertools.product(*(factors[name] for name in factor_names))]
    rows = []
    for candidate in candidates:
        for cell_index, cell in enumerate(cells, start=1):
            for replicate in range(1, replicates + 1):
                run_id = "{}-{}-c{:02d}-r{:02d}".format(
                    campaign_id, candidate, cell_index, replicate)
                rows.append({
                    "run_id": run_id,
                    "candidate_id": candidate,
                    "cell_id": "c{:02d}".format(cell_index),
                    "factors": cell,
                    "replicate": replicate,
                    "dataset_id": dataset_id,
                })
    return {
        "schema_version": "compression-doe-plan/v1",
        "campaign_id": campaign_id,
        "dataset_id": dataset_id,
        "factor_cells": len(cells),
        "candidates": len(candidates),
        "replicates": replicates,
        "planned_runs": len(rows),
        "rows": rows,
    }


def expand_argv(argv: Sequence[str], values: Mapping[str, str]) -> List[str]:
    """Expand the four supported path tokens in a command argv array."""
    if not isinstance(argv, (list, tuple)) or not argv:
        raise BenchmarkError("command argv must be a non-empty array")
    expanded = []
    for item in argv:
        if not isinstance(item, str) or not item:
            raise BenchmarkError("command argv items must be non-empty strings")
        try:
            expanded.append(item.format_map(values))
        except KeyError as exc:
            raise BenchmarkError("unknown command placeholder: {}".format(exc.args[0]))
        except ValueError as exc:
            raise BenchmarkError("invalid command placeholder: {}".format(exc))
    return expanded


def _resolve_config_path(config_path: Path, value: Any, key: str) -> Optional[Path]:
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise BenchmarkError("{} must be a path string or null".format(key))
    path = Path(value)
    if not path.is_absolute():
        path = config_path.parent / path
    path = path.resolve()
    if not path.is_file():
        raise BenchmarkError("{} file is unavailable: {}".format(key, path))
    return path


def _run_command(argv: Sequence[str], cwd: Path, timeout: Optional[int],
                 prefix: str) -> Dict[str, Any]:
    stdout_path = cwd / (prefix + ".stdout.log")
    stderr_path = cwd / (prefix + ".stderr.log")
    started = time.perf_counter()
    return_code: Optional[int] = None
    timed_out = False
    with stdout_path.open("wb") as stdout_file, stderr_path.open("wb") as stderr_file:
        try:
            result = subprocess.run(
                list(argv), cwd=str(cwd), stdout=stdout_file, stderr=stderr_file,
                check=False, timeout=timeout,
            )
            return_code = result.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            stderr_file.write(b"command reached its configured timeout\n")
        except OSError as exc:
            stderr_file.write((str(exc) + "\n").encode("utf-8", errors="replace"))
            return_code = 127
    elapsed = time.perf_counter() - started
    return {
        "return_code": return_code,
        "timed_out": timed_out,
        "duration_seconds": round(elapsed, 6),
        "stdout_log": stdout_path.name,
        "stdout_bytes": file_size(stdout_path),
        "stdout_sha256": sha256_file(stdout_path),
        "stderr_log": stderr_path.name,
        "stderr_bytes": file_size(stderr_path),
        "stderr_sha256": sha256_file(stderr_path),
    }


def _directory_size(path: Path) -> int:
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def _resource_observation(workdir: Path, config: Mapping[str, Any]) -> Dict[str, Any]:
    if resource is None:
        usage_data = {"observer": "unavailable", "peak_child_rss_bytes": None,
                      "child_user_seconds": None, "child_system_seconds": None}
    else:
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        multiplier = 1 if sys.platform == "darwin" else 1024
        usage_data = {"observer": "getrusage(RUSAGE_CHILDREN)",
                      "peak_child_rss_bytes": int(usage.ru_maxrss * multiplier),
                      "child_user_seconds": round(usage.ru_utime, 6),
                      "child_system_seconds": round(usage.ru_stime, 6)}
    usage_data.update({
        "final_workdir_bytes": _directory_size(workdir),
        "gpu_model": config.get("gpu_model"),
        "gpu_count": config.get("gpu_count"),
        "energy_joules": config.get("energy_joules"),
        "declared_metadata_source": "candidate-config",
    })
    return usage_data


def _environment() -> Dict[str, Any]:
    return {
        "python": platform.python_version(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
    }


def run_benchmark(config_path: Path, input_path: Path, workdir: Path,
                  receipt_path: Path) -> Dict[str, Any]:
    """Run one candidate and emit a receipt with byte-exact verification."""
    config_path = config_path.resolve()
    input_path = input_path.resolve()
    workdir = workdir.resolve()
    receipt_path = receipt_path.resolve()
    config = _load_json(config_path)
    if config.get("schema_version") != "compression-candidate/v1":
        raise BenchmarkError("schema_version must equal compression-candidate/v1")
    if not input_path.is_file():
        raise BenchmarkError("input file is unavailable: {}".format(input_path))

    suite_id = _required_text(config, "suite_id")
    dataset_id = _required_text(config, "dataset_id")
    candidate_id = _required_text(config, "candidate_id")
    candidate_version = _required_text(config, "candidate_version")
    decoder_mode = config.get("decoder_mode")
    if decoder_mode not in {"self_extracting", "external_package"}:
        raise BenchmarkError("decoder_mode must be self_extracting or external_package")
    run_role = config.get("run_role", "full_compression")
    compression_measurement = config.get("compression_measurement", "measured")
    if run_role not in {"full_compression", "decoder_reproduction"}:
        raise BenchmarkError("run_role must be full_compression or decoder_reproduction")
    if compression_measurement not in {"measured", "archive_staging_only"}:
        raise BenchmarkError("compression_measurement must be measured or archive_staging_only")
    if (run_role == "full_compression") != (compression_measurement == "measured"):
        raise BenchmarkError("run_role and compression_measurement must use a matching pair")
    decoder_package = _resolve_config_path(
        config_path, config.get("decoder_package_path"), "decoder_package_path")
    if decoder_mode == "external_package" and decoder_package is None:
        raise BenchmarkError("external_package requires decoder_package_path")
    if decoder_mode == "self_extracting" and decoder_package is not None:
        raise BenchmarkError("self_extracting uses the archive as its decoder package")
    compressor_binary = _resolve_config_path(
        config_path, config.get("compressor_binary_path"), "compressor_binary_path")
    options_file = _resolve_config_path(
        config_path, config.get("options_file_path"), "options_file_path")
    archive_name = _safe_name(config.get("archive_name"), "archive_name")
    output_name = _safe_name(config.get("output_name"), "output_name")
    timeout = config.get("timeout_seconds")
    if timeout is not None and (
        not isinstance(timeout, int) or isinstance(timeout, bool) or timeout < 1
    ):
        raise BenchmarkError("timeout_seconds must be a positive integer or null")

    expected_bytes = config.get("expected_input_bytes")
    expected_sha = config.get("expected_input_sha256")
    if expected_bytes is not None and (
        not isinstance(expected_bytes, int) or isinstance(expected_bytes, bool) or expected_bytes < 0
    ):
        raise BenchmarkError("expected_input_bytes must be a non-negative integer or null")
    if expected_sha is not None and (not isinstance(expected_sha, str) or len(expected_sha) != 64 or any(c not in "0123456789abcdefABCDEF" for c in expected_sha)):
        raise BenchmarkError("expected_input_sha256 must be a 64-character hexadecimal string or null")
    expected_archive_bytes = config.get("expected_archive_bytes")
    expected_archive_sha = config.get("expected_archive_sha256")
    expected_decoder_bytes = config.get("expected_decoder_package_bytes")
    expected_decoder_sha = config.get("expected_decoder_package_sha256")
    for key, value in (("expected_archive_bytes", expected_archive_bytes), ("expected_decoder_package_bytes", expected_decoder_bytes)):
        if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
            raise BenchmarkError("{} must be a non-negative integer or null".format(key))
    for key, value in (("expected_archive_sha256", expected_archive_sha), ("expected_decoder_package_sha256", expected_decoder_sha)):
        if value is not None and (not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdefABCDEF" for c in value)):
            raise BenchmarkError("{} must be a 64-character hexadecimal string or null".format(key))
    input_bytes = file_size(input_path)
    input_sha = sha256_file(input_path)
    if expected_bytes is not None and input_bytes != expected_bytes:
        raise BenchmarkError("input byte count differs from the configured dataset contract")
    if expected_sha is not None and input_sha.lower() != expected_sha.lower():
        raise BenchmarkError("input SHA-256 differs from the configured dataset contract")

    if workdir.exists():
        raise BenchmarkError("workdir must be a fresh directory: {}".format(workdir))
    archive_path = workdir / archive_name
    output_path = workdir / output_name
    values = {
        "input": str(input_path),
        "archive": str(archive_path),
        "output": str(output_path),
        "workdir": str(workdir),
    }
    compress_argv = expand_argv(config.get("compress_argv", []), values)
    decompress_argv = expand_argv(config.get("decompress_argv", []), values)
    compress_hash = hashlib.sha256(json.dumps(compress_argv, separators=(",", ":")).encode()).hexdigest()
    decompress_hash = hashlib.sha256(json.dumps(decompress_argv, separators=(",", ":")).encode()).hexdigest()
    workdir.mkdir(parents=True)

    compression = _run_command(compress_argv, workdir, timeout, "compress")
    archive_exists = archive_path.is_file()
    decompression: Optional[Dict[str, Any]] = None
    if compression["return_code"] == 0 and not compression["timed_out"] and archive_exists:
        decompression = _run_command(decompress_argv, workdir, timeout, "decompress")

    output_exists = output_path.is_file()
    output_bytes = file_size(output_path) if output_exists else None
    output_sha = sha256_file(output_path) if output_exists else None
    archive_bytes = file_size(archive_path) if archive_exists else None
    archive_sha = sha256_file(archive_path) if archive_exists else None
    decoder_bytes = file_size(decoder_package) if decoder_package else 0
    decoder_sha = sha256_file(decoder_package) if decoder_package else None
    compressor_bytes = file_size(compressor_binary) if compressor_binary else None
    compressor_sha = sha256_file(compressor_binary) if compressor_binary else None
    options_bytes = file_size(options_file) if options_file else 0
    options_sha = sha256_file(options_file) if options_file else None
    archive_integrity = bool(archive_exists)
    if expected_archive_bytes is not None:
        archive_integrity = archive_integrity and archive_bytes == expected_archive_bytes
    if expected_archive_sha is not None:
        archive_integrity = archive_integrity and archive_sha == expected_archive_sha.lower()
    decoder_integrity = bool(decoder_package) if decoder_mode == "external_package" else True
    if expected_decoder_bytes is not None:
        decoder_integrity = decoder_integrity and decoder_bytes == expected_decoder_bytes
    if expected_decoder_sha is not None:
        decoder_integrity = decoder_integrity and decoder_sha == expected_decoder_sha.lower()
    roundtrip = bool(
        decompression and decompression["return_code"] == 0
        and not decompression["timed_out"] and output_exists
        and output_bytes == input_bytes and output_sha == input_sha
    )
    status = "verified" if roundtrip and archive_integrity and decoder_integrity else "failed"
    failure_reason = None
    if compression["timed_out"]:
        status, failure_reason = "timed_out", "compression command reached timeout"
    elif compression["return_code"] != 0:
        failure_reason = "compression command returned a non-zero status"
    elif not archive_exists:
        failure_reason = "compression command produced no archive"
    elif not archive_integrity:
        failure_reason = "archive bytes or SHA-256 differ from the declared source artifact"
    elif not decoder_integrity:
        failure_reason = "decoder package bytes or SHA-256 differ from the declared source artifact"
    elif decompression and decompression["timed_out"]:
        status, failure_reason = "timed_out", "decompression command reached timeout"
    elif decompression and decompression["return_code"] != 0:
        failure_reason = "decompression command returned a non-zero status"
    elif not output_exists:
        failure_reason = "decompression command produced no output"
    elif not roundtrip:
        failure_reason = "decoded output differs from the source bytes"

    receipt = {
        "schema_version": "compression-evidence/v1",
        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "suite_id": suite_id,
        "dataset_id": dataset_id,
        "candidate_id": candidate_id,
        "candidate_version": candidate_version,
        "candidate_commit": config.get("candidate_commit"),
        "run_role": run_role,
        "compression_measurement": compression_measurement,
        "resource_profile": config.get("resource_profile", "unspecified"),
        "config_sha256": sha256_file(config_path),
        "input_bytes": input_bytes,
        "input_sha256": input_sha,
        "expected_input_sha256": expected_sha,
        "archive_bytes": archive_bytes,
        "archive_sha256": archive_sha,
        "expected_archive_bytes": expected_archive_bytes,
        "expected_archive_sha256": expected_archive_sha,
        "archive_integrity_verified": archive_integrity,
        "decoder_mode": decoder_mode,
        "decoder_package_bytes": decoder_bytes,
        "decoder_package_sha256": decoder_sha,
        "expected_decoder_package_bytes": expected_decoder_bytes,
        "expected_decoder_package_sha256": expected_decoder_sha,
        "decoder_package_integrity_verified": decoder_integrity,
        "ltcb_total_bytes": archive_bytes + decoder_bytes if archive_bytes is not None else None,
        "compressor_binary_bytes": compressor_bytes,
        "compressor_binary_sha256": compressor_sha,
        "options_bytes": options_bytes,
        "options_sha256": options_sha,
        "hutter_s_bytes": compressor_bytes + archive_bytes + options_bytes
            if decoder_mode == "self_extracting" and compressor_bytes is not None and archive_bytes is not None else None,
        "compression": compression,
        "decompression": decompression,
        "output_bytes": output_bytes,
        "output_sha256": output_sha,
        "roundtrip_verified": roundtrip,
        "status": status,
        "failure_reason": failure_reason,
        "command_sha256": {
            "compress": compress_hash,
            "decompress": decompress_hash,
        },
        "environment": _environment(),
        "resource_observation": _resource_observation(workdir, config),
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return receipt


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    plan_parser = commands.add_parser("plan", help="create a deterministic factorial plan")
    plan_parser.add_argument("--design", required=True)
    plan_parser.add_argument("--output", required=True)
    run_parser = commands.add_parser("run", help="run one lossless compression candidate")
    run_parser.add_argument("--config", required=True)
    run_parser.add_argument("--input", required=True)
    run_parser.add_argument("--workdir", required=True)
    run_parser.add_argument("--receipt", required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            design = _load_json(Path(args.design))
            plan = build_plan(design)
            output = Path(args.output)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print("PLAN {}: {} runs".format(plan["campaign_id"], plan["planned_runs"]))
            return 0
        receipt = run_benchmark(
            Path(args.config), Path(args.input), Path(args.workdir), Path(args.receipt))
        print("{}: {} bytes; roundtrip={}".format(
            receipt["status"], receipt["ltcb_total_bytes"], receipt["roundtrip_verified"]))
        return 0 if receipt["status"] == "verified" else 1
    except BenchmarkError as exc:
        print("benchmark error: {}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
