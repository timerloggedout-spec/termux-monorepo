"""EXPERIMENT.schema.json additive extension proof.

Ruling (doe-expert, on the Viz schema question): optional slots
{session_id, window, usage{value, unit, source, match, status}}
(readings-row shape); additive minor bump; usage carries a value only
when measured; the slots are not configured-instance identity fields.
The routed-dispatch and sanitized provider-telemetry properties are
additive too; they admit routed-dispatch records that rev 1.0 rejected
for undeclared top-level fields. Records with unrelated validation
errors remain non-conformant.

Proof obligations encoded here:
1. Every non-routed-dispatch record preserves its validation verdict
   under the rev-1.0 schema (vendored fixture) and the current schema —
   including pilot-1 (conform in both) and live-3 dispatch-0001
   (campaign-native; non-conform in both). The only allowed verdict
   change is false-to-true for routed-dispatch records admitted by the
   declared extension.
2. The new slots accept their lawful shapes and reject unlawful
   ones (bad status, value present while activity_only /
   not_established, unknown keys).
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

jsonschema = pytest.importorskip("jsonschema")

ROOT = Path(__file__).resolve().parents[1]
NEW = json.loads((ROOT / "docs/ops/corpus/EXPERIMENT.schema.json")
                 .read_text())
OLD = json.loads((Path(__file__).parent / "fixtures" /
                  "EXPERIMENT.schema.v1.0.json").read_text())
RECORDS = sorted((ROOT / "experiments/doe").glob("*/records/*.json"))


def verdict(schema, rec) -> bool:
    try:
        jsonschema.validate(rec, schema)
        return True
    except Exception:
        return False


def test_legacy_verdicts_unchanged_and_extension_changes_scoped():
    assert RECORDS, "no doe records found"
    changed_legacy = []
    admitted_routed_dispatch = []
    for path in RECORDS:
        rec = json.loads(path.read_text())
        old_valid, new_valid = verdict(OLD, rec), verdict(NEW, rec)
        if old_valid == new_valid:
            continue
        record_path = str(path.relative_to(ROOT))
        if path.parent.parent.name == "routed-dispatch" and not old_valid and new_valid:
            admitted_routed_dispatch.append(record_path)
        else:
            changed_legacy.append(record_path)
    assert admitted_routed_dispatch, "no routed-dispatch records admitted by the extension"
    assert changed_legacy == [], f"legacy verdict changed for: {changed_legacy}"


def _pilot_base():
    for path in RECORDS:
        if "pilot-1" in path.name or "pilot-1" in str(path):
            rec = json.loads(path.read_text())
            if verdict(NEW, rec):
                return rec
    raise AssertionError("no conforming pilot-1 record found")


def test_new_slots_accepted_on_a_conforming_record():
    rec = copy.deepcopy(_pilot_base())
    rec["session_id"] = "sess-123"
    rec["window"] = {"start": "2026-11-03T00:00:00Z",
                     "end": "2026-11-03T01:00:00Z"}
    rec["usage"] = {"value": 1234, "unit": "tokens",
                    "source": "openrouter/usage",
                    "match": "exact", "status": "measured"}
    assert verdict(NEW, rec)


def test_usage_value_only_when_measured():
    base = _pilot_base()
    for status in ("activity_only", "not_established"):
        rec = copy.deepcopy(base)
        rec["usage"] = {"value": 5, "unit": "tokens",
                        "source": "x", "match": None,
                        "status": status}
        assert not verdict(NEW, rec), status
        rec["usage"]["value"] = None
        assert verdict(NEW, rec), status
    rec = copy.deepcopy(base)
    rec["usage"] = {"value": 5, "unit": None, "source": None,
                    "match": None, "status": "estimated"}
    assert verdict(NEW, rec)


def test_usage_status_vocab_and_shape_closed():
    base = _pilot_base()
    rec = copy.deepcopy(base)
    rec["usage"] = {"value": None, "status": "guessed"}
    assert not verdict(NEW, rec)
    rec = copy.deepcopy(base)
    rec["usage"] = {"value": None, "status": "measured", "zz": 1}
    assert not verdict(NEW, rec)
    rec = copy.deepcopy(base)
    rec["bogus_top_level"] = 1
    assert not verdict(NEW, rec)
