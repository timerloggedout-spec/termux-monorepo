from __future__ import annotations

import datetime as dt
import json
import sys

import pytest

from scripts.ops import doe_endpoint_gate as gate
from scripts.ops import provider_invoke

NOW = dt.datetime(2026, 12, 3, 17, 40, tzinfo=dt.timezone.utc)
MODEL = "llama-3.3-70b-versatile"
SCOPE = "opaque-scope-groq-test"
PROVIDER = "groq"


def iso(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def private_json(tmp_path, name, value):
    tmp_path.chmod(0o700)
    path = tmp_path / name
    path.write_text(json.dumps(value), encoding="utf-8")
    path.chmod(0o600)
    return path


def evidence_docs(now=NOW):
    observed = now - dt.timedelta(seconds=30)
    expires = now + dt.timedelta(minutes=4)
    endpoint_url = provider_invoke.resolve_provider(PROVIDER)[0]
    admission = {
        "provider": PROVIDER,
        "model": MODEL,
        "free_account_verified": True,
        "terms_accepted": True,
        "data_class": "public",
        "expires_at": iso(now + dt.timedelta(hours=1)),
        "account_scope_id": SCOPE,
        "account_evidence": {
            "status": "confirmed",
            "account_scope_id": SCOPE,
            "account_type": "free",
            "observed_at": iso(observed),
            "expires_at": iso(expires),
            "source_url": "https://provider.example/account-plan",
        },
        "pricing": {
            "currency": "USD",
            "account_scope_id": SCOPE,
            "input_usd_per_1m_tokens": 0,
            "output_usd_per_1m_tokens": 0,
            "observed_at": iso(observed),
            "expires_at": iso(expires),
            "source_url": "https://provider.example/pricing",
        },
    }
    quota = {
        "provider": PROVIDER,
        "model": MODEL,
        "account_scope_id": SCOPE,
        "quota_unit": "requests",
        "evidence_status": "confirmed",
        "horizon": "H0",
        "limit": 10,
        "used": 2,
        "remaining": 8,
        "observed_at": iso(observed),
        "reset_at": iso(now + dt.timedelta(hours=1)),
        "expires_at": iso(expires),
        "source_url": "https://provider.example/quota",
        "endpoint_headroom": {
            "endpoint_url": endpoint_url,
            "account_scope_id": SCOPE,
            "bucket_key": "groq/model/requests/opaque-scope-groq-test",
            "unit": "requests",
            "basis": "live",
            "remaining_requests": 8,
            "observed_at": iso(observed),
            "expires_at": iso(expires),
            "source_url": "https://provider.example/quota",
        },
    }
    return {"schema": "research-provider-admission/v1", "entries": [admission]}, {
        "schema": "provider-quota-evidence/v1", "entries": [quota]
    }


def preregistration(now=NOW):
    return {
        "schema": gate.PREREG_SCHEMA,
        "protocol": "5587",
        "work_item": {
            "kind": "issue",
            "ref": "5587",
            "url": "https://github.com/timerloggedout-spec/termux-monorepo/issues/5587",
        },
        "endpoint": {"provider": PROVIDER, "model": MODEL},
        "data_class": "public_synthetic",
        "registered_at": iso(now - dt.timedelta(minutes=10)),
        "expires_at": iso(now + dt.timedelta(hours=1)),
        "filing_url": "https://github.com/timerloggedout-spec/termux-monorepo/issues/5587#issuecomment-123456",
        "success_criteria": ["One exact task completion is receipted."],
        "falsifiers": ["Any non-zero price or scope mismatch blocks the attempt."],
        "attempt_2": {
            "enabled": True,
            "max_attempts": 2,
            "receipt_required": True,
            "fresh_preflight_required": True,
            "eligible_failure_classes": ["provider_capacity", "transport_connect_before_send"],
        },
    }


def attempt_one_receipt(prereg):
    return {
        "schema": gate.RECEIPT_SCHEMA,
        "receipt_id": "synthetic-receipt-1",
        "run_id": "synthetic-run-1",
        "source_url": "https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/123",
        "work_item": prereg["work_item"],
        "preregistration_sha256": gate.preregistration_sha256(prereg),
        "provider": PROVIDER,
        "model": MODEL,
        "account_scope_id": SCOPE,
        "endpoint_url": provider_invoke.resolve_provider(PROVIDER)[0],
        "attempt": 1,
        "recorded_at": iso(NOW - dt.timedelta(minutes=1)),
        "result_class": "provider_capacity",
        "completed": False,
        "provider_request_count": 1,
    }


def configure_private_environment(tmp_path, monkeypatch, *, quota=None, now=NOW):
    policy, default_quota = evidence_docs(now)
    policy_path = private_json(tmp_path, "admission.json", policy)
    quota_doc = quota if quota is not None else default_quota
    quota_path = private_json(tmp_path, "quota.json", quota_doc)
    monkeypatch.setenv("LLM_API_HUB_PROVIDER_POLICY", str(policy_path))
    monkeypatch.setenv("PROVIDER_QUOTA_EVIDENCE_FILE", str(quota_path))
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-test-credential")
    return quota_path


def forbid_network(*args, **kwargs):
    raise AssertionError("offline gate attempted network I/O")


def test_attempt_one_reuses_exact_admission_and_endpoint_headroom_without_network(
        tmp_path, monkeypatch):
    quota_path = configure_private_environment(tmp_path, monkeypatch)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)

    verdict = gate.evaluate_gate(preregistration(), evidence_docs()[1], quota_path=str(quota_path), now=NOW)

    assert verdict == {"decision": "READY", "reason": "evidence_qualified"}


