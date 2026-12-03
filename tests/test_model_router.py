import json
import os
import sys
import urllib.request
from unittest.mock import MagicMock

import pytest

# Add scripts to path so we can import model_router
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import scripts.model_router as mr


def test_parse_yaml(tmp_path):
    # Create a dummy yaml file
    yaml_content = """
# Test comment
version: 2
updated_at: "2026-08-09"
models:
  "model/a:free":
    elo: 1300
    role_suitability:
      review: 1.2
      triage: 0.8
  "model/b:free":
    elo: 1100
    role_suitability:
      review: 0.5
      triage: 1.5
"""
    yaml_file = tmp_path / "test_matrix.yaml"
    yaml_file.write_text(yaml_content)

    parsed = mr.parse_yaml(str(yaml_file))
    assert parsed["version"] == 2
    assert parsed["updated_at"] == "2026-08-09"
    assert parsed["models"]["model/a:free"]["elo"] == 1300
    assert parsed["models"]["model/a:free"]["role_suitability"]["review"] == 1.2
    assert parsed["models"]["model/b:free"]["elo"] == 1100
    assert parsed["models"]["model/b:free"]["role_suitability"]["triage"] == 1.5


def test_fetch_openrouter_free_models_success(monkeypatch):
    # Mock response from OpenRouter
    mock_response = MagicMock()
    mock_response.read.return_value = json.dumps({
        "data": [
            {"id": "meta-llama/llama-3.3-70b-instruct:free", "pricing": {"prompt": "0", "completion": "0"}},
            {"id": "google/gemma-3-12b-it:free", "pricing": {"prompt": "0", "completion": "0"}},
            {"id": "paid/model-example", "pricing": {"prompt": "0.0015", "completion": "0.002"}}
        ]
    }).encode("utf-8")

    # Configure the mock response as a proper context manager
    mock_response.__enter__.return_value = mock_response

    # Mock urllib.request.urlopen
    monkeypatch.setattr(urllib.request, "urlopen", lambda *args, **kwargs: mock_response)

    models = mr.fetch_openrouter_free_models()
    assert models is not None
    assert "meta-llama/llama-3.3-70b-instruct:free" in models
    assert "google/gemma-3-12b-it:free" in models
    assert "paid/model-example" not in models


def test_fetch_openrouter_free_models_failure(monkeypatch):
    # Simulate urllib network exception
    def mock_urlopen(*args, **kwargs):
        raise OSError("Network Timeout")

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    models = mr.fetch_openrouter_free_models()
    assert models is None


