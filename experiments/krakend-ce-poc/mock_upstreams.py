#!/usr/bin/env python3
"""Deterministic HTTP upstreams for the KrakenD CI integration smoke test."""
from __future__ import annotations
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import uuid

LLM_RESPONSE = json.dumps({
    "id": "ci-chat-completion", "object": "chat.completion",
    "model": "router-owned-model-alias",
    "choices": [{"index": 0, "message": {"role": "assistant", "content": "POC_OK"}, "finish_reason": "stop"}],
}, separators=(",", ":")).encode()
MCP_RESPONSE = json.dumps({
    "jsonrpc": "2.0", "id": "poc-1", "result": {"tools": []},
}, separators=(",", ":")).encode()

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return
        self._send(200, b"ok", "text/plain")
    def do_POST(self):
        expected_paths = {9001: "/", 8000: "/v1/chat/completions", 3000: "/mcp"}
        expected_path = expected_paths.get(self.server.server_port)
        if self.path != expected_path:
            self.send_error(404, f"unexpected path: {self.path}")
            return
        transfer_encoding = self.headers.get("Transfer-Encoding", "").lower()
        if "chunked" in transfer_encoding:
            chunks = []
            while True:
                size_line = self.rfile.readline()
                if not size_line:
                    self.send_error(400, "incomplete chunked request")
                    return
                try:
                    chunk_size = int(size_line.split(b";", 1)[0].strip(), 16)
                except ValueError:
                    self.send_error(400, "invalid chunk size")
                    return
                if chunk_size == 0:
                    while self.rfile.readline() not in (b"\r\n", b"\n", b""):
                        pass
                    break
                chunks.append(self.rfile.read(chunk_size))
                self.rfile.read(2)
            request_body = b"".join(chunks)
        else:
            length = int(self.headers.get("Content-Length", "0"))
            request_body = self.rfile.read(length)
        if self.server.server_port == 9001:
            body, content_type = request_body or b"{}", "application/json"
        elif self.server.server_port == 8000:
            body, content_type = LLM_RESPONSE, "application/json"
        elif self.server.server_port == 3000:
            body, content_type = MCP_RESPONSE, "application/json"
        else:
            self.send_error(404)
            return
        self._send(200, body, content_type)
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        raw_request_id = self.headers.get("X-Request-ID", "")
        try:
            request_id = str(uuid.UUID(raw_request_id))
        except (ValueError, AttributeError):
            request_id = ""
        if request_id and request_id == raw_request_id.lower():
            self.send_header("X-Request-ID", request_id)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, _format, *_args):
        return

def main():
    servers = [ThreadingHTTPServer(("0.0.0.0", port), Handler) for port in (9001, 8000, 3000)]
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    print("mock upstreams ready on :9001, :8000, :3000", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()

if __name__ == "__main__":
    main()
