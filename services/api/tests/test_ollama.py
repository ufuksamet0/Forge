import json
from app.engine import ollama

class Handler:
    def __init__(self, mode="ok"):
        self.mode = mode
    def handle_get(self, h):
        import json as j
        body = j.dumps({"models": [{"name": "stub-llm"}]}).encode()
        _send(h, body)
    def handle_post(self, h):
        import json as j
        n = int(h.headers.get("Content-Length", 0))
        h.rfile.read(n)
        if self.mode == "ok":
            body = j.dumps({"message": {"content": '[{"name":"t1","kind":"echo","payload":{"text":"hi"}}]'}}).encode()
        else:
            body = j.dumps({"error": "bad"}).encode()
        _send(h, body, code=200 if self.mode == "ok" else 500)


def _send(h, body, code=200):
    h.send_response(code)
    h.send_header("Content-Type", "application/json")
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    h.wfile.write(body)

def _with_base(url, fn, *a, **k):
    import os
    old = os.environ.get("OLLAMA_URL")
    os.environ["OLLAMA_URL"] = url
    try:
        return fn(*a, **k)
    finally:
        if old is None:
            os.environ.pop("OLLAMA_URL", None)
        else:
            os.environ["OLLAMA_URL"] = old

def test_tags_stub():
    with ollama.stub_server(Handler()) as url:
        assert _with_base(url, ollama.tags) == ["stub-llm"]

def test_chat_stub():
    with ollama.stub_server(Handler()) as url:
        out = _with_base(url, ollama.chat, "stub-llm", "hi")
        assert "t1" in out

def test_absent_daemon_unavailable():
    import os
    old = os.environ.get("OLLAMA_URL")
    os.environ["OLLAMA_URL"] = "http://127.0.0.1:9"
    try:
        assert ollama.available(timeout=1) is False
    finally:
        if old is None:
            os.environ.pop("OLLAMA_URL", None)
        else:
            os.environ["OLLAMA_URL"] = old
