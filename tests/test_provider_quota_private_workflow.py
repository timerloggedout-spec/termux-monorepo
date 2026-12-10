"""Offline workflow contracts: no provider call or credentials are needed."""
import itertools
from pathlib import Path

import yaml


PATH = Path(__file__).resolve().parents[1] / ".github/workflows/provider-batch.yml"


def workflow():
    return yaml.safe_load(PATH.read_text())


def enabled(expression, *, event, trusted, flags):
    expression = expression.replace(
        "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)",
        str(trusted),
    ).replace("github.event_name == 'workflow_dispatch'", str(event == "workflow_dispatch"))
    for name, value in flags.items():
        expression = expression.replace("inputs." + name, str(value))
    return eval(expression.replace("&&", " and ").replace("!", " not "), {"__builtins__": {}}, {})


def test_private_quota_is_manual_default_off_and_no_schedule():
    doc = workflow()
    events = doc.get("on", doc.get(True))  # YAML 1.1 treats 'on' as a boolean.
    assert "schedule" not in events
    assert events["workflow_dispatch"]["inputs"]["observe_openrouter_quota"] == {
        "description": "One read-only OpenRouter current-key GET; attest a private v2 counter proof; no inference or routing changes",
        "type": "boolean", "default": False,
    }
    assert doc["permissions"] == {}
    job = doc["jobs"]["private_openrouter_quota"]
    assert job["permissions"] == {"contents": "read", "id-token": "write", "attestations": "write"}
    expected_other_permissions = {
        "contracts": {"contents": "read"},
        "contracts_diagnostics": {"contents": "read", "issues": "write"},
        "diagnose": {"contents": "read"},
        "observe": {"contents": "read", "pull-requests": "read"},
        "operational_providers": {"contents": "read"},
    }
    assert {name: other.get("permissions", {}) for name, other in doc["jobs"].items()
            if name != "private_openrouter_quota"} == expected_other_permissions
    assert job["needs"] == "contracts"
    assert job["steps"][0]["with"] == {"ref": "${{ github.sha }}", "persist-credentials": False}


def test_all_flag_combinations_isolate_private_read_from_other_provider_jobs():
    jobs = workflow()["jobs"]
    names = ["observe_openrouter_quota", "diagnose_free_limits", "execute_free_smoke", "observe_public_research", "check_operational_providers"]
    for values in itertools.product((False, True), repeat=len(names)):
        flags = dict(zip(names, values))
        for event in ("workflow_dispatch", "pull_request", "push", "schedule"):
            for trusted in (False, True):
                active = {name: enabled(jobs[name]["if"], event=event, trusted=trusted, flags=flags)
                          for name in ("private_openrouter_quota", "diagnose", "observe", "operational_providers")}
                expected = event == "workflow_dispatch" and trusted and values == (True, False, False, False, False)
                assert bool(active["private_openrouter_quota"]) == expected
                if flags["observe_openrouter_quota"]:
                    assert not active["diagnose"] and not active["observe"] and not active["operational_providers"]


