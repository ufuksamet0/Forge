"""Replay (events/checkpoints) + keys + health/metrics."""
import time
from fastapi import APIRouter, Request, Depends
from sqlalchemy.orm import Session
from .. import models
from ..deps import db, cid, problem, ok, need, audit
from ..auth import new_key, hash_of, scopes_for

r = APIRouter()
_started = time.time()

@r.get("/runs/{rid}/events")
def run_events(rid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    if not s.query(models.Run).filter_by(id=rid).first():
        return problem(c, 404, "Not Found", "run not found")
    evs = s.query(models.RunEvent).filter_by(run_id=rid).order_by(models.RunEvent.seq).all()
    ck = s.query(models.Checkpoint).filter_by(run_id=rid).order_by(models.Checkpoint.created_at.desc()).first()
    return ok({"events": [{"seq": e.seq, "kind": e.kind, "data": e.data} for e in evs],
               "checkpoint": ck.state if ck else None}, c)

@r.post("/keys")
def create_key(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    if s.query(models.ApiKey).count():
        k, err = need(s, req, "manage")
        if err and err[0] == "unauth":
            return problem(c, 401, "Unauthorized", "valid X-API-Key required")
        if err:
            return problem(c, 403, "Forbidden", "manage scope required")
        role = str(body.get("role", "member"))
        if role not in ("owner", "admin", "member", "viewer"):
            return problem(c, 422, "Unprocessable", "role must be owner|admin|member|viewer")
    else:
        role = "owner"
    name = str(body.get("name", "default")) or "default"
    raw, prefix, h = new_key()
    k = models.ApiKey(name=name, hash=h, prefix=prefix, scopes=scopes_for(role), role=role)
    s.add(k)
    audit(s, "bootstrap" if role == "owner" and s.query(models.ApiKey).count() == 0 else name, "key.create", k.id)
    s.commit()
    return ok({"id": k.id, "prefix": prefix, "role": role, "scopes": scopes_for(role), "api_key": raw}, c, 201)

@r.get("/keys")
def list_keys(req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "manage")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    if err:
        return problem(c, 403, "Forbidden", "manage scope required")
    return ok([{"id": k.id, "name": k.name, "prefix": k.prefix, "role": k.role, "revoked": k.revoked}
               for k in s.query(models.ApiKey).all()], c)

@r.delete("/keys/{kid}")
def revoke_key(kid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "manage")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    if err:
        return problem(c, 403, "Forbidden", "manage scope required")
    k = s.query(models.ApiKey).filter_by(id=kid).first()
    if not k:
        return problem(c, 404, "Not Found", "key not found")
    k.revoked = True
    audit(s, "api", "key.revoke", kid)
    s.commit()
    return ok({"id": kid, "revoked": True}, c)

@r.get("/healthz")
def health():
    return {"status": "ok"}

EXPORT_TABLES = ("projects", "repositories", "requirements", "plans", "tasks",
                 "task_dependencies", "runs", "run_steps", "changesets", "approvals",
                 "code_chunks", "index_jobs", "test_runs", "findings", "api_keys")

@r.get("/admin/export")
def admin_export(req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "manage")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    if err:
        return problem(c, 403, "Forbidden", "manage scope required")
    import datetime
    dump: dict = {}
    for name in EXPORT_TABLES:
        t = models.Base.metadata.tables[name]
        rows = []
        for row in s.execute(t.select()).mappings():
            d = dict(row)
            for k, v in d.items():
                if isinstance(v, datetime.datetime):
                    d[k] = v.isoformat()
            rows.append(d)
        dump[name] = rows
    audit(s, "api", "admin.export", "")
    s.commit()
    return ok({"tables": dump, "count": sum(len(v) for v in dump.values())}, c)

@r.post("/admin/import")
def admin_import(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "manage")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    if err:
        return problem(c, 403, "Forbidden", "manage scope required")
    tables = body.get("tables", {})
    if not isinstance(tables, dict):
        return problem(c, 400, "Bad Request", "tables must be an object")
    import datetime
    restored = 0
    for name in EXPORT_TABLES:
        rows = tables.get(name, [])
        if not isinstance(rows, list) or len(rows) > 5000:
            return problem(c, 422, "Unprocessable", f"table {name}: 0..5000 rows")
        t = models.Base.metadata.tables[name]
        for row in rows:
            if not isinstance(row, dict) or "id" not in row:
                return problem(c, 422, "Unprocessable", f"table {name}: each row needs id")
            if s.execute(t.select().where(t.c.id == row["id"])).first():
                continue
            clean = {}
            for col in t.columns:
                if col.name in row:
                    v = row[col.name]
                    if isinstance(v, str) and "T" in v and col.name.endswith(("at", "created_at")):
                        try:
                            v = datetime.datetime.fromisoformat(v)
                        except ValueError:
                            pass
                    clean[col.name] = v
            s.execute(t.insert().values(**clean))
            restored += 1
    audit(s, "api", "admin.import", "")
    s.commit()
    return ok({"restored": restored}, c, 201)

@r.get("/readyz")
def ready():
    return {"ready": True, "uptime_s": int(time.time() - _started)}

@r.get("/metrics")
def metrics(s: Session = Depends(db)):
    return {"runs": s.query(models.Run).count(),
            "queued": s.query(models.Run).filter_by(status="queued").count(),
            "running": s.query(models.Run).filter_by(status="running").count()}
