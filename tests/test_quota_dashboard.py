"""Public web/TUI quota contracts; no network or provider credentials."""
import importlib.util
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("quota_tui", ROOT / "scripts/quota_tui.py")
tui = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tui)
QP_SPEC = importlib.util.spec_from_file_location("quota_poll", ROOT / "scripts/quota_poll.py")
qp = importlib.util.module_from_spec(QP_SPEC)
QP_SPEC.loader.exec_module(qp)
NOW = datetime(2026, 10, 21, 9, 0, tzinfo=timezone.utc)
SERVICE = {"id": "example.requests", "lane": "ops", "provider": "example"}


def reading(**kwargs):
    return {"resource_id": SERVICE["id"], "observed_at": "2026-10-21T08:59:00Z",
            "status": "ok", "horizon": "H0", "evidence_status": "confirmed", **kwargs}


@pytest.mark.parametrize("patch,expected", [
    ({}, "ok"),
    ({"observed_at": None}, "unknown"),
    ({"observed_at": "2026-10-20T08:59:00Z"}, "stale"),
    ({"observed_at": "2026-10-21T09:01:00Z"}, "unknown"),
    ({"observed_at": "2026-10-21T08:59:00"}, "unknown"),
    ({"evidence_status": "attributed_claim"}, "reported"),
    ({"reset": "2026-10-21T08:59:30Z"}, "unknown"),
    ({"reset": "not-a-reset"}, "unknown"),
    ({"status": "made-up"}, "unknown"),
])
def test_terminal_evidence_states(patch, expected):
    rows = tui.public_readings([SERVICE], [reading(**patch)], NOW)
    assert rows[0]["status"] == expected


def test_terminal_private_fields_and_duplicates_are_not_displayed():
    raw = reading(used=714239, limit=714240, note="private-prompt-canary", api_key="secret-canary")
    safe = tui.public_readings([SERVICE], [raw], NOW)
    assert safe == [{"resource_id": SERVICE["id"], "status": "ok"}]
    model = {**SERVICE, "lane": "model"}
    assert tui.public_readings([model], [raw], NOW)[0]["status"] == "private_preflight"
    assert tui.public_readings([SERVICE], [raw, raw, raw], NOW)[0]["status"] == "unknown"
    raw["resource_id"] = "quota:" + SERVICE["id"]
    assert tui.public_readings([SERVICE], [raw], NOW)[0]["resource_id"] == SERVICE["id"]


def test_terminal_render_does_not_leak_private_content():
    output = tui.render([SERVICE], [reading(used=714239, note="private-prompt-canary")], {}, 80, "test")
    assert "714239" not in output
    assert "private-prompt-canary" not in output
    assert "unknown is not healthy" in output


def test_openrouter_counter_displays_scope_but_malformed_identity_is_withheld():
    service = {"id": "openrouter.free_models", "lane": "model",
               "provider": "openrouter", "limit": None,
               "unit": "requests/day (dynamic tier; endpoint supplies limit)"}
    counter = {"key": "free_model_daily_requests", "unit": "requests",
               "window": "daily UTC", "reset": "UTC midnight",
               "scope": "credential-selected-key",
               "account_identity_status": "unverified"}
    raw = reading(resource_id=service["id"], status="private_preflight",
                  observed_at="2026-10-21T08:59:00Z", horizon="H0",
                  evidence_status="confirmed", used=12, limit=50,
                  remaining=38, unit=service["unit"], reset="UTC midnight",
                  public_counter=counter)
    safe = tui.public_readings([service], [raw], NOW)[0]
    assert safe["status"] == "private_preflight"
    assert (safe["used"], safe["limit"], safe["remaining"]) == (12, 50, 38)
    assert safe["public_counter"] == counter
    output = tui.render([service], [raw], {}, 100, "test", now=NOW)
    assert "remaining: 38 requests over daily UTC" in output
    assert "credential-selected-key" in output
    assert "account identity unverified" in output
    assert "dispatch gate held" in output

    malformed = {**raw, "public_counter": {**counter, "account_ref": "PRIVATE CANARY"}}
    rejected = tui.public_readings([service], [malformed], NOW)[0]
    assert "used" not in rejected
    assert "PRIVATE CANARY" not in json.dumps(rejected)


