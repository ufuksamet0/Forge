"""Forge Phase 1/2 tests: DAG, sandbox isolation, tools, mandatory §08 scenarios."""
import os, time
import pytest
from fastapi.testclient import TestClient

os.environ["SQLITE_PATH"] = "/tmp/forge-test.db"
os.environ["WORK_ROOT"] = "/tmp/forge-work-test"
os.environ["RATE_LIMIT_RPM"] = "0"
os.environ["FORGE_SANDBOX"] = "trusted-local"

from app.main import app
from app.db import init_db, Session
from app import models

@pytest.fixture(scope="session", autouse=True)
def _clean():
    for suffix in ("", "-wal", "-shm", "-journal"):
        try: os.remove("/tmp/forge-test.db" + suffix)
        except OSError: pass
    import shutil
    shutil.rmtree("/tmp/forge-work-test", ignore_errors=True)
    init_db()
    yield

@pytest.fixture(scope="session")
def client():
    return TestClient(app)

@pytest.fixture(scope="session")
def owner(client):
    r = client.post("/keys", json={"name": "o"})
    assert r.status_code == 201, r.text
    return r.json()["api_key"]

def H(k):
    return {"X-API-Key": k}

def test_cycle_rejected(client, owner):
    p = client.post("/projects", json={"name": "c"}, headers=H(owner)).json()
    r = client.post("/plans", json={"project_id": p["id"], "tasks": [
        {"name": "a", "kind": "echo", "payload": {"text": "x"}},
        {"name": "b", "kind": "echo", "payload": {"text": "y"}}],
        "deps": [["a", "b"], ["b", "a"]]}, headers=H(owner))
    assert r.status_code == 422 and "cyclic" in r.text

def _mk_repo(tmp_path):
    import subprocess
    d = str(tmp_path / "repo")
    os.makedirs(d)
    subprocess.run(["git", "init", "-q", d], check=True)
    subprocess.run(["git", "-C", d, "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", d, "config", "user.name", "t"], check=True)
    open(os.path.join(d, "f.py"), "w").write("x=1\n")
    subprocess.run(["git", "-C", d, "add", "."], check=True)
    subprocess.run(["git", "-C", d, "commit", "-qm", "init"], check=True)
    return d

def test_run_e2e_and_replay(client, owner, tmp_path):
    repo = _mk_repo(tmp_path)
    p = client.post("/projects", json={"name": "e2e"}, headers=H(owner)).json()
    im = client.post(f"/projects/{p['id']}/import", json={"path": repo, "requirements": ["ship it"]}, headers=H(owner))
    assert im.status_code == 201, im.text
    pl = client.post("/plans", json={"project_id": p["id"], "tasks": [
        {"name": "lint", "kind": "echo", "payload": {"text": "lint ok"}},
        {"name": "test", "kind": "run", "payload": {"cmd": ["echo", "tests"]}},
        {"name": "note", "kind": "write", "payload": {"path": "note.txt", "content": "hi"}}],
        "deps": [["lint", "test"], ["test", "note"]]}, headers=H(owner))
    assert pl.status_code == 201, pl.text
    pid = pl.json()["id"]
    assert client.post(f"/plans/{pid}/approve", json={"approve": True}, headers=H(owner)).status_code == 200
    rn = client.post("/runs", json={"plan_id": pid, "idempotency_key": "k1"}, headers=H(owner))
    assert rn.status_code == 202
    rid = rn.json()["id"]
    # idempotent duplicate
    rn2 = client.post("/runs", json={"plan_id": pid, "idempotency_key": "k1"}, headers=H(owner))
    assert rn2.json().get("deduplicated") is True
    for _ in range(100):
        g = client.get(f"/runs/{rid}", headers=H(owner)).json()
        if g["status"] in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(0.2)
    assert g["status"] == "succeeded", g
    ev = client.get(f"/runs/{rid}/events", headers=H(owner)).json()
    assert ev["checkpoint"] and len(ev["events"]) >= 5
    # resume on succeeded → 409
    assert client.post(f"/runs/{rid}/resume", headers=H(owner)).status_code == 409

def test_unapproved_plan_blocked(client, owner):
    p = client.post("/projects", json={"name": "u"}, headers=H(owner)).json()
    pl = client.post("/plans", json={"project_id": p["id"], "tasks": [{"name": "a", "kind": "echo", "payload": {"text": "x"}}]}, headers=H(owner)).json()
    r = client.post("/runs", json={"plan_id": pl["id"]}, headers=H(owner))
    assert r.status_code == 409

def test_secret_and_path_blocked(client, owner):
    # blocked env key
    from app.engine import sandbox as sbx
    try:
        sbx.scrubbed_env({"HOST_SECRET": "x"})
        assert False
    except ValueError:
        pass
    # traversal + host secret paths
    for bad in ("../escape.txt", "/etc/passwd", os.path.expanduser("~/.ssh")):
        try:
            sbx.assert_safe_path("/tmp/forge-work-test", bad)
            assert False, bad
        except ValueError:
            pass
    # unapproved network tool rejected
    r = client.post("/sandboxes", json={"cmd": ["curl", "http://x"]}, headers=H(owner))
    assert r.status_code == 422

