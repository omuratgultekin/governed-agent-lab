"""Dependency-free HTTP entry point. API keys bind callers to roles."""
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import Agent, ROLE_ACCESS


def configured_keys() -> dict[str, str]:
    raw = json.loads(os.environ.get("LAB_KEYS_JSON", "{}"))
    if not isinstance(raw, dict) or not raw or any(not isinstance(k, str) or len(k) < 12 or v not in ROLE_ACCESS for k, v in raw.items()):
        raise ValueError("LAB_KEYS_JSON must map API keys of at least 12 characters to roles")
    return raw


def role_for_key(provided: str, keys: dict[str, str]) -> str | None:
    for key, role in keys.items():
        if hmac.compare_digest(provided, key):
            return role
    return None


class Handler(BaseHTTPRequestHandler):
    agent: Agent
    keys: dict[str, str]

    def _send(self, status: int, payload: dict):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            self._send(200, {"status": "up", "hardrag_configured": bool(os.environ.get("HARDRAG_URL")), "model_configured": bool(os.environ.get("MODEL_URL"))})
        else:
            self._send(404, {"reason": "not_found"})

    def do_POST(self):
        if self.path != "/ask":
            return self._send(404, {"reason": "not_found"})
        role = role_for_key(self.headers.get("X-API-Key", ""), self.keys)
        if role is None:
            return self._send(401, {"reason": "unauthorized"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                return self._send(413, {"reason": "invalid_body_size"})
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("body must be object")
        except (ValueError, json.JSONDecodeError):
            return self._send(400, {"reason": "invalid_json"})
        outcome = self.agent.ask(payload.get("question"), role)
        self._send(outcome.status, outcome.body)


def main():
    keys = configured_keys()
    if os.environ.get("MODEL_URL") and not os.environ.get("HARDRAG_URL"):
        raise ValueError("MODEL_URL requires HARDRAG_URL so real model output is validated")
    Handler.keys = keys
    Handler.agent = Agent(os.environ.get("AUDIT_PATH", "audit.jsonl"))
    host = os.environ.get("LAB_HOST", "127.0.0.1")
    port = int(os.environ.get("LAB_PORT", "8080"))
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
