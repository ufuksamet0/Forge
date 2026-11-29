"""Ollama local adapter (http://127.0.0.1:11434). No daemon here → unverified;
stub-verified via httptest-style server in tests. Never faked as live."""
from __future__ import annotations
import contextlib, json, os, urllib.request

def base_url() -> str:
    return os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

def available(timeout: int = 3) -> bool:
    try:
        req = urllib.request.Request(base_url() + "/api/tags")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False

def tags(timeout: int = 5) -> list[str]:
    req = urllib.request.Request(base_url() + "/api/tags")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    return [m.get("name", "") for m in data.get("models", [])]

def chat(model: str, prompt: str, timeout: int = 60) -> str:
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False}).encode()
    req = urllib.request.Request(base_url() + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    return data.get("message", {}).get("content", "")

@contextlib.contextmanager
def stub_server(handler):
    """Minimal stub for tests (no external deps)."""
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            handler.handle_get(self)
        def do_POST(self):
            handler.handle_post(self)
        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        yield f"http://127.0.0.1:{srv.server_port}"
    finally:
        srv.shutdown()