def test_attempt_two_requires_receipt_bound_to_the_same_preregistration_and_scope(
        tmp_path, monkeypatch):
    quota_path = configure_private_environment(tmp_path, monkeypatch)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)
    prereg = preregistration()
    receipt = attempt_one_receipt(prereg)

    verdict = gate.evaluate_gate(prereg, evidence_docs()[1], attempt=2, receipt=receipt,
                                 quota_path=str(quota_path), now=NOW)

    assert verdict == {"decision": "READY", "reason": "evidence_qualified"}


@pytest.mark.parametrize("mutation", [
    lambda r: r.update(preregistration_sha256="0" * 64),
    lambda r: r.update(account_scope_id="other-scope"),
    lambda r: r.update(result_class="quota_unknown"),
    lambda r: r.update(completed=True),
    lambda r: r.update(provider_request_count=2),
])
def test_attempt_two_holds_on_unbound_or_ineligible_receipt(tmp_path, monkeypatch, mutation):
    quota_path = configure_private_environment(tmp_path, monkeypatch)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)
    prereg = preregistration()
    receipt = attempt_one_receipt(prereg)
    mutation(receipt)

    verdict = gate.evaluate_gate(prereg, evidence_docs()[1], attempt=2, receipt=receipt,
                                 quota_path=str(quota_path), now=NOW)

    assert verdict == {"decision": "HOLD", "reason": "attempt_2_receipt_unverified"}


@pytest.mark.parametrize("mutation", [
    lambda q: q["endpoint_headroom"].update(endpoint_url="https://other.example/chat"),
    lambda q: q["endpoint_headroom"].update(account_scope_id="other-scope"),
    lambda q: q["endpoint_headroom"].update(remaining_requests=0),
    lambda q: q["endpoint_headroom"].update(observed_at=iso(NOW - dt.timedelta(minutes=6))),
    lambda q: q["endpoint_headroom"].update(basis="unattested"),
])
def test_endpoint_headroom_must_be_exact_fresh_positive_and_same_scope(
        tmp_path, monkeypatch, mutation):
    _, quota_doc = evidence_docs()
    mutation(quota_doc["entries"][0])
    quota_path = configure_private_environment(tmp_path, monkeypatch, quota=quota_doc)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)

    verdict = gate.evaluate_gate(preregistration(), quota_doc, quota_path=str(quota_path), now=NOW)

    assert verdict == {"decision": "HOLD", "reason": "headroom_unverified"}


def test_coverage_stamped_upper_bound_requires_a_fresh_endpoint_and_scope_receipt(
        tmp_path, monkeypatch):
    _, quota_doc = evidence_docs()
    quota = quota_doc["entries"][0]
    headroom = quota["endpoint_headroom"]
    headroom.update(basis="coverage_stamped_upper_bound", remaining_requests=5)
    headroom["coverage_stamp"] = {
        "status": "confirmed",
        "endpoint_url": headroom["endpoint_url"],
        "account_scope_id": SCOPE,
        "unit": "requests",
        "upper_bound_requests": 5,
        "observed_at": iso(NOW - dt.timedelta(seconds=20)),
        "expires_at": iso(NOW + dt.timedelta(minutes=3)),
        "source_url": "https://provider.example/coverage-stamp",
        "sha256": "a" * 64,
    }
    quota_path = configure_private_environment(tmp_path, monkeypatch, quota=quota_doc)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)

    verdict = gate.evaluate_gate(preregistration(), quota_doc, quota_path=str(quota_path), now=NOW)

    assert verdict == {"decision": "READY", "reason": "evidence_qualified"}


def test_unstamped_coverage_upper_bound_holds(tmp_path, monkeypatch):
    _, quota_doc = evidence_docs()
    quota_doc["entries"][0]["endpoint_headroom"].update(
        basis="coverage_stamped_upper_bound", remaining_requests=5)
    quota_path = configure_private_environment(tmp_path, monkeypatch, quota=quota_doc)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)

    verdict = gate.evaluate_gate(preregistration(), quota_doc, quota_path=str(quota_path), now=NOW)

    assert verdict == {"decision": "HOLD", "reason": "headroom_unverified"}


