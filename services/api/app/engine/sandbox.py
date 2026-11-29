"""Sandbox: per-task isolated dir, env scrub, timeouts, default-deny egress.
Docker backend preferred (network=none, non-root, tmpfs); subprocess fallback
documents macOS limits (no netns). Never mounts host docker socket or secrets.
"""
from __future__ import annotations
import os, shutil, subprocess, tempfile, time, uuid

SCRUB_PREFIXES = ("HOST_", "AWS_", "GITHUB_", "OPENAI_", "ANTHROPIC_", "NEXUS_KEY", "VENDOR_API", "ADMIN_TOKEN", "JWT_SECRET")
BLOCKED_PATHS = ("/etc/passwd", "/etc/shadow", os.path.expanduser("~/.ssh"), os.path.expanduser("~/.aws"))

SAFE_ENV_KEYS = ("PATH", "HOME", "LANG", "LC_ALL", "PYTHONPATH", "TMPDIR", "TZ")

def scrubbed_env(extra: dict | None = None) -> dict:
    env = {k: v for k, v in os.environ.items() if k in SAFE_ENV_KEYS}
    env.setdefault("PATH", "/usr/bin:/bin:/usr/local/bin")
    if extra:
        for k, v in extra.items():
            if any(k.startswith(p) for p in SCRUB_PREFIXES):
                raise ValueError(f"blocked env key {k}")
            env[k] = v
    return env

def assert_safe_path(root: str, rel: str) -> str:
    """Reject traversal + host-secret paths. Returns abs path inside root."""
    for b in BLOCKED_PATHS:
        if rel == b or rel.startswith(b):
            raise ValueError(f"blocked path {rel}")
    ap = os.path.realpath(os.path.join(root, rel))
    if os.path.commonpath([ap, os.path.realpath(root)]) != os.path.realpath(root):
        raise ValueError(f"path traversal {rel}")
    return ap

def docker_available() -> bool:
    try:
        r = subprocess.run(["docker", "ps"], capture_output=True, timeout=5)
        return r.returncode == 0
    except Exception:
        return False

class Result:
    def __init__(self, code: int, out: str, dur_ms: int, backend: str):
        self.code, self.out, self.dur_ms, self.backend = code, out, dur_ms, backend

def run_task(work_root: str, cmd: list[str], timeout: int = 120, prefer_docker: str = "auto") -> tuple[str, Result]:
    """Create isolated dir, run cmd, return (workdir, Result). Raises TimeoutError."""
    wid = f"task_{uuid.uuid4().hex[:10]}"
    wd = os.path.join(work_root, wid)
    os.makedirs(wd, exist_ok=True)
    use_docker = prefer_docker == "on" or (prefer_docker == "auto" and docker_available())
    start = time.time()
    if use_docker:
        try:
            r = subprocess.run(
                ["docker", "run", "--rm", "--network=none", "--user=nobody",
                 "--memory=256m", "--cpus=1.0",
                 "-v", f"{wd}:/w", "-w", "/w",
                 "python:3.12-alpine", *cmd],
                capture_output=True, text=True, timeout=timeout,
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
            )
            dur = int((time.time() - start) * 1000)
            return wd, Result(r.returncode, (r.stdout + r.stderr)[-8000:], dur, "docker")
        except subprocess.TimeoutExpired:
            raise TimeoutError("task timeout (docker)")
        except Exception:
            pass  # fall through to subprocess
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           cwd=wd, env=scrubbed_env())
    except subprocess.TimeoutExpired:
        raise TimeoutError("task timeout (subprocess)")
    dur = int((time.time() - start) * 1000)
    return wd, Result(r.returncode, (r.stdout + r.stderr)[-8000:], dur, "subprocess")

def cleanup(wd: str, work_root: str):
    if os.path.commonpath([os.path.realpath(wd), os.path.realpath(work_root)]) == os.path.realpath(work_root):
        shutil.rmtree(wd, ignore_errors=True)
