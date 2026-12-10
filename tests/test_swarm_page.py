"""Swarm quota page contract (owner build 2026-11-01 22:45 PT): the
page distinguishes the Swarm (DoE participant population) from the
quota registry, renders the swarm-feed layers legibly, carries the
403 events series and the nested-family task view, stamped + STALE.
PR-1 state: no Primary nav yet - the chrome PR adds its anchor
family-wide in one go (family.html precedent)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps/tribute-dashboard"
PAGE = APP / "quota-swarm.html"
FEED = APP / "data/swarm-feed.json"


def test_swarm_feed_shape():
    feed = json.loads(FEED.read_text())
    assert feed["schema"] == "quota.swarm-feed/v1"
    assert feed["generated_at"]
    assert (ROOT / "ops/quota/swarm-feed.json").read_bytes() == FEED.read_bytes()
    s = feed["summary"]
    assert s["registry_model_records"] >= 90
    assert s["distinct_providers"] >= 90
    den = s["service_denominators"]
    authoritative = den["authoritative_registry"]
    endpoint_db = den["endpoint_database"]
    assert authoritative["service_rows"] == 173
    assert authoritative["unique_service_ids"] == 173
    assert authoritative["owner_reference_floor"] == 172
    assert authoritative["row_delta_vs_floor"] == 1
    assert den["quota_feed_model_records"] == s["registry_model_records"] == 99
    assert endpoint_db["rows"] == 9588
    assert endpoint_db["provider_labels"] == 67
    growth = s["catalogue_growth"]
    assert growth["registered"]["endpoint_models"] > 0
    assert growth["mapped"]["endpoint_models"] > 0
    assert growth["mapped"]["endpoint_models"] <= (
        growth["registered"]["endpoint_models"])
    assert growth["dispatchable"]["evidence_state"]
    assert growth["transacting"]["evidence_state"]
    assert growth["historical"]["api_verified_families"] == (
        s["historical_api_verified_families"])
    activity = s["activity_evidence"]
    assert activity["fresh_measurement_epoch"]["epoch_at"] == (
        "2026-12-09T19:22:04Z")
    assert len(activity["historical_operational_snapshots"]) == 2
    g4f = next(p for p in feed["providers"] if p["provider"] == "g4f")
    assert g4f["record_count"] >= 60  # aggregator backends nest here
    assert feed["events"]["schema"] == "quota.rate-limit-events/v1"
    assert len(feed["events"]["events"]) >= 7


def test_page_renders_layers_events_and_tasks():
    html = PAGE.read_text()
    assert "swarm-feed.json" in html and "nested-family-feed.json" in html
    for marker in ("chart-layers", "chart-families", "eventTimeline",
                   "catalogue-growth-cards", "catalogue-growth-note",
                   "Catalogue activation stages",
                   "Authoritative quota registry", "Endpoint database",
                   "service_denominators", "owner reference floor",
                   "Fresh evidence vs. historical operations",
                   "activity-evidence-cards", "activity_evidence",
                   "historical_operational_snapshots", "fresh-qualified routes",
                   "non-null remaining value",
                   "atwork-tree", "CK.bars", "CK.line", "CK.stampState",
                   "participant population"):
        assert marker in html
    assert 'aria-label="Primary"' in html
    assert 'quota-swarm.html" aria-current="page">Swarm Quota' in html


def test_registry_sitemap_crosslinks():
    manifest = json.loads((APP / "version-manifest.json").read_text())
    files = [p["file"] for p in manifest["pages"]]
    assert "quota-swarm.html" in files and files == sorted(files)
    assert '"file":"quota-swarm.html"' in (APP / "versioning.js").read_text().replace(" ", "")
    assert "https://timerloggedout-spec.github.io/tribute/quota-swarm.html" in (APP / "sitemap.xml").read_text()
    assert "./quota-swarm.html" in (APP / "quota.html").read_text()
    assert "./quota-swarm.html" in (APP / "family.html").read_text()
    assert "./quota-swarm.html" in (APP / "admin.html").read_text()
