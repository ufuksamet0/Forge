#!/usr/bin/env python3
"""Reproducible bench: fixed plan on fixture repo, N sequential runs. Records raw output."""
import json, os, subprocess, sys, tempfile, time, urllib.request

BASE = os.environ.get("BASE_URL", "http://localhost:8090")
N = int(os.environ.get("N", "10"))
OUT = os.environ.get("OUT", "docs/evidence/bench-forge.json")

def api(method, path, body=None, key=None):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"}
    if key:
        h["X-API-Key"] = key
    req = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

urllib.request.urlopen(BASE + "/healthz", timeout=10).read()
key = api("POST", "/keys", {"name": "bench"})["api_key"]
repo = tempfile.mkdtemp() + "/repo"
os.makedirs(repo)
fx = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures", "demo-repo")
subprocess.run(["cp", "-r", fx + "/.", repo], check=True)
subprocess.run(["git", "-C", repo, "init", "-q"], check=True)
subprocess.run(["git", "-C", repo, "config", "user.email", "b@b"], check=True)
subprocess.run(["git", "-C", repo, "config", "user.name", "b"], check=True)
subprocess.run(["git", "-C", repo, "add", "."], check=True)
subprocess.run(["git", "-C", repo, "commit", "-qm", "init"], check=True)
proj = api("POST", "/projects", {"name": "bench"}, key)["id"]
api("POST", f"/projects/{proj}/import", {"path": repo}, key)
plan = api("POST", "/plans", {"project_id": proj, "tasks": [
    {"name": "lint", "kind": "echo", "payload": {"text": "lint"}},
    {"name": "test", "kind": "run", "payload": {"cmd": ["python3", "-m", "pytest", "-q", "tests"]}},
    {"name": "note", "kind": "write", "payload": {"path": "n.txt", "content": "x"}}],
    "deps": [["lint", "test"], ["test", "note"]]}, key)["id"]
api("POST", f"/plans/{plan}/approve", {"approve": True}, key)
ts = []
for _ in range(N):
    rid = api("POST", "/runs", {"plan_id": plan}, key)["id"]
    s = time.perf_counter()
    for _ in range(120):
        st = api("GET", f"/runs/{rid}", None, key)["status"]
        if st in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(0.5)
    ts.append((time.perf_counter() - s) * 1000)
    assert st == "succeeded", st
ts.sort()
def pct(p):
    import math
    k = max(0, min(len(ts) - 1, math.ceil(p / 100 * len(ts)) - 1))
    return round(ts[k], 1)
out = {"n": N, "min_ms": round(ts[0], 1), "p50_ms": pct(50), "p95_ms": pct(95), "p99_ms": pct(99), "max_ms": round(ts[-1], 1)}
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
json.dump(out, open(OUT, "w"), indent=2)
print(json.dumps(out))
print("summary:", OUT)
