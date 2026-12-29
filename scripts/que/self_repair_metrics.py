#!/usr/bin/env python3
"""Compute QDesk self-repair metrics -> ops/que/self-repair/metrics.json (que.self-repair.metrics.v1).

Source: class:self-repair issues + their linked merged PRs (GitHub REST, GH_TOKEN).
MTTR = issue open -> fix merge; self-merge = merged by a bot or Hark without Owner review;
regression = same signature re-filed within 7d; HITL = items carrying an owner-action label;
cost = 0 on free tiers. Appends one row per run (capped at 500 rows).
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("ops/que/self-repair/metrics.json")
REPO = os.environ.get("GITHUB_REPOSITORY", "timerloggedout-spec/termux-monorepo")


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + os.environ.get("GH_TOKEN", ""),
        "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def is_bot_merge(pr):
    by = (pr.get("merged_by") or {})
    login = by.get("login", "")
    return by.get("type") == "Bot" or login.endswith("[bot]") or login == "hark-app"


def main():
    issues = []
    for page in (1, 2, 3):
        batch = api(f"/repos/{REPO}/issues?labels=class:self-repair&state=all&per_page=100&page={page}")
        issues += [i for i in batch if "pull_request" not in i]
        if len(batch) < 100:
            break
    fixed, self_merged, hours, receipts, hitl = 0, 0, [], [], 0
    sigs = {}
    for i in issues:
        labels = [l["name"] for l in i["labels"]]
        if any("owner-action" in l or "owner_action" in l for l in labels):
            hitl += 1
        sig = re.sub(r"\d{4}-\d\d-\d\d.*$", "", i["title"]).strip()
        sigs.setdefault(sig, []).append(ts(i["created_at"]))
        if i["state"] != "closed":
            continue
        text = i.get("body") or ""
        for c in api(f"/repos/{REPO}/issues/{i['number']}/comments?per_page=50"):
            text += "\n" + (c["body"] or "")
        for n in sorted(set(re.findall(r"(?:fixed in|merged in|PR|via|closes|fixes)\s*#(\d+)", text, re.I)), key=int)[:3]:
            try:
                pr = api(f"/repos/{REPO}/pulls/{n}")
            except Exception:
                continue
            if not pr.get("merged"):
                continue
            if ts(pr["merged_at"]) < ts(i["created_at"]):
                continue  # merged before the issue was filed: a reference, not the fix
            fixed += 1
            hours.append((ts(pr["merged_at"]) - ts(i["created_at"])).total_seconds() / 3600)
            if is_bot_merge(pr):
                self_merged += 1
            receipts.append(f"#{i['number']}->PR#{n}@{(pr.get('merge_commit_sha') or '')[:7]}")
            break
    regress = sum(1 for v in sigs.values() for a, b in zip(sorted(v), sorted(v)[1:]) if (b - a).days < 7)
    total = max(len(issues), 1)
    row = {
        "ts_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mttr_h": round(sum(hours) / len(hours), 2) if hours else None,
        "self_merge_rate": round(self_merged / fixed, 3) if fixed else None,
        "regression_rate": round(regress / total, 3),
        "hitl_rate": round(hitl / total, 3),
        "cost_per_fix_usd": 0,
        "n_fixed": fixed,
        "receipts": receipts[:20],
    }
    doc = {"schema": "que.self-repair.metrics.v1", "rows": []}
    if OUT.exists():
        try:
            doc = json.loads(OUT.read_text())
        except Exception:
            pass
    doc["rows"] = (doc.get("rows", []) + [row])[-500:]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps(row))


if __name__ == "__main__":
    sys.exit(main())
