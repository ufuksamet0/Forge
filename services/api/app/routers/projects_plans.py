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
    from ..engine import agents
    try:
        for task in tasks: agents.validate_tool(task.get("kind", "echo"), task.get("payload", {}))
    except (ValueError, AttributeError) as error:
        return problem(c, 422, "Invalid Tool", str(error))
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
                          kind=str(t.get("kind", "echo")) if t.get("kind") in ("echo", "write", "run", "agent") else "echo",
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
    if err:
        return problem(c, 403, "Forbidden", "projects scope required")
    from .. import ai_client
    from ..engine import agents
    goal = str(body.get("goal", ""))[:2000]
    if not goal.strip():
        return problem(c, 422, "Unprocessable", "goal required")
    try:
        if ai_client.enabled():
            response = ai_client.chat([
                {"role": "system", "content": 'Propose 1-5 coding tasks. Return JSON {"tasks":[{"name":"...","kind":"echo|write|run|agent","payload":{...}}]}. echo requires text, write requires relative path and content, run requires cmd as string array. Prefer kind agent with payload {"goal":"specific coding goal","max_steps":8} for tasks requiring repository inspection, changes and tests. Tasks are suggestions only and require human approval.'},
                {"role": "user", "content": goal}], json_output=True)
            raw = response["content"]
            model = response["model"]
        else:
            from ..engine import ollama as _ol
            if not _ol.available():
                return problem(c, 503, "Unavailable", "Configure a provider or start a local Ollama model")
            model = str(body.get("model", "qwen2.5:0.5b"))[:100]
            raw = _ol.chat(model, 'Return JSON {"tasks":[{name,kind,payload}]} with 1-5 coding tasks for: ' + goal)
        import json
        decoded = json.loads(raw)
        tasks = decoded.get("tasks") if isinstance(decoded, dict) else decoded
        if not isinstance(tasks, list) or not 1 <= len(tasks) <= 5:
            raise ValueError("1..5 tasks required")
        names = set()
        for task in tasks:
            if not isinstance(task.get("name"), str) or not task["name"].strip() or task["name"] in names:
                raise ValueError("unique task names required")
            names.add(task["name"])
            agents.validate_tool(task["kind"], task["payload"])
    except ai_client.AIError as exc:
        return problem(c, 503, "Provider Unavailable", str(exc))
    except (ValueError, TypeError, KeyError, AttributeError):
        return problem(c, 502, "Bad Gateway", "Model returned invalid task suggestions")
    return ok({"suggestions": tasks, "model": model, "requires_approval": True}, c)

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
