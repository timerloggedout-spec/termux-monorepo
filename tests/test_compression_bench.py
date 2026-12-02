import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "compression"))
import bench


class BenchmarkPlanTests(unittest.TestCase):
    def test_plan_expands_factorial_and_replicates(self):
        design = {
            "schema_version": "compression-doe/v1",
            "campaign_id": "unit-test",
            "dataset_id": "fixture",
            "replicates": 2,
            "candidates": ["copy-a", "copy-b"],
            "factors": {"preprocessor": ["raw", "xml"], "cache": ["off", "on"]},
        }
        plan = bench.build_plan(design)
        self.assertEqual(plan["factor_cells"], 4)
        self.assertEqual(plan["planned_runs"], 16)
        self.assertEqual(len(plan["rows"]), 16)

    def test_plan_is_deterministic(self):
        design = {
            "schema_version": "compression-doe/v1",
            "campaign_id": "unit-test",
            "dataset_id": "fixture",
            "replicates": 1,
            "candidates": ["copy"],
            "factors": {"model": ["ppm", "transformer"]},
        }
        self.assertEqual(bench.build_plan(design), bench.build_plan(design))


class BenchmarkRunTests(unittest.TestCase):
    def _config(self, root, corrupt=False):
        source = root / "input.bin"
        source.write_bytes(b"wikipedia compression fixture\x00\xff" * 17)
        py = sys.executable
        copy_code = "import shutil,sys; shutil.copyfile(sys.argv[1],sys.argv[2])"
        decode_code = (
            "import pathlib,sys; pathlib.Path(sys.argv[2]).write_bytes(b'corrupt')"
            if corrupt else copy_code
        )
        config = {
            "schema_version": "compression-candidate/v1",
            "suite_id": "unit-test",
            "dataset_id": "fixture",
            "candidate_id": "copy-codec",
            "candidate_version": "1",
            "candidate_commit": "fixture-sha",
            "compress_argv": [py, "-c", copy_code, "{input}", "{archive}"],
            "decompress_argv": [py, "-c", decode_code, "{archive}", "{output}"],
            "archive_name": "archive.bin",
            "output_name": "restored.bin",
            "decoder_mode": "self_extracting",
            "resource_profile": "local-fixture",
        }
        config_path = root / "candidate.json"
        config_path.write_text(json.dumps(config))
        return config_path, source, config

    def test_roundtrip_receipt_and_size_accounting(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, source, _ = self._config(root)
            run_dir = root / "run"
            receipt_path = root / "receipt.json"
            receipt = bench.run_benchmark(config, source, run_dir, receipt_path)
            self.assertEqual(receipt["status"], "verified")
            self.assertTrue(receipt["roundtrip_verified"])
            self.assertEqual(receipt["input_bytes"], source.stat().st_size)
            self.assertEqual(receipt["ltcb_total_bytes"], receipt["archive_bytes"])
            self.assertIsNone(receipt["hutter_s_bytes"])
            self.assertTrue(receipt_path.is_file())
            self.assertTrue((run_dir / "compress.stdout.log").is_file())
            self.assertIn("peak_child_rss_bytes", receipt["resource_observation"])
            self.assertGreater(receipt["resource_observation"]["final_workdir_bytes"], 0)
            schema_path = ROOT / "docs" / "research" / "wikipedia-compression" / "COMPRESSION-EVIDENCE.schema.json"
            schema = json.loads(schema_path.read_text())
            self.assertEqual(set(receipt), set(schema["required"]))

    def test_external_decoder_and_hutter_size_accounting(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, source, data = self._config(root)
            decoder = root / "decoder.zip"
            compressor = root / "compressor"
            options = root / "options.txt"
            decoder.write_bytes(b"decoder")
            compressor.write_bytes(b"compressor-binary")
            options.write_bytes(b"-9")
            data.update({
                "decoder_mode": "external_package",
                "decoder_package_path": "decoder.zip",
                "compressor_binary_path": "compressor",
                "options_file_path": "options.txt",
                "expected_archive_bytes": source.stat().st_size,
                "expected_archive_sha256": bench.sha256_file(source),
                "expected_decoder_package_bytes": 7,
            })
            config.write_text(json.dumps(data))
            receipt = bench.run_benchmark(config, source, root / "run", root / "receipt.json")
            self.assertEqual(receipt["status"], "verified")
            self.assertEqual(receipt["decoder_package_bytes"], 7)
            self.assertTrue(receipt["archive_integrity_verified"])
            self.assertTrue(receipt["decoder_package_integrity_verified"])
            self.assertEqual(receipt["archive_sha256"], bench.sha256_file(source))
            self.assertEqual(receipt["ltcb_total_bytes"], receipt["archive_bytes"] + 7)
            self.assertIsNone(receipt["hutter_s_bytes"])

    def test_hutter_s_counts_self_extracting_compressor_and_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, source, data = self._config(root)
            compressor = root / "compressor"
            options = root / "options.txt"
            compressor.write_bytes(b"compressor-binary")
            options.write_bytes(b"-9")
            data.update({
                "decoder_mode": "self_extracting",
                "compressor_binary_path": "compressor",
                "options_file_path": "options.txt",
            })
            config.write_text(json.dumps(data))
            receipt = bench.run_benchmark(config, source, root / "run", root / "receipt.json")
            self.assertEqual(receipt["status"], "verified")
            self.assertEqual(
                receipt["hutter_s_bytes"],
                receipt["archive_bytes"] + compressor.stat().st_size + options.stat().st_size,
            )

    def test_declared_archive_hash_mismatch_fails_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, source, data = self._config(root)
            data["expected_archive_sha256"] = "0" * 64
            config.write_text(json.dumps(data))
            receipt = bench.run_benchmark(config, source, root / "run", root / "receipt.json")
            self.assertEqual(receipt["status"], "failed")
            self.assertTrue(receipt["roundtrip_verified"])
            self.assertFalse(receipt["archive_integrity_verified"])

    def test_run_role_and_measurement_pair_is_enforced(self):
        invalid_pairs = [
            ("decoder_reproduction", "measured"),
            ("full_compression", "archive_staging_only"),
        ]
        for run_role, measurement in invalid_pairs:
            with self.subTest(run_role=run_role, measurement=measurement):
                with tempfile.TemporaryDirectory() as temp:
                    root = Path(temp)
                    config, source, data = self._config(root)
                    data["run_role"] = run_role
                    data["compression_measurement"] = measurement
                    config.write_text(json.dumps(data))
                    with self.assertRaises(bench.BenchmarkError):
                        bench.run_benchmark(config, source, root / "run", root / "receipt.json")

    def test_schema_enforces_measurement_role_and_hutter_boundary(self):
        schema_path = ROOT / "docs" / "research" / "wikipedia-compression" / "COMPRESSION-EVIDENCE.schema.json"
        schema = json.loads(schema_path.read_text())
        rules = {}
        for rule in schema["allOf"]:
            key, condition = next(iter(rule["if"]["properties"].items()))
            rules[(key, condition["const"])] = rule["then"]["properties"]
        self.assertEqual(rules[("run_role", "decoder_reproduction")]["compression_measurement"]["const"], "archive_staging_only")
        self.assertEqual(rules[("run_role", "full_compression")]["compression_measurement"]["const"], "measured")
        self.assertEqual(rules[("decoder_mode", "external_package")]["hutter_s_bytes"]["type"], "null")

    def test_mismatched_decode_fails_roundtrip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, source, _ = self._config(root, corrupt=True)
            receipt = bench.run_benchmark(config, source, root / "run", root / "receipt.json")
            self.assertEqual(receipt["status"], "failed")
            self.assertFalse(receipt["roundtrip_verified"])

    def test_unknown_command_placeholder_is_rejected(self):
        with self.assertRaises(bench.BenchmarkError):
            bench.expand_argv(["codec", "{unknown}"], {"input": "a"})

    def test_timeout_produces_timed_out_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, source, data = self._config(root)
            data["compress_argv"] = [sys.executable, "-c", "import time; time.sleep(2)"]
            data["timeout_seconds"] = 1
            config.write_text(json.dumps(data))
            receipt = bench.run_benchmark(config, source, root / "run", root / "receipt.json")
            self.assertEqual(receipt["status"], "timed_out")
            self.assertTrue(receipt["compression"]["timed_out"])
            self.assertIsNone(receipt["decompression"])

    def test_run_directory_must_be_fresh(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config, source, _ = self._config(root)
            run_dir = root / "run"
            run_dir.mkdir()
            with self.assertRaises(bench.BenchmarkError):
                bench.run_benchmark(config, source, run_dir, root / "receipt.json")


if __name__ == "__main__":
    unittest.main()
