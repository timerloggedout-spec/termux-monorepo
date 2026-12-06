"""Synthetic safety fixtures only; never used as live experiment observations."""
import datetime as dt
import json
import os
from argparse import Namespace

import pytest
from scripts.model_selection_market import live_task_experiment as mod


def counter(used=2, limit=20, remaining=18):
    return {'data': {'free_model_daily_requests': {'used': used, 'limit': limit, 'remaining': remaining}}}


def test_quota_counter_strict_and_never_converts_credit_balance_to_requests():
    assert mod.parse_daily_counter(counter())['remaining'] == 18
    for bad in ({}, {'data': {'limit_remaining': 100}}, counter(True), counter(2, 20, 17), counter(0, 0, 0)):
        with pytest.raises(ValueError):
            mod.parse_daily_counter(bad)


def test_task_status_is_operational_triage_not_patch_success():
    pr = {'state': 'open', 'merged': False, 'draft': False}
    assert mod.classify_task(pr, ['src/a.py']) == ('OPEN_PATCH', 'review')
    assert mod.classify_task(pr, ['src/a.py'], True) == ('OPEN_PATCH', 'review')
    assert mod.classify_task(pr, ['stake.txt']) == ('OPEN_STAKE', 'implement')
    assert mod.classify_task(pr, ['stake.txt'], True) == ('OPEN_UNVERIFIED', 'inspect')
    assert mod.classify_task({**pr, 'draft': True}, ['src/a.py']) == ('OPEN_DRAFT', 'wait')
    assert mod.classify_task({**pr, 'merged': True}, []) == ('MERGED', 'observe')
    assert mod.classify_task({**pr, 'state': 'closed'}, []) == ('CLOSED_UNMERGED', 'stop')


def test_claim_requires_head_bound_unambiguous_json_including_serialized_wrappers():
    claim = {'head_sha': 'a' * 40, 'status': 'OPEN_PATCH', 'next_action': 'review'}
    text = json.dumps(claim)
    assert mod.parse_claim('answer: ' + text) == claim
    assert mod.parse_claim(json.dumps({'result': text})) == claim
    assert mod.parse_claim(text + json.dumps({**claim, 'head_sha': 'b' * 40})) is None
    assert mod.parse_claim(json.dumps({**claim, 'head_sha': 'abc'})) is None
    assert mod.parse_claim(json.dumps({**claim, 'status': 'SUCCESS'})) is None
    assert mod.parse_claim('{"result": ' + text + ', "result": null}') is None


