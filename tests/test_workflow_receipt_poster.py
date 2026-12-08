from __future__ import annotations
import importlib.util
from pathlib import Path
MODULE = Path(__file__).parents[1] / "scripts" / "dispatch" / "workflow_receipt_poster.py"
SPEC = importlib.util.spec_from_file_location("workflow_receipt_poster", MODULE)
poster = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(poster)
def sample_run():
    return {"name": "flywheel-comms-feed", "id": 471, "run_attempt": 2, "conclusion": "success", "head_sha": "a" * 40}
def sample_registry():
    channel = {"id": "FLY-003", "participants": ["vm exporters (muse-vm, cue)", poster.POSTER],
               "post_classes": ["export_receipt", "workflow_receipt"], "status": "established", "scope": "Backup/export relay feed"}
    return {"channels": [channel], "peers": [{"name": poster.POSTER, "channels": ["FLY-003"], "status": "registered"}]}
def sample_provenance():
    return {field: "declared:" + field for field in poster.PROVENANCE_FIELDS}
def test_rule12_requires_exact_poster_participant_and_post_class():
    row = sample_registry()["channels"][0]
    assert poster.authorization_reasons("FLY-003", row, sample_registry()["peers"][0]) == []
    row["participants"].remove(poster.POSTER)
    assert any("participants" in reason for reason in poster.authorization_reasons("FLY-003", row, sample_registry()["peers"][0]))
    row["participants"].append(poster.POSTER)
    row["scope"] = "Unrelated documentation surface"
    assert any("scope does not match" in reason for reason in poster.authorization_reasons("FLY-003", row, sample_registry()["peers"][0]))
    row["scope"] = "Backup/export relay feed"
    row["post_classes"].remove("workflow_receipt")
    assert any("post_classes" in reason for reason in poster.authorization_reasons("FLY-003", row, sample_registry()["peers"][0]))
    assert any("Registry row is missing" in reason for reason in poster.authorization_reasons("FLY-003", None, sample_registry()["peers"][0]))
    assert any("peer is missing" in reason for reason in poster.authorization_reasons("FLY-003", row, None))
def test_workflow_channel_mapping_is_closed():
    assert poster.WORKFLOW_CHANNELS["flywheel-comms-feed"] == "FLY-003"
    try:
        poster.resolve_channel(sample_registry(), "unregistered-workflow")
    except ValueError as exc:
        assert "outside the wired set" in str(exc)
    else:
        raise AssertionError("unwired workflow was admitted")
def test_receipt_carries_every_required_field():
    receipt = poster.build_receipt(sample_run(), sample_provenance())
    assert receipt["workflow"] == "flywheel-comms-feed"
    assert receipt["run_id"] == 471 and receipt["conclusion"] == "success"
    assert receipt["head"] == "a" * 40
    assert set(receipt["provenance"]) == set(poster.PROVENANCE_FIELDS)
def test_missing_run_identity_is_rejected():
    run = sample_run()
    run["head_sha"] = ""
    try:
        poster.build_receipt(run, sample_provenance())
    except ValueError as exc:
        assert "head SHA" in str(exc)
    else:
        raise AssertionError("incomplete run identity was accepted")
def test_provenance_missing_artifact_is_explicitly_stamped(tmp_path):
    result = poster.load_provenance(tmp_path, sample_run())
    assert set(result) == set(poster.PROVENANCE_FIELDS)
    assert all(value.startswith("UNDECLARED_AT_SOURCE_DISPATCH") for value in result.values())
def test_jsonl_append_is_idempotent(tmp_path):
    path = tmp_path / "feed.jsonl"
    row = {"run_id": 471, "run_attempt": 2, "kind": "workflow_receipt"}
    assert poster.append_jsonl(path, row, ("471", "2")) is True
    assert poster.append_jsonl(path, row, ("471", "2")) is False
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1


def test_registered_peer_must_be_enrolled_for_the_owning_channel():
    registry = sample_registry()
    channel_id, row, peer = poster.resolve_channel(registry, "flywheel-comms-feed")
    assert channel_id == "FLY-003"
    assert peer["status"] == "registered"
    peer["channels"] = []
    reasons = poster.authorization_reasons(channel_id, row, peer)
    assert any("channel enrollment" in reason for reason in reasons)


def test_initial_surface_wiring_targets_only_authorized_channels():
    assert poster.WORKFLOW_CHANNELS["project-task-dispatch"] == "FLY-001"
    assert poster.WORKFLOW_CHANNELS["flywheel-comms-feed"] == "FLY-003"
    assert poster.WORKFLOW_CHANNELS["Provider invoke (inference batch)"] == "FLY-013"
    assert poster.WORKFLOW_CHANNELS["Prnvider availability cnntinuity"] == "FLY-013"


def test_provenance_stamp_values_are_single_line_and_bounded():
    value = poster.clean_stamp(" provider\nmodel\x00" + ("x" * 600))
    assert "\n" not in value and "\x00" not in value
    assert len(value) == 500
