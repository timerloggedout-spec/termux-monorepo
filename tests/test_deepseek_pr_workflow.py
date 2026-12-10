from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_workflow(path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def test_secret_bearing_deepseek_agent_has_no_pr_trigger_and_requires_quota_gate():
    path = ROOT / ".github/workflows/deepseek-ci.yml"
    workflow = load_workflow(path)
    events = workflow["on"]
    assert "pull_request" not in events
    assert set(events) == {
        "issue_comment", "pull_request_review_comment", "workflow_dispatch"
    }

    eligibility = workflow["jobs"]["quota_eligibility"]
    assert eligibility["permissions"] == {
        "contents": "read", "attestations": "read"
    }
    proof_step = next(step for step in eligibility["steps"]
                      if step.get("id") == "proof")
    assert "provider_quota_gate.py" in proof_step["run"]
    assert "--provider deepseek" in proof_step["run"]
    assert "--model expert" in proof_step["run"]
    assert '--account-ref ""' in proof_step["run"]

    agent = workflow["jobs"]["deepseek-agent"]
    assert agent["needs"] == "quota_eligibility"
    assert "needs.quota_eligibility.outputs.eligible == 'true'" in agent["if"]
    checkout = next(step for step in agent["steps"]
                    if step.get("uses", "").startswith("actions/checkout"))
    assert checkout["with"]["ref"] == "${{ github.event.repository.default_branch }}"


def test_pr_contract_workflow_is_read_only_and_runs_only_offline_tests():
    path = ROOT / ".github/workflows/deepseek-pr-contracts.yml"
    text = path.read_text(encoding="utf-8")
    workflow = load_workflow(path)
    events = workflow["on"]
    assert set(events) == {"pull_request"}
    assert workflow["permissions"] == {"contents": "read"}
    assert "secrets." not in text
    assert "pull_request_target" not in text
    assert "deepcli.ci_mode" not in text
    assert "tests/test_deepseek_pr_workflow.py" in text
    assert "tests/test_proposal_feedback_api.py" in text

    job = workflow["jobs"]["offline-contracts"]
    assert job["permissions"] == {"contents": "read"}
    checkout = next(step for step in job["steps"]
                    if step.get("uses", "").startswith("actions/checkout"))
    assert checkout["with"]["persist-credentials"] == "false"