def test_catalog_never_selects_first_free_and_requires_fresh_explicit_zero_price_model(tmp_path):
    rows = [
        {'provider': 'openrouter', 'id': 'paid:free', 'pricing_classification': 'paid', 'pricing': {'prompt': '0', 'completion': '0'}},
        {'provider': 'openrouter', 'id': 'vendor/ok:free', 'pricing_classification': 'free_zero_price', 'pricing': {'prompt': '0', 'completion': '0'}},
        {'provider': 'openrouter', 'id': 'vendor/also-ok:free', 'pricing_classification': 'free_zero_price', 'pricing': {'prompt': '0', 'completion': '0'}},
        {'provider': 'openrouter', 'id': 'fee:free', 'pricing_classification': 'free_zero_price', 'pricing': {'prompt': '0', 'completion': '0', 'request': '1'}},
        {'provider': 'openrouter', 'id': 'not-free', 'pricing_classification': 'free_zero_price', 'pricing': {'prompt': '0', 'completion': '0'}},
    ]
    path = tmp_path / 'catalog.json'
    mod.write_json(path, {'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'models': rows})
    with pytest.raises(mod.LiveBlocked, match='doe_tournament_model_required'):
        mod.get_free_catalog(path)
    assert mod.get_free_catalog(path, 'vendor/ok:free') == 'openrouter/vendor/ok:free'
    for model in ('paid:free', 'fee:free', 'not-free'):
        with pytest.raises(ValueError):
            mod.get_free_catalog(path, model)
    mod.write_json(path, {'observed_at': '2020-01-01T00:00:00Z', 'models': rows})
    with pytest.raises(ValueError, match='catalog_not_fresh'):
        mod.get_free_catalog(path, 'vendor/ok:free')


def test_private_github_source_is_rejected_before_file_metadata_or_inference(monkeypatch):
    calls = []
    def read(command, endpoint):
        calls.append(endpoint)
        return {'base': {'repo': {'private': True}}}
    monkeypatch.setattr(mod, 'gh_json', read)
    with pytest.raises(ValueError, match='public_source_not_verified'):
        mod.safe_snapshot('https://github.com/example/private/pull/1', 'gh')
    assert len(calls) == 1
    assert not mod.valid_pr_url('https://github.com/evil/repo/pull/1?token=secret')
    assert not mod.valid_pr_url('https://github.com.evil.test/x/y/pull/1')


@pytest.mark.parametrize("changed_revision", ["head", "base"])
def test_snapshot_rejects_head_or_base_revision_race(monkeypatch, changed_revision):
    head, base = "a" * 40, "b" * 40
    initial = {"base": {"repo": {"private": False}, "sha": base},
               "head": {"sha": head}, "title": "fixture", "state": "open",
               "merged_at": None, "draft": False, "changed_files": 1}
    confirmed = json.loads(json.dumps(initial))
    confirmed["head"]["sha"] = "c" * 40 if changed_revision == "head" else head
    confirmed["base"]["sha"] = "d" * 40 if changed_revision == "base" else base
    responses = [initial, [{"filename": "src/fixture.py"}], confirmed]
    calls = []

    def read(_command, endpoint):
        calls.append(endpoint)
        return responses.pop(0)

    monkeypatch.setattr(mod, "gh_json", read)
    with pytest.raises(ValueError, match="source_snapshot_changed_during_collection"):
        mod.safe_snapshot("https://github.com/example/repo/pull/12", "gh")
    assert len(calls) == 3


def test_stable_snapshot_records_head_and_base_revisions(monkeypatch):
    head, base = "a" * 40, "b" * 40
    pr = {"base": {"repo": {"private": False}, "sha": base},
          "head": {"sha": head}, "title": "fixture", "state": "open",
          "merged_at": None, "draft": False, "changed_files": 1}
    responses = [pr, [{"filename": "src/fixture.py"}], pr]
    monkeypatch.setattr(mod, "gh_json", lambda *_: responses.pop(0))

    facts = mod.safe_snapshot("https://github.com/example/repo/pull/12", "gh")

    assert facts["head_sha"] == head and facts["base_sha"] == base


def test_snapshot_uses_confirmed_mutable_pr_metadata(monkeypatch):
    head, base = "a" * 40, "b" * 40
    initial = {"base": {"repo": {"private": False}, "sha": base},
               "head": {"sha": head}, "title": "initial title", "state": "open",
               "merged_at": None, "draft": False, "changed_files": 1}
    confirmed = {**initial, "title": "confirmed title", "draft": True}
    responses = [initial, [{"filename": "src/fixture.py"}], confirmed]
    monkeypatch.setattr(mod, "gh_json", lambda *_: responses.pop(0))

    facts = mod.safe_snapshot("https://github.com/example/repo/pull/12", "gh")

    assert facts["title"] == "confirmed title"
    assert facts["draft"] is True
    assert facts["state"] == "open" and facts["changed_files"] == 1


def test_snapshot_flags_long_path_truncation(monkeypatch):
    head, base = "a" * 40, "b" * 40
    pr = {"base": {"repo": {"private": False}, "sha": base},
          "head": {"sha": head}, "title": "fixture", "state": "open",
          "merged_at": None, "draft": False, "changed_files": 1}
    long_path = "src/" + "x" * 110 + ".py"
    responses = [pr, [{"filename": long_path}], pr]
    monkeypatch.setattr(mod, "gh_json", lambda *_: responses.pop(0))

    facts = mod.safe_snapshot("https://github.com/example/repo/pull/12", "gh")

    assert facts["filepaths"] == [long_path[:100]]
    assert facts["files_truncated"] is True


def test_canonical_publication_uses_real_schema_and_drops_account_payload(tmp_path):
    private = tmp_path / 'private'
    private.mkdir()
    payload = counter()
    payload['data']['label'] = 'fake-sensitive-key-label'
    model = 'openrouter/vendor/model:free'
    mod.publish_counter(private, payload, model, observed_at=dt.datetime.now(dt.timezone.utc))
    path = private / 'observations.json'
    text = path.read_text()
    assert 'fake-sensitive-key-label' not in text
    record = json.loads(text)['records'][0]
    assert record['remaining'] == 18 and record['model'] == model
    assert record['scope'] == 'account:free_model_daily_requests'
    assert path.stat().st_mode & 0o777 == 0o600


def test_counter_from_previous_utc_day_cannot_be_published_as_fresh(tmp_path, monkeypatch):
    private = tmp_path / 'private'
    private.mkdir()
    real_datetime = dt.datetime

    class FrozenDateTime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 1, 2, 0, 0, 1, tzinfo=dt.timezone.utc)

    monkeypatch.setattr(mod.dt, 'datetime', FrozenDateTime)
    observed_at = FrozenDateTime(2026, 1, 1, 23, 59, 59, tzinfo=dt.timezone.utc)
    with pytest.raises(mod.LiveBlocked, match='counter_expired_before_publication'):
        mod.publish_counter(private, counter(), 'openrouter/vendor/model:free', observed_at=observed_at)
    assert not (private / 'observations.json').exists()


def test_runner_blocks_without_shared_doe_cohort_before_collection_or_provider_calls(tmp_path, monkeypatch):
    monkeypatch.delenv('OPENROUTER_API_KEY', raising=False)
    def forbidden(*a, **k):
        raise AssertionError('No task/provider/hub work allowed without a shared DoE cohort')
    monkeypatch.setattr(mod, 'collect_tasks', forbidden)
    monkeypatch.setattr(mod, 'fetch_counter', forbidden)
    monkeypatch.setattr(mod.urllib.request, 'build_opener', forbidden)
    monkeypatch.setattr(mod, 'execute_pilot', forbidden)
    catalog = tmp_path / 'catalog.json'
    args = Namespace(output=str(tmp_path / 'out'), gh_command='gh', pairs_per_context=1,
                     exclude_pr='1541', mode='pilot', catalog=str(catalog), model='fixture:free')
    assert mod.run(args) == 0
    result = json.loads((tmp_path / 'out/evaluation.json').read_text())
    assert result['status'] == 'BLOCKED'
    assert result['reason'] == 'shared_doe_eligible_cohort_unavailable'
    assert result['inference_requests_dispatched'] == 0


def test_canonical_hub_client_explicit_completion_bound(monkeypatch):
    from llm_api_hub.clients import openai_compat as client
    observed = []
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self): return b'{"choices":[]}'
    def open_request(request, **kwargs):
        observed.append(json.loads(request.data))
        return Response()
    monkeypatch.setattr(client.urllib.request, 'urlopen', open_request)
    client.chat_completions([{'role': 'user', 'content': 'fake safety fixture'}], max_tokens=256)
    assert observed[0]['max_tokens'] == 256
    with pytest.raises(ValueError):
        client.chat_completions([], max_tokens=True)


