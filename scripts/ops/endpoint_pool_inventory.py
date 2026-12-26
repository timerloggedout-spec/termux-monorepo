#!/usr/bin/env python3
"""Offline inventory of logical provider endpoints and transport observations.

The inventory reads repository declarations and dated local snapshots only.
It never probes providers or infers live transports from static configuration.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import importlib
import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PROVIDER_FIELDS = frozenset({
    "enabled", "api_key_env", "auth_method", "base_url", "rate_limit", "timeout",
    "retry_attempts", "retry_delay", "max_tokens", "temperature", "top_p",
    "models", "features", "headers", "endpoints", "notes", "thinking_mode", "pow_solver",
})


def _yaml_scalar(value: str) -> Any:
    value = value.strip()
    if not value:
        return None
    if value.startswith(("'", '"')):
        try:
            return ast.literal_eval(value)
        except (SyntaxError, ValueError) as exc:
            raise ValueError("invalid provider YAML scalar") from exc
    scalar = value.split(" #", 1)[0].strip()
    if scalar == "true":
        return True
    if scalar == "false":
        return False
    if scalar in {"null", "~"}:
        return None
    return scalar


def normalize_origin(url: str) -> str:
    """Normalize an HTTP(S) URL to scheme, host, and non-default port."""
    if not isinstance(url, str) or not url.strip() or url != url.strip():
        raise ValueError("endpoint URL must be a non-empty trimmed string")
    if any(ord(char) < 32 or char.isspace() for char in url):
        raise ValueError("endpoint URL contains whitespace or control characters")
    parsed = urlsplit(url)
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"} or not parsed.hostname or not parsed.netloc:
        raise ValueError("endpoint URL must be absolute HTTP(S)")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("endpoint URL credentials are unsupported")
    if parsed.query or parsed.fragment or "?" in url or "#" in url:
        raise ValueError("endpoint URL query strings and fragments are unsupported")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("endpoint URL has an invalid port") from exc
    if parsed.netloc.endswith(":") or (port is not None and not 1 <= port <= 65535):
        raise ValueError("endpoint URL has an invalid port")
    host = parsed.hostname.lower()
    if ":" in host:
        authority = f"[{host}]"
    else:
        try:
            authority = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise ValueError("endpoint URL has an invalid hostname") from exc
    default_port = 443 if scheme == "https" else 80
    if port is not None and port != default_port:
        authority = f"{authority}:{port}"
    return f"{scheme}://{authority}"


def parse_provider_config(text: str) -> list[dict[str, Any]]:
    """Extract provider-operation identities from the repo's constrained YAML."""
    in_section = False
    current: dict[str, Any] | None = None
    in_endpoints = False
    providers: list[dict[str, Any]] = []
    seen: set[str] = set()

    def finish() -> None:
        nonlocal current
        if current is None:
            return
        base_url = current.get("base_url")
        if not isinstance(base_url, str) or not base_url:
            raise ValueError(f"provider {current['provider']} is missing base_url")
        origin = normalize_origin(base_url)
        operations = current["operations"]
        if operations:
            for operation in operations:
                providers.append({
                    "provider": current["provider"],
                    "enabled": current.get("enabled"),
                    "operation": operation,
                    "origin": origin,
                })
        else:
            providers.append({
                "provider": current["provider"],
                "enabled": current.get("enabled"),
                "operation": "base",
                "origin": origin,
            })
        current = None

    for line in text.splitlines():
        if not in_section:
            if re.fullmatch(r"llm_providers:\s*(?:#.*)?", line.strip()):
                in_section = True
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        provider_match = re.fullmatch(r"  ([A-Za-z0-9_.-]+):\s*(?:#.*)?", line)
        if provider_match:
            finish()
            name = provider_match.group(1)
            if name in seen:
                raise ValueError(f"duplicate provider declaration: {name}")
            seen.add(name)
            current = {"provider": name, "operations": []}
            in_endpoints = False
            continue
        if current is None:
            raise ValueError("provider YAML has a malformed provider declaration")
        indentation = len(line) - len(line.lstrip(" "))
        if 0 < indentation < 4:
            raise ValueError("provider YAML has a malformed provider declaration")
        field_match = re.fullmatch(r"    ([A-Za-z0-9_.-]+):(?:\s*(.*))?", line)
        if field_match:
            key, raw_value = field_match.group(1), field_match.group(2) or ""
            if key not in PROVIDER_FIELDS:
                raise ValueError(f"provider {current['provider']} has an unsupported field: {key}")
            if key == "endpoints" and raw_value.strip():
                raise ValueError(f"provider {current['provider']} inline endpoint mappings are unsupported")
            if in_endpoints and raw_value.strip():
                candidate = _yaml_scalar(raw_value)
                if isinstance(candidate, str) and candidate.startswith("/"):
                    raise ValueError(f"provider {current['provider']} has a malformed endpoint declaration")
            in_endpoints = key == "endpoints" and not raw_value.strip()
            if key in {"base_url", "enabled"}:
                current[key] = _yaml_scalar(raw_value)
            continue
        if in_endpoints:
            operation_match = re.fullmatch(r"      ([A-Za-z0-9_.-]+):\s*(.+?)\s*", line)
            if not operation_match:
                raise ValueError(f"provider {current['provider']} has a malformed endpoint declaration")
            operation = operation_match.group(1)
            route = _yaml_scalar(operation_match.group(2))
            if (not isinstance(route, str) or not route.startswith("/")
                    or "?" in route or "#" in route
                    or any(ord(char) < 32 or char.isspace() for char in route)):
                raise ValueError(f"provider {current['provider']} endpoint {operation} must be an absolute path without query or fragment")
            if operation in current["operations"]:
                raise ValueError(f"provider {current['provider']} has a duplicate endpoint declaration: {operation}")
            current["operations"].append(operation)
    if not in_section:
        raise ValueError("provider YAML is missing llm_providers section")
    finish()
    return providers


