import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "dispatch-stamps"

spec = importlib.util.spec_from_file_location(
    "dispatch_provenance", ROOT / "scripts" / "ops" / "dispatch_provenance.py"
)
dispatch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dispatch)


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class DispatchStampConformanceFixtures(unittest.TestCase):
    def test_valid_dispatch_fixture_passes(self):
        dispatch.validate_stamp(load_fixture("valid.json"))

    def test_missing_preflight_fixture_fails(self):
        with self.assertRaisesRegex(ValueError, "preflight_stamp"):
            dispatch.validate_stamp(load_fixture("missing-preflight.json"))

    def test_post_hoc_filled_preflight_fixture_fails(self):
        with self.assertRaisesRegex(ValueError, "post-hoc preflight"):
            dispatch.validate_stamp(load_fixture("post-hoc-filled.json"))


if __name__ == "__main__":
    unittest.main()
