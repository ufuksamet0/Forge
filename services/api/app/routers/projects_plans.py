"""Projects, plans (DAG + approval)."""
from fastapi import APIRouter, Request, Depends
from sqlalchemy.orm import Session
from .. import models
from ..deps import db, cid, problem, ok, need, audit
from ..engine import dag, gitops

r = APIRouter()

@r.post("/projects")
def create_project(body: dict, req: Request, s: Session = Depends(db)):
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth" and s.query(models.ApiKey).count():
        return problem(cid(req), 401, "Unauthorized", "valid X-API-Key required")
    name = (body.get("name") or "").strip()
    if not name:
        return problem(cid(req), 400, "Bad Request", "name required")
    p = models.Project(name=name)
    s.add(p); audit(s, "api", "project.create", p.id); s.commit()
    return ok({"id": p.id, "name": name}, cid(req), 201)

@r.post("/projects/{pid}/import")
def import_repo(pid: str, body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    k, err = need(s, req, "projects")
    if err and err[0] in ("unauth",):
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    p = s.query(models.Project).filter_by(id=pid).first()
    if not p:
        return problem(c, 404, "Not Found", "project not found")
    path = (body.get("path") or "").strip()
    if not path:
        return problem(c, 400, "Bad Request", "path required")
    import os
    if not os.path.isdir(path):
        return problem(c, 422, "Unprocessable", "path must be an authorized local directory")
    try:
        base = gitops.baseline_commit(path)
    except RuntimeError as e:
        return problem(c, 422, "Unprocessable", str(e))
    repo = models.Repository(project_id=pid, url=path, baseline_commit=base)
    s.add(repo)
    for t in body.get("requirements", []) or []:
        if isinstance(t, str) and t.strip():
            s.add(models.Requirement(project_id=pid, title=t.strip()[:500]))
    audit(s, getattr(k, "name", "bootstrap"), "repo.import", repo.id)
    s.commit()
    return ok({"id": repo.id, "baseline_commit": base}, c, 201)

@r.post("/plans")
def create_plan(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    k, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    pid = body.get("project_id", "")
    if not s.query(models.Project).filter_by(id=pid).first():
        return problem(c, 404, "Not Found", "project not found")
    tasks = body.get("tasks", [])
    if not tasks or len(tasks) > 50:
        return problem(c, 400, "Bad Request", "tasks 1..50 required")
    names = [t.get("name", f"t{i}") for i, t in enumerate(tasks)]
    deps = [(d[0], d[1]) for d in (body.get("deps", []) or [])]
    try:
        dag.order(names, deps)
    except ValueError as e:
        return problem(c, 422, "Unprocessable", str(e))
    plan = models.Plan(project_id=pid, est_cost=dag.estimate(tasks))
    s.add(plan); s.flush()
    for t in tasks:
        s.add(models.Task(plan_id=plan.id, name=str(t.get("name", ""))[:200],
                          kind=str(t.get("kind", "echo")) if t.get("kind") in ("echo", "write", "run") else "echo",
                          payload=t.get("payload", {}) if isinstance(t.get("payload"), dict) else {}))
    s.flush()
    id_by_name = {t.name: t.id for t in s.query(models.Task).filter_by(plan_id=plan.id).all()}
    for b, a in deps:
        s.add(models.TaskDep(plan_id=plan.id, before_id=id_by_name[b], after_id=id_by_name[a]))
    audit(s, getattr(k, "name", "bootstrap"), "plan.create", plan.id)
    s.commit()
    return ok({"id": plan.id, "status": "draft", "est_cost_cents": plan.est_cost,
               "tasks": [{"id": t.id, "name": t.name} for t in s.query(models.Task).filter_by(plan_id=plan.id).all()]}, c, 201)

@r.post("/plans/assist")
def assist_plan(body: dict, req: Request, s: Session = Depends(db)):
    """Ollama-backed task suggestion. 501 when no daemon (unverified, never faked)."""
    c = cid(req)
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    from ..engine import ollama as _ol
    if not _ol.available():
        return problem(c, 501, "Not Implemented", "no Ollama daemon at OLLAMA_URL (default 127.0.0.1:11434); assist unverified")
    goal = str(body.get("goal", ""))[:500]
    model = str(body.get("model", "llama3"))[:100]
    try:
        raw = _ol.chat(model, "Propose 1-5 coding tasks as JSON list [{name,kind,payload}] for: " + goal)
    except Exception as e:
        return problem(c, 503, "Unavailable", f"ollama error: {str(e)[:200]}")
    import json as _j
    try:
        start, end = raw.index("["), raw.rindex("]") + 1
        tasks = _j.loads(raw[start:end])
    except Exception:
        return problem(c, 502, "Bad Gateway", "ollama returned non-JSON")
    return ok({"suggestions": tasks, "model": model}, c)

@r.post("/plans/{pid}/approve")
def approve_plan(pid: str, body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    k, err = need(s, req, "manage")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    if err:
        return problem(c, 403, "Forbidden", "manage scope required")
    p = s.query(models.Plan).filter_by(id=pid).first()
    if not p:
        return problem(c, 404, "Not Found", "plan not found")
    if p.status != "draft":
        return problem(c, 409, "Conflict", f"plan is {p.status}")
    yes = bool(body.get("approve", True))
    p.status = "approved" if yes else "rejected"
    s.add(models.Approval(target_type="plan", target_id=pid, actor=getattr(k, "name", "bootstrap") if k else "bootstrap"))
    audit(s, getattr(k, "name", "bootstrap") if k else "bootstrap", f"plan.{p.status}", pid)
    s.commit()
    return ok({"id": pid, "status": p.status}, c)
