"""Regression tests for the live G4F universe/database/probe join."""
import datetime as dt

from scripts.ops.g4f_live_pool import build_pool
from scripts.ops.g4f_free_smoke import rotating_slice

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def inputs():
    universe = {
        "schema": "g4f-endpoint-universe/v2",
        "generated_at": "2026-12-03T11:00:00+00:00",
        "pairs": [
            {"provider": "Alpha", "model": "m1", "source": "both"},
            {"provider": "Beta", "model": "m2", "source": "upstream-g4f"},
        ],
    }
    db = {
        ("alpha", "m1"): {"provider": "Alpha", "model": "m1", "limit": "100"},
        ("beta", "m2"): {"provider": "Beta", "model": "m2", "limit": "100"},
    }
    probes = {
        "schema": "g4f-probe-state/v1",
        "endpoints": {
            "alpha::m1": {
                "provider": "Alpha", "model": "m1",
                "observed_at": "2026-12-03T11:30:00+00:00", "inference_ok": True,
            },
            "beta::m2": {
                "provider": "Beta", "model": "m2",
                "observed_at": "2026-12-03T11:30:00+00:00", "inference_ok": True,
            },
        },
    }
    return universe, db, probes


def test_identical_inputs_reproduce_fingerprint():
    universe, db, probes = inputs()
    a = build_pool(universe, db, probes, "db-sha", now=NOW)
    b = build_pool(universe, db, probes, "db-sha", now=NOW)
    assert a["fingerprint"] == b["fingerprint"]


def test_two_runs_change_when_endpoints_db_changes():
    universe, db, probes = inputs()
    first = build_pool(universe, db, probes, "db-sha-a", now=NOW)
    changed = dict(db)
    changed[("alpha", "m1")] = {**db[("alpha", "m1")], "limit": "250"}
    second = build_pool(universe, changed, probes, "db-sha-b", now=NOW)
    assert first["fingerprint"] != second["fingerprint"]
    assert first["pairs"][0]["endpoints_db_record"]["limit"] == "100"
    assert second["pairs"][0]["endpoints_db_record"]["limit"] == "250"


def test_new_universe_pair_changes_fingerprint_and_count():
    universe, db, probes = inputs()
    first = build_pool(universe, db, probes, "db-sha", now=NOW)
    expanded = {**universe, "pairs": universe["pairs"] + [
        {"provider": "Gamma", "model": "m3", "source": "upstream-g4f"}
    ]}
    second = build_pool(expanded, db, probes, "db-sha", now=NOW)
    assert second["counts"]["universe_pairs"] == first["counts"]["universe_pairs"] + 1
    assert second["fingerprint"] != first["fingerprint"]


def test_fresh_probe_failure_removes_candidate():
    universe, db, probes = inputs()
    first = build_pool(universe, db, probes, "db-sha", now=NOW)
    probes["endpoints"]["alpha::m1"]["inference_ok"] = False
    second = build_pool(universe, db, probes, "db-sha", now=NOW)
    assert second["counts"]["candidates"] == first["counts"]["candidates"] - 1
    assert second["fingerprint"] != first["fingerprint"]


def test_stale_probe_cannot_create_candidate():
    universe, db, probes = inputs()
    probes["endpoints"]["alpha::m1"]["observed_at"] = "2026-11-01T00:00:00+00:00"
    result = build_pool(universe, db, probes, "db-sha", now=NOW)
    assert result["pairs"][0]["probe_status"] == "stale"
    assert result["pairs"][0]["candidate"] is False


def test_database_only_rows_are_counted():
    universe, db, probes = inputs()
    db[("orphan", "legacy")] = {"provider": "Orphan", "model": "legacy"}
    result = build_pool(universe, db, probes, "db-sha", now=NOW)
    assert result["counts"]["endpoints_db_only"] == 1


def test_missing_database_join_blocks_candidate():
    universe, db, probes = inputs()
    del db[("alpha", "m1")]
    result = build_pool(universe, db, probes, "db-sha", now=NOW)
    assert result["counts"]["endpoints_db_unmatched"] == 1
    assert result["pairs"][0]["candidate"] is False


