import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_provider_quota_registry_preserves_floor_and_g4f_reference_rows():
    registry = json.loads((ROOT / "ops" / "quota" / "registry.json").read_text(encoding="utf-8"))
    services = registry["services"]
    assert len(services) >= 172

    by_id = {row["id"]: row for row in services}
    reference_only = {
        row["id"] for row in services
        if "REFERENCE_ONLY" in str(row.get("live", ""))
    }
    assert len(reference_only) >= 60
    assert all(service_id.startswith("g4f.") for service_id in reference_only)
    assert all(service_id in by_id for service_id in reference_only)
    assert all("runtime_eligible=false" in by_id[service_id]["live"]
               for service_id in reference_only)
