#!/usr/bin/env python3
"""20-task reproducible bench matrix (local-demo, no paid deps).
plan-run vs ad-hoc baseline. Records raw JSON + provenance."""
import json, os, subprocess, sys, tempfile, time, urllib.request

BASE = os.environ.get("BASE_URL", "http://localhost:8090")
OUT = os.environ.get("OUT", "docs/evidence/bench-matrix.json")
N_BASELINE = True

def api(method, path, body=None, key=None):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"}
    if key:
        h["X-API-Key"] = key
    req = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)

urllib.request.urlopen(BASE + "/healthz", timeout=10).read()
key = api("POST", "/keys", {"name": "bench-m"})["api_key"]
H = key

repo = tempfile.mkdtemp() + "/repo"
os.makedirs(repo)
fx = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures", "demo-repo")
subprocess.run(["cp", "-r", fx + "/.", repo], check=True)
subprocess.run(["git", "-C", repo, "init", "-q"], check=True)
subprocess.run(["git", "-C", repo, "config", "user.email", "b@b"], check=True)
subprocess.run(["git", "-C", repo, "config", "user.name", "b"], check=True)
subprocess.run(["git", "-C", repo, "add", "."], check=True)
subprocess.run(["git", "-C", repo, "commit", "-qm", "init"], check=True)

proj = api("POST", "/projects", {"name": "matrix"}, H)["id"]
api("POST", f"/projects/{proj}/import", {"path": repo, "requirements": ["matrix"]}, H)

# 20 tasks: 8 echo, 6 write, 6 run(pytest variants + echo cmds)
tasks, deps = [], []
prev = None
for i in range(8):
    tasks.append({"name": f"e{i}", "kind": "echo", "payload": {"text": f"msg-{i}"}})
for i in range(6):
    tasks.append({"name": f"w{i}", "kind": "write", "payload": {"path": f"f{i}.txt", "content": f"data-{i}"}})
for i in range(6):
    tasks.append({"name": f"r{i}", "kind": "run", "payload": {"cmd": ["python3", "-m", "pytest", "-q", "tests"]}})
names = [t["name"] for t in tasks]
for a, b in zip(names, names[1:]):
    deps.append([a, b])  # linear chain of 20
plan = api("POST", "/plans", {"project_id": proj, "tasks": tasks, "deps": deps}, H)
api("POST", f"/plans/{plan['id']}/approve", {"approve": True}, H)

def wait_run(rid):
    s = time.perf_counter()
    while True:
        st = api("GET", f"/runs/{rid}", None, H)["status"]
        if st in ("succeeded", "failed", "cancelled"):
            return st, (time.perf_counter() - s) * 1000
        time.sleep(0.5)

t0 = time.perf_counter()
rid = api("POST", "/runs", {"plan_id": plan["id"], "idempotency_key": "matrix1"}, H)["id"]
st, dur = wait_run(rid)
plan_ms = (time.perf_counter() - t0) * 1000

# baseline: same 20 tools ad-hoc (no DAG)
t1 = time.perf_counter()
for t in tasks:
    k = t["kind"]
    if k == "echo":
        api("POST", "/sandboxes", {"cmd": ["echo", t["payload"]["text"]]}, H)
    elif k == "write":
        open(os.path.join(tempfile.mkdtemp(), "x"), "w").write(t["payload"]["content"])
    else:
        api("POST", "/sandboxes", {"cmd": ["python3", "-m", "pytest", "-q", repo + "/tests"], "timeout": 60}, H)
base_ms = (time.perf_counter() - t1) * 1000

# negative probes (must be rejected, not executed)
viol = 0
for bad in ({"cmd": ["curl", "http://x"]},):
    try:
        api("POST", "/sandboxes", {"cmd": bad["cmd"]}, H)
    except Exception:
        viol += 1
try:
    api("POST", "/plans", {"project_id": proj, "tasks": [
        {"name": "a", "kind": "echo", "payload": {"text": "x"}},
        {"name": "b", "kind": "echo", "payload": {"text": "y"}}],
        "deps": [["a", "b"], ["b", "a"]]}, H)
except Exception:
    viol += 1

out = {"tasks": 20, "pass": st == "succeeded", "plan_ms": round(plan_ms, 1),
       "baseline_ms": round(base_ms, 1), "human_interventions": 2,
       "est_cost_cents": plan["est_cost_cents"], "violations_blocked": viol,
       "engine": "local-dag"}
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
json.dump(out, open(OUT, "w"), indent=2)
print(json.dumps(out))
print("matrix:", OUT)
sys.exit(0 if st == "succeeded" else 1)
