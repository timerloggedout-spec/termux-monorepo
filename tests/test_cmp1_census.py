import importlib.util
import json
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "experiments/doe/cmp-register/scripts/cmp1_census.py"
SPEC = importlib.util.spec_from_file_location("cmp1_census", MODULE_PATH)
CMP1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CMP1)

GOOD = """---
name: census-fixture
description: "A fixture skill."
---

# Census fixture
"""

class Cmp1CensusTests(unittest.TestCase):
    def test_census_records_source_and_package_inventory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            skill_dir = root / ".agents/skills/sample"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(GOOD, encoding="utf-8")
            (skill_dir / "reference.md").write_text("supporting asset", encoding="utf-8")
            package = root / "sample.skill"
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr("SKILL.md", GOOD)
                archive.writestr("references/reference.md", "supporting asset")
            record = CMP1.collect_inventory(root, "2026-12-03T00:00:00Z")
            self.assertEqual(record["census_version"], 2)
            self.assertEqual((record["skill_md_count"], record["dot_skill_count"]), (1, 1))
            self.assertEqual(record["valid_dot_skill_count"], 1)
            self.assertEqual(record["skill_md_inventory"][0]["sibling_asset_count"], 1)
            self.assertEqual(record["dot_skill_inventory"][0]["asset_count"], 1)
            self.assertEqual(record["observed_at"], "2026-12-03T00:00:00Z")
            json.dumps(record)

    def test_census_prunes_git_generated_and_symlink_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            skill_dir = root / ".agents/skills/sample"
            skill_dir.mkdir(parents=True)
            canonical = skill_dir / "SKILL.md"
            canonical.write_text(GOOD, encoding="utf-8")
            hidden = root / ".git"
            hidden.mkdir()
            (hidden / "SKILL.md").write_text(GOOD, encoding="utf-8")
            generated = root / ".venv"
            generated.mkdir()
            (generated / "SKILL.md").write_text(GOOD, encoding="utf-8")
            linked = root / "linked.skill"
            linked.symlink_to(canonical)
            record = CMP1.collect_inventory(root, "2026-12-03T00:00:00Z")
            self.assertEqual(record["skill_md_count"], 1)
            self.assertEqual(record["dot_skill_count"], 0)

    def test_package_inventory_marks_traversal_as_invalid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "unsafe.skill"
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr("../SKILL.md", GOOD)
            record = CMP1.package_inventory(package, root)
            self.assertFalse(record["package_valid"])
            self.assertEqual(record["integrity_error"], "unsafe_path")

    def test_package_inventory_marks_windows_drive_paths_as_invalid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "windows-path.skill"
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr("C:/SKILL.md", GOOD)
            record = CMP1.package_inventory(package, root)
            self.assertFalse(record["package_valid"])
            self.assertEqual(record["integrity_error"], "unsafe_path")

    def test_package_inventory_marks_symlink_members_as_invalid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "symlink.skill"
            info = zipfile.ZipInfo("SKILL.md")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr(info, "target")
            record = CMP1.package_inventory(package, root)
            self.assertFalse(record["package_valid"])
            self.assertEqual(record["integrity_error"], "unsafe_path")

    def test_package_inventory_marks_symlink_directory_members_as_invalid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "symlink-directory.skill"
            info = zipfile.ZipInfo("linked-assets/")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr(info, "target")
                archive.writestr("SKILL.md", GOOD)
            record = CMP1.package_inventory(package, root)
            self.assertFalse(record["package_valid"])
            self.assertEqual(record["integrity_error"], "unsafe_path")

    def test_package_inventory_marks_duplicate_skill_files_as_invalid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "duplicate.skill"
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr("SKILL.md", GOOD)
                archive.writestr("nested/SKILL.md", GOOD)
            record = CMP1.package_inventory(package, root)
            self.assertFalse(record["package_valid"])
            self.assertEqual(record["integrity_error"], "expected_exactly_one_SKILL.md")

    def test_workflow_commands_reference_the_nested_census_script(self):
        root = Path(__file__).resolve().parents[1]
        script = "experiments/doe/cmp-register/scripts/cmp1_census.py"
        self.assertTrue((root / script).is_file())
        for workflow in (
            ".github/workflows/doe-cmp1-census.yml",
            ".github/workflows/skill-quality-lane.yml",
        ):
            with self.subTest(workflow=workflow):
                content = (root / workflow).read_text(encoding="utf-8")
                self.assertIn(script, content)

if __name__ == "__main__":
    unittest.main()