def test_swarm_dashboard_labels_public_counter_scope_and_gate():
    html = (ROOT / "apps/tribute-dashboard/quota-swarm.html").read_text()
    feed_path = ROOT / "apps/tribute-dashboard/data/swarm-feed.json"
    assert (ROOT / "ops/quota/swarm-feed.json").read_bytes() == feed_path.read_bytes()
    assert "Fresh public counter: " in html and "STALE validated" in html
    assert "rd.remaining" in html and "counter.window" in html
    assert "rd.window_start" in html and "rd.window_end" in html
    assert "rd.valid_until" in html and "freshPublicCounterRow" in html
    assert "counter.scope" in html and "counter.account_identity_status" in html
    assert "dispatch gate held" in html

    helpers = [re.search(pattern, html, re.S).group(0) for pattern in (
        r"function validPublicCounterRow\(r\)\{.*?\n\}",
        r"function freshPublicCounterRow\(r\)\{.*?\n\}",
        r"function recordRow\(r\)\{.*?\n\}",
        r"function openrouterCounterSummary\(feed\)\{.*?\n\}",
    )]
    source = "\n".join(helpers)
    script = r"""
const assert=require('node:assert/strict');
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const api=(new Function('esc',process.argv[1]+';return {recordRow,openrouterCounterSummary};'))(esc);
const {recordRow,openrouterCounterSummary}=api;
const now=Date.now();
const counter={key:'free_model_daily_requests',unit:'requests',window:'daily UTC',
 reset:'UTC midnight',scope:'credential-selected-key',account_identity_status:'unverified'};
const row=observed_at=>{
 const observed=Date.parse(observed_at),start=new Date(observed),startMs=(()=>{start.setUTCHours(0,0,0,0);return start.getTime()})(),end=new Date(startMs+86400000);
 const validUntil=new Date(Math.min(observed+10*60*1000,end.getTime()));
 return {id:'openrouter.free_models',provider:'openrouter',readings:{
  status:Date.now()-observed>15*60*1000?'stale':'fresh',used:12,limit:50,remaining:38,
  unit:'requests',reset:'UTC midnight',horizon:'H0',evidence_status:'confirmed',observed_at,
  window_start:new Date(startMs).toISOString(),window_end:end.toISOString(),
  valid_until:validUntil.toISOString(),
  source:{endpoint:'https://openrouter.ai/api/v1/key',method:'GET',read_only:true},
  public_counter:counter}};
};
const fresh=recordRow(row(new Date(now-30000).toISOString()));
assert(fresh.includes('12 used / 50 limit / 38 remaining requests'));
assert(fresh.includes('credential-selected-key')&&fresh.includes('account identity unverified'));
assert(fresh.includes('UTC window')&&fresh.includes('valid until'));
assert(fresh.includes('dispatch gate held'));
const stale=recordRow(row(new Date(now-16*60*1000).toISOString()));
assert(stale.includes('12 used / 50 limit'));
assert(stale.includes('STALE validated')&&stale.includes('observed')&&stale.includes('valid until'));
const malformed=row(new Date(now-60000).toISOString());
malformed.readings.public_counter={...counter,account_ref:'private-canary'};
const rejected=recordRow(malformed);
assert(!rejected.includes('12 used / 50 limit')&&!rejected.includes('private-canary'));
assert(rejected.includes('counter hidden'));
const historical={evidence_kind:'documented_historical_provider_observation',
 observed_at:'2026-11-01T01:26Z',used:3,limit:50,remaining:47,
 usable_for_current_decision:false};
const feed={providers:[{provider:'openrouter',records:[{
 id:'openrouter.free_models',provider:'openrouter',
 readings:{...row(new Date(now-60000).toISOString()).readings,public_counter:counter}
}]}],quota_counter_reconciliation:{historical_provider_observation:historical,
 comparison:{status:'missing'}}};
const summary=openrouterCounterSummary(feed);
assert(summary.includes('Fresh public counter: 12 used / 50 limit / 38 remaining'));
assert(summary.includes('UTC window')&&summary.includes('valid until'));
assert(summary.includes('Historical only: 3 used / 50 limit / 47 remaining'));
assert(summary.includes('2026-11-01T01:26Z')&&summary.includes('Not current quota proof.'));
assert(summary.includes('account identity unverified'));
assert(summary.includes('Signed provider counter proof is missing; dispatch remains held.'));
const noCurrent=openrouterCounterSummary({providers:[],quota_counter_reconciliation:{
 historical_provider_observation:historical,comparison:{status:'missing'}}});
assert(noCurrent.includes('No fresh, validated public counter is present in this feed.'));
assert(noCurrent.includes('Historical only: 3 used / 50 limit / 47 remaining'));
const actual=openrouterCounterSummary(require(process.argv[2]));
assert(actual.includes('No fresh, validated public counter is present in this feed.'));
assert(actual.includes('Historical only: 3 used / 50 limit / 47 remaining'));
assert(actual.includes('2026-11-01T01:26Z')&&actual.includes('Signed provider counter proof is missing'));
const staleFeed={providers:[{provider:'openrouter',records:[row(new Date(now-16*60*1000).toISOString())]}],
 quota_counter_reconciliation:{historical_provider_observation:historical,comparison:{status:'stale'}}};
const staleSummary=openrouterCounterSummary(staleFeed);
assert(staleSummary.includes('Stale validated public counter: 12 used / 50 limit / 38 remaining'));
assert(staleSummary.includes('Not current quota.'));
"""
    subprocess.run(["node", "-e", script, source, str(feed_path)], check=True)


