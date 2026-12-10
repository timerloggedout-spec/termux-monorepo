"""Opaque, stable OpenRouter credential-scope identifiers for private evidence."""
from __future__ import annotations

import hashlib
import hmac
import re

FINGERPRINT_PREFIX = "hmac-sha256-v1:"
_DOMAIN = b"termux-monorepo/provider-quota/openrouter-credential-scope/v1"
_FINGERPRINT_RE = re.compile(r"^hmac-sha256-v1:[0-9a-f]{64}$")


def credential_scope_ref(api_key: str) -> str | None:
    """Derive a deterministic pseudonymous scope ref without exposing the key.

    The provider credential is used as the HMAC key; the output is an opaque,
    stable correlation value, never an account or project identity.
    """
    if (not isinstance(api_key, str) or not api_key or len(api_key) > 4096
            or any(ord(char) <= 32 or ord(char) >= 127 for char in api_key)):
        return None
    digest = hmac.new(api_key.encode("ascii"), _DOMAIN, hashlib.sha256).hexdigest()
    return FINGERPRINT_PREFIX + digest


def valid_credential_scope_ref(value: object) -> bool:
    return isinstance(value, str) and _FINGERPRINT_RE.fullmatch(value) is not None