def test_cancel_kills_subprocess(client, owner):
    p = client.post("/projects", json={"name": "cx"}, headers=H(owner)).json()
    pl = client.post("/plans", json={"project_id": p["id"], "tasks": [
        {"name": "slow", "kind": "run", "payload": {"cmd": ["python3", "-c", "import time; time.sleep(30)"]}}]},
        headers=H(owner)).json()
    client.post(f"/plans/{pl['id']}/approve", json={"approve": True}, headers=H(owner))
    rn = client.post("/runs", json={"plan_id": pl["id"]}, headers=H(owner))
    rid = rn.json()["id"]
    time.sleep(0.5)
    assert client.post(f"/runs/{rid}/cancel", headers=H(owner)).status_code == 200
    for _ in range(60):
        g = client.get(f"/runs/{rid}", headers=H(owner)).json()
        if g["status"] in ("cancelled", "failed", "succeeded"):
            break
        time.sleep(0.2)
    assert g["status"] == "cancelled", g

def test_failed_tests_block_merge(client, owner, tmp_path):
    repo = _mk_repo(tmp_path)
    p = client.post("/projects", json={"name": "q"}, headers=H(owner)).json()
    client.post(f"/projects/{p['id']}/import", json={"path": repo}, headers=H(owner))
    pl = client.post("/plans", json={"project_id": p["id"], "tasks": [{"name": "a", "kind": "echo", "payload": {"text": "x"}}]}, headers=H(owner)).json()
    client.post(f"/plans/{pl['id']}/approve", json={"approve": True}, headers=H(owner))
    rid = client.post("/runs", json={"plan_id": pl["id"]}, headers=H(owner)).json()["id"]
    for _ in range(60):
        if client.get(f"/runs/{rid}", headers=H(owner)).json()["status"] == "succeeded":
            break
        time.sleep(0.2)
    import subprocess
    bad = str(tmp_path / "bad")
    os.makedirs(bad)
    open(os.path.join(bad, "test_bad.py"), "w").write("def test_no():\n assert False\n")
    tr = client.post("/tests/runs", json={"run_id": rid, "path": bad}, headers=H(owner)).json()
    assert tr["status"] == "failed"
    # changeset exists from run; approve must 409 (no passing tests)
    s = Session()
    cs = s.query(models.Changeset).filter_by(run_id=rid).first()
    s.close()
    r = client.post(f"/changesets/{cs.id}/approve", json={"approve": True}, headers=H(owner))
    assert r.status_code == 409

def test_artifact_download_and_backup(client, owner, tmp_path):
    repo = _mk_repo(tmp_path)
    p = client.post("/projects", json={"name": "bk"}, headers=H(owner)).json()
    client.post(f"/projects/{p['id']}/import", json={"path": repo}, headers=H(owner))
    pl = client.post("/plans", json={"project_id": p["id"], "tasks": [{"name": "a", "kind": "echo", "payload": {"text": "x"}}]}, headers=H(owner)).json()
    client.post(f"/plans/{pl['id']}/approve", json={"approve": True}, headers=H(owner))
    rid = client.post("/runs", json={"plan_id": pl["id"]}, headers=H(owner)).json()["id"]
    for _ in range(60):
        if client.get(f"/runs/{rid}", headers=H(owner)).json()["status"] == "succeeded":
            break
        time.sleep(0.2)
    bad = str(tmp_path / "bad2")
    os.makedirs(bad)
    open(os.path.join(bad, "test_x.py"), "w").write("def test_x():\n assert True\n")
    tr = client.post("/tests/runs", json={"run_id": rid, "path": bad}, headers=H(owner)).json()
    art = client.get(f"/tests/runs/{tr['id']}/artifact", headers=H(owner))
    assert art.status_code == 200 and "status: passed" in art.text
    assert "attachment" in art.headers.get("content-disposition", "")
    exp = client.get("/admin/export", headers=H(owner))
    assert exp.status_code == 200 and exp.json()["count"] > 5
    # member cannot export
    m = client.post("/keys", json={"name": "m", "role": "member"}, headers=H(owner)).json()
    r2 = client.get("/admin/export", headers={"X-API-Key": m["api_key"]})
    assert r2.status_code == 403, r2.text
    # import validation
    bad_imp = client.post("/admin/import", json={"tables": {"projects": [{"name": "noid"}]}}, headers=H(owner))
    assert bad_imp.status_code == 422

def test_problem_envelope(client):
    r = client.post("/plans", json={})
    assert r.status_code in (401, 404)
    j = r.json()
    assert all(k in j for k in ("type", "title", "status", "instance"))
    assert r.headers.get("X-Request-ID")