def test_fetch_openrouter_free_models_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))

    mock_response = MagicMock()
    mock_response.read.return_value = json.dumps({
        "data": [
            {"id": "google/gemma-4-31b-it:free", "pricing": {"prompt": "0", "completion": "0"}}
        ]
    }).encode("utf-8")
    mock_response.__enter__.return_value = mock_response

    call_count = 0
    def mock_urlopen(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        return mock_response

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    # First fetch should trigger network request
    models1 = mr.fetch_openrouter_free_models_cached()
    assert models1 == ["google/gemma-4-31b-it:free"]
    assert call_count == 1

    # Second fetch should use file cache and NOT trigger network request
    models2 = mr.fetch_openrouter_free_models_cached()
    assert models2 == ["google/gemma-4-31b-it:free"]
    assert call_count == 1


def test_usage_counters(tmp_path, monkeypatch):
    # Set COUNTER_DIR environment variable and reload mr.COUNTER_DIR
    monkeypatch.setenv("COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))

    # Usage should start at 0
    usage = mr.get_usage("openrouter", "google/gemma-3-12b-it:free")
    assert usage == 0

    # Increment usage
    new_usage = mr.increment_usage("openrouter", "google/gemma-3-12b-it:free")
    assert new_usage == 1

    # Read again
    usage = mr.get_usage("openrouter", "google/gemma-3-12b-it:free")
    assert usage == 1


def test_main_routing_decision_openrouter(tmp_path, monkeypatch, capsys):
    # Set up test environment
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "true")
    monkeypatch.setenv("HAS_GEMINI", "false")
    monkeypatch.setenv("COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "current_route_admission", lambda provider, model: {"status": "qualified", "reason": None})

    # Create mock success matrix
    matrix_content = """
models:
  "google/gemma-4-31b-it:free":
    elo: 1300
    role_suitability:
      triage: 1.5
"""
    matrix_file = tmp_path / "model-success-matrix.yaml"
    matrix_file.write_text(matrix_content)

    # Redirect success matrix path cleanly without recursion
    original_parse_yaml = mr.parse_yaml
    monkeypatch.setattr(mr, "parse_yaml", lambda path: original_parse_yaml(str(matrix_file)) if "success" in path else {})

    # Mock polling to say google/gemma-4-31b-it:free is available.
    monkeypatch.setattr(
        mr,
        "fetch_openrouter_free_models_cached_with_source",
        lambda: (["google/gemma-4-31b-it:free"], "live"),
    )

    # Redirect GITHUB_OUTPUT
    go_file = tmp_path / "github_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(go_file))

    # Run main
    mr.main()

    # Verify stdout outputs
    captured = capsys.readouterr()
    assert "::set-output name=provider::openrouter" in captured.out
    assert "::set-output name=model::google/gemma-4-31b-it:free" in captured.out
    assert "::set-output name=skip::false" in captured.out

    # Verify GITHUB_OUTPUT file contents
    assert go_file.exists()
    outputs = go_file.read_text()
    assert "provider=openrouter" in outputs
    assert "model=google/gemma-4-31b-it:free" in outputs
    assert "skip=false" in outputs


def test_main_emits_observe_decision_without_changing_legacy_selection(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "true")
    monkeypatch.setenv("HAS_GEMINI", "false")
    monkeypatch.setenv("CAPABILITY_SPINE_OBSERVE", "true")
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "current_route_admission", lambda provider, model: {"status": "qualified", "reason": None})
    matrix_file = tmp_path / "model-success-matrix.yaml"
    matrix_file.write_text(
        "models:\n  \"google/gemma-4-31b-it:free\":\n    elo: 1300\n    role_suitability:\n      triage: 1.3\n"
    )
    original_parse_yaml = mr.parse_yaml
    monkeypatch.setattr(mr, "parse_yaml", lambda path: original_parse_yaml(str(matrix_file)) if "success" in path else {})
    monkeypatch.setattr(
        mr,
        "fetch_openrouter_free_models_cached_with_source",
        lambda: (["google/gemma-4-31b-it:free"], "live"),
    )
    output_file = tmp_path / "github_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    mr.main()

    captured = capsys.readouterr()
    assert "::set-output name=provider::openrouter" in captured.out
    outputs = output_file.read_text()
    assert "decision={" in outputs
    assert '\"mode\":\"observe\"' in outputs
    assert "decision_summary=observe capability=triage" in outputs


def test_observe_feature_gate_keeps_execution_route_and_marks_decision_disabled(tmp_path, monkeypatch):
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "false")
    monkeypatch.setenv("HAS_GEMINI", "true")
    monkeypatch.setenv("CAPABILITY_SPINE_OBSERVE", "false")
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "current_route_admission", lambda provider, model: {"status": "qualified", "reason": None})
    output_file = tmp_path / "github_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    mr.main()

    outputs = output_file.read_text()
    assert 'decision={"schema_version": 2, "mode": "disabled"}' in outputs
    assert "provider=gemini" in outputs
    assert "skip=false" in outputs


def test_stale_target_sha_fails_closed_in_observe_decision_only(tmp_path, monkeypatch):
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "false")
    monkeypatch.setenv("HAS_GEMINI", "true")
    monkeypatch.setenv("CAPABILITY_SPINE_OBSERVE", "true")
    monkeypatch.setenv("TARGET_SHA", "a" * 40)
    monkeypatch.setenv("CURRENT_SHA", "b" * 40)
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "current_route_admission", lambda provider, model: {"status": "qualified", "reason": None})
    output_file = tmp_path / "github_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    mr.main()

    outputs = output_file.read_text()
    assert '"state":"no_eligible_specialist"' in outputs
    assert '"exclusion":"current-SHA gate is missing or stale"' in outputs
    assert "provider=gemini" in outputs
    assert "skip=false" in outputs


def test_catalog_availability_without_current_proof_blocks_execution(tmp_path, monkeypatch):
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "true")
    monkeypatch.setenv("HAS_GEMINI", "false")
    monkeypatch.setenv("CAPABILITY_SPINE_OBSERVE", "false")
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    matrix_file = tmp_path / "model-success-matrix.yaml"
    matrix_file.write_text("models:\n  \"google/gemma-4-31b-it:free\":\n    elo: 1300\n")
    original_parse_yaml = mr.parse_yaml
    monkeypatch.setattr(mr, "parse_yaml", lambda path: original_parse_yaml(str(matrix_file)) if "success" in path else {})
    monkeypatch.setattr(
        mr,
        "fetch_openrouter_free_models_cached_with_source",
        lambda: (["google/gemma-4-31b-it:free"], "live"),
    )
    output_file = tmp_path / "github_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    mr.main()

    outputs = output_file.read_text()
    assert "provider=none" in outputs
    assert "skip=true" in outputs
    assert "admission_state=blocked" in outputs


