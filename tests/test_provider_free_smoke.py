import datetime as dt
import json
from unittest.mock import patch
import urllib.error

import pytest
from scripts.ops import provider_free_smoke as smoke

UTC = dt.timezone.utc


def model(pricing=None):
    return {"id": smoke.MODEL, "pricing": pricing if pricing is not None else {"prompt": "0", "completion": "0", "request": "0"}}


def response():
    return {"model": smoke.MODEL, "choices": [{"message": {"content": "OK"}}], "usage": {"cost": 0}}


def quota_observation(*, free=True, used=2, limit=10, remaining=8, observed_at=None, valid_until=None):
    now = dt.datetime.now(UTC)
    observed_at = observed_at or now.isoformat()
    valid_until = valid_until or (now + dt.timedelta(seconds=60)).isoformat()
    return {
        "schema": "provider-quota-service-observation/v1",
        "service_id": "openrouter.key",
        "provider_family": "openrouter",
        "source": smoke.provider_quota_service.OPENROUTER_KEY_URL,
        "observed_at": observed_at,
        "scope": "key:primary",
        "scope_status": "credential_selected_key_account_identity_unverified",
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


def run(quota=None, catalog=None, completion=None, final_quota=None):
    quota_reads = [quota or quota_observation(), final_quota or quota_observation()]
    replies = [
        {"data": [model()]} if catalog is None else catalog,
        response() if completion is None else completion,
    ]
    with patch.object(smoke.provider_quota_service, "observe_service", side_effect=quota_reads) as quota_reader:
        with patch.object(smoke, "request", side_effect=replies) as request:
            report = smoke.observe("never-serialize-secret", execute=True)
    return report, request, quota_reader


def test_default_never_contacts_provider():
    with patch.object(smoke, "request") as request:
        with patch.object(smoke.provider_quota_service, "observe_service") as quota_reader:
            report = smoke.observe("secret")
    request.assert_not_called()
    quota_reader.assert_not_called()
    assert not report["inference_attempted"]
    assert report["reason"] == "explicit_smoke_not_requested"


def test_missing_secret_never_contacts_provider():
    with patch.object(smoke, "request") as request:
        with patch.object(smoke.provider_quota_service, "observe_service") as quota_reader:
            report = smoke.observe(None, execute=True)
    request.assert_not_called()
    quota_reader.assert_not_called()
    assert report["reason"] == "missing_secret"


@pytest.mark.parametrize("free", [False, 1, "true", None])
def test_non_free_or_unverified_account_never_reaches_catalog_or_inference(free):
    observation = quota_observation(free=free)
    report, request, quota_reader = run(quota=observation)
    assert quota_reader.call_count == 1
    request.assert_not_called()
    assert report["reason"] == "free_account_unverified"
    assert not report["inference_attempted"]


@pytest.mark.parametrize("field,value", [("scope", "key:other"), ("source", "https://other.invalid/key"),
                                         ("request_quota", "unknown"), ("status", "unknown")])
def test_quota_evidence_must_be_exact_and_source_bound(field, value):
    observation = quota_observation()
    observation[field] = value
    report, request, quota_reader = run(quota=observation)
    assert quota_reader.call_count == 1
    request.assert_not_called()
    assert report["reason"] == "quota_observation_unverified"
    assert not report["inference_attempted"]


@pytest.mark.parametrize("used,limit,remaining", [(2, 10, 7), (True, 10, 9), (-1, 10, 11), (2, 0, 0), (2.0, 10, 8)])
def test_malformed_or_inconsistent_daily_request_counter_blocks(used, limit, remaining):
    report, request, quota_reader = run(quota=quota_observation(used=used, limit=limit, remaining=remaining))
    assert quota_reader.call_count == 1
    request.assert_not_called()
    assert report["reason"] == "free_model_quota_unverified"
    assert not report["positive_remaining_quota_verified"]


def test_zero_remaining_quota_blocks_before_catalog_or_inference():
    report, request, quota_reader = run(quota=quota_observation(used=10, limit=10, remaining=0))
    assert quota_reader.call_count == 1
    request.assert_not_called()
    assert report["reason"] == "free_model_quota_exhausted"
    assert report["free_model_quota_verified"]
    assert not report["positive_remaining_quota_verified"]
    serialized = json.dumps(report)
    assert all(counter not in serialized for counter in (
        "free_model_daily_used", "free_model_daily_limit", "free_model_daily_remaining"
    ))


def test_stale_or_expired_quota_evidence_blocks_before_catalog_or_inference():
    now = dt.datetime.now(UTC)
    stale = quota_observation(observed_at=(now - dt.timedelta(seconds=61)).isoformat(),
                              valid_until=(now + dt.timedelta(seconds=10)).isoformat())
    expired = quota_observation(observed_at=(now - dt.timedelta(seconds=10)).isoformat(),
                                valid_until=(now - dt.timedelta(seconds=1)).isoformat())
    for observation in (stale, expired):
        report, request, quota_reader = run(quota=observation)
        assert quota_reader.call_count == 1
        request.assert_not_called()
        assert report["reason"] == "stale_or_expired_quota_evidence"
        assert not report["inference_attempted"]


@pytest.mark.parametrize("pricing", [{}, {"prompt": "0"}, {"prompt": "0", "completion": ".1"}, {"prompt": "0", "completion": "0", "request": "1"}, {"prompt": "NaN", "completion": "0"}, {"prompt": False, "completion": "0"}, {"prompt": None, "completion": "0"}, {"prompt": "-1", "completion": "0"}])
def test_nonzero_or_incomplete_pricing_blocks_all_posts(pricing):
    report, request, quota_reader = run(catalog={"data": [model(pricing)]})
    assert quota_reader.call_count == 1
    assert request.call_count == 1
    assert report["reason"] == "exact_zero_price_model_unverified"
    assert not report["inference_attempted"]


@pytest.mark.parametrize("rows", [[], [model(), model()], [{"id": "another/model:free", "pricing": {"prompt": "0", "completion": "0"}}]])
def test_missing_ambiguous_or_other_exact_model_is_not_selected(rows):
    report, request, quota_reader = run(catalog={"data": rows})
    assert quota_reader.call_count == 1
    assert request.call_count == 1
    assert not report["inference_attempted"]


def test_final_fresh_quota_recheck_blocks_when_another_job_consumed_capacity():
    report, request, quota_reader = run(final_quota=quota_observation(used=10, limit=10, remaining=0))
    assert quota_reader.call_count == 2
    assert request.call_count == 1  # catalog only; no completion POST
    assert report["reason"] == "free_model_quota_exhausted"
    assert not report["positive_remaining_quota_verified"]
    assert not report["inference_attempted"]


def test_one_bounded_smoke_with_zero_price_no_fallback_and_fresh_positive_quota():
    report, request, quota_reader = run()
    assert report["schema"] == "provider-free-smoke/v2"
    assert report["inference_ok"]
    assert report["completion_requests"] == 1
    assert report["free_account_verified"]
    assert report["free_model_quota_verified"]
    assert report["positive_remaining_quota_verified"]
    assert request.call_count == 2
    assert quota_reader.call_count == 2
    assert quota_reader.call_args_list[0].args == ("openrouter.key", "never-serialize-secret")
    assert quota_reader.call_args_list[0].kwargs == {"scope": "key:primary"}
    assert request.call_args.args[0:2] == ("/chat/completions", "never-serialize-secret")
    payload = request.call_args.args[2]
    assert payload["model"] == smoke.MODEL
    assert payload["max_tokens"] == 16
    assert payload["stream"] is False
    assert "models" not in payload and "plugins" not in payload and "tools" not in payload
    assert payload["provider"] == {"allow_fallbacks": False, "require_parameters": True, "max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0}}
    assert "never-serialize-secret" not in json.dumps(report)
    assert report["production_admission_changed"] is False


@pytest.mark.parametrize("completion", [{}, {"model": "other", "choices": [{"message": {"content": "OK"}}]}, {"model": smoke.MODEL, "choices": [{"message": {"content": "private-provider-text"}}]}, {"model": smoke.MODEL, "choices": [{"message": {"content": "OK"}}], "usage": {"cost": ".1"}}, {"model": smoke.MODEL, "choices": [{"message": {"content": "OK"}}], "usage": {}}])
def test_invalid_completion_or_cost_never_claims_success(completion):
    report, request, quota_reader = run(completion=completion)
    assert request.call_count == 2
    assert quota_reader.call_count == 2
    assert not report["inference_ok"]
    assert "private-provider-text" not in json.dumps(report)


def test_error_no_retry_no_body_no_token():
    error = urllib.error.HTTPError("https://private?key=secret", 429, "private", {}, None)
    with patch.object(smoke.provider_quota_service, "observe_service", side_effect=[quota_observation(), quota_observation()]) as quota_reader:
        with patch.object(smoke, "request", side_effect=[{"data": [model()]}, error]) as request:
            report = smoke.observe("never-leak", execute=True)
    assert request.call_count == 2
    assert quota_reader.call_count == 2
    assert report["completion_requests"] == 1
    assert report["reason"] == "inference_http_429"
    assert "private" not in json.dumps(report) and "never-leak" not in json.dumps(report)


def test_get_only_collects_key_quota_and_exact_catalog_price_without_inference():
    with patch.object(smoke.provider_quota_service, "observe_service",
                      return_value=quota_observation()) as quota_reader:
        with patch.object(smoke, "request", return_value={"data": [model()]}) as request:
            evidence = smoke.observe_get_only("private-key")

    quota_reader.assert_called_once_with("openrouter.key", "private-key", scope="key:primary")
    request.assert_called_once_with("/models", "private-key")
    assert evidence["quota"]["verified"] is True
    assert evidence["quota"]["positive_remaining"] is True
    assert evidence["quota"]["remaining"] == 8
    assert evidence["pricing"]["verified"] is True
    assert evidence["pricing"]["prompt"] == "0"
    assert evidence["pricing"]["completion"] == "0"
    assert evidence["scope"]["account_identity_status"] == "unverified"
    assert evidence["scope"]["source_scope_status"] == "credential_selected_key_account_identity_unverified"
    assert evidence["qualification"]["decision"] == "HOLD"
    assert evidence["qualification"]["reason"] == "account_identity_and_endpoint_headroom_unverified"
    assert "private-key" not in json.dumps(evidence)


def test_get_only_cli_writes_owner_private_evidence_and_logs_status_only(
        tmp_path, monkeypatch, capsys):
    tmp_path.chmod(0o700)
    monkeypatch.setenv("OPENROUTER_API_KEY", "never-print-this-key")
    output = tmp_path / "status.json"
    private_output = tmp_path / "private-evidence.json"
    with patch.object(smoke.provider_quota_service, "observe_service",
                      return_value=quota_observation()):
        with patch.object(smoke, "request", return_value={"data": [model()]}) as request:
            assert smoke.main(["--get-only", "--output", str(output),
                               "--private-output", str(private_output)]) == 0

    request.assert_called_once_with("/models", "never-print-this-key")
    status = json.loads(output.read_text())
    private = json.loads(private_output.read_text())
    stdout = capsys.readouterr().out
    assert status == {"decision": "HOLD", "get_only": True,
                      "inference_attempted": False,
                      "reason": "account_identity_and_endpoint_headroom_unverified"}
    assert json.loads(stdout) == status
    assert "never-print-this-key" not in stdout
    assert "remaining" not in stdout and smoke.MODEL not in stdout
    assert private["quota"]["remaining"] == 8
    assert private["pricing"]["prompt"] == "0"
    assert private_output.stat().st_mode & 0o777 == 0o600


def test_get_only_without_secret_makes_no_request(tmp_path, monkeypatch):
    tmp_path.chmod(0o700)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with patch.object(smoke.provider_quota_service, "observe_service") as quota_reader:
        with patch.object(smoke, "request") as request:
            evidence = smoke.observe_get_only(None)
    quota_reader.assert_not_called()
    request.assert_not_called()
    assert evidence["qualification"]["reason"] == "missing_secret"
    assert evidence["qualification"]["decision"] == "HOLD"


def test_account_labels_balances_and_quota_counts_are_not_persisted():
    observation = quota_observation()
    observation["private_label"] = "PRIVATE_ACCOUNT_LABEL"
    observation["private_id"] = "PRIVATE_ACCOUNT_ID"
    observation["signals"]["openrouter_effective_budget_remaining_usd"] = 12345.0
    report, _, _ = run(quota=observation)
    encoded = json.dumps(report)
    assert report["inference_ok"]
    assert "PRIVATE" not in encoded and "12345" not in encoded


def test_transport_is_bounded_and_redirects_refused():
    assert smoke.NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.invalid") is None
    with pytest.raises(ValueError, match="invalid_endpoint"):
        smoke.request("https://evil.invalid", "secret")


def test_cli_requires_explicit_execution(tmp_path):
    path = tmp_path / "receipt.json"
    with patch.object(smoke, "request") as request:
        with patch.object(smoke.provider_quota_service, "observe_service") as quota_reader:
            assert smoke.main(["--output", str(path)]) == 0
    request.assert_not_called()
    quota_reader.assert_not_called()
    assert json.loads(path.read_text())["completion_requests"] == 0


def test_smoke_workflow_is_explicit_default_branch_only_and_secret_scoped():
    from pathlib import Path
    import yaml
    workflow = yaml.safe_load((Path(__file__).resolve().parents[1] / '.github/workflows/provider-batch.yml').read_text())
    events = workflow.get('on', workflow.get(True))
    assert events['workflow_dispatch']['inputs']['execute_free_smoke']['default'] is False
    assert 'github.event.repository.default_branch' in workflow['jobs']['observe']['if']
    step = next(s for s in workflow['jobs']['observe']['steps'] if s.get('name') == 'Execute one explicitly requested verified no-cost smoke')
    assert step['if'] == 'inputs.execute_free_smoke'
    assert set(step['env']) == {'OPENROUTER_API_KEY'}
    assert '--execute' in step['run']


def test_scheduled_availability_is_catalog_only():
    from pathlib import Path
    import yaml
    workflow = yaml.safe_load((Path(__file__).resolve().parents[1] / '.github/workflows/provider-availability.yml').read_text())
    script = next(s['run'] for s in workflow['jobs']['probe']['steps'] if s.get('name') == 'Validate configured-provider continuity')
    assert 'ok=p["catalog_ok"]' in script
    assert 'required_inference=' not in script


def test_exact_canonical_response_model_is_accepted_without_routing_change():
    completion = response()
    completion['model'] = smoke.MODEL.removesuffix(':free')
    report, request, quota_reader = run(completion=completion)
    assert report['inference_ok']
    assert request.call_args.args[2]['model'] == smoke.MODEL
    assert quota_reader.call_count == 2


def test_inventory_direct_cli_has_import_parity(tmp_path):
    import os
    from pathlib import Path
    import subprocess
    import sys
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, GH_TOKEN='')
    env.pop('PYTHONPATH', None)
    path = tmp_path / 'inventory.json'
    result = subprocess.run([sys.executable, str(root / 'scripts/ops/provider_secret_inventory.py'), '--output', str(path)], cwd=tmp_path, env=env, text=True, capture_output=True)
    assert result.returncode == 0
    assert json.loads(path.read_text())['reason'] == 'missing_inventory_credential'


def test_limit_diagnostics_are_explicit_read_only_and_secret_scoped():
    from pathlib import Path
    import yaml
    workflow = yaml.safe_load((Path(__file__).resolve().parents[1] / '.github/workflows/provider-batch.yml').read_text())
    events = workflow.get('on', workflow.get(True))
    assert events['workflow_dispatch']['inputs']['diagnose_free_limits']['default'] is False
    job = workflow['jobs']['diagnose']
    step = next(s for s in job['steps'] if s.get('name') == 'Diagnose existing free-key limits without inference')
    assert 'inputs.diagnose_free_limits' in job['if']
    assert job['permissions'] == {'contents': 'read'}
    assert set(step['env']) == {'OPENROUTER_API_KEY'}
    assert 'scripts.ops.provider_free_diagnostics' in step['run']
    assert '--execute' not in step['run']
    assert 'github.event.repository.default_branch' in job['if']
    assert '!inputs.diagnose_free_limits' in workflow['jobs']['observe']['if']
