"""Static safety contracts; these are not production outcome observations."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]


def workflow():
    return yaml.load((ROOT / '.github/workflows/continuous-evaluation.yml').read_text(), Loader=yaml.BaseLoader)


def _condition(expression, *, event_name, live_mode):
    text = expression.strip()
    assert text.startswith('${{') and text.endswith('}}')
    text = text[3:-2]
    text = text.replace('github.event_name', repr(event_name))
    text = text.replace('inputs.live_mode', repr(live_mode))
    text = text.replace('&&', ' and ').replace('||', ' or ')
    return eval(text, {'__builtins__': {}}, {})


def test_live_mode_never_runs_the_legacy_broad_matrix():
    d = workflow()
    inputs = d['on']['workflow_dispatch']['inputs']
    assert inputs['live_mode']['default'] == 'catalog'
    assert inputs['live_mode']['options'] == ['catalog', 'preflight', 'pilot']
    assert inputs['task_pairs']['default'] == '2'
    experiment_if = d['jobs']['experiment']['if']
    live_if = d['jobs']['live-task-experiment']['if']
    assert ' '.join(experiment_if.split()) == "${{ inputs.live_mode != 'preflight' && inputs.live_mode != 'pilot' }}"
    assert ' '.join(live_if.split()) == "${{ github.event_name == 'workflow_dispatch' && (inputs.live_mode == 'preflight' || inputs.live_mode == 'pilot') }}"
    # Truth table across dispatch modes plus a push event lacking dispatch inputs.
    cases = [
        ('workflow_dispatch', 'catalog', True, False),
        ('workflow_dispatch', 'preflight', False, True),
        ('workflow_dispatch', 'pilot', False, True),
        ('push', '', True, False),
    ]
    for event_name, live_mode, experiment_runs, live_runs in cases:
        assert _condition(experiment_if, event_name=event_name, live_mode=live_mode) is experiment_runs
        assert _condition(live_if, event_name=event_name, live_mode=live_mode) is live_runs


def test_live_job_keeps_credentials_out_of_installs_and_artifacts():
    d = workflow()
    assert d['permissions'] == {'contents': 'read'}
    steps = d['jobs']['live-task-experiment']['steps']
    installs = [s for s in steps if 'pip install' in s.get('run', '')]
    assert installs and all('env' not in step for step in installs)
    run = next(s for s in steps if 'live_task_experiment' in s.get('run', ''))
    assert run['env']['OPENROUTER_API_KEY'] == '${{ secrets.OPENROUTER_API_KEY }}'
    assert '--pairs-per-context "$TASK_PAIRS"' in run['run']
    assert '--exclude-pr "$TARGET_NUMBER"' in run['run']
    upload = next(s for s in steps if s.get('uses', '').startswith('actions/upload-artifact@'))
    assert upload['with']['path'] == '/tmp/live-task-evidence'
    assert 'private' not in upload['with']['path']
    assert upload['if'] == "always() && steps.receipt.outcome == 'success'"


def test_live_artifacts_and_matrix_lanes_are_unique_per_attempt_and_model():
    text = (ROOT / '.github/workflows/continuous-evaluation.yml').read_text()
    assert 'live-task-${{ inputs.live_mode }}-${{ github.sha }}-${{ github.run_id }}-${{ github.run_attempt }}' in text
    assert 'provider-catalog-${{ github.run_id }}-${{ github.run_attempt }}' in text
    assert "hashlib.sha256((provider+'\\0'+model).encode()).hexdigest()[:10]" in text
