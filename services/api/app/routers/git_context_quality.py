"""Git changesets + context index/search + quality gate (tests block merge)."""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from .. import models
from ..deps import db, cid, problem, ok, need, audit
from ..engine import gitops, contextx, quality

r = APIRouter()

@r.get("/runs/{rid}/changeset")
def run_changeset(rid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    cs = s.query(models.Changeset).filter_by(run_id=rid).order_by(models.Changeset.created_at.desc()).first()
    if not cs:
        return problem(c, 404, "Not Found", "no changeset yet")
    return ok({"id": cs.id, "status": cs.status}, c)

@r.get("/changesets/{csid}")
def get_changeset(csid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    cs = s.query(models.Changeset).filter_by(id=csid).first()
    if not cs:
        return problem(c, 404, "Not Found", "changeset not found")
    return ok({"id": cs.id, "run_id": cs.run_id, "status": cs.status, "diff": cs.diff[:8000]}, c)

@r.post("/changesets/{csid}/approve")
def approve_changeset(csid: str, body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    k, err = need(s, req, "manage")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    if err:
        return problem(c, 403, "Forbidden", "manage scope required")
    cs = s.query(models.Changeset).filter_by(id=csid).first()
    if not cs:
        return problem(c, 404, "Not Found", "changeset not found")
    if cs.status != "pending":
        return problem(c, 409, "Conflict", f"changeset is {cs.status}")
    if not body.get("approve", True):
        cs.status = "pending"
        s.commit()
        return ok({"id": csid, "status": "pending"}, c)
    # quality gate: latest test run for this run must have passed
    tr = s.query(models.TestRun).filter_by(run_id=cs.run_id).order_by(models.TestRun.created_at.desc()).first()
    if not tr or tr.status != "passed":
        return problem(c, 409, "Conflict", "failed or missing tests block merge — run POST /tests/runs first")
    run = s.query(models.Run).filter_by(id=cs.run_id).first()
    plan = s.query(models.Plan).filter_by(id=run.plan_id).first() if run else None
    repo = None
    if plan:
        repo = s.query(models.Repository).filter_by(project_id=plan.project_id).order_by(models.Repository.created_at.desc()).first()
    if repo:
        import os
        wt = os.path.join(__import__("app.config", fromlist=["Cfg"]).Cfg.WORK_ROOT, cs.run_id, "wt")
        branch = f"task-{cs.run_id}"
        if __import__("os").getenv("FORGE_SANDBOX") != "trusted-local":
            if tr.revision != gitops.baseline_commit(wt) or gitops.diff_of(wt):
                return problem(c, 409, "Conflict", "Code changed after tests; run tests again")
        merged, out = gitops.try_merge(repo.url, branch)
        if not merged:
            cs.status = "conflicted"
            if run:
                run.status = "paused"
            s.commit()
            return problem(c, 409, "Conflict", f"merge conflict pauses run: {out[:500]}")
    cs.status = "merged"
    s.add(models.Approval(target_type="changeset", target_id=csid, actor=getattr(k, "name", "owner")))
    audit(s, getattr(k, "name", "owner"), "changeset.merge", csid)
    s.commit()
    return ok({"id": csid, "status": "merged"}, c)

@r.post("/index/jobs")
def index_job(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    pid = body.get("project_id", "")
    if not s.query(models.Project).filter_by(id=pid).first():
        return problem(c, 404, "Not Found", "project not found")
    repo = s.query(models.Repository).filter_by(project_id=pid).order_by(models.Repository.created_at.desc()).first()
    root = repo.url if repo else ""
    import os
    if not root or not os.path.isdir(root):
        return problem(c, 422, "Unprocessable", "no imported repository to index")
    chunks = contextx.index_dir(root)
    job = models.IndexJob(project_id=pid, status="succeeded", chunks=len(chunks))
    s.add(job); s.flush()
    base = ""
    try:
        base = gitops.baseline_commit(root)
    except Exception:
        pass
    for rel, lang, text in chunks[:2000]:
        s.add(models.CodeChunk(project_id=pid, path=rel, commit=base, lang=lang, text=text))
    s.flush()  # rows must exist before embedding UPDATEs match them
    _store_embeddings(s, pid, chunks)
    audit(s, "api", "index.job", job.id)
    s.commit()
    return ok({"id": job.id, "chunks": len(chunks)}, c, 201)

@r.post("/context/search")
def context_search(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    q = (body.get("q") or "").strip()
    if not q:
        return problem(c, 400, "Bad Request", "q required")
    pid = body.get("project_id", "")
    mode = (body.get("mode") or "lexical").strip()
    if mode == "semantic":
        hits = _semantic_search(s, pid, q)
        if hits is None:
            return problem(c, 501, "Not Implemented", "semantic search needs Postgres+pgvector (DATABASE_URL); SQLite uses lexical")
        eng = ("tree-sitter" if _has_ts() else "line-fallback") + "+pgvector-cosine"
        return ok({"hits": hits, "engine": eng}, c)
    rows = s.query(models.CodeChunk).filter_by(project_id=pid).all() if pid else []
    hits = [{"path": r.path, "commit": r.commit, "snippet": r.text[:300]} for r in rows if q.lower() in r.text.lower()][:20]
    return ok({"hits": hits, "engine": "tree-sitter" if _has_ts() else "line-fallback"}, c)

def _store_embeddings(s, pid: str, chunks: list) -> int:
    """Best-effort pgvector write; returns count stored (0 on SQLite)."""
    from ..engine import embed as emb
    from sqlalchemy import text as _text
    try:
        for rel, lang, txt in chunks[:2000]:
            v = emb.embed(txt[:2000])
            lit = "[" + ",".join(f"{x:.6f}" for x in v) + "]"
            s.execute(_text("UPDATE code_chunks SET embedding = CAST(:e AS vector) WHERE project_id = :p AND path = :r AND text = :t"),
                      {"e": lit, "p": pid, "r": rel, "t": txt[:4000]})
        s.commit()
        return min(len(chunks), 2000)
    except Exception:
        s.rollback()
        return 0

def _semantic_search(s, pid: str, q: str):
    """Returns hits or None when pgvector unavailable. Never fabricates."""
    from ..engine import embed as emb
    from sqlalchemy import text as _text
    try:
        v = emb.embed(q)
        lit = "[" + ",".join(f"{x:.6f}" for x in v) + "]"
        rows = s.execute(_text(
            "SELECT path, commit, left(text,300) AS snip, embedding <=> CAST(:e AS vector) AS d "
            "FROM code_chunks WHERE project_id = :p AND embedding IS NOT NULL "
            "ORDER BY d LIMIT 20"), {"e": lit, "p": pid}).mappings().all()
        return [{"path": r["path"], "commit": r["commit"], "snippet": r["snip"], "distance": round(float(r["d"]), 4)} for r in rows]
    except Exception:
        return None

def _has_ts() -> bool:
    try:
        import tree_sitter  # noqa
        return True
    except Exception:
        return False

@r.post("/tests/runs")
def tests_run(body: dict, req: Request, s: Session = Depends(db)):
    c = cid(req)
    _, err = need(s, req, "projects")
    if err and err[0] == "unauth":
        return problem(c, 401, "Unauthorized", "valid X-API-Key required")
    rid = body.get("run_id", "")
    path = (body.get("path") or "").strip()
    if not rid:
        return problem(c, 400, "Bad Request", "run_id required")
    if not path:
        path = __import__("os").path.join(__import__("app.config", fromlist=["Cfg"]).Cfg.WORK_ROOT, rid, "wt")
    import os
    if not os.path.isdir(path):
        return problem(c, 422, "Unprocessable", "path must exist")
    from ..config import Cfg
    wt = os.path.join(Cfg.WORK_ROOT, rid, "wt")
    if os.getenv("FORGE_SANDBOX") != "trusted-local":
        if os.path.realpath(path) not in (os.path.realpath(wt), os.path.realpath(os.path.join(wt, "tests"))):
            return problem(c, 422, "Unprocessable", "Tests must run against this run's worktree")
    revision = ""
    try: revision = gitops.baseline_commit(wt)
    except RuntimeError: pass
    passed, out = quality.run_pytest(path)
    tr = models.TestRun(run_id=rid, revision=revision, status="passed" if passed else "failed", summary=out[-2000:])
    s.add(tr); s.flush()
    if not passed:
        s.add(models.Finding(test_run_id=tr.id, severity="error", message=out[-1000:]))
    audit(s, "api", f"tests.{tr.status}", tr.id)
    s.commit()
    code = 201 if passed else 200
    if not passed:
        return JSONResponse({"id": tr.id, "status": "failed", "summary": out[-2000:]}, status_code=200, headers={"X-Request-ID": c})
    return ok({"id": tr.id, "status": "passed"}, c, code)

@r.get("/tests/runs/{tid}/artifact")
def tests_artifact(tid: str, req: Request, s: Session = Depends(db)):
    from fastapi.responses import PlainTextResponse
    c = cid(req)
    tr = s.query(models.TestRun).filter_by(id=tid).first()
    if not tr:
        return problem(c, 404, "Not Found", "test run not found")
    fnds = s.query(models.Finding).filter_by(test_run_id=tid).all()
    body = f"# Forge test artifact {tr.id}\nstatus: {tr.status}\nrun: {tr.run_id}\n\n## summary\n{tr.summary}\n\n## findings\n" + "\n".join(f"- [{f.severity}] {f.message[:500]}" for f in fnds)
    return PlainTextResponse(body, headers={"X-Request-ID": c, "Content-Disposition": f"attachment; filename={tid}.log"})

@r.get("/tests/runs/{tid}")
def tests_get(tid: str, req: Request, s: Session = Depends(db)):
    c = cid(req)
    tr = s.query(models.TestRun).filter_by(id=tid).first()
    if not tr:
        return problem(c, 404, "Not Found", "test run not found")
    fnds = s.query(models.Finding).filter_by(test_run_id=tid).all()
    return ok({"id": tr.id, "status": tr.status, "summary": tr.summary,
               "findings": [{"severity": f.severity, "message": f.message[:500]} for f in fnds]}, c)