def test_path_traversal_prevention(tmp_path, monkeypatch):
    import pytest
    import scripts.openrouter_free_catalog as cat

    bad_dir = str(tmp_path / ".." / "escaped")
    monkeypatch.setattr(mr, "COUNTER_DIR", bad_dir)

    with pytest.raises(ValueError, match="Path traversal detected"):
        mr.get_usage("openrouter", "model")

    with pytest.raises(ValueError, match="Path traversal detected"):
        mr.increment_usage("openrouter", "model")

    with pytest.raises(ValueError, match="Path traversal detected"):
        mr.fetch_openrouter_free_models_cached_with_source()

    with pytest.raises(ValueError, match="Path traversal detected"):
        cat.resolve_free_catalog(bad_dir)


def test_symlink_hijacking_prevention(tmp_path, monkeypatch):
    import pytest
    import scripts.openrouter_free_catalog as cat

    target_file = tmp_path / "target.txt"
    target_file.write_text("original")

    symlink_dir = tmp_path / "symlink_dir"
    symlink_dir.symlink_to(tmp_path, target_is_directory=True)

    monkeypatch.setattr(mr, "COUNTER_DIR", str(symlink_dir))
    with pytest.raises(ValueError, match="COUNTER_DIR is a symlink"):
        mr.increment_usage("openrouter", "model")

    real_dir = tmp_path / "counter_dir"
    real_dir.mkdir()
    monkeypatch.setattr(mr, "COUNTER_DIR", str(real_dir))

    usage_symlink = real_dir / "openrouter_model.txt"
    usage_symlink.symlink_to(target_file)

    assert mr.get_usage("openrouter", "model") == 0

    with pytest.raises(ValueError, match="Usage file is a symlink"):
        mr.increment_usage("openrouter", "model")

    cache_symlink = real_dir / "openrouter_models_cache.json"
    cache_symlink.symlink_to(target_file)

    monkeypatch.setattr(mr, "fetch_openrouter_free_models", lambda: ["model:free"])
    mr.fetch_openrouter_free_models_cached_with_source()
    assert target_file.read_text() == "original"

    monkeypatch.setattr(cat, "fetch_live_free_ids", lambda: ["model:free"])
    cat.resolve_free_catalog(str(real_dir))
    assert target_file.read_text() == "original"


def test_secure_permissions_and_creation(tmp_path, monkeypatch):
    import stat

    counter_dir = tmp_path / "secure_dir"
    monkeypatch.setattr(mr, "COUNTER_DIR", str(counter_dir))

    mr.increment_usage("openrouter", "model:free")
    usage_file = counter_dir / "openrouter_model:free.txt"
    assert usage_file.exists()
    mode = os.stat(usage_file).st_mode
    assert stat.S_IMODE(mode) == 0o600

    monkeypatch.setattr(mr, "fetch_openrouter_free_models", lambda: ["model:free"])
    mr.fetch_openrouter_free_models_cached_with_source()
    cache_file = counter_dir / "openrouter_models_cache.json"
    assert cache_file.exists()
    mode = os.stat(cache_file).st_mode
    assert stat.S_IMODE(mode) == 0o600


def _catalog_v5(observed_at, provider_observed_at, rows):
    return {
        "schema": "provider-model-catalog/v5",
        "observed_at": observed_at,
        "provider_observations": {"groq": {"catalog_observed_at": provider_observed_at}},
        "models": rows,
    }


def test_local_catalog_rejects_missing_and_stale_observations(tmp_path):
    import datetime as dt

    now = dt.datetime.now(dt.timezone.utc)
    fresh = now.isoformat()
    stale = (now - dt.timedelta(minutes=10)).isoformat()
    matrix = {"models": {"llama-3.1-8b": {"role_suitability": {"triage": 1.2}}}}
    path = tmp_path / "catalog.json"
    row = [{"provider": "groq", "id": "llama-3.1-8b", "pricing_classification": "free_zero_price"}]
    path.write_text(json.dumps(_catalog_v5(stale, fresh, row)))
    assert mr.local_catalog_routes(str(path), "triage", matrix) == []
    path.write_text(json.dumps(_catalog_v5(fresh, stale, row)))
    assert mr.local_catalog_routes(str(path), "triage", matrix) == []
    path.write_text(json.dumps({**_catalog_v5(fresh, fresh, row), "provider_observations": {}}))
    assert mr.local_catalog_routes(str(path), "triage", matrix) == []