def test_missing_universe_timestamp_blocks_every_candidate():
    universe, db, probes = inputs()
    universe.pop("generated_at")
    result = build_pool(universe, db, probes, "db-sha", now=NOW)
    assert result["freshness"]["universe_fresh"] is False
    assert result["counts"]["candidates"] == 0


def test_probe_rotation_advances_and_wraps_without_duplicates():
    entries = [("p", str(index)) for index in range(5)]
    selected, start, next_offset, total = rotating_slice(entries, 3, 4)
    assert selected == [("p", "4"), ("p", "0"), ("p", "1")]
    assert (start, next_offset, total) == (4, 2, 5)
    selected_again, _, _, _ = rotating_slice(entries, 3, next_offset)
    assert selected_again == [("p", "2"), ("p", "3"), ("p", "4")]


def test_probe_rotation_caps_at_universe_size():
    entries = [("p", "a"), ("p", "b")]
    selected, start, next_offset, total = rotating_slice(entries, 100, 0)
    assert selected == entries
    assert len(set(selected)) == total
    assert (start, next_offset) == (0, 0)


def test_universe_generation_clock_does_not_change_fingerprint():
    universe, db, probes = inputs()
    first = build_pool(universe, db, probes, "db-sha", now=NOW)
    refreshed = {**universe, "generated_at": "2026-12-03T11:59:00+00:00"}
    second = build_pool(refreshed, db, probes, "db-sha", now=NOW)
    assert first["fingerprint"] == second["fingerprint"]


def test_probe_state_refresh_clock_does_not_change_fingerprint():
    universe, db, probes = inputs()
    first = build_pool(universe, db, probes, "db-sha", now=NOW)
    refreshed = {**probes, "updated_at": "2026-12-03T12:00:00+00:00"}
    second = build_pool(universe, db, refreshed, "db-sha", now=NOW)
    assert first["fingerprint"] == second["fingerprint"]


def test_consecutive_runs_add_one_joined_candidate_when_inputs_grow():
    universe, db, probes = inputs()
    first = build_pool(universe, db, probes, "db-sha-a", now=NOW)

    # Run 2: one runtime pair, its endpoints-db row, and a fresh successful probe arrive.
    expanded_universe = {
        **universe,
        "pairs": universe["pairs"] + [
            {"provider": "Gamma", "model": "m3", "source": "upstream-g4f"}
        ],
    }
    expanded_db = {
        **db,
        ("gamma", "m3"): {"provider": "Gamma", "model": "m3", "limit": "75"},
    }
    expanded_probes = {
        **probes,
        "endpoints": {
            **probes["endpoints"],
            "gamma::m3": {
                "provider": "Gamma",
                "model": "m3",
                "observed_at": "2026-12-03T11:45:00+00:00",
                "inference_ok": True,
            },
        },
    }
    second = build_pool(expanded_universe, expanded_db, expanded_probes, "db-sha-b", now=NOW)

    assert first["counts"] == {
        "universe_pairs": 2,
        "endpoints_db_rows": 2,
        "endpoints_db_joined": 2,
        "endpoints_db_unmatched": 0,
        "endpoints_db_only": 0,
        "probe_fresh_ok": 2,
        "probe_fresh_failed": 0,
        "probe_stale": 0,
        "probe_unknown": 0,
        "candidates": 2,
    }
    assert second["counts"] == {
        "universe_pairs": 3,
        "endpoints_db_rows": 3,
        "endpoints_db_joined": 3,
        "endpoints_db_unmatched": 0,
        "endpoints_db_only": 0,
        "probe_fresh_ok": 3,
        "probe_fresh_failed": 0,
        "probe_stale": 0,
        "probe_unknown": 0,
        "candidates": 3,
    }
    assert second["fingerprint"] != first["fingerprint"]
    assert second["pairs"][2]["provider"] == "Gamma"
    assert second["pairs"][2]["candidate"] is True
