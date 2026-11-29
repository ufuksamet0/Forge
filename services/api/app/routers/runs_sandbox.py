"""Runs (background execution, cancellation, idempotent resume) + sandboxes."""
import os, threading, time, subprocess
from fastapi import APIRouter, Request, Depends
from sqlalchemy.orm import Session
from .. import models
from ..deps import db, cid, problem, ok, need, audit
from ..engine import dag, agents, sandbox as sbx, gitops, graph
from ..config import Cfg

r = APIRouter()
_engine: dict = {}
_locks: dict[str, threading.Lock] = {}
def _lock(run_id: str) -> threading.Lock:
    return _locks.setdefault(run_id, threading.Lock())

def _emit(s: Session, run_id: str, kind: str, data: dict):
    n = s.query(models.RunEvent).filter_by(run_id=run_id).count()
    s.add(models.RunEvent(run_id=run_id, seq=n, kind=kind, data=data))

def _run_dir(run_id: str) -> str:
    d = os.path.join(Cfg.WORK_ROOT, run_id)
    os.makedirs(d, exist_ok=True)
    return d

def _execute(run_id: str):
    """Background worker. Own DB session. Cancellable via run.status flag."""
    from ..db import Session as Mk
    s = Mk()
    try:
        run = s.query(models.Run).filter_by(id=run_id).first()
        if not run:
            return
        plan = s.query(models.Plan).filter_by(id=run.plan_id).first()
        tasks = s.query(models.Task).filter_by(plan_id=run.plan_id).all()
        deps = [(d.before_id, d.after_id) for d in s.query(models.TaskDep).filter_by(plan_id=run.plan_id).all()]
        names = [t.name for t in tasks]
        by_name = {t.name: t for t in tasks}
        id_by_name = {t.name: t.id for t in tasks}
        name_by_id = {t.id: t.name for t in tasks}
        try:
            ordered = dag.order(names, [(name_by_id[b], name_by_id[a]) for b, a in deps])
        except ValueError as e:
            run.status, run.failure = "failed", str(e)
            s.commit()
            return
        # git worktree for the run (best effort; plain dir fallback)
        wt = os.path.join(_run_dir(run_id), "wt")
        branch = f"task-{run_id[:8]}"
        have_git = False
        repo = s.query(models.Repository).filter_by(project_id=plan.project_id).order_by(models.Repository.created_at.desc()).first()
        if repo and os.path.isdir(repo.url):
            try:
                gitops.make_worktree(repo.url, wt, branch)
                have_git = True
            except RuntimeError:
                os.makedirs(wt, exist_ok=True)
        else:
            os.makedirs(wt, exist_ok=True)
        run.status = "running"
        _emit(s, run_id, "started", {"plan": plan.id})
        s.commit()
        # skip already-succeeded (resume path)
        done = {st.task_id for st in s.query(models.RunStep).filter_by(run_id=run_id, status="succeeded").all()}
        idx_of = {nm: i for i, nm in enumerate(names)}
        named_deps = [(name_by_id[b], name_by_id[a]) for b, a in deps]
        # Graph engine seam: local DAG runner by default, LangGraph StateGraph
        # when FORGE_GRAPH=langgraph (verified where installed).
        from ..engine import graph as _graph
        _engine["backend"] = _graph.backend_name()

        def do(nm: str) -> str:
            return _do_task(s, run_id, wt, have_git, by_name[nm], idx_of[nm], done)

        graph.run_ordered(names, named_deps, do)
        run = s.query(models.Run).filter_by(id=run_id).first()
        if run.status == "running":
            run.status = "succeeded"
            _emit(s, run_id, "succeeded", {})
            s.commit()
        if run.status != "cancelled":
            _finalize_changeset(s, run_id, wt, have_git, branch)
    finally:
        s.close()