def test_local_catalog_requires_exact_resolution_admission_and_explicit_suitability(tmp_path, monkeypatch):
    import datetime as dt
    from scripts.ops import provider_invoke

    timestamp = dt.datetime.now(dt.timezone.utc).isoformat()
    path = tmp_path / "catalog.json"
    inventory_rows = [
        {"provider": "groq", "id": "llama-3.1-8b", "pricing_classification": "free_zero_price"},
        {"provider": "groq", "id": "catalog-only", "pricing_classification": "free_zero_price"},
    ]
    path.write_text(json.dumps(_catalog_v5(timestamp, timestamp, inventory_rows)))
    matrix = {"models": {
        "llama-3.1-8b": {"elo": 1200, "role_suitability": {"triage": 1.5}},
        "catalog-only": {"elo": 9999},
    }}
    resolved = []
    monkeypatch.setattr(provider_invoke, "resolve_provider", lambda provider: (resolved.append(provider) or "https://api.groq.com/openai/v1/chat/completions", ("GROQ_API_KEY",), "https://api.groq.com/openai/v1/models", ""))
    monkeypatch.setattr(mr, "current_route_admission", lambda provider, model: {"status": "qualified" if model == "llama-3.1-8b" else "blocked"})
    routes = mr.local_catalog_routes(str(path), "triage", matrix)
    assert routes == [{"provider": "groq", "model": "llama-3.1-8b", "score": 1800.0}]
    assert resolved == ["groq"]
    # Projecting candidates must not prune or rewrite the catalog inventory.
    assert json.loads(path.read_text())["models"] == inventory_rows


def test_local_catalog_rejects_boolean_nonpositive_and_nonfinite_suitability(tmp_path, monkeypatch):
    import datetime as dt
    from scripts.ops import provider_invoke

    timestamp = dt.datetime.now(dt.timezone.utc).isoformat()
    path = tmp_path / "catalog.json"
    rows = [{"provider": "groq", "id": "llama-3.1-8b"}]
    path.write_text(json.dumps(_catalog_v5(timestamp, timestamp, rows)))
    monkeypatch.setattr(provider_invoke, "resolve_provider", lambda _provider: (
        "https://api.groq.com/openai/v1/chat/completions", ("GROQ_API_KEY",), None, ""))
    monkeypatch.setattr(mr, "current_route_admission", lambda *_args: {"status": "qualified"})

    for score in (True, 0, -0.1, float("inf"), float("nan"), "1.5"):
        matrix = {"models": {"llama-3.1-8b": {"role_suitability": {"triage": score}}}}
        assert mr.local_catalog_routes(str(path), "triage", matrix) == []


def test_optional_catalog_does_not_replace_static_routes(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "false")
    monkeypatch.setenv("HAS_GEMINI", "true")
    monkeypatch.setenv("CAPABILITY_SPINE_OBSERVE", "false")
    monkeypatch.setenv("MODEL_ROUTER_CATALOG_FILE", str(tmp_path / "missing.json"))
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "current_route_admission", lambda provider, model: {"status": "qualified", "reason": None})
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    mr.main()
    assert "provider=gemini" in output.read_text()
    assert "skip=false" in output.read_text()


@pytest.mark.parametrize("suitability", [None, True, 0, -0.1, float("inf"), float("nan"), "1.5"])
def test_static_routes_require_explicit_positive_finite_suitability(
        tmp_path, monkeypatch, suitability):
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "false")
    monkeypatch.setenv("HAS_GEMINI", "true")
    monkeypatch.setenv("CAPABILITY_SPINE_OBSERVE", "false")
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    entry = {"elo": 1300}
    if suitability is not None:
        entry["role_suitability"] = {"triage": suitability}
    monkeypatch.setattr(mr, "parse_yaml", lambda _path: {"models": {"gemini-3.1-flash-lite": entry}})
    monkeypatch.setattr(mr, "current_route_admission", lambda *_args: {"status": "qualified", "reason": None})
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    mr.main()

    outputs = output.read_text()
    assert "provider=none" in outputs
    assert "skip=true" in outputs
    assert "role_suitability_unverified" in outputs


def test_static_route_selects_with_explicit_positive_suitability(tmp_path, monkeypatch):
    monkeypatch.setenv("ROLE", "triage")
    monkeypatch.setenv("HAS_OMNI", "false")
    monkeypatch.setenv("HAS_OPENROUTER", "false")
    monkeypatch.setenv("HAS_GEMINI", "true")
    monkeypatch.setenv("CAPABILITY_SPINE_OBSERVE", "false")
    monkeypatch.setattr(mr, "COUNTER_DIR", str(tmp_path))
    monkeypatch.setattr(mr, "parse_yaml", lambda _path: {"models": {
        "gemini-3.1-flash-lite": {"elo": 1300, "role_suitability": {"triage": 1.25}}
    }})
    monkeypatch.setattr(mr, "current_route_admission", lambda *_args: {"status": "qualified", "reason": None})
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    mr.main()

    outputs = output.read_text()
    assert "provider=gemini" in outputs
    assert "model=gemini-3.1-flash-lite" in outputs
    assert "skip=false" in outputs
