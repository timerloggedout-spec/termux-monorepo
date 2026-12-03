"""Regression tests for the local llm-api-hub contract."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
import unittest
import tempfile
from unittest.mock import patch
from hub_quota_fixture import SeededQuotaClient
from src import telemetry

from fastapi.testclient import TestClient


APP_PATH = Path(__file__).parents[1] / "llm_api_hub" / "server" / "app.py"


def load_app():
    spec = importlib.util.spec_from_file_location("termux_llm_api_hub_test", APP_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load hub app from {APP_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class HubServerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hub-test-")
        self.addCleanup(self.directory.cleanup)
        self.log_patch = patch.object(telemetry, "TELEMETRY_LOG", str(Path(self.directory.name) / "telemetry.jsonl"))
        self.log_patch.start()
        self.addCleanup(self.log_patch.stop)

    def client(self, module):
        return SeededQuotaClient(module, self.directory.name)

    def test_health_and_models_are_available_without_provider_calls(self):
        module = load_app()
        client = self.client(module)

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        models = client.get("/v1/models")
        self.assertEqual(models.status_code, 200)
        self.assertIn("wrapper/deepseek", {item["id"] for item in models.json()["data"]})

    def test_wrapper_request_is_normalized_to_openai_shape(self):
        module = load_app()
        module.runtime.complete_wrapper = lambda provider, request: f"{provider}:ok"
        client = self.client(module)

        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "wrapper/deepseek",
                "messages": [
                    {"role": "system", "content": "be concise"},
                    {"role": "user", "content": "hello"},
                ],
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["object"], "chat.completion")
        self.assertEqual(body["model"], "wrapper/deepseek")
        self.assertEqual(
            body["choices"][0]["message"],
            {"role": "assistant", "content": "deepseek:ok"},
        )

    def test_wrapper_preflight_failure_precedes_quota_reservation(self):
        module = load_app()
        client = self.client(module)

        def missing_runtime():
            raise module.HubError(500, "multi-ai-cli directory is missing", code="runtime_missing")

        module.runtime.preflight_wrapper = missing_runtime
        module.runtime.complete_wrapper = lambda *_args: self.fail("dispatched past a failed wrapper preflight")
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "wrapper/deepseek",
                "messages": [{"role": "user", "content": "hello"}],
            },
        )
        self.assertEqual(response.status_code, 500)

    def test_wrapper_provider_429_is_preserved_for_cooldown_handling(self):
        from types import SimpleNamespace

        module = load_app()

        class RateLimitError(Exception):
            status_code = 429
            response = SimpleNamespace(headers={"Retry-After": "90"})

        class Backend:
            def send_message(self, *_args):
                raise RateLimitError("provider response body must not be exposed")

        class Dispatcher:
            def get_backend(self, _provider):
                return Backend()

        module.runtime._get_dispatcher = lambda: Dispatcher()
        events = []
        module.admission = SimpleNamespace(
            reserve=lambda *_args, **_kwargs: "fixture-reservation",
            mark_sent=lambda token: events.append(("sent", token)),
            add_cooldown=lambda token, seconds: events.append(("cooldown", token, seconds)),
            reconcile=lambda token, **kwargs: events.append(("reconcile", token, kwargs)),
        )
        client = TestClient(module.app)
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "wrapper/deepseek",
                "messages": [{"role": "user", "content": "hello"}],
            },
        )

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers.get("retry-after"), "90")
        self.assertEqual(response.json()["error"]["code"], "upstream_rate_limited")
        self.assertNotIn("provider response body", response.text)
        self.assertIn(("cooldown", "fixture-reservation", 90), events)
        self.assertIn(("reconcile", "fixture-reservation", {"actual": None, "ambiguous": True}), events)

    def test_http_json_uses_ascii_safe_retry_after_fallback(self):
        from urllib.error import HTTPError

        module = load_app()
        error = HTTPError("https://fixture.invalid", 429, "rate limit", {"Retry-After": "²"}, None)

        class Opener:
            def open(self, *_args, **_kwargs):
                raise error

        with patch.object(module, "build_opener", return_value=Opener()):
            with self.assertRaises(module.HubError) as caught:
                module.http_json("https://fixture.invalid", {}, headers={}, timeout=1)

        self.assertEqual(caught.exception.status_code, 429)
        self.assertEqual(caught.exception.headers, {"Retry-After": "60"})

    def test_unicode_retry_after_records_safe_cooldown(self):
        from types import SimpleNamespace

        module = load_app()

        class RateLimitError(Exception):
            status_code = 429
            response = SimpleNamespace(headers={"Retry-After": "²"})

        class Backend:
            def send_message(self, *_args):
                raise RateLimitError("fixture")

        class Dispatcher:
            def get_backend(self, _provider):
                return Backend()

        module.runtime._get_dispatcher = lambda: Dispatcher()
        events = []
        module.admission = SimpleNamespace(
            reserve=lambda *_args, **_kwargs: "fixture-reservation",
            mark_sent=lambda token: events.append(("sent", token)),
            add_cooldown=lambda token, seconds: events.append(("cooldown", token, seconds)),
            reconcile=lambda token, **kwargs: events.append(("reconcile", token, kwargs)),
        )
        response = TestClient(module.app).post("/v1/chat/completions", json={
            "model": "wrapper/deepseek", "messages": [{"role": "user", "content": "hello"}]
        })

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers.get("retry-after"), "60")
        self.assertIn(("cooldown", "fixture-reservation", 60), events)
        self.assertIn(("reconcile", "fixture-reservation", {"actual": None, "ambiguous": True}), events)

    def test_mark_sent_admission_denial_releases_reservation_and_skips_dispatch(self):
        from types import SimpleNamespace

        module = load_app()
        events = []

        def deny_send(token):
            events.append(("mark_sent", token))
            raise module.AdmissionDenied("quota_reset_refresh_required")

        module.admission = SimpleNamespace(
            reserve=lambda *_args, **_kwargs: "fixture-reservation",
            mark_sent=deny_send,
            add_cooldown=lambda *_args: self.fail("cooldown recorded for a pre-send denial"),
            reconcile=lambda token, **kwargs: events.append(("reconcile", token, kwargs)),
        )
        module.runtime.complete_wrapper = lambda *_args: self.fail("dispatched after send admission denial")
        response = TestClient(module.app).post("/v1/chat/completions", json={
            "model": "wrapper/deepseek", "messages": [{"role": "user", "content": "hello"}]
        })

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["error"]["code"], "quota_denied")
        self.assertEqual(events, [
            ("mark_sent", "fixture-reservation"),
            ("reconcile", "fixture-reservation", {"actual": 0, "ambiguous": False}),
        ])

    def test_completed_response_survives_quota_reconciliation_failure(self):
        from types import SimpleNamespace

        module = load_app()
        events = []

        def failed_reconcile(token, **kwargs):
            events.append(("reconcile", token, kwargs))
            raise OSError("fixture accounting failure")

        module.admission = SimpleNamespace(
            reserve=lambda *_args, **_kwargs: "fixture-reservation",
            mark_sent=lambda token: events.append(("sent", token)),
            add_cooldown=lambda *_args: None,
            reconcile=failed_reconcile,
        )
        module.runtime.complete_wrapper = lambda *_args: "completed fixture"
        response = TestClient(module.app).post("/v1/chat/completions", json={
            "model": "wrapper/deepseek", "messages": [{"role": "user", "content": "hello"}]
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["choices"][0]["message"]["content"], "completed fixture")
        self.assertEqual(len(events), 3)
        self.assertEqual(events[1][2], {"actual": 1, "actual_tokens": None})
        self.assertEqual(events[2][2], {"actual": None, "ambiguous": True})

    def test_missing_upstream_credential_fails_before_quota_reservation(self):
        from types import SimpleNamespace

        module = load_app()
        module.admission = SimpleNamespace(
            reserve=lambda *_args, **_kwargs: self.fail("reserved quota without provider credentials")
        )
        original = os.environ.pop("OPENROUTER_API_KEY", None)
        try:
            response = TestClient(module.app).post("/v1/chat/completions", json={
                "model": "openrouter/fixture", "messages": [{"role": "user", "content": "hello"}]
            })
        finally:
            if original is not None:
                os.environ["OPENROUTER_API_KEY"] = original

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "provider_unconfigured")

    def test_stream_request_emits_terminal_done_event(self):
        module = load_app()
        module.runtime.complete_wrapper = lambda provider, request: "streamed"
        client = self.client(module)

        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "wrapper/mistral",
                "messages": [{"role": "user", "content": "hello"}],
                "stream": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("data: [DONE]", response.text)

    def test_session_id_path_traversal_is_rejected(self):
        module = load_app()
        client = self.client(module)

        for invalid_sid in ["../etc/passwd", "..\\boot.ini", "/absolute/path", "subdir/file"]:
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "wrapper/deepseek",
                    "messages": [{"role": "user", "content": "hello"}],
                    "session_id": invalid_sid,
                },
            )
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["error"]["code"], "invalid_session_id")

    def test_optional_bearer_auth_is_enforced(self):
        module = load_app()
        client = self.client(module)
        original = os.environ.get("LLM_API_HUB_KEY")
        os.environ["LLM_API_HUB_KEY"] = "test-key"
        try:
            self.assertEqual(client.get("/v1/models").status_code, 401)
            self.assertEqual(
                client.get(
                    "/v1/models", headers={"Authorization": "Bearer test-key"}
                ).status_code,
                200,
            )
        finally:
            if original is None:
                os.environ.pop("LLM_API_HUB_KEY", None)
            else:
                os.environ["LLM_API_HUB_KEY"] = original

    def test_telemetry_failure_does_not_change_success_or_quota_reconciliation(self):
        from types import SimpleNamespace

        module = load_app()
        events = []
        module.admission = SimpleNamespace(
            reserve=lambda *args, **kwargs: "fixture-reservation",
            mark_sent=lambda token: events.append(("sent", token)),
            reconcile=lambda token, **kwargs: events.append(("reconciled", token)),
        )
        module.runtime.complete_wrapper = lambda provider, request: "ok"
        client = TestClient(module.app)
        with patch.object(telemetry.TermuxTelemetryLogger, "notify", side_effect=OSError("log sink unavailable")):
            response = client.post("/v1/chat/completions", json={
                "model": "wrapper/deepseek", "messages": [{"role": "user", "content": "hello"}]
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual([event[0] for event in events], ["sent", "reconciled"])

    def test_padded_model_is_normalized_for_admission_and_dispatch(self):
        from types import SimpleNamespace

        module = load_app()
        seen = {}
        module.admission = SimpleNamespace(
            reserve=lambda provider, model, **kwargs: seen.update(reserved=(provider, model)) or "fixture-reservation",
            mark_sent=lambda _token: None,
            reconcile=lambda *_args, **_kwargs: None,
        )
        module.runtime.preflight_upstream = lambda _provider: None
        module.runtime.complete_upstream = lambda provider, request: (
            seen.update(dispatched=(provider, request.model)) or {"id": "fixture", "choices": []}
        )
        original = os.environ.get("OPENROUTER_API_KEY")
        os.environ["OPENROUTER_API_KEY"] = "fixture-key"
        try:
            response = TestClient(module.app).post("/v1/chat/completions", json={
                "model": "  openrouter/fixture  ", "messages": [{"role": "user", "content": "hello"}]
            })
        finally:
            if original is None:
                os.environ.pop("OPENROUTER_API_KEY", None)
            else:
                os.environ["OPENROUTER_API_KEY"] = original
        self.assertEqual(response.status_code, 200)
        self.assertEqual(seen["reserved"], ("openrouter", "openrouter/fixture"))
        self.assertEqual(seen["dispatched"], ("openrouter", "openrouter/fixture"))

    def test_unbounded_multimodal_upstream_content_is_rejected_before_reservation(self):
        from types import SimpleNamespace

        module = load_app()
        module.admission = SimpleNamespace(reserve=lambda *_args, **_kwargs: self.fail("reserved image input"))
        module.runtime.preflight_upstream = lambda _provider: None
        module.runtime.complete_upstream = lambda *_args: self.fail("dispatched image input")
        original = os.environ.get("OPENROUTER_API_KEY")
        os.environ["OPENROUTER_API_KEY"] = "fixture-key"
        try:
            response = TestClient(module.app).post("/v1/chat/completions", json={
                "model": "openrouter/fixture", "messages": [{"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": "https://example.test/image.png"}}
                ]}]
            })
        finally:
            if original is None:
                os.environ.pop("OPENROUTER_API_KEY", None)
            else:
                os.environ["OPENROUTER_API_KEY"] = original
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_messages")

    def test_usage_total_must_agree_with_exact_component_counts(self):
        module = load_app()
        self.assertEqual(module.reported_actual_tokens({"usage": {"total_tokens": 5}}), 5)
        self.assertEqual(module.reported_actual_tokens({"usage": {"input_tokens": 2, "output_tokens": 3}}), 5)
        self.assertIsNone(module.reported_actual_tokens({"usage": {
            "total_tokens": 1, "input_tokens": 2, "output_tokens": 3
        }}))
        self.assertIsNone(module.reported_actual_tokens({"usage": {
            "total_tokens": 5, "input_tokens": True, "output_tokens": 4
        }}))


if __name__ == "__main__":
    unittest.main()
