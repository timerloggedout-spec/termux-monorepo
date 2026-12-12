"""Bridge role and TTL guards; tests run with local command stubs."""
import base64
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLISHER = ROOT / "scripts/termux/publish-pinggy-endpoint.sh"
CONNECTOR = ROOT / "scripts/termux/connect-live-bridge.sh"


def write_manifest(tmp_path, *, device_id="tmx-node-primary", role="bridge", expires_at="2030-01-01T00:00:00Z"):
    value = {
        "status": "active",
        "device_id": device_id,
        "device_role": role,
        "endpoint": "bridge.example.invalid",
        "port": 12345,
        "ssh_user": "termux",
        "expires_at": expires_at,
    }
    encoded = base64.b64encode(json.dumps(value).encode()).decode()
    return value, encoded


def connector_run(tmp_path, manifest):
    value, encoded = manifest
    bindir = tmp_path / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    marker = tmp_path / "ssh-called"
    gh = bindir / "gh"
    gh.write_text("#!/bin/sh\nprintf '%s' \"$MANIFEST_B64\"\n")
    gh.chmod(0o755)
    ssh = bindir / "ssh"
    ssh.write_text(f"#!/bin/sh\nprintf called > '{marker}'\n")
    ssh.chmod(0o755)
    key = tmp_path / "termux_mcp_client"
    key.write_text("fixture-key")
    env = {
        **os.environ,
        "HOME": str(tmp_path),
        "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", ""),
        "MANIFEST_B64": encoded,
        "TERMUX_MCP_SSH_KEY": str(key),
    }
    result = subprocess.run(["bash", str(CONNECTOR)], capture_output=True, text=True, env=env, timeout=20)
    return result, marker


def test_pinggy_publisher_rejects_secondary_observer(tmp_path):
    config = tmp_path / ".config/tmx-device"
    config.mkdir(parents=True)
    (config / "identity.env").write_text(
        "TERMUX_DEVICE_ID=tmx-node-55619bd5\nTERMUX_DEVICE_ROLE=observer\n"
    )
    env = {**os.environ, "HOME": str(tmp_path), "TMX_CONFIG_DIR": str(config)}
    result = subprocess.run(["bash", str(PUBLISHER)], capture_output=True, text=True, env=env, timeout=20)
    assert result.returncode != 0
    assert "publisher requires bridge role" in result.stderr


def test_pinggy_publisher_rejects_non_origin_bridge_identity(tmp_path):
    config = tmp_path / ".config/tmx-device"
    config.mkdir(parents=True)
    (config / "identity.env").write_text(
        "TERMUX_DEVICE_ID=tmx-node-55619bd5\nTERMUX_DEVICE_ROLE=bridge\n"
    )
    env = {**os.environ, "HOME": str(tmp_path), "TMX_CONFIG_DIR": str(config)}
    result = subprocess.run(["bash", str(PUBLISHER)], capture_output=True, text=True, env=env, timeout=20)
    assert result.returncode != 0
    assert "publisher requires Origin device identity" in result.stderr


def test_live_bridge_connector_rejects_expired_endpoint(tmp_path):
    manifest = write_manifest(tmp_path, expires_at="2026-01-01T00:00:00Z")
    result, marker = connector_run(tmp_path, manifest)
    assert result.returncode != 0
    assert "bridge manifest target, endpoint, or expiry invalid" in result.stderr
    assert not marker.exists()


def test_live_bridge_connector_rejects_secondary_manifest(tmp_path):
    manifest = write_manifest(tmp_path, device_id="tmx-node-55619bd5", role="observer")
    result, marker = connector_run(tmp_path, manifest)
    assert result.returncode != 0
    assert "bridge manifest target, endpoint, or expiry invalid" in result.stderr
    assert not marker.exists()


def test_live_bridge_connector_uses_pinned_ssh_for_valid_origin_manifest(tmp_path):
    manifest = write_manifest(tmp_path)
    result, marker = connector_run(tmp_path, manifest)
    assert result.returncode == 0, result.stderr
    assert marker.exists()
    source = CONNECTOR.read_text()
    assert "StrictHostKeyChecking=yes" in source
    assert "IdentitiesOnly=yes" in source