def test_public_snapshot_does_not_invent_openrouter_reset():
    snapshots = [json.loads((ROOT / p).read_text()) for p in (
        "docs/ops/generated/quota-status.json", "apps/tribute-dashboard/data/quota.json")]
    assert snapshots[0] == snapshots[1]
    row = next(r for r in snapshots[0]["readings"] if r["resource_id"] == "openrouter.free_models")
    assert row["reset"] is None and row["status"] == "unknown"
    assert row["used"] is None
    assert "not a live quota feed" in snapshots[0]["source"]


@pytest.mark.skipif(not shutil.which("node"), reason="Node required for browser helper parity")
def test_browser_evidence_contract():
    module = ROOT / "apps/tribute-dashboard/quota-evidence.js"
    script = r"""
const assert=require('node:assert/strict'), q=require(process.argv[1]);
const now=Date.parse('2026-10-21T09:00:00Z');
const service={lane:'ops'};
const r={resource_id:'quota:example.requests',status:'ok',observed_at:'2026-10-21T08:59:00Z',horizon:'H0',evidence_status:'confirmed',used:714239,note:'private-prompt-canary'};
assert.equal(q.readingView(service,r,now).status,'ok');
for(const [patch,want] of [
 [{observed_at:null},'unknown'],[{observed_at:'2026-10-20T08:59:00Z'},'stale'],
 [{observed_at:'2026-10-21T09:01:00Z'},'unknown'],[{observed_at:'2026-10-21T08:59:00'},'unknown'],
 [{evidence_status:'attributed_claim'},'reported'],[{reset:'2026-10-21T08:59:30Z'},'unknown'],
 [{reset:'bad'},'unknown'],[{status:'made-up'},'unknown']]) {
 assert.equal(q.readingView(service,{...r,...patch},now).status,want);
}
assert.equal(q.readingView({lane:'model'},r,now).status,'private');
assert.equal(q.indexReadings([r])['example.requests'],r);
assert.equal(q.indexReadings([r,r,r])['example.requests'],null);
assert.equal(q.indexReadings([{resource_id:'__proto__'}]).__proto__.resource_id,'__proto__');
const serialized=JSON.stringify(q.readingView(service,r,now));
assert(!serialized.includes('714239')&&!serialized.includes('private-prompt-canary'));
const cv=q.coverageView({mapping_state:'documented_mapping',evidence_state:'unknown',scope:'project/model',quota_kind:'private_balance_not_publicly_observed',documented_limit:null,free_entitlement:null,remaining:17,account_id:'private'});
assert.equal(cv.evidence,'unknown');assert.equal(cv.scope,'project/model');assert.equal(cv.balance,'not published');
assert(!JSON.stringify(cv).includes('account_id')&&!JSON.stringify(cv).includes('17'));
"""
    subprocess.run(["node", "-e", script, str(module)], check=True)


CONV_SERVICES = [
    {"id": "example.requests", "provider": "example", "lane": "ops",
     "source": "https://example.com/docs", "limit": 100, "unit": "requests",
     "planned_use": {"safety": 0.9}},
    {"id": "openrouter.free_models", "provider": "openrouter", "lane": "model",
     "source": "https://openrouter.ai/docs", "limit": None, "unit": "requests/day"},
    {"id": "plain.requests", "provider": "plain", "lane": "ops",
     "source": "https://plain.example/docs", "limit": 5, "unit": "requests"},
]
CONV_NOW = datetime(2026, 10, 27, 12, 0, tzinfo=timezone.utc)


