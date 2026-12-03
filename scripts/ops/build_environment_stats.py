#!/usr/bin/env python3
"""Build a sanitized static Environment Stats page from VM source logs."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
from datetime import datetime, timezone
from pathlib import Path

AVAILABILITY_FIELDS = ("ts_utc", "vm_ram_total_gb", "vm_ram_avail_gb", "disk_free_gb", "load1")
REPLACEMENT_EVENTS = {"VM_REPLACED_OR_REBOOTED", "UNITS_RESTORED"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_timestamp(value: str) -> datetime:
    text = value.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def load_jsonl(path: Path) -> tuple[list[dict], bytes]:
    raw = path.read_bytes()
    rows = []
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"{path}:{line_number}: expected an object")
        rows.append(row)
    return rows, raw


def load_readings(path: Path, minimum: int, source_ref: str) -> tuple[list[dict], str, str]:
    rows, raw = load_jsonl(path)
    out = []
    measurement_keys = {"vm_ram_total_gb", "vm_ram_avail_gb", "disk_free_gb", "load1"}
    for index, row in enumerate(rows, 1):
        if not any(field in row for field in measurement_keys):
            continue
        missing = [field for field in AVAILABILITY_FIELDS if field not in row]
        if missing:
            raise ValueError(f"availability reading {index} lacks fields: {', '.join(missing)}")
        ts = parse_timestamp(str(row["ts_utc"]))
        total = float(row["vm_ram_total_gb"])
        available = float(row["vm_ram_avail_gb"])
        disk = float(row["disk_free_gb"])
        load1 = float(row["load1"])
        if total <= 0 or available < 0 or available > total or disk < 0 or load1 < 0:
            raise ValueError(f"availability record {index} carries an out-of-range measurement")
        out.append({
            "ts_utc": ts.isoformat().replace("+00:00", "Z"),
            "vm_ram_total_gb": round(total, 4),
            "vm_ram_avail_gb": round(available, 4),
            "vm_ram_used_gb": round(total - available, 4),
            "disk_free_gb": round(disk, 4),
            "load1": round(load1, 4),
        })
    if len(out) < minimum:
        raise ValueError(f"Expected at least {minimum} availability readings; found {len(out)}")
    out.sort(key=lambda item: item["ts_utc"])
    return out, sha256(raw), source_ref


def load_replacement_events(path: Path, minimum: int, source_label: str) -> tuple[list[dict], str]:
    rows, raw = load_jsonl(path)
    events = []
    for index, row in enumerate(rows, 1):
        event_obj = row.get("event") if isinstance(row.get("event"), dict) else {}
        kind = next((row.get(key) for key in ("event", "event_type", "type", "kind", "event_class", "event_name")
                     if isinstance(row.get(key), str)), "")
        if not kind:
            kind = next((event_obj.get(key) for key in ("type", "name", "event_type", "kind")
                         if isinstance(event_obj.get(key), str)), "")
        if kind not in REPLACEMENT_EVENTS:
            continue
        ts = next((row.get(key) for key in ("ts_utc", "occurred_at", "timestamp", "ts", "observed_at", "at") if row.get(key)), None)
        if not ts and event_obj:
            ts = next((event_obj.get(key) for key in ("ts_utc", "occurred_at", "timestamp", "ts") if event_obj.get(key)), None)
        if not ts:
            raise ValueError(f"VM-state event {index} has no timestamp")
        events.append({"ts_utc": parse_timestamp(str(ts)).isoformat().replace("+00:00", "Z"), "event": kind, "source": source_label})
    if sum(1 for item in events if item["event"] == "VM_REPLACED_OR_REBOOTED") < minimum:
        raise ValueError(f"Expected at least {minimum} replacement markers; found {len(events)} event markers")
    events.sort(key=lambda item: item["ts_utc"])
    return events, sha256(raw)


def svg_line_chart(title: str, series: list[tuple[str, list[float], str]], labels: list[str], unit: str) -> str:
    width, height = 1000, 300
    left, right, top, bottom = 72, 24, 34, 52
    plot_w, plot_h = width - left - right, height - top - bottom
    values = [v for _, data, _ in series for v in data]
    low, high = min(values), max(values)
    if math.isclose(low, high):
        pad = max(abs(low) * 0.08, 0.5)
        low, high = low - pad, high + pad
    else:
        pad = (high - low) * 0.08
        low, high = max(0, low - pad), high + pad
    def x(i: int) -> float:
        return left + (plot_w * i / max(len(labels) - 1, 1))
    def y(v: float) -> float:
        return top + plot_h * (high - v) / (high - low)
    parts = [f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">']
    parts.append(f'<text x="{left}" y="22" class="axis-title">{html.escape(title)} ({html.escape(unit)})</text>')
    for tick in range(5):
        val = low + (high - low) * tick / 4
        yy = y(val)
        parts.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{width-right}" y2="{yy:.1f}" class="grid"/>')
        parts.append(f'<text x="{left-12}" y="{yy+4:.1f}" text-anchor="end" class="tick">{val:.2f}</text>')
    for name, data, cls in series:
        points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(data))
        parts.append(f'<polyline class="series {cls}" points="{points}"/>')
    parts.append(f'<text x="{left}" y="{height-16}" class="tick">{html.escape(labels[0][:10])}</text>')
    parts.append(f'<text x="{width-right}" y="{height-16}" text-anchor="end" class="tick">{html.escape(labels[-1][:10])}</text>')
    parts.append("</svg>")
    legend = "".join(f'<span class="legend-item"><i class="swatch {cls}"></i>{html.escape(name)}</span>' for name, _, cls in series)
    return f'<section class="chart-card"><div class="legend">{legend}</div>{"".join(parts)}</section>'


def replacement_chart(events: list[dict], readings: list[dict]) -> str:
    start = parse_timestamp(readings[0]["ts_utc"]).timestamp()
    end = parse_timestamp(readings[-1]["ts_utc"]).timestamp()
    span = max(end - start, 1)
    width, height, left, right = 1000, 190, 72, 24
    plot_w = width - left - right
    rows = {"VM_REPLACED_OR_REBOOTED": (68, "replacement"), "UNITS_RESTORED": (126, "restored")}
    parts = ['<section class="chart-card"><div class="legend"><span class="legend-item"><i class="swatch replacement"></i>VM replacement</span><span class="legend-item"><i class="swatch restored"></i>Units restored</span></div>',
             '<svg class="chart" viewBox="0 0 1000 190" role="img" aria-label="VM replacement and restoration events">',
             '<text x="72" y="22" class="axis-title">Replacement cycle markers (UTC)</text>',
             '<line x1="72" y1="68" x2="976" y2="68" class="timeline"/>',
             '<line x1="72" y1="126" x2="976" y2="126" class="timeline"/>',
             '<text x="62" y="72" text-anchor="end" class="tick">BOOT</text>',
             '<text x="62" y="130" text-anchor="end" class="tick">READY</text>']
    for event in events:
        stamp = parse_timestamp(event["ts_utc"]).timestamp()
        px = left + plot_w * min(max((stamp - start) / span, 0), 1)
        py, cls = rows[event["event"]]
        label = html.escape(event["event"] + " · " + event["ts_utc"] + " · " + ", ".join(event.get("sources", [])))
        parts.append(f'<circle cx="{px:.1f}" cy="{py}" r="6" class="marker {cls}"><title>{label}</title></circle>')
    parts.append(f'<text x="{left}" y="174" class="tick">{html.escape(readings[0]["ts_utc"][:10])}</text>')
    parts.append(f'<text x="{width-right}" y="174" text-anchor="end" class="tick">{html.escape(readings[-1]["ts_utc"][:10])}</text>')
    parts.append("</svg></section>")
    return "".join(parts)


def render_page(data: dict, manifest: dict) -> str:
    readings = data["readings"]
    latest = readings[-1]
    labels = [row["ts_utc"] for row in readings]
    ram_chart = svg_line_chart("RAM availability and use", [
        ("Available", [r["vm_ram_avail_gb"] for r in readings], "available"),
        ("Used (derived)", [r["vm_ram_used_gb"] for r in readings], "used"),
    ], labels, "GB")
    load_chart = svg_line_chart("System load · 1 minute", [("Load 1", [r["load1"] for r in readings], "load")], labels, "load")
    replacement = replacement_chart(data["replacement_events"], readings)
    first = html.escape(readings[0]["ts_utc"])
    last = html.escape(readings[-1]["ts_utc"])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Environment Stats</title><meta name="description" content="Provenance-backed Muse VM environment and replacement-cycle telemetry.">
<style>
:root{{color-scheme:dark;--bg:#0b1220;--panel:#121d30;--line:#27364d;--ink:#e6edf7;--muted:#9fb0c7;--accent:#63b3ed;--green:#68d391;--orange:#f6ad55;--red:#fc8181}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:32px 22px 48px}}h1{{font-size:clamp(1.8rem,4vw,2.8rem);margin:0}}p,.muted{{color:var(--muted)}}.top{{display:flex;justify-content:space-between;gap:20px;align-items:end;margin-bottom:24px}}.status{{border:1px solid var(--line);border-radius:999px;padding:6px 12px;color:var(--green);white-space:nowrap}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px;margin:22px 0}}.kpi,.chart-card,.meta{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}}.kpi small{{display:block;color:var(--muted)}}.kpi strong{{font-size:1.55rem;display:block;margin-top:4px;font-variant-numeric:tabular-nums}}.charts{{display:grid;gap:16px}}.chart{{width:100%;height:auto;display:block;overflow:visible}}.axis-title{{fill:var(--ink);font-size:13px;font-weight:600}}.tick{{fill:var(--muted);font-size:11px}}.chart .grid{{stroke:var(--line);stroke-width:1}}.series{{fill:none;stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}}.available{{stroke:var(--green)}}.used{{stroke:var(--orange)}}.load{{stroke:var(--accent)}}.legend{{display:flex;gap:18px;flex-wrap:wrap;margin-bottom:8px;color:var(--muted);font-size:13px}}.legend-item{{display:inline-flex;gap:7px;align-items:center}}.swatch{{display:inline-block;width:10px;height:10px;border-radius:50%;background:currentColor}}.swatch.available{{color:var(--green)}}.swatch.used{{color:var(--orange)}}.swatch.load{{color:var(--accent)}}.swatch.replacement{{color:var(--red)}}.swatch.restored{{color:var(--green)}}.timeline{{stroke:var(--line);stroke-width:2}}.marker{{stroke:var(--bg);stroke-width:2}}.marker.replacement{{fill:var(--red)}}.marker.restored{{fill:var(--green)}}.meta{{margin-top:20px;font-size:13px;overflow-wrap:anywhere}}footer{{margin-top:24px;border-top:1px solid var(--line);padding-top:18px;color:var(--muted);font-size:13px}}@media(max-width:620px){{main{{padding:22px 12px}}.top{{align-items:start;flex-direction:column}}.chart-card{{padding:10px}}}}
</style></head><body><main>
<header class="top"><div><p class="muted">MESH OBSERVABILITY · READ-ONLY</p><h1>Environment Stats</h1><p>VM capacity, memory pressure, system load and replacement cycles.</p></div><span class="status">SOURCE VALIDATED · {manifest['sample_count']} readings</span></header>
<section class="grid">
<div class="kpi"><small>RAM available</small><strong>{latest['vm_ram_avail_gb']:.2f} GB</strong></div>
<div class="kpi"><small>RAM used · derived</small><strong>{latest['vm_ram_used_gb']:.2f} GB</strong></div>
<div class="kpi"><small>RAM total</small><strong>{latest['vm_ram_total_gb']:.2f} GB</strong></div>
<div class="kpi"><small>Disk free</small><strong>{latest['disk_free_gb']:.1f} GB</strong></div>
<div class="kpi"><small>Load · 1m</small><strong>{latest['load1']:.2f}</strong></div>
<div class="kpi"><small>Replacement events</small><strong>{manifest['replacement_count']}</strong></div>
</section>
<div class="charts">{ram_chart}{load_chart}{replacement}</div>
<section class="meta"><strong>Evidence window</strong><br>{first} → {last}<br><strong>Source</strong>: <code>{html.escape(manifest['source_ref'])}</code><br><strong>Source SHA-256</strong>: <code>{manifest['source_sha256']}</code><br><strong>VM-state SHA-256</strong>: <code>{manifest['vm_state_sha256']}</code><br><strong>Generated from latest source event</strong>: {html.escape(manifest['generated_at'])}</section>
<footer>Fleet identity: rename tournament QUE #5584 remains pending. The interface label stays Environment Stats until the tournament records its decision. Values are source observations; RAM used is derived as total minus available. Tailnet peer names and raw host logs stay private.</footer>
</main></body></html>'''


def build(availability: Path, vm_state: Path, out: Path, minimum_readings: int, minimum_replacements: int, source_ref: str, max_age_minutes: int | None = 90) -> dict:
    readings, source_hash, source_ref = load_readings(availability, minimum_readings, source_ref)
    state_events, vm_hash = load_replacement_events(vm_state, 0, "vm-state.jsonl")
    availability_events, _ = load_replacement_events(availability, 0, "availability.jsonl")
    event_map = {}
    for event in state_events + availability_events:
        key = (event["ts_utc"], event["event"])
        if key not in event_map:
            event_map[key] = {"ts_utc": event["ts_utc"], "event": event["event"], "sources": []}
        event_map[key]["sources"].append(event["source"])
    events = sorted(
        [{**event, "sources": sorted(set(event["sources"]))} for event in event_map.values()],
        key=lambda item: item["ts_utc"],
    )
    first_ts, last_ts = readings[0]["ts_utc"], readings[-1]["ts_utc"]
    latest_at = parse_timestamp(last_ts)
    age_minutes = (datetime.now(timezone.utc) - latest_at).total_seconds() / 60
    if age_minutes < -5:
        raise ValueError("Latest availability reading is more than five minutes in the future")
    if max_age_minutes is not None and age_minutes > max_age_minutes:
        raise ValueError(f"Latest availability reading is stale: {age_minutes:.1f} minutes old; maximum is {max_age_minutes}")
    events = [event for event in events if first_ts <= event["ts_utc"] <= last_ts]
    replacement_count = sum(1 for event in events if event["event"] == "VM_REPLACED_OR_REBOOTED")
    if replacement_count < minimum_replacements:
        raise ValueError(f"Expected at least {minimum_replacements} replacement markers in the availability window; found {replacement_count}")
    data = {"schema": "environment-stats-data/v1", "readings": readings, "replacement_events": events}
    latest_ts = readings[-1]["ts_utc"]
    manifest = {
        "schema": "environment-stats-manifest/v1",
        "page_title": "Environment Stats",
        "generated_at": latest_ts,
        "source_ref": source_ref,
        "source_sha256": source_hash,
        "vm_state_sha256": vm_hash,
        "sample_count": len(readings),
        "freshness_policy_minutes": max_age_minutes,
        "replacement_count": replacement_count,
        "restoration_count": sum(1 for event in events if event["event"] == "UNITS_RESTORED"),
        "replacement_event_sources": sorted({source for event in events for source in event.get("sources", [])}),
        "first_sample_at": readings[0]["ts_utc"],
        "last_sample_at": latest_ts,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "environment-stats.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render_page(data, manifest), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--availability", type=Path, required=True)
    parser.add_argument("--vm-state", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--min-readings", type=int, default=537)
    parser.add_argument("--min-replacements", type=int, default=1)
    parser.add_argument("--max-age-minutes", type=int, default=90)
    parser.add_argument("--source-ref", default="Muse VM: ~/workspace/backend-mesh-resiliency/availability.jsonl")
    args = parser.parse_args(argv)
    manifest = build(args.availability, args.vm_state, args.out, args.min_readings, args.min_replacements, args.source_ref, args.max_age_minutes)
    print(json.dumps(manifest, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
