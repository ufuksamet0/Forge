"""Assist endpoint: validation + stub-safe unavailable (no live key needed)."""
import os
from fastapi.testclient import TestClient

os.environ["SQLITE_PATH"] = "/tmp/forge-test-assist.db"
os.environ["WORK_ROOT"] = "/tmp/forge-work-assist"
os.environ["RATE_LIMIT_RPM"] = "0"
os.environ["FORGE_SANDBOX"] = "trusted-local"
os.environ.pop("AI_MODE", None)

from app.main import app
from app.db import init_db


def test_assist_validation_and_stub_unavailable(monkeypatch):
    import app.engine.ollama as _ol
    monkeypatch.setattr(_ol, "available", lambda: False)
    monkeypatch.delenv("AI_MODE", raising=False)
    # fresh db for this test module run
    try:
        os.remove("/tmp/forge-test-assist.db")
    except FileNotFoundError:
        pass
    init_db()
    c = TestClient(app)
    key = c.post("/keys", json={"name": "o"}).json()["api_key"]
    H = {"X-API-Key": key}
    r = c.post("/plans/assist", json={"goal": "  "}, headers=H)
    assert r.status_code == 422, r.text
    r = c.post("/plans/assist", json={"goal": "add a health endpoint"}, headers=H)
    # No provider + no ollama daemon -> honest 503, never faked
    assert r.status_code == 503, r.text
    assert r.headers.get("X-Request-ID"), "problem envelope must carry correlation id"