def converted_rows():
    public = qp.public_snapshot(CONV_SERVICES, {"example.requests": {"used": 10, "limit": 100},
                                                 "openrouter.free_models": {"used": 9}}, CONV_NOW)
    return qp.readings_snapshot(public, CONV_SERVICES)["readings"]


def test_converted_projection_feeds_terminal_without_hand_seeding():
    """Publisher path end to end: probe projection (v2, #1826) -> converter
    -> both consumers' contract. A genuine coarse ok surfaces; everything
    without live evidence stays unknown/private; aged rows go stale."""
    rows = converted_rows()
    view = {r["resource_id"]: r["status"] for r in tui.public_readings(CONV_SERVICES, rows, CONV_NOW)}
    assert view == {"example.requests": "ok",
                    "openrouter.free_models": "private_preflight",
                    "plain.requests": "unknown"}
    later = datetime(2026, 10, 27, 12, 16, tzinfo=timezone.utc)
    stale = {r["resource_id"]: r["status"] for r in tui.public_readings(CONV_SERVICES, rows, later)}
    assert stale["example.requests"] == "stale"
    assert stale["plain.requests"] == "unknown"  # unobserved rows never go stale/fresh


@pytest.mark.skipif(not shutil.which("node"), reason="Node required for browser helper parity")
def test_converted_projection_feeds_browser_without_hand_seeding(tmp_path):
    rows_file = tmp_path / "converted.json"
    rows_file.write_text(json.dumps(converted_rows()))
    module = ROOT / "apps/tribute-dashboard/quota-evidence.js"
    script = r"""
const assert=require('node:assert/strict'), q=require(process.argv[1]);
const rows=require(process.argv[2]);
const now=Date.parse('2026-10-27T12:00:00Z');
const byId=Object.fromEntries(rows.map(r=>[r.resource_id,r]));
assert.equal(q.readingView({lane:'ops'},byId['example.requests'],now).status,'ok');
assert.equal(q.readingView({lane:'model'},byId['openrouter.free_models'],now).status,'private');
assert.equal(q.readingView({lane:'ops'},byId['plain.requests'],now).status,'unknown');
assert.equal(q.readingView({lane:'ops'},byId['example.requests'],now+16*60*1000).status,'stale');
"""
    subprocess.run(["node", "-e", script, str(module), str(rows_file)], check=True)


def test_snapshot_rows_all_carry_observed_at_key():
    """Shape pin for the 2026-10-27 gap fill: a row may be unobserved
    (observed_at null) but must never omit the field — before the fill, 2 of
    3 seed rows omitted it and rendered unknown for shape, not evidence."""
    for p in ("docs/ops/generated/quota-status.json", "apps/tribute-dashboard/data/quota.json"):
        snap = json.loads((ROOT / p).read_text())
        for row in snap["readings"]:
            assert "observed_at" in row, f"{p}: {row['resource_id']} omits observed_at"


def test_web_panel_uses_evidence_helper_and_hides_balances():
    html = (ROOT / "apps/tribute-dashboard/quota.html").read_text()
    assert 'src="./quota-evidence.js"' in html
    assert "QuotaEvidence.readingView" in html and "QuotaEvidence.indexReadings" in html
    assert "provider-quota-coverage.json" in html
    assert "r.used" not in html and "r.note" not in html
    assert "setInterval(load,60000)" in html  # interval must refetch (load), not only re-render stale data
    assert "Public documented evidence" in html
    assert "Private balance" in html and "not published" in html
    assert "function coverageView" in (ROOT / "apps/tribute-dashboard/quota-evidence.js").read_text()