def test_private_job_converts_attests_verifies_and_cleans_ephemeral_proof():
    job = workflow()["jobs"]["private_openrouter_quota"]
    steps = job["steps"]
    assert len(steps) == 6
    observe = steps[1]
    assert observe["id"] == "quota_observation"
    assert observe["env"] == {"OPENROUTER_API_KEY": "${{ secrets.OPENROUTER_API_KEY }}"}
    run = observe["run"]
    assert "umask 077" in run and 'mkdir -m 700 -- "$private_dir"' in run
    assert 'printf \'observation_path=%s\\n\' "$private_dir/observation.json" >> "$GITHUB_OUTPUT"' in run
    assert 'printf \'subject_path=%s\\n\' "$private_dir/provider-quota-proof.json" >> "$GITHUB_OUTPUT"' in run
    assert run.count("provider_quota_service.py") == 1
    assert "--service openrouter.key" in run and "--observe" in run
    assert '--private-out "$private_dir/observation.json"' in run
    for forbidden in ("cat ", "upload-artifact", "GITHUB_STEP_SUMMARY", "provider_free_smoke", "quota_poll", "curl", "tee "):
        assert forbidden not in run

    convert = steps[2]
    assert "private v2" in convert["name"]
    assert convert["env"] == {
        "OPENROUTER_API_KEY": "${{ secrets.OPENROUTER_API_KEY }}",
        "OBSERVATION_PATH": "${{ steps.quota_observation.outputs.observation_path }}",
        "PROOF_PATH": "${{ steps.quota_observation.outputs.subject_path }}",
    }
    assert "provider_quota_proof_converter.py" in convert["run"]
    assert "--root \"$GITHUB_WORKSPACE\"" in convert["run"]
    assert "tee " not in convert["run"] and "GITHUB_STEP_SUMMARY" not in convert["run"]

    attest = steps[3]
    assert attest["id"] == "quota_attestation"
    assert attest["uses"] == "actions/attest@v4"
    assert attest["with"] == {
        "subject-path": "${{ steps.quota_observation.outputs.subject_path }}",
        "push-to-registry": False,
        "show-summary": False,
    }

    verify = steps[4]
    assert verify["env"] == {
        "GH_TOKEN": "${{ github.token }}",
        "PROOF_PATH": "${{ steps.quota_observation.outputs.subject_path }}",
    }
    for pin in (
        "gh attestation verify", "--repo timerloggedout-spec/termux-monorepo",
        "--signer-workflow github.com/timerloggedout-spec/termux-monorepo/.github/workflows/provider-batch.yml",
        "--source-ref refs/heads/master", "--cert-oidc-issuer https://token.actions.githubusercontent.com",
        "--predicate-type https://slsa.dev/provenance/v1", "--deny-self-hosted-runners",
    ):
        assert pin in verify["run"]
    assert ">/dev/null 2>&1" in verify["run"]

    cleanup = steps[5]
    assert cleanup["if"] == "always()"
    assert cleanup["env"] == {"PRIVATE_DIR": "${{ steps.quota_observation.outputs.private_dir }}"}
    assert '"$RUNNER_TEMP"/openrouter-quota-observation-*' in cleanup["run"]
    assert "rm -rf -- \"$PRIVATE_DIR\"" in cleanup["run"]
    assert "upload-artifact" not in str(job)
    assert "artifact-metadata" not in str(job["permissions"])
    assert "secrets." not in str(workflow()["jobs"]["contracts"])


def test_new_contracts_run_on_pull_requests_and_pushes():
    doc = workflow()
    events = doc.get("on", doc.get(True))
    commands = str(doc["jobs"]["contracts"])
    assert events["push"]["branches"] == ["master"]
    assert ".github/workflows/provider-batch.yml" in events["push"]["paths"]
    assert ".github/workflows/provider-batch.yml" in events["pull_request"]["paths"]
    for filename in (
        "tests/test_provider_quota_openrouter.py",
        "tests/test_provider_quota_private_workflow.py",
        "tests/test_provider_quota_proof_converter.py",
        "tests/test_quota_counter_reconciliation.py",
        "tests/test_provider_quota_gate.py",
        "tests/test_stamp_fanout.py",
    ):
        assert filename in commands
        assert filename in events["pull_request"]["paths"]
        assert filename in events["push"]["paths"]


def test_observation_registry_does_not_change_legacy_routing_weights():
    import datetime as dt
    import json
    import os
    from unittest.mock import patch
    from scripts import provider_quota_service, quota_poll

    root = PATH.parents[2]
    registry = json.loads((root / "ops/quota/registry.json").read_text())
    row = next(s for s in registry["services"] if s["id"] == "openrouter.key")
    assert row["lane"] == "model-observation"
    record = quota_poll.record(row, None, dt.datetime.now(dt.timezone.utc))
    assert record["lane_id"] not in {"quota-model", "quota-deploy", "quota-data"}
    # Registered live status-only (owner decision, 2026-10-28): the poller
    # carries the reader, but it stays opt-in gated (OPENROUTER_KEY_OBSERVE)
    # and value-free, so the observation still cannot move routing weights.
    assert quota_poll.LIVE["openrouter.key"] is quota_poll.openrouter_key_reader
    with patch.dict(os.environ, {}, clear=True):
        assert quota_poll.openrouter_key_reader(dt.datetime.now(dt.timezone.utc)) is None
    assert all(fn.__module__ != provider_quota_service.__name__ for fn in quota_poll.MULTI)


def test_operational_readiness_is_exclusive_in_every_flag_combination():
    jobs = workflow()["jobs"]
    names = ["observe_openrouter_quota", "diagnose_free_limits", "execute_free_smoke", "observe_public_research", "check_operational_providers"]
    for values in itertools.product((False, True), repeat=len(names)):
        flags = dict(zip(names, values))
        for event in ("workflow_dispatch", "pull_request", "push", "schedule"):
            for trusted in (False, True):
                active = {name: enabled(jobs[name]["if"], event=event, trusted=trusted, flags=flags)
                          for name in ("private_openrouter_quota", "diagnose", "observe", "operational_providers")}
                expected = event == "workflow_dispatch" and trusted and values == (False, False, False, False, True)
                assert bool(active["operational_providers"]) == expected
                if flags["check_operational_providers"]:
                    assert not any(active[name] for name in ("private_openrouter_quota", "diagnose", "observe"))
