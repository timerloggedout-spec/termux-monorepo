"""Minimal OpenAI-compatible client for hub / multi-ai-cli local server.

NexusCLI and agents should import this instead of embedding provider SDKs.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional


DEFAULT_BASE = os.environ.get("LLM_API_HUB_BASE", "http://127.0.0.1:8787/v1")
_IDENTIFIER_KEYS = {"run_id", "job_id", "request_id", "attempt_id", "parent_id", "adapter", "source_revision"}


def chat_completions(
    messages: List[Dict[str, str]],
    model: str = "wrapper/deepseek",
    *,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    temperature: float = 0.7,
    stream: bool = False,
    timeout: float = 120.0,
    correlation: Optional[Dict[str, str]] = None,
    max_tokens: Optional[int] = None,
) -> Dict[str, Any]:
    """POST /chat/completions — OpenAI shape."""
    if stream:
        raise NotImplementedError("stream=True: use stream_chat_completions when server supports SSE")

    url = (base_url or DEFAULT_BASE).rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "stream": False,
    }
    if max_tokens is not None:
        if type(max_tokens) is not int or max_tokens < 1:
            raise ValueError("max_tokens must be a positive integer")
        body["max_tokens"] = max_tokens
    data = json.dumps(body).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key or os.environ.get('LLM_API_HUB_KEY', 'local')}",
    }
    if isinstance(correlation, dict):
        allowed = {"run_id", "job_id", "request_id", "attempt_id", "parent_id", "adapter", "source_revision", "model", "provider", "outcome", "event"}
        # Dedicated headers carry bounded scalar identifiers; arbitrary metadata stays out.
        for key in allowed:
            value = correlation.get(key)
            if key in _IDENTIFIER_KEYS and value is not None:
                if (not isinstance(value, str) or not 1 <= len(value) <= 160
                        or any(not (c.isascii() and (c.isalnum() or c in "_.:-")) for c in value)):
                    raise ValueError(f"invalid hub correlation identifier: {key}")
                headers["X-Termux-" + "-".join(part.title() for part in key.split("_"))] = value
            elif isinstance(value, str) and 0 < len(value) <= 160 and value.isascii() and value.isprintable() and not any(c in value for c in "\r\n"):
                headers["X-Termux-" + "-".join(part.title() for part in key.split("_"))] = value
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"hub HTTP {e.code}: {detail}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(
            f"hub unreachable at {url}. Start llm-api-hub server or use multi-ai-cli CLI. ({e})"
        ) from e


def assistant_text(response: Dict[str, Any]) -> str:
    """Extract first choice message content."""
    choices = response.get("choices") or []
    if not choices:
        return ""
    msg = choices[0].get("message") or {}
    return msg.get("content") or ""