def test_preregistration_requires_criteria_falsifiers_and_live_expiry(tmp_path, monkeypatch):
    quota_path = configure_private_environment(tmp_path, monkeypatch)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)
    prereg = preregistration()
    prereg["falsifiers"] = []

    verdict = gate.evaluate_gate(prereg, evidence_docs()[1], quota_path=str(quota_path), now=NOW)

    assert verdict == {"decision": "HOLD", "reason": "preregistration_unverified"}


def test_private_input_file_requires_owner_only_permissions_and_stays_outside_worktree(tmp_path):
    private = private_json(tmp_path, "private.json", {"ok": True})
    assert gate._private_local_file(str(private)) is True
    private.chmod(0o644)
    assert gate._private_local_file(str(private)) is False


def test_cli_output_contains_only_sanitized_gate_state(tmp_path, monkeypatch, capsys):
    now = dt.datetime.now(dt.timezone.utc)
    quota_path = configure_private_environment(tmp_path, monkeypatch, now=now)
    prereg_path = private_json(tmp_path, "preregistration.json", preregistration(now))
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)

    assert gate.main(["--preregistration-file", str(prereg_path),
                      "--quota-evidence-file", str(quota_path)]) == 0
    output = capsys.readouterr().out

    for sensitive in ("synthetic-test-credential", SCOPE, MODEL, "groq", "remaining_requests", "provider.example"):
        assert sensitive not in output
    assert json.loads(output) == {
        "attempt": 1,
        "decision": "READY",
        "provider_call_made": False,
        "reason": "evidence_qualified",
        "schema": gate.RESULT_SCHEMA,
    }


def test_expected_work_item_mismatch_holds_before_admission(tmp_path, monkeypatch):
    quota_path = configure_private_environment(tmp_path, monkeypatch)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)
    prereg = preregistration()
    wrong_work_item = {**prereg["work_item"], "ref": "5588",
                       "url": "https://github.com/timerloggedout-spec/termux-monorepo/issues/5588"}

    verdict = gate.evaluate_gate(prereg, evidence_docs()[1], quota_path=str(quota_path),
                                 expected_work_item=wrong_work_item, now=NOW)

    assert verdict == {"decision": "HOLD", "reason": "work_item_unverified"}


def test_session_consumes_evidenced_headroom_and_holds_before_extra_request(
        tmp_path, monkeypatch):
    _, quota_doc = evidence_docs()
    quota = quota_doc["entries"][0]
    quota.update(limit=10, used=9, remaining=1)
    quota["endpoint_headroom"]["remaining_requests"] = 1
    quota_path = configure_private_environment(tmp_path, monkeypatch, quota=quota_doc)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)
    prereg = preregistration()
    session = gate.EndpointGateSession(
        prereg, quota_doc, quota_path=str(quota_path),
        expected_work_item=prereg["work_item"], now=NOW,
    )
    resolved_url, secret_names, _, _ = provider_invoke.resolve_provider(PROVIDER)
    arm = {"model": MODEL, "endpoint": {"provider": PROVIDER,
                                           "url": resolved_url,
                                           "secret_env": secret_names[0]}}

    assert session.preflight(arm) == {"decision": "READY", "reason": "evidence_qualified"}
    assert session.authorize(arm) is None
    assert session.authorize(arm) == "endpoint_headroom_consumed"
    assert session.requests_authorized == 1


@pytest.mark.parametrize("field,value", [
    ("url", "https://unreviewed.example/chat/completions"),
    ("secret_env", "UNREVIEWED_PROVIDER_KEY"),
])
def test_session_holds_when_arm_route_or_credential_differs_from_reviewed_route(
        tmp_path, monkeypatch, field, value):
    _, quota_doc = evidence_docs()
    quota_path = configure_private_environment(tmp_path, monkeypatch, quota=quota_doc)
    monkeypatch.setattr(provider_invoke, "http_json", forbid_network)
    prereg = preregistration()
    resolved_url, secret_names, _, _ = provider_invoke.resolve_provider(PROVIDER)
    endpoint = {"provider": PROVIDER, "url": resolved_url,
                "secret_env": secret_names[0]}
    endpoint[field] = value
    session = gate.EndpointGateSession(
        prereg, quota_doc, quota_path=str(quota_path),
        expected_work_item=prereg["work_item"], now=NOW,
    )

    assert session.preflight({"model": MODEL, "endpoint": endpoint}) == {
        "decision": "HOLD", "reason": "provider_route_unverified"
    }
