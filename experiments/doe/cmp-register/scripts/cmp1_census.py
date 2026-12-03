#!/usr/bin/env python3
"""CMP-1 inventory census for canonical SKILL.md sources and .skill packages."""
from __future__ import annotations
import datetime, hashlib, json, pathlib, stat, zipfile
from pathlib import PurePosixPath, PureWindowsPath

ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT = ROOT / "experiments/doe/cmp-register/records/cmp1-census.jsonl"

def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def skill_source_inventory(root: pathlib.Path) -> list[dict]:
    records = []
    for path in sorted(root.rglob("SKILL.md")):
        if ".git" in path.parts or path.is_symlink() or not path.is_file():
            continue
        siblings = sorted(item for item in path.parent.rglob("*")
                          if item.is_file() and not item.is_symlink() and item != path and ".git" not in item.parts)
        records.append({
            "path": path.relative_to(root).as_posix(),
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "sibling_asset_count": len(siblings),
            "sibling_asset_bytes": sum(item.stat().st_size for item in siblings),
        })
    return records

def package_inventory(path: pathlib.Path, root: pathlib.Path) -> dict:
    record = {
        "path": path.relative_to(root).as_posix(), "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path), "valid_zip": False, "safe_paths": False,
        "skill_md_count": 0, "member_count": 0, "asset_count": 0,
        "uncompressed_bytes": 0, "integrity_error": None,
    }
    try:
        with zipfile.ZipFile(path) as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
            names = [item.filename for item in members]
            record["valid_zip"] = True
            record["safe_paths"] = all(
                not PurePosixPath(item.filename).is_absolute()
                and not PureWindowsPath(item.filename).is_absolute()
                and not PureWindowsPath(item.filename).drive
                and ".." not in PurePosixPath(item.filename).parts
                and "\\" not in item.filename
                and "\x00" not in item.filename
                and not stat.S_ISLNK(item.external_attr >> 16)
                for item in members
            )
            skill_files = [item for item in members if PurePosixPath(item.filename).name == "SKILL.md"]
            record["skill_md_count"] = len(skill_files)
            record["member_count"] = len(members)
            record["asset_count"] = sum(PurePosixPath(item.filename).name != "SKILL.md" for item in members)
            record["uncompressed_bytes"] = sum(item.file_size for item in members)
            corrupt = archive.testzip()
            if corrupt:
                record["integrity_error"] = "crc:" + corrupt
            elif not record["safe_paths"]:
                record["integrity_error"] = "unsafe_path"
            elif len(skill_files) != 1:
                record["integrity_error"] = "expected_exactly_one_SKILL.md"
            else:
                try:
                    archive.read(skill_files[0]).decode("utf-8")
                except UnicodeDecodeError:
                    record["integrity_error"] = "skill_md_not_utf8"
    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        record["integrity_error"] = type(exc).__name__
    record["package_valid"] = bool(
        record["valid_zip"] and record["safe_paths"]
        and record["skill_md_count"] == 1 and record["integrity_error"] is None
    )
    return record

def collect_inventory(root: pathlib.Path, observed_at: str | None = None) -> dict:
    root = root.resolve()
    sources = skill_source_inventory(root)
    packages = sorted((p for p in root.rglob("*.skill")
                       if ".git" not in p.parts and not p.is_symlink() and p.is_file()), key=lambda p: p.as_posix())
    package_records = [package_inventory(p, root) for p in packages]
    return {
        "campaign_id": "cmp-register", "entry": "CMP-1",
        "observed_at": observed_at or datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "census_version": 2, "skill_md_count": len(sources),
        "dot_skill_count": len(package_records),
        "skill_md_total_bytes": sum(x["size_bytes"] for x in sources),
        "dot_skill_total_bytes": sum(x["size_bytes"] for x in package_records),
        "valid_dot_skill_count": sum(x["package_valid"] for x in package_records),
        "invalid_dot_skill_count": sum(not x["package_valid"] for x in package_records),
        "skill_md_inventory": sources, "dot_skill_inventory": package_records,
    }

def main() -> int:
    record = collect_inventory(ROOT)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, sort_keys=True) + "\n")
    print(json.dumps(record, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