def test_dashboard_does_not_equate_static_links_or_parsers_with_live_managers():
    html = (ROOT / "apps/tribute-dashboard/quota.html").read_text()
    assert "static adapter links" in html
    assert "quota-service mappings" in html
    assert "passive parsers · " in html and "live accounts unknown" in html
    assert "r.static_mapping_state==='static_roster_link_only'" in html
    assert "r.mapping_state==='documented_registry_mapping'" in html
    snapshot = json.loads((ROOT / "apps/tribute-dashboard/data/provider-quota-coverage.json").read_text())
    counts = snapshot["coverage_counts"]
    assert "live_account_managers" not in counts
    assert counts["implemented_passive_adapters"] == 6
    assert counts["missing_actual_quota_service_mappings"] == counts["provider_families"] - counts["actual_quota_service_mappings"]
    assert counts["opt_in_private_service_managers"] == 2
    assert "opt-in private services" in html
    assert all(row["evidence_state"] == "unknown" for row in snapshot["provider_families"])


@pytest.mark.skipif(not shutil.which("node"), reason="Node required for browser syntax")
def test_all_panel_javascript_parses(tmp_path):
    html = (ROOT / "apps/tribute-dashboard/quota.html").read_text()
    for index, script in enumerate(re.findall(r"<script>(.*?)</script>", html, re.S)):
        path = tmp_path / f"panel-{index}.js"
        path.write_text(script)
        subprocess.run(["node", "--check", str(path)], check=True)


def test_complete_terminal_render_never_calls_old_ok_current():
    raw = reading(observed_at="2000-01-01T00:00:00Z", status="ok")
    output = tui.render([SERVICE], [raw], {}, 80, "test")
    assert "STALE" in output
    assert "status: OK" not in output
    assert "status reported" not in output


def test_quota_txt_is_the_deterministic_snapshot_render(monkeypatch):
    """Regeneration wiring (G-12c (2)): quota.txt must be byte-identical to
    the renderer's --snapshot output (as of the readings generated_at).
    Any registry or readings change — count, limit, unit, window, status —
    that is not followed by regeneration fails here, and provider-batch
    runs this test on every PR touching ops/quota/registry.json. Before
    --snapshot existed, regeneration depended on wall-clock freshness, so
    no exact guard was possible and drift was caught only for counts."""
    registry = json.loads((ROOT / "ops/quota/registry.json").read_text())
    readings_file = json.loads((ROOT / "apps/tribute-dashboard/data/quota.json").read_text())
    coverage = json.loads((ROOT / "apps/tribute-dashboard/data/provider-quota-coverage.json").read_text())
    meta = {**readings_file, "provider_quota_coverage": coverage}
    now = datetime.fromisoformat(readings_file["generated_at"].replace("Z", "+00:00"))
    monkeypatch.setattr(tui, "USE_COLOR", False)
    rendered = tui.render(registry["services"], readings_file["readings"], meta, 80,
                          "apps/tribute-dashboard/data/quota.json + ops/quota/registry.json",
                          now=now)
    committed = (ROOT / "apps/tribute-dashboard/quota.txt").read_text()
    assert rendered == committed, (
        "quota.txt is stale; regenerate with: python3 scripts/quota_tui.py "
        "--once --snapshot apps/tribute-dashboard/data/quota.json "
        "--registry ops/quota/registry.json > apps/tribute-dashboard/quota.txt")


def test_terminal_alerts_surface_stale_and_reported_like_the_web_panel():
    """The seeded vercel cap_tripped row (H1, days old) can never render as
    a live cap_tripped — but the text lane must still surface it, labelled
    stale, exactly as the web panel's Needs attention does, instead of
    printing 'No services are reporting a problem state.'"""
    stale = reading(observed_at="2026-10-20T08:59:00Z", status="cap_tripped",
                    horizon="H1", evidence_status="attributed_claim")
    output = tui.render([SERVICE], [stale], {}, 80, "test", now=NOW)
    assert "[STALE]" in output
    assert "No services are reporting a problem state" not in output
    reported = reading(evidence_status="attributed_claim")
    output = tui.render([SERVICE], [reported], {}, 80, "test", now=NOW)
    assert "[REPORTED]" in output


def test_quota_txt_matches_registry_count_and_lists_every_service():
    """Guard against the 2026-10-21 drift (assessment P1-7): quota.txt said
    26 services while the registry had already grown. The text lane must be
    regenerated in the same change that grows the registry."""
    registry = json.loads((ROOT / "ops/quota/registry.json").read_text())
    services = registry["services"]
    txt = (ROOT / "apps/tribute-dashboard/quota.txt").read_text()
    assert f"({len(services)} registry records)" in txt.splitlines()[1]
    missing = [s["id"] for s in services if s["id"] not in txt]
    assert missing == [], f"quota.txt is stale; missing services: {missing}"
