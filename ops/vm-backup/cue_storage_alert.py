#!/usr/bin/env python3
"""Transition-only disk-pressure alerts for the existing Cue backup watcher.

Reads the same statvfs pressure policy as cue_backup.py. Posts only when the
state changes; it never cleans files, changes thresholds, or touches archives.
"""
import json
import os
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from export_vm_workspace import BK, pressure_snapshot

URL_FILE = Path.home() / ".config" / "cue-storage-watch" / "trigger_url"
STATE_FILE = BK / "state" / "storage-pressure-alert.json"
WEBHOOK_HOST = "api.manus.im"
WEBHOOK_PATH_PREFIX = "/api/webhook/triggers/"


def read_webhook_url(path=URL_FILE):
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode):
        raise PermissionError("webhook URL must be a regular file")
    if metadata.st_uid != os.getuid() or stat.S_IMODE(metadata.st_mode) != 0o600:
        raise PermissionError("webhook URL must be owned by this user with mode 0600")
    url = path.read_text(encoding="utf-8").strip()
    parsed = urlparse(url)
    if (parsed.scheme != "https" or parsed.netloc != WEBHOOK_HOST or
            not parsed.path.startswith(WEBHOOK_PATH_PREFIX) or parsed.query or parsed.fragment):
        raise ValueError("webhook URL is not an approved HTTPS Trigger URL")
    return url


class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def load_previous_level(path=STATE_FILE):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError):
        return None
    level = data.get("level") if isinstance(data, dict) else None
    return level if level in {"ok", "warning", "blocked", "unknown"} else None


def save_level(level, path=STATE_FILE):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"level": level, "updated_at": datetime.now(timezone.utc).isoformat()}
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent,
                prefix=".storage-pressure-", delete=False) as stream:
            temp_name = stream.name
            os.chmod(temp_name, 0o600)
            json.dump(payload, stream, separators=(",", ":"))
            stream.write("\n")
        os.replace(temp_name, path)
        os.chmod(path, 0o600)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def build_payload(pressure, previous_level):
    level = pressure["level"]
    available = pressure.get("disk_available_bytes")
    return {
        "source": "cue-sandbox-storage",
        "event": "storage_recovered" if level == "ok" else "storage_pressure_changed",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "previous_level": previous_level,
        "level": level,
        "exports_paused": bool(pressure.get("pauses_export", pressure.get("blocks_export", True))),
        "disk_available_bytes": available,
        "disk_available_gib": round(available / (1024 ** 3), 2) if available is not None else None,
        "disk_used_pct": round(pressure["disk_used_pct"], 1) if pressure.get("disk_used_pct") is not None else None,
        "inode_used_pct": round(pressure["inode_used_pct"], 1) if pressure.get("inode_used_pct") is not None else None,
        "pressure_reasons": pressure.get("pressure_reasons", []),
        "error": pressure.get("error"),
    }


def post_webhook(url, payload, timeout=5):
    request = Request(
        url,
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "cue-storage-watch/1"},
        method="POST",
    )
    opener = build_opener(NoRedirectHandler())
    with opener.open(request, timeout=timeout) as response:
        status = getattr(response, "status", response.getcode())
        if not 200 <= status < 300:
            raise RuntimeError(f"webhook returned HTTP {status}")
        return status


def process_pressure(pressure, state_path=STATE_FILE, url=None, sender=post_webhook):
    level = pressure.get("level")
    if level not in {"ok", "warning", "blocked", "unknown"}:
        return {"status": "failed", "reason": "invalid_pressure_level"}
    previous = load_previous_level(state_path)
    if previous == level:
        return {"status": "unchanged", "level": level}
    if previous is None and level == "ok":
        save_level(level, state_path)
        return {"status": "initialized", "level": level}
    if not url:
        return {"status": "failed", "reason": "webhook_url_missing", "level": level}
    payload = build_payload(pressure, previous)
    try:
        sender(url, payload)
    except Exception as exc:
        # Do not persist a transition that was not delivered; the existing
        # 15-minute watcher will retry on its next ordinary tick.
        return {"status": "failed", "reason": type(exc).__name__, "level": level}
    save_level(level, state_path)
    return {"status": "sent", "previous_level": previous, "level": level}


def main():
    pressure = pressure_snapshot(BK)
    try:
        url = read_webhook_url()
    except FileNotFoundError:
        url = None
    except Exception as exc:
        print(json.dumps({"status": "failed", "reason": type(exc).__name__}))
        return 1
    result = process_pressure(pressure, url=url)
    print(json.dumps(result, separators=(",", ":")))
    return 1 if result["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
