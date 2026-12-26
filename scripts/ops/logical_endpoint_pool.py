"""Logical endpoint registry with separately leased shared transports.

This is a metadata-only reference implementation. It creates no sockets,
processes, network requests, or background workers. Endpoint identity and
transport ownership are deliberately separate so callers can measure and
admit each resource class independently.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
from threading import RLock
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Endpoint:
    endpoint_id: str
    target: str
    origin: str
    quota_class: str
    transport_id: str | None = None


@dataclass(frozen=True)
class Transport:
    transport_id: str
    origin: str
    endpoint_refs: int


class LogicalEndpointPool:
    """Bounded logical endpoint registry; transport leases are lazy/shared."""

    def __init__(self, *, max_endpoints: int, max_transports: int) -> None:
        if not isinstance(max_endpoints, int) or isinstance(max_endpoints, bool) or max_endpoints < 1:
            raise ValueError("max_endpoints must be a positive integer")
        if not isinstance(max_transports, int) or isinstance(max_transports, bool) or max_transports < 1:
            raise ValueError("max_transports must be a positive integer")
        self.max_endpoints = int(max_endpoints)
        self.max_transports = int(max_transports)
        self._endpoints: dict[str, Endpoint] = {}
        self._transports: dict[str, Transport] = {}
        self._origin_to_transport: dict[str, str] = {}
        self._lock = RLock()

    @staticmethod
    def _origin(target: str) -> str:
        if not isinstance(target, str) or not target.strip():
            raise ValueError("target must be a non-empty absolute HTTP(S) URL")
        parsed = urlsplit(target.strip())
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            raise ValueError("target must be an absolute HTTP(S) URL")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("credentials in endpoint URLs are not supported")
        if parsed.query or parsed.fragment:
            raise ValueError("query strings and URL fragments are not valid endpoint targets")
        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("endpoint URL has an invalid port") from exc
        host = parsed.hostname.lower()
        default_port = 443 if parsed.scheme.lower() == "https" else 80
        authority = f"[{host}]" if ":" in host else host
        if port is not None and port != default_port:
            authority = f"{authority}:{port}"
        return f"{parsed.scheme.lower()}://{authority}"

    @staticmethod
    def _required_text(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
        if value != value.strip():
            raise ValueError(f"{field} must not contain surrounding whitespace")
        return value

    def register(self, endpoint_id: str, target: str, quota_class: str = "default") -> Endpoint:
        endpoint_id = self._required_text(endpoint_id, "endpoint_id")
        quota_class = self._required_text(quota_class, "quota_class")
        origin = self._origin(target)
        target = target.strip()
        with self._lock:
            existing = self._endpoints.get(endpoint_id)
            candidate = Endpoint(endpoint_id, target, origin, quota_class)
            if existing is not None:
                same_identity = (
                    existing.target == candidate.target
                    and existing.origin == candidate.origin
                    and existing.quota_class == candidate.quota_class
                )
                if same_identity:
                    return existing
                raise ValueError(f"endpoint_id already registered with different attributes: {endpoint_id}")
            if len(self._endpoints) >= self.max_endpoints:
                raise RuntimeError("logical endpoint capacity exhausted")
            self._endpoints[endpoint_id] = candidate
            return candidate

    def acquire_transport(self, endpoint_id: str) -> Transport:
        """Lazily bind an endpoint to a shared origin-scoped transport lease."""
        with self._lock:
            endpoint = self._endpoints.get(endpoint_id)
            if endpoint is None:
                raise KeyError(f"unknown endpoint: {endpoint_id}")
            if endpoint.transport_id is not None:
                return self._transports[endpoint.transport_id]

            transport_id = self._origin_to_transport.get(endpoint.origin)
            if transport_id is None:
                if len(self._transports) >= self.max_transports:
                    raise RuntimeError("transport capacity exhausted")
                transport_id = sha256(endpoint.origin.encode("utf-8")).hexdigest()[:16]
                self._transports[transport_id] = Transport(transport_id, endpoint.origin, 0)
                self._origin_to_transport[endpoint.origin] = transport_id

            transport = self._transports[transport_id]
            transport = Transport(transport.transport_id, transport.origin, transport.endpoint_refs + 1)
            self._transports[transport_id] = transport
            self._endpoints[endpoint_id] = Endpoint(
                endpoint.endpoint_id, endpoint.target, endpoint.origin,
                endpoint.quota_class, transport_id,
            )
            return transport

    def release_transport(self, endpoint_id: str) -> bool:
        """Release one endpoint's lease; return False when it held no lease."""
        with self._lock:
            endpoint = self._endpoints.get(endpoint_id)
            if endpoint is None:
                raise KeyError(f"unknown endpoint: {endpoint_id}")
            if endpoint.transport_id is None:
                return False
            transport = self._transports[endpoint.transport_id]
            refs = transport.endpoint_refs - 1
            self._endpoints[endpoint_id] = Endpoint(
                endpoint.endpoint_id, endpoint.target, endpoint.origin,
                endpoint.quota_class, None,
            )
            if refs == 0:
                del self._transports[transport.transport_id]
                del self._origin_to_transport[transport.origin]
            else:
                self._transports[transport.transport_id] = Transport(
                    transport.transport_id, transport.origin, refs,
                )
            return True

    def unregister(self, endpoint_id: str) -> bool:
        with self._lock:
            if endpoint_id not in self._endpoints:
                return False
            self.release_transport(endpoint_id)
            del self._endpoints[endpoint_id]
            return True

    def snapshot(self) -> dict:
        """Return counts and sanitized metadata; contains no credentials."""
        with self._lock:
            return {
                "schema": "logical-endpoint-pool/v1",
                "logical_endpoint_count": len(self._endpoints),
                "transport_count": len(self._transports),
                "max_endpoints": self.max_endpoints,
                "max_transports": self.max_transports,
                "endpoints": [
                    {
                        "endpoint_id": self._endpoints[k].endpoint_id,
                        "origin": self._endpoints[k].origin,
                        "quota_class": self._endpoints[k].quota_class,
                        "transport_id": self._endpoints[k].transport_id,
                    }
                    for k in sorted(self._endpoints)
                ],
                "transports": [asdict(self._transports[k]) for k in sorted(self._transports)],
            }