def _endpoint_url(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (tuple, list)) and value and isinstance(value[0], str):
        return value[0]
    raise ValueError("endpoint map contains an unsupported value")


def _snapshot_count(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"G4F snapshot {field} must be a non-negative integer")
    return value


def _runtime_observation(snapshot: Mapping[str, Any] | None) -> dict[str, Any]:
    if snapshot is None:
        return {
            "schema": "runtime-transport-observation/v1",
            "status": "unobserved",
            "observed_at": None,
            "source": None,
            "active_transport_count": None,
            "active_socket_count": None,
        }
    if not isinstance(snapshot, Mapping) or snapshot.get("schema") != "runtime-transport-observation/v1":
        raise ValueError("runtime snapshot schema must be runtime-transport-observation/v1")
    observed_at = snapshot.get("observed_at")
    source = snapshot.get("source")
    if not isinstance(observed_at, str) or not observed_at.strip():
        raise ValueError("runtime snapshot observed_at is required")
    try:
        parsed_time = dt.datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("runtime snapshot observed_at must be ISO-8601") from exc
    if parsed_time.tzinfo is None:
        raise ValueError("runtime snapshot observed_at must include a timezone")
    if not isinstance(source, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/ -]{0,127}", source):
        raise ValueError("runtime snapshot source must be a short safe label")
    counts = {}
    for field in ("active_transport_count", "active_socket_count"):
        value = snapshot.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"runtime snapshot {field} must be a non-negative integer")
        counts[field] = value
    return {
        "schema": "runtime-transport-observation/v1",
        "status": "observed",
        "observed_at": observed_at,
        "source": source,
        **counts,
    }


def _source_summary(endpoint_map: Mapping[str, Any]) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    origins: list[tuple[str, str]] = []
    for provider in sorted(endpoint_map):
        origin = normalize_origin(_endpoint_url(endpoint_map[provider]))
        origins.append((provider, origin))
    return {
        "logical_endpoint_count": len(origins),
        "provider_count": len(origins),
        "unique_origin_count": len({origin for _, origin in origins}),
    }, origins