def _do_task(s: Session, run_id: str, wt: str, have_git: bool, t, idx: int, done: set) -> str:
    """Execute one task; no-op when run already terminal (no duplicate side effects)."""
    from ..db import Session as Mk
    run = s.query(models.Run).filter_by(id=run_id).first()
    if run.status in ("failed", "cancelled", "paused"):
        return run.status
    if t.id in done:
        return "succeeded"
    nm = t.name
    s2 = Mk()
    cur = s2.query(models.Run).filter_by(id=run_id).first()
    if cur and cur.status == "cancelled":
        s2.close()
        run.status = "cancelled"
        _emit(s, run_id, "cancelled", {"at": nm})
        s.commit()
        return "cancelled"
    s2.close()
    role = agents.role_for(t.kind, idx)
    step = models.RunStep(run_id=run_id, task_id=t.id, status="running")
    s.add(step); s.flush()
    _emit(s, run_id, "step_started", {"task": nm, "role": role})
    s.add(models.Checkpoint(run_id=run_id, state={"at": nm}))
    s.commit()
    try:
        if t.kind == "echo":
            agents.validate_tool("echo", t.payload)
            out = "echo: " + t.payload.get("text", "")
            s.add(models.ToolCall(run_id=run_id, step_id=step.id, tool="echo", args=t.payload, result=out))
            step.status, step.output = "succeeded", out
        elif t.kind == "write":
            agents.validate_tool("write", t.payload)
            ap = sbx.assert_safe_path(wt, t.payload["path"])
            os.makedirs(os.path.dirname(ap) or wt, exist_ok=True)
            with open(ap, "w") as f:
                f.write(t.payload.get("content", ""))
            s.add(models.ToolCall(run_id=run_id, step_id=step.id, tool="write", args={"path": t.payload["path"]}, result=f"wrote {t.payload['path']}"))
            step.status, step.output = "succeeded", f"wrote {t.payload['path']}"
        else:
            agents.validate_tool("run", t.payload)
            cmd = t.payload["cmd"]
            box = models.Sandbox(run_id=run_id, task_id=t.id, backend="subprocess", workdir=wt)
            s.add(box); s.flush()
            code, out = _cancellable_run(wt, cmd, box.id, run_id)
            s.add(models.ExecEvent(sandbox_id=box.id, data=out[-4000:]))
            s.add(models.ToolCall(run_id=run_id, step_id=step.id, tool="run", args={"cmd": cmd}, result=f"exit={code}"))
            box.status = "done"
            if code == 0:
                step.status, step.output = "succeeded", out[-2000:]
            else:
                step.status, step.output = "failed", out[-2000:]
                run.status, run.failure = "failed", f"task {nm} exit {code}"
                _emit(s, run_id, "step_failed", {"task": nm, "code": code})
                s.add(models.Checkpoint(run_id=run_id, state={"at": nm, "failed": True}))
                s.commit()
                return "failed"
        _emit(s, run_id, "step_done", {"task": nm})
        s.commit()
        return "succeeded"
    except (ValueError, TimeoutError) as e:
        step.status, step.output = "failed", str(e)[:2000]
        run.status, run.failure = "failed", str(e)[:500]
        _emit(s, run_id, "step_failed", {"task": nm, "error": str(e)[:200]})
        s.commit()
        return "failed"


def _cancellable_run(wt: str, cmd: list, box_id: str, run_id: str, timeout: int = 120) -> tuple[int, str]:
    """Popen + poll so cancel kills the subprocess (mandatory scenario)."""
    from ..db import Session as Mk
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, cwd=wt, env=sbx.scrubbed_env())
    out = ""
    start = time.time()
    while True:
        if p.poll() is not None:
            out += p.stdout.read() or ""
            return p.returncode, out[-8000:]
        if time.time() - start > timeout:
            p.kill()
            return 124, (out + "\ntask timeout")[-8000:]
        s = Mk()
        cur = s.query(models.Run).filter_by(id=run_id).first()
        cancelled = bool(cur and cur.status == "cancelled")
        s.close()
        if cancelled:
            p.kill()
            return 130, (out + "\ncancelled")[-8000:]
        time.sleep(0.2)

def _finalize_changeset(s: Session, run_id: str, wt: str, have_git: bool, branch: str):
    diff = ""
    if have_git:
        try:
            diff = gitops.diff_of(wt)
        except Exception:
            diff = ""
    s.add(models.Changeset(run_id=run_id, diff=diff or "(no changes)", status="pending"))
    s.commit()

