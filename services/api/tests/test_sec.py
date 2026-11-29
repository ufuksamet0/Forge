"""Phase 5: rate limit, security headers, body cap."""
import os
import pytest
from fastapi.testclient import TestClient

os.environ["SQLITE_PATH"] = "/tmp/forge-sec.db"
os.environ["WORK_ROOT"] = "/tmp/forge-work-sec"
os.environ["RATE_LIMIT_RPM"] = "0"

from app.main import app
from app.db import init_db

@pytest.fixture(scope="session", autouse=True)
def _clean():
    for f in ("/tmp/forge-sec.db",):
        try: os.remove(f)
        except OSError: pass
    init_db()
    yield

def _client():
    return TestClient(app, raise_server_exceptions=False)

def test_security_headers():
    c = _client()
    r = c.get("/healthz")
    for h in ("X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy",
              "Content-Security-Policy", "Permissions-Policy", "X-Request-ID"):
        assert r.headers.get(h), h

def test_body_cap_413():
    import app.main as M
    old = M.Cfg.RATE_LIMIT_RPM
    M.Cfg.RATE_LIMIT_RPM = 0
    try:
        c = _client()
        r = c.post("/projects", content=b"x" * (6 * 1024 * 1024),
                   headers={"Content-Type": "application/json"})
        assert r.status_code == 413, r.status_code
    finally:
        M.Cfg.RATE_LIMIT_RPM = old

def test_rate_limit_429():
    import app.main as M
    old = M.Cfg.RATE_LIMIT_RPM
    M.Cfg.RATE_LIMIT_RPM = 2
    M._buckets.clear()
    try:
        c = _client()
        codes = [c.get("/healthz", headers={"X-Forwarded-For": "9.9.9.9"}).status_code for _ in range(45)]
        assert 200 in codes
        assert 429 in codes, codes[:8]
        r = c.get("/healthz", headers={"X-Forwarded-For": "9.9.9.9"})
        assert r.headers.get("Retry-After")
    finally:
        M.Cfg.RATE_LIMIT_RPM = old
        M._buckets.clear()