def build_inventory(
    root: Path = ROOT,
    *,
    catalog_endpoints: Mapping[str, Any] | None = None,
    admission_endpoints: Mapping[str, Any] | None = None,
    runtime_snapshot: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a source-separated endpoint inventory without network access."""
    root = Path(root)
    config_path = root / ".github/connectors/llm_providers.yaml"
    snapshot_path = root / "data/g4f-working/working-endpoints.json"
    config_rows = parse_provider_config(config_path.read_text(encoding="utf-8"))
    g4f = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if not isinstance(g4f, dict) or g4f.get("schema") != "g4f-working-endpoints/v1":
        raise ValueError("G4F snapshot schema must be g4f-working-endpoints/v1")
    probed_at = g4f.get("probed_at")
    if not isinstance(probed_at, str):
        raise ValueError("G4F snapshot probed_at is required")
    try:
        probed_time = dt.datetime.fromisoformat(probed_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("G4F snapshot probed_at must be ISO-8601") from exc
    if probed_time.tzinfo is None:
        raise ValueError("G4F snapshot probed_at must include a timezone")

    if catalog_endpoints is None or admission_endpoints is None:
        root_string = str(root.resolve())
        if root_string not in sys.path:
            sys.path.insert(0, root_string)
        if catalog_endpoints is None:
            catalog_endpoints = importlib.import_module("scripts.provider_model_catalog").ENDPOINTS
        if admission_endpoints is None:
            admission_endpoints = importlib.import_module("llm_api_hub.server.research_providers").ENDPOINTS

    config_origins = [(row["provider"], row["origin"]) for row in config_rows]
    catalog_summary, catalog_origins = _source_summary(catalog_endpoints or {})
    admission_summary, admission_origins = _source_summary(admission_endpoints or {})
    all_origins = config_origins + catalog_origins + admission_origins
    distribution = Counter(origin for _, origin in all_origins)

    universe = g4f.get("universe")
    endpoints = g4f.get("endpoints")
    providers_ok = g4f.get("providers_ok")
    if (not isinstance(universe, dict) or not isinstance(endpoints, list)
            or not isinstance(providers_ok, dict)):
        raise ValueError("G4F snapshot has an invalid shape")
    universe_counts = {
        field: _snapshot_count(universe.get(field), f"universe.{field}")
        for field in ("providers_total", "fork_pairs_distinct", "upstream_pairs", "pairs_total")
    }
    attempted = _snapshot_count(g4f.get("attempted"), "attempted")
    inference_ok = _snapshot_count(g4f.get("inference_ok"), "inference_ok")
    for provider, count in providers_ok.items():
        if not isinstance(provider, str):
            raise ValueError("G4F snapshot providers_ok keys must be strings")
        _snapshot_count(count, f"providers_ok.{provider}")
    for row in endpoints:
        if (not isinstance(row, dict) or not isinstance(row.get("provider"), str) or not row["provider"]
                or not isinstance(row.get("model"), str) or not row["model"]):
            raise ValueError("G4F snapshot has an invalid endpoint row")

    config_provider_states: dict[str, Any] = {}
    for row in config_rows:
        config_provider_states[row["provider"]] = row["enabled"]
    enabled = sum(value is True for value in config_provider_states.values())
    disabled = sum(value is False for value in config_provider_states.values())
    unknown = len(config_provider_states) - enabled - disabled

    declared_count = len(all_origins)
    runtime = _runtime_observation(runtime_snapshot)
    return {
        "schema": "endpoint-pool-inventory/v1",
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "summary": {
            "declared_logical_endpoint_count": declared_count,
            "unique_origin_count": len(distribution),
            "logical_endpoint_source_counts": {
                "provider_config": len(config_rows),
                "model_catalog": catalog_summary["logical_endpoint_count"],
                "native_admission": admission_summary["logical_endpoint_count"],
            },
        },
        "sources": {
            "provider_config": {
                "logical_endpoint_count": len(config_rows),
                "provider_count": len(config_provider_states),
                "enabled_provider_count": enabled,
                "disabled_provider_count": disabled,
                "unknown_enabled_state_count": unknown,
                "unique_origin_count": len({origin for _, origin in config_origins}),
            },
            "model_catalog": catalog_summary,
            "native_admission": admission_summary,
            "g4f_snapshot": {
                "source_schema": g4f["schema"],
                "probed_at": probed_at,
                "providers_total": universe_counts["providers_total"],
                "distinct_provider_model_pairs": universe_counts["fork_pairs_distinct"],
                "upstream_provider_model_pairs": universe_counts["upstream_pairs"],
                "total_provider_model_pairs": universe_counts["pairs_total"],
                "attempted_pairs": attempted,
                "inference_ok_pairs": inference_ok,
                "inference_ok_endpoint_rows": len(endpoints),
                "providers_with_inference_ok": len(providers_ok),
                "http_origin_coverage": "unavailable",
            },
        },
        "origin_distribution": [
            {"origin": origin, "declaration_count": distribution[origin]}
            for origin in sorted(distribution)
        ],
        "runtime_observation": runtime,
        "safety": {
            "network_requests": 0,
            "routing_behavior_changed": False,
            "credentials_emitted": False,
            "url_paths_emitted": False,
            "model_ids_emitted": False,
        },
    }


def _load_runtime_snapshot(path: str | None) -> Mapping[str, Any] | None:
    if path is None:
        return None
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("runtime snapshot must be a JSON object")
    return value


def _write_output(document: dict[str, Any], output: str) -> None:
    rendered = json.dumps(document, indent=2, sort_keys=True) + "\n"
    if output == "-":
        print(rendered, end="")
        return
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".endpoint-inventory-", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-snapshot", help="explicit runtime-transport-observation/v1 JSON file")
    parser.add_argument("--output", default="-", help="JSON output path; '-' writes to stdout")
    args = parser.parse_args(argv)
    try:
        runtime = _load_runtime_snapshot(args.runtime_snapshot)
        _write_output(build_inventory(ROOT, runtime_snapshot=runtime), args.output)
    except (OSError, ValueError, ImportError, json.JSONDecodeError) as exc:
        print(f"endpoint_inventory_error={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
