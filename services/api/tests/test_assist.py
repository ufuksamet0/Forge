"""Assist endpoint: validation + stub-safe unavailable (no live key needed).

Fully isolated engine (own sqlite file in tmp_path) via monkeypatched
app.db.Session / app.db.engine / app.deps.SessMaker — the middleware and
routers resolve these globals per-request, so the shared suite DB is
untouched in both directions.
"""
import os

os.environ["SQLITE_PATH"] = "/tmp/forge-test.db"
os.environ["WORK_ROOT"] = "/tmp/forge-work-test"
os.environ["RATE_LIMIT_RPM"] = "0"
os.environ["FORGE_SANDBOX"] = "trusted-local"
os.environ.pop("AI_MODE", None)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture()
def client(tmp_path, monkeypatch):
    import app.db as _db
    import app.deps as _deps
    from app import models
    from app.main import app

    url = f"sqlite:///{tmp_path}/assist.db"
    eng = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})
    models.Base.metadata.create_all(eng)
    maker = sessionmaker(bind=eng)
    monkeypatch.setattr(_db, "Session", maker, raising=True)
    monkeypatch.setattr(_db, "engine", eng, raising=True)
    monkeypatch.setattr(_deps, "SessMaker", maker, raising=True)
    c = TestClient(app)
    key = c.post("/keys", json={"name": "assist-o"}).json()["api_key"]
    yield c, key


def test_assist_rejects_empty_goal(client, monkeypatch):
    import app.engine.ollama as _ol
    monkeypatch.setattr(_ol, "available", lambda: False)
    c, key = client
    r = c.post("/plans/assist", json={"goal": "  "}, headers={"X-API-Key": key})
    assert r.status_code == 422, r.text


def test_assist_unavailable_without_provider(client, monkeypatch):
    import app.engine.ollama as _ol
    monkeypatch.setattr(_ol, "available", lambda: False)
    monkeypatch.delenv("AI_MODE", raising=False)
    c, key = client
    r = c.post("/plans/assist", json={"goal": "add a health endpoint"},
               headers={"X-API-Key": key})
    # No provider + no ollama daemon -> honest 503, never faked
    assert r.status_code == 503, r.text
    assert r.headers.get("X-Request-ID"), "problem envelope must carry correlation id"
