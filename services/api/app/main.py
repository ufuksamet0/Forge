import os, time, uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from .db import init_db
from .config import Cfg
from .routers import projects_plans, runs_sandbox, git_context_quality, replay_auth

app = FastAPI(title="Forge", version="0.1.0")

@app.middleware("http")
async def mw(req: Request, call_next):
    c = req.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
    t = time.time()
    try:
        resp = await call_next(req)
    except Exception:
        return JSONResponse({"type": "https://forge.local/problems/internal", "title": "Internal",
                             "status": 500, "instance": c}, status_code=500, headers={"X-Request-ID": c})
    resp.headers["X-Request-ID"] = c
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp

@app.on_event("startup")
def startup():
    os.makedirs(Cfg.WORK_ROOT, exist_ok=True)
    init_db()

for mod in (projects_plans, runs_sandbox, git_context_quality, replay_auth):
    app.include_router(mod.r)
