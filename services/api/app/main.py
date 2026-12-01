import os, time, uuid
from collections import defaultdict
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from .db import init_db
from .config import Cfg
from .routers import projects_plans, runs_sandbox, git_context_quality, replay_auth

app = FastAPI(title="Forge", version="0.4.0")

_buckets: dict[str, list] = defaultdict(lambda: [0.0, 40.0])  # id -> [last_min, tokens]
_BURST = 40

def _allow(ident: str) -> tuple[bool, int]:
    rpm = Cfg.RATE_LIMIT_RPM
    if rpm <= 0:
        return True, 0
    now = time.time() / 60.0
    last, tokens = _buckets[ident]
    tokens = min(_BURST, tokens + (now - last) * rpm)
    if tokens >= 1:
        _buckets[ident] = [now, tokens - 1]
        return True, 0
    secs = max(1, int((1 - tokens) / (rpm / 60.0)))
    _buckets[ident] = [now, tokens]
    return False, secs

def _ident(req: Request) -> str:
    k = req.headers.get("X-API-Key", "")
    if k and len(k) >= 8:
        return "key:" + k[:8]
    ah = req.headers.get("Authorization", "")
    if len(ah) > 20:
        return "tok:" + ah[-8:]
    return "ip:" + (req.headers.get("X-Forwarded-For", "") or (req.client.host if req.client else "?"))

@app.middleware("http")
async def mw(req: Request, call_next):
    c = req.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
    t = time.time()
    if req.method in ("POST", "PUT", "PATCH"):
        cl = req.headers.get("content-length")
        if cl and cl.isdigit() and int(cl) > 5 * 1024 * 1024:
            return JSONResponse({"type": "https://forge.local/problems/too-large", "title": "Too Large",
                                 "status": 413, "detail": "body max 5MB", "instance": c},
                                status_code=413, headers={"X-Request-ID": c})
    ok, retry = _allow(_ident(req))
    if not ok:
        return JSONResponse({"type": "https://forge.local/problems/rate-limited", "title": "Rate Limited",
                             "status": 429, "detail": "per-identity rate limit", "instance": c},
                            status_code=429, headers={"X-Request-ID": c, "Retry-After": str(retry)})
    if req.url.path not in ("/healthz", "/readyz", "/openapi.json", "/docs") and req.method != "OPTIONS":
        from .db import Session as SessionFactory
        from .deps import need
        with SessionFactory() as session:
            first_key = req.url.path == "/keys" and req.method == "POST" and session.query(__import__("app.models", fromlist=["ApiKey"]).ApiKey).count() == 0
            if not first_key:
                scopes = () if req.method in ("GET", "HEAD") else (("manage",) if req.url.path.startswith("/keys") else ("projects",))
                key, error = need(session, req, *scopes)
                if key is None or error:
                    status = 401 if key is None else 403
                    return __import__("app.deps", fromlist=["problem"]).problem(c, status, "Unauthorized" if status == 401 else "Forbidden", "Valid access with the required permission is needed")
    try:
        resp = await call_next(req)
    except Exception:
        return JSONResponse({"type": "https://forge.local/problems/internal", "title": "Internal",
                             "status": 500, "instance": c}, status_code=500, headers={"X-Request-ID": c})
    resp.headers["X-Request-ID"] = c
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    resp.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    return resp

@app.on_event("startup")
def startup():
    os.makedirs(Cfg.WORK_ROOT, exist_ok=True)
    init_db()
    from .db import Session
    from . import models
    with Session() as session:
        for run in session.query(models.Run).filter(models.Run.status.in_(("queued", "running"))).all():
            run.status, run.failure = "paused", "Service restarted; review the partial worktree before resuming"
        session.commit()

for mod in (projects_plans, runs_sandbox, git_context_quality, replay_auth):
    app.include_router(mod.r)