@r.post("/runs")
def create_run(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    pid = body.get("plan_id", "")
    plan = s.query(models.Plan).filter_by(id=pid).first()
    if not plan:
        return problem(c, 404, "Not Found", "plan not found")
    if plan.status != "approved":
        return problem(c, 409, "Conflict", "plan must be approved before execution")
    key = str(body.get("idempotency_key", ""))[:128]
    if key:
        ex = s.query(models.Run).filter_by(plan_id=pid, idempotency_key=key).first()
        if ex:
            return ok({"id": ex.id, "status": ex.status, "deduplicated": True}, c)
    run = models.Run(plan_id=pid, idempotency_key=key)
    s.add(run)
    s.flush()  # populate run.id before events
    _emit(s, run.id, "queued", {})
    audit(s, "api", "run.create", run.id)
    s.commit()
    th = threading.Thread(target=_execute, args=(run.id,), daemon=True)
    th.start()
    return ok({"id": run.id, "status": "queued"}, c, 202)

@r.get("/runs/{rid}")
def get_run(rid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    run = s.query(models.Run).filter_by(id=rid).first()
    if not run:
        return problem(c, 404, "Not Found", "run not found")
    steps = s.query(models.RunStep).filter_by(run_id=rid).all()
    return ok({"id": run.id, "status": run.status, "failure": run.failure,
               "steps": [{"task": st.task_id, "status": st.status, "output": st.output[:500]} for st in steps]}, c)

@r.post("/runs/{rid}/cancel")
def cancel_run(rid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    run = s.query(models.Run).filter_by(id=rid).first()
    if not run:
        return problem(c, 404, "Not Found", "run not found")
    if run.status not in ("queued", "running"):
        return problem(c, 409, "Conflict", f"run is {run.status}")
    run.status = "cancelled"
    _emit(s, rid, "cancel_requested", {})
    audit(s, "api", "run.cancel", rid)
    s.commit()
    return ok({"id": rid, "status": "cancelled"}, c)

@r.post("/runs/{rid}/resume")
def resume_run(rid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    run = s.query(models.Run).filter_by(id=rid).first()
    if not run:
        return problem(c, 404, "Not Found", "run not found")
    if run.status not in ("failed", "cancelled", "paused"):
        return problem(c, 409, "Conflict", f"nothing to resume (status {run.status})")
    run.status, run.failure = "queued", ""
    _emit(s, rid, "resumed", {})
    audit(s, "api", "run.resume", rid)
    s.commit()
    th = threading.Thread(target=_execute, args=(rid,), daemon=True)
    th.start()
    return ok({"id": rid, "status": "queued", "resumed": True}, c, 202)

@r.post("/sandboxes")
def create_sandbox(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    cmd = body.get("cmd", [])
    try:
        agents.validate_tool("run", {"cmd": cmd})
    except ValueError as e:
        return problem(c, 422, "Unprocessable", str(e))
    try:
        wd, res = sbx.run_task(Cfg.WORK_ROOT, cmd, timeout=min(int(body.get("timeout", 60)), Cfg.MAX_TASK_SECS))
    except (ValueError, TimeoutError) as e:
        return problem(c, 422 if isinstance(e, ValueError) else 503, "Sandbox Error", str(e))
    box = models.Sandbox(run_id=body.get("run_id", ""), task_id=body.get("task_id", ""), backend=res.backend, workdir=wd)
    s.add(box); s.flush()
    s.add(models.ExecEvent(sandbox_id=box.id, data=res.out[-4000:]))
    audit(s, "api", "sandbox.exec", box.id)
    s.commit()
    return ok({"id": box.id, "backend": res.backend, "exit": res.code, "output": res.out[-2000:], "dur_ms": res.dur_ms}, c, 201)

@r.get("/sandboxes/{sid}/logs")
def sandbox_logs(sid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    evs = s.query(models.ExecEvent).filter_by(sandbox_id=sid).all()
    if not evs and not s.query(models.Sandbox).filter_by(id=sid).first():
        return problem(c, 404, "Not Found", "sandbox not found")
    return ok([{"stream": e.stream, "data": e.data} for e in evs], c)