def test_canonical_hub_client_rejects_invalid_identifiers_before_network(monkeypatch):
    from llm_api_hub.clients import openai_compat as client

    monkeypatch.setattr(client.urllib.request, "urlopen", lambda *_args, **_kwargs: pytest.fail("invalid ID reached hub"))
    invalid = {
        "run_id": "run/one", "job_id": "job one", "request_id": "é",
        "attempt_id": "", "parent_id": "x" * 161, "adapter": "bad?", "source_revision": "line\nbreak",
    }
    for key, value in invalid.items():
        with pytest.raises(ValueError, match="correlation identifier"):
            client.chat_completions([{"role": "user", "content": "fixture"}], correlation={key: value})

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self): return b'{"choices":[]}'

    sent = []
    def open_request(request, **_kwargs):
        sent.append(request.get_header("X-termux-run-id"))
        return Response()

    monkeypatch.setattr(client.urllib.request, "urlopen", open_request)
    client.chat_completions([{"role": "user", "content": "fixture"}], correlation={"run_id": "a-1_.:b"})
    assert sent == ["a-1_.:b"]


def test_end_to_end_offline_pilot_uses_real_running_hub_quota_research_and_paper_journal(tmp_path, monkeypatch):
    """Synthetic public-shaped fixtures only; not production tasks or source-corpus evidence."""
    import csv
    import io

    from llm_api_hub.server import app as hub
    from src.advanced_research_adapter import PIN

    fake_counter = {'data': {'free_model_daily_requests': {'used': 0, 'limit': 1000, 'remaining': 1000}}}
    model = 'openrouter/fixture-public-model:free'
    fake_candidate_sha = 'c' * 40
    tasks = []
    for index, context in enumerate(mod.CONTEXTS):
        # Deliberately public-URL-shaped, fully fabricated fixtures; fetching is absent.
        facts = {
            'url': f'https://github.com/fake-public-fixture-{index}/synthetic-repo/pull/{index + 41}',
            'title': 'Synthetic fixture PR; no real source corpus',
            'state': 'open', 'merged': False, 'draft': False,
            'head_sha': 'a' * 40, 'changed_files': 1,
            'filepaths': ['src/synthetic_fixture.py'], 'files_truncated': False,
        }
        tasks.append({'context': context, 'facts': facts, 'snapshot_sha256': mod.digest(facts)})

    monkeypatch.setenv('OPENROUTER_API_KEY', 'fake-fixture-key-never-used-upstream')
    monkeypatch.setenv('LLM_API_HUB_KEY', 'outer-fixture-key-restored-by-monkeypatch')
    monkeypatch.setattr(mod, 'collect_tasks', lambda *args: (tasks, []))
    # Test-only bypass: exercise downstream hub/quota/research/accounting safety
    # with a synthetic model; live DoE eligibility remains unverified.
    monkeypatch.setattr(mod, '_require_shared_doe_cohort', lambda: None)
    real_check_output = mod.subprocess.check_output
    def fixture_revision(command, **kwargs):
        if command == ['git', 'rev-parse', 'HEAD']:
            return fake_candidate_sha + ('\n' if kwargs.get('text') else '').encode() if not kwargs.get('text') else fake_candidate_sha + '\n'
        return real_check_output(command, **kwargs)
    monkeypatch.setattr(mod.subprocess, 'check_output', fixture_revision)
    monkeypatch.setattr(mod, 'fetch_counter', lambda key: (fake_counter, mod.parse_daily_counter(fake_counter), dt.datetime.now(dt.timezone.utc)))
    monkeypatch.setattr(mod, 'throttle', lambda private: None)
    # Only replace the actual provider boundary. Keep the app, HTTP client/socket,
    # admission controller, reservation SQLite, and pinned child runtime real.
    observed_models = []
    def fake_completion(provider, request):
        observed_models.append(request.model)
        assert request.model == model
        system = str(request.messages[0].content)
        user = str(request.messages[-1].content)
        if system.startswith('Director'):
            answer = json.dumps({'queries': ['synthetic bounded fixture query']})
        elif system == mod.CONTRACT:
            assert 'head_sha' in user and 'src/synthetic_fixture.py' in user
            answer = json.dumps({'head_sha': 'a' * 40, 'status': 'OPEN_PATCH', 'next_action': 'review'})
        else:
            assert 'Frozen task contract:\n' + mod.CONTRACT in system
            assert user.startswith('synthetic bounded fixture query\nEvidence:\n')
            assert 'src/synthetic_fixture.py' in user
            answer = json.dumps({'head_sha': 'a' * 40, 'status': 'OPEN_PATCH', 'next_action': 'review'})
        return hub.completion_response(request.model, answer, {'total_tokens': 7})
    monkeypatch.setattr(hub.runtime, 'complete_upstream', fake_completion)

    private = tmp_path / 'private-quota'
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    mod.publish_counter(private, fake_counter, model, observed_at=dt.datetime.now(dt.timezone.utc))
    output = tmp_path / 'pilot-output'
    output.mkdir()
    catalog = tmp_path / 'fixture-catalog.json'
    catalog.write_text(json.dumps({
        'observed_at': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),
        'models': [{'provider': 'openrouter', 'id': 'fixture-public-model:free',
                    'pricing_classification': 'free_zero_price',
                    'pricing': {'prompt': '0', 'completion': '0'}}],
    }))
    # Legacy entrypoint configuration is also made local before the runner applies
    # its own events.jsonl destination; monkeypatch restores this environment later.
    monkeypatch.setenv('TERMUX_TELEMETRY_LOG', str(output / 'legacy-events.jsonl'))
    monkeypatch.setenv('GITHUB_RUN_ID', 'synthetic-offline-run')
    args = Namespace(output=str(output), gh_command='unused-never-called', pairs_per_context=1,
                     exclude_pr='1541', mode='pilot', catalog=str(catalog), model='fixture-public-model:free')
    assert mod.run(args) == 0

    result = json.loads((output / 'evaluation.json').read_text())
    assert result['status'] == 'SCREENING_COMPLETE'
    assert observed_models and set(observed_models) == {model}
    assert result['research_source_revision'] == PIN
    assert [item['outcome'] for item in result['attempts']] == ['PASS'] * 4
    assert {item['arm'] for item in result['attempts']} == {'control', 'candidate'}
    assert result['inference_requests_dispatched'] == 3 * len(tasks)
    assert result['unsettled_sent_requests'] == 0
    assert result['request_reservation_states'] == {'charged': 6}

    plan_record = json.loads((output / 'plan.json').read_text())
    assert plan_record['plan']['screening'] is True
    assert plan_record['plan']['planned_looks'] == [1] and plan_record['plan']['sample_cap'] == 1
    assert plan_record['plan']['control_arm'] == 'control'
    assert plan_record['plan']['candidate_arm'] == 'candidate'
    assert plan_record['candidate_sha'] == fake_candidate_sha

    evidence_path = output / '3l0-execution.jsonl'
    evidence = [json.loads(line) for line in evidence_path.read_text().splitlines()]
    assert len(evidence) == 6
    assert all(sample['confidence'] == 0 for sample in evidence)
    assert all(sample['provenance']['task_outcome'] == 'UNKNOWN' for sample in evidence)
    journal_path = output / 'paper-market.jsonl'
    snapshot = mod.json.loads((output / 'paper-market.json').read_text())
    from scripts.model_selection_market.market import MarketGraph
    from scripts.model_selection_market.paper_wallet import parse_csv, write_csv
    replay = MarketGraph(event_path=str(journal_path)).snapshot()
    assert replay == snapshot
    with (output / 'paper-market.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    account_rows = [row for row in rows if row['record_type'] == 'account']
    assert account_rows and all(int(row['balance']) >= 0 and int(row['reserved']) >= 0 and int(row['available']) >= 0 for row in account_rows)
    assert all(int(row['balance']) == int(row['reserved']) + int(row['available']) for row in account_rows)
    with (output / 'paper-market.csv').open(newline='') as stream:
        actual_csv = stream.read()
    expected_csv = io.StringIO(newline='')
    write_csv(replay, expected_csv)
    assert parse_csv(actual_csv) == parse_csv(expected_csv.getvalue())
    # The runner removes its private reservation DB after the pilot; persisted
    # returned metrics prove all dispatched reservations were charged and settled.
    assert result['request_reservation_states'] == {'charged': 6}
    assert result['unsettled_sent_requests'] == 0
    telemetry_text = (output / 'events.jsonl').read_text()
    assert 'synthetic bounded fixture query' not in telemetry_text
    assert 'synthetic_fixture.py' not in telemetry_text


def test_pilot_reservation_metrics_survive_execution_exception(tmp_path, monkeypatch):
    """Fixture-only exception path; no provider, GitHub, or hub request is made."""
    tasks = []
    for index, context in enumerate(mod.CONTEXTS):
        facts = {'url': f'https://github.com/fixture/repo/pull/{index + 1}', 'head_sha': 'a' * 40}
        tasks.append({'context': context, 'facts': facts, 'snapshot_sha256': mod.digest(facts)})
    monkeypatch.setattr(mod, 'collect_tasks', lambda *args: (tasks, []))
    # Fixture-only downstream exception coverage; cohort and eligibility claims remain outside scope.
    monkeypatch.setattr(mod, '_require_shared_doe_cohort', lambda: None)
    monkeypatch.setattr(mod, 'get_free_catalog', lambda *args: 'openrouter/fake:free')
    monkeypatch.setattr(mod, 'fetch_counter', lambda key: ({}, {'remaining': 100}, dt.datetime.now(dt.timezone.utc)))
    monkeypatch.setattr(mod, 'publish_counter', lambda *args, **kwargs: None)
    monkeypatch.setattr(mod.subprocess, 'check_output', lambda *args, **kwargs: 'c' * 40 + '\n')
    observed = []
    metrics = {'states': {'charged': 2}, 'sent': 3, 'reserved_token_budget': 768,
               'unsettled_sent_requests': 1}

    def read_metrics(private, prefix=None):
        assert private.is_dir()
        observed.append(private)
        return metrics

    def fail_pilot(*args):
        raise RuntimeError('fixture exception after reservation')

    monkeypatch.setattr(mod, 'reservation_metrics', read_metrics)
    monkeypatch.setattr(mod, 'execute_pilot', fail_pilot)
    catalog = tmp_path / 'catalog.json'
    catalog.write_text('{}')
    output = tmp_path / 'output'
    output.mkdir()
    args = Namespace(output=str(output), gh_command='unused', pairs_per_context=1,
                     exclude_pr='1541', mode='pilot', catalog=str(catalog), model=None)

    assert mod.run(args) == 0
    result = json.loads((output / 'evaluation.json').read_text())
    assert result['status'] == 'BLOCKED'
    assert result['reason'] == 'experiment_unavailable'
    assert result['request_reservation_states'] == {'charged': 2}
    assert result['inference_requests_dispatched'] == 3
    assert result['unsettled_sent_requests'] == 1
    assert len(observed) == 1 and not observed[0].exists()


def test_running_hub_restores_global_state_after_exception(tmp_path, monkeypatch):
    from llm_api_hub.server import app as hub
    from src import telemetry

    private, output = tmp_path / 'private', tmp_path / 'output'
    private.mkdir()
    output.mkdir()
    previous_admission = hub.admission
    previous_log = str(tmp_path / 'previous-telemetry.jsonl')
    monkeypatch.setattr(telemetry, 'TELEMETRY_LOG', previous_log)
    monkeypatch.setenv('LLM_API_HUB_KEY', 'old-hub-key')
    monkeypatch.setenv('OPENROUTER_BASE_URL', 'https://old.example/v1')
    monkeypatch.setenv('TERMUX_TELEMETRY_LOG', 'old-telemetry-path')

    with pytest.raises(RuntimeError, match='fixture abort'):
        with mod.running_hub(private, output):
            assert hub.admission is not previous_admission
            assert telemetry.TELEMETRY_LOG == str(output / 'events.jsonl')
            assert os.environ['LLM_API_HUB_KEY'] != 'old-hub-key'
            raise RuntimeError('fixture abort')

    assert hub.admission is previous_admission
    assert telemetry.TELEMETRY_LOG == previous_log
    assert os.environ['LLM_API_HUB_KEY'] == 'old-hub-key'
    assert os.environ['OPENROUTER_BASE_URL'] == 'https://old.example/v1'
    assert os.environ['TERMUX_TELEMETRY_LOG'] == 'old-telemetry-path'
