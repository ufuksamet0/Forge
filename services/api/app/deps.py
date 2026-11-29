import uuid
from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from .db import Session as SessMaker
from . import models

def cid(req: Request) -> str:
    v = req.headers.get("X-Request-ID")
    return v if v else uuid.uuid4().hex[:12]

def problem(c: str, code: int, title: str, detail: str = ""):
    return JSONResponse({"type": f"https://forge.local/problems/{title.lower().replace(' ','-')}",
                         "title": title, "status": code, "detail": detail, "instance": c},
                        status_code=code, headers={"X-Request-ID": c})

def ok(data, c: str, code: int = 200):
    if isinstance(data, dict):
        return JSONResponse(data, status_code=code, headers={"X-Request-ID": c})
    return JSONResponse({"data": data}, status_code=code, headers={"X-Request-ID": c})

def db() -> Session:
    s = SessMaker()
    try:
        yield s
    finally:
        s.close()

def audit(s: Session, actor: str, action: str, target: str = ""):
    s.add(models.AuditEvent(actor=actor, action=action, target=target))

def caller(s: Session, req: Request):
    raw = req.headers.get("X-API-Key", "") or req.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not raw:
        return None
    import hashlib
    h = hashlib.sha256(raw.encode()).hexdigest()
    k = s.query(models.ApiKey).filter_by(hash=h, revoked=False).first()
    return k

def need(s: Session, req: Request, *scopes: str):
    """Bootstrap: first key creation allowed. Returns (key|None, error-response|None)."""
    n = s.query(models.ApiKey).count()
    if n == 0:
        return None, None
    k = caller(s, req)
    if not k:
        return None, ("unauth", None)
    have = set((k.scopes or []))
    if scopes and not any(x in have for x in scopes):
        return k, ("forbidden", k)
    return k, None
