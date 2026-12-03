from __future__ import annotations

import json
import datetime as dt
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from scripts.ops import provider_free_smoke as smoke


MODEL_ROW = {
    "id": smoke.MODEL,
    "pricing": {"prompt": "0", "completion": "0", "request": "0"},
}


def quota_observation(*, identity=True, free=True, used=2, limit=10, remaining=8, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    observed_at = (now - dt.timedelta(seconds=5)).astimezone(dt.timezone.utc)
    valid_until = observed_at + dt.timedelta(seconds=50)
    observed_at = observed_at.isoformat().replace("+00:00", "Z")
    valid_until = valid_until.isoformat().replace("+00:00", "Z")
    result = {
        "schema": "provider-quota-service-observation/v1",
        "service_id": "openrouter.key",
        "provider_family": "openrouter",
        "source": smoke.provider_quota_service.OPENROUTER_KEY_URL,
        "observed_at": observed_at,
        "scope": "key:primary",
        "scope_status": (
            "credential_selected_key_provider_identity_verified" if identity
            else "credential_selected_key_account_identity_unverified"
        ),
        "status": "observed",
        "request_quota": "observed",
        "valid_until": valid_until,
        "signals": {
            "openrouter_is_free_tier": free,
            "free_model_daily_used": used,
            "free_model_daily_limit": limit,
            "free_model_daily_remaining": remaining,
        },
    }
    if identity:
        result["account_identity"] = {
            "status": "confirmed",
            "account_scope_id": "hmac-sha256:" + "a" * 64,
            "source_url": smoke.provider_quota_service.OPENROUTER_KEY_URL,
            "observed_at": result["observed_at"],
        }
    return result


def test_observe_modes_never_contact_a_provider_or_attempt_inference():
    for execute in (False, True):
        with patch.object(smoke, "request") as catalog_request:
            with patch.object(smoke.provider_quota_service, "observe_service") as quota_reader:
                report = smoke.observe("synthetic-secret", execute=execute)
        catalog_request.assert_not_called()
        quota_reader.assert_not_called()
        assert report["inference_attempted"] is False
        assert report["completion_requests"] == 0
        assert report["inference_ok"] is False
        assert report["production_admission_changed"] is False
        assert report["reason"] == (
            "endpoint_specific_request_headroom_unverified" if execute
            else "explicit_smoke_not_requested"
        )
        assert "synthetic-secret" not in json.dumps(report)


def test_get_only_reads_exact_quota_and_model_catalog_then_holds_for_endpoint_headroom():
    calls = []

    def catalog_request(path, token, payload=None):
        calls.append((path, token, payload))
        assert path == "/models"
        assert payload is None
        return {"data": [MODEL_ROW]}

    with patch.object(smoke.provider_quota_service, "observe_service",
                      return_value=quota_observation()) as quota_reader:
        with patch.object(smoke, "request", side_effect=catalog_request):
            evidence = smoke.observe_get_only("synthetic-secret")

    quota_reader.assert_called_once_with(
        "openrouter.key", "synthetic-secret", scope="key:primary"
    )
    assert calls == [("/models", "synthetic-secret", None)]
    assert evidence["scope"]["account_identity_status"] == "confirmed"
    assert evidence["quota"]["verified"] is True
    assert evidence["quota"]["positive_remaining"] is True
    assert evidence["pricing"]["verified"] is True
    assert evidence["qualification"]["decision"] == "HOLD"
    assert evidence["qualification"]["reason"] == "endpoint_specific_request_headroom_unverified"
    assert "synthetic-secret" not in json.dumps(evidence)


def test_missing_or_null_account_identity_keeps_exact_route_on_hold():
    observation = quota_observation(identity=False)
    reason, free_ok, quota_ok, positive = smoke.quota_decision(observation)
    assert reason == "independent_account_identity_unverified"
    assert free_ok is False and quota_ok is False and positive is False

    observation["account_identity"] = None
    reason, *_ = smoke.quota_decision(observation)
    assert reason == "independent_account_identity_unverified"


def test_stale_or_future_quota_observations_are_rejected():
    now = dt.datetime.now(dt.timezone.utc)
    stale = quota_observation(now=now)
    stale_at = (now - dt.timedelta(minutes=2)).isoformat().replace("+00:00", "Z")
    stale["observed_at"] = stale_at
    stale["valid_until"] = (now - dt.timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    stale["account_identity"]["observed_at"] = stale_at
    reason, free_ok, quota_ok, positive = smoke.quota_decision(stale, now=now)
    assert reason == "stale_or_expired_quota_evidence"
    assert free_ok is True and quota_ok is False and positive is False

    future = quota_observation(now=now)
    future_at = (now + dt.timedelta(seconds=1)).isoformat().replace("+00:00", "Z")
    future["observed_at"] = future_at
    future["account_identity"]["observed_at"] = future_at
    reason, *_ = smoke.quota_decision(future, now=now)
    assert reason == "stale_or_expired_quota_evidence"


def test_nonfree_or_inconsistent_quota_stays_held_without_inference():
    for observation in (
        quota_observation(free=False),
        quota_observation(used=2, limit=10, remaining=7),
        quota_observation(used=10, limit=10, remaining=0),
    ):
        with patch.object(smoke.provider_quota_service, "observe_service", return_value=observation):
            with patch.object(smoke, "request", return_value={"data": [MODEL_ROW]}) as catalog_request:
                evidence = smoke.observe_get_only("synthetic-secret")
        assert catalog_request.call_count == 1
        assert evidence["qualification"]["decision"] == "HOLD"
        assert evidence["qualification"].get("reason") != "evidence_qualified"
        assert evidence["endpoint_headroom"]["verified"] is False


def test_catalog_price_requires_one_exact_model_and_literal_zero_values():
    assert smoke.free_model(MODEL_ROW)
    assert not smoke.free_model({"id": smoke.MODEL, "pricing": {"prompt": "0", "completion": "0.1"}})
    assert not smoke.free_model({"id": smoke.MODEL, "pricing": {"prompt": "0", "completion": "0", "request": "1"}})
    assert not smoke.free_model({"id": "other/model:free", "pricing": {"prompt": "0", "completion": "0"}})


def test_request_builder_accepts_only_catalog_get_and_never_builds_a_post(monkeypatch):
    response_body = json.dumps({"data": [MODEL_ROW]}).encode()
    calls = []

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self, _size):
            return response_body

    class FakeOpener:
        def open(self, request, timeout):
            calls.append((request, timeout))
            return FakeResponse()

    monkeypatch.setattr(smoke.urllib.request, "build_opener", lambda *_handlers: FakeOpener())
    assert smoke.request("/models", "synthetic-secret") == {"data": [MODEL_ROW]}
    request, timeout = calls[0]
    assert request.get_method() == "GET"
    assert request.data is None
    assert request.full_url == smoke.BASE + "/models"
    assert timeout == smoke.TIMEOUT
    for path, payload in (("/chat/completions", None), ("/models", {"model": smoke.MODEL})):
        with pytest.raises(ValueError, match="get_only_endpoint_required"):
            smoke.request(path, "synthetic-secret", payload)
    assert len(calls) == 1


def test_get_only_cli_writes_private_evidence_and_logs_status_only(tmp_path, monkeypatch, capsys):
    tmp_path.chmod(0o700)
    monkeypatch.setenv("OPENROUTER_API_KEY", "never-print-this-key")
    output = tmp_path / "status.json"
    private_output = tmp_path / "private-evidence.json"
    with patch.object(smoke.provider_quota_service, "observe_service",
                      return_value=quota_observation()):
        with patch.object(smoke, "request", return_value={"data": [MODEL_ROW]}) as request:
            assert smoke.main(["--get-only", "--output", str(output),
                               "--private-output", str(private_output)]) == 0

    request.assert_called_once_with("/models", "never-print-this-key")
    status = json.loads(output.read_text())
    private = json.loads(private_output.read_text())
    stdout = capsys.readouterr().out
    assert status == {
        "decision": "HOLD",
        "get_only": True,
        "inference_attempted": False,
        "reason": "endpoint_specific_request_headroom_unverified",
    }
    assert json.loads(stdout) == status
    for sensitive in ("never-print-this-key", "remaining", smoke.MODEL, "hmac-sha256:"):
        assert sensitive not in stdout and sensitive not in output.read_text()
    assert private["quota"]["remaining"] == 8
    assert private["pricing"]["prompt"] == "0"
    assert private_output.stat().st_mode & 0o777 == 0o600


def test_get_only_without_secret_makes_no_request():
    with patch.object(smoke.provider_quota_service, "observe_service") as quota_reader:
        with patch.object(smoke, "request") as request:
            evidence = smoke.observe_get_only(None)
    quota_reader.assert_not_called()
    request.assert_not_called()
    assert evidence["qualification"]["reason"] == "missing_secret"
    assert evidence["qualification"]["decision"] == "HOLD"


def test_deprecated_execute_cli_is_a_network_free_hold(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", "never-print-this-key")
    output = tmp_path / "deprecated.json"
    with patch.object(smoke, "request") as catalog_request:
        with patch.object(smoke.provider_quota_service, "observe_service") as quota_reader:
            assert smoke.main(["--execute", "--output", str(output)]) == 0
    catalog_request.assert_not_called()
    quota_reader.assert_not_called()
    report = json.loads(output.read_text())
    assert report["inference_attempted"] is False
    assert report["completion_requests"] == 0
    assert report["reason"] == "endpoint_specific_request_headroom_unverified"
    assert "never-print-this-key" not in capsys.readouterr().out


def test_private_quota_workflow_runs_get_only_collector_with_ephemeral_private_files():
    path = Path(__file__).resolve().parents[1] / ".github/workflows/provider-batch.yml"
    workflow = yaml.safe_load(path.read_text())
    events = workflow.get("on", workflow.get(True))
    assert events["workflow_dispatch"]["inputs"]["observe_openrouter_quota"]["default"] is False
    job = workflow["jobs"]["private_openrouter_quota"]
    assert "github.event.repository.default_branch" in job["if"]
    assert job["permissions"] == {"contents": "read"}
    assert len(job["steps"]) == 2
    step = job["steps"][1]
    assert step["env"] == {"OPENROUTER_API_KEY": "${{ secrets.OPENROUTER_API_KEY }}"}
    run = step["run"]
    assert "umask 077" in run and "mktemp -d" in run
    assert "trap 'rm -rf -- \"$private_dir\"' EXIT" in run
    assert "scripts/ops/provider_free_smoke.py --get-only" in run
    assert '--output "$private_dir/status.json"' in run
    assert '--private-output "$private_dir/evidence.json"' in run
    for forbidden in ("provider_quota_service.py", "upload-artifact", "GITHUB_STEP_SUMMARY",
                      "curl", "tee ", "cat ", "--execute", "--post"):
        assert forbidden not in run
    assert "secrets." not in str(workflow["jobs"]["contracts"])


def test_deprecated_smoke_workflow_step_is_network_free_only():
    path = Path(__file__).resolve().parents[1] / ".github/workflows/provider-batch.yml"
    workflow = yaml.safe_load(path.read_text())
    events = workflow.get("on", workflow.get(True))
    assert events["workflow_dispatch"]["inputs"]["execute_free_smoke"]["default"] is False
    step = next(s for s in workflow["jobs"]["observe"]["steps"]
                if s.get("name") == "Hold deprecated inference mode without provider calls")
    assert step["if"] == "inputs.execute_free_smoke"
    assert set(step["env"]) == {"OPENROUTER_API_KEY"}
    assert "--execute" in step["run"]
    assert "--get-only" not in step["run"]


def test_scheduled_availability_is_catalog_only():
    path = Path(__file__).resolve().parents[1] / ".github/workflows/provider-availability.yml"
    workflow = yaml.safe_load(path.read_text())
    script = next(s["run"] for s in workflow["jobs"]["probe"]["steps"]
                  if s.get("name") == "Validate configured-provider continuity")
    assert "ok=p[\"catalog_ok\"]" in script
    assert "required_inference=" not in script
