import unittest

from scripts.ops.logical_endpoint_pool import LogicalEndpointPool


class LogicalEndpointPoolTests(unittest.TestCase):
    def setUp(self):
        self.pool = LogicalEndpointPool(max_endpoints=4, max_transports=2)

    def test_registration_is_logical_and_does_not_allocate_transport(self):
        endpoint = self.pool.register("e1", "https://api.example.test/v1/chat")
        self.assertIsNone(endpoint.transport_id)
        state = self.pool.snapshot()
        self.assertEqual(state["logical_endpoint_count"], 1)
        self.assertEqual(state["transport_count"], 0)

    def test_endpoints_on_same_origin_share_transport_lease(self):
        self.pool.register("e1", "https://api.example.test/v1/chat")
        self.pool.register("e2", "https://api.example.test/v1/models")
        first = self.pool.acquire_transport("e1")
        second = self.pool.acquire_transport("e2")
        self.assertEqual(first.transport_id, second.transport_id)
        self.assertEqual(second.endpoint_refs, 2)
        self.assertEqual(self.pool.snapshot()["transport_count"], 1)

    def test_release_removes_transport_after_last_endpoint_lease(self):
        self.pool.register("e1", "https://api.example.test/v1/chat")
        self.pool.register("e2", "https://api.example.test/v1/models")
        self.pool.acquire_transport("e1")
        self.pool.acquire_transport("e2")
        self.assertTrue(self.pool.release_transport("e1"))
        self.assertEqual(self.pool.snapshot()["transport_count"], 1)
        self.assertTrue(self.pool.release_transport("e2"))
        self.assertEqual(self.pool.snapshot()["transport_count"], 0)
        self.assertFalse(self.pool.release_transport("e2"))

    def test_unregister_releases_its_transport_reference(self):
        self.pool.register("e1", "https://api.example.test/a")
        self.pool.register("e2", "https://api.example.test/b")
        self.pool.acquire_transport("e1")
        self.pool.acquire_transport("e2")
        self.assertTrue(self.pool.unregister("e1"))
        state = self.pool.snapshot()
        self.assertEqual(state["logical_endpoint_count"], 1)
        self.assertEqual(state["transport_count"], 1)
        self.assertEqual(state["transports"][0]["endpoint_refs"], 1)

    def test_transport_capacity_is_independent_of_endpoint_capacity(self):
        self.pool.register("e1", "https://one.example.test")
        self.pool.register("e2", "https://two.example.test")
        self.pool.register("e3", "https://three.example.test/other")
        self.pool.acquire_transport("e1")
        self.pool.acquire_transport("e2")
        with self.assertRaisesRegex(RuntimeError, "transport capacity"):
            self.pool.acquire_transport("e3")

    def test_logical_endpoint_capacity_is_bounded_separately(self):
        for index in range(4):
            self.pool.register(f"e{index}", f"https://api.example.test/{index}")
        with self.assertRaisesRegex(RuntimeError, "logical endpoint capacity"):
            self.pool.register("overflow", "https://api.example.test/overflow")
        self.assertEqual(self.pool.snapshot()["transport_count"], 0)

    def test_registration_is_idempotent_even_after_transport_acquisition(self):
        original = self.pool.register("e1", "https://api.example.test/v1")
        self.pool.acquire_transport("e1")
        again = self.pool.register("e1", "https://api.example.test/v1")
        self.assertEqual(original.endpoint_id, again.endpoint_id)
        self.assertIsNotNone(again.transport_id)

    def test_invalid_or_credential_bearing_targets_are_rejected(self):
        for target in ("", "/relative", "ftp://api.example.test", "https://user:pass@example.test",
                       "https://api.example.test/path#fragment", "https://api.example.test/path?token=secret", "https://example.test:bad"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                self.pool.register("e1", target)

    def test_unknown_endpoint_operations_raise_key_error(self):
        with self.assertRaises(KeyError):
            self.pool.acquire_transport("missing")
        with self.assertRaises(KeyError):
            self.pool.release_transport("missing")

    def test_snapshot_exposes_separate_counts_and_no_url_credentials(self):
        self.pool.register("e1", "https://api.example.test/private-path-segment")
        self.pool.acquire_transport("e1")
        state = self.pool.snapshot()
        self.assertEqual(state["schema"], "logical-endpoint-pool/v1")
        self.assertEqual(state["logical_endpoint_count"], 1)
        self.assertEqual(state["transport_count"], 1)
        self.assertNotIn("private-path-segment", repr(state))
        self.assertNotIn("token", repr(state).lower())


if __name__ == "__main__":
    unittest.main()
