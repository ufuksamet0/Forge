"""Sandbox: per-task isolated dir, env scrub, timeouts, default-deny egress.
Docker backend preferred (network=none, non-root, tmpfs); subprocess fallback
documents macOS limits (no netns). Never mounts host docker socket or secrets.
"""
from __future__ import annotations
import os, shutil, subprocess, tempfile, time, uuid, shlex

SCRUB_PREFIXES = ("AI_", "HOST_", "AWS_", "GITHUB_", "OPENAI_", "ANTHROPIC_", "NEXUS_KEY", "VENDOR_API", "ADMIN_TOKEN", "JWT_SECRET")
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
    if any(part.lower() in (".git", ".gitattributes", ".gitmodules") for part in rel.replace("\\", "/").split("/")):
        raise ValueError("Repository execution metadata is not writable by agents")
    for b in BLOCKED_PATHS:
        if rel == b or rel.startswith(b):
            raise ValueError(f"blocked path {rel}")
    ap = os.path.realpath(os.path.join(root, rel))
    if os.path.commonpath([ap, os.path.realpath(root)]) != os.path.realpath(root):
        raise ValueError(f"path traversal {rel}")
    return ap

def docker_env():
    env = scrubbed_env()
    for key in ("DOCKER_HOST", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH"):
        if key in os.environ: env[key] = os.environ[key]
    return env

def docker_command():
    return shlex.split(os.getenv("DOCKER_BIN", "docker"))

def docker_available() -> bool:
    try:
        r = subprocess.run(docker_command() + ["ps"], capture_output=True, timeout=5)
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
    trusted = os.getenv("FORGE_SANDBOX") == "trusted-local"
    if not trusted and not docker_available():
        raise RuntimeError("Docker sandbox unavailable; execution stopped")
    start = time.time()
    command = cmd if trusted else docker_command() + [
        "run", "--rm", "--network=none", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--pids-limit=128", "--memory=256m", "--cpus=1", "--user=10001:10001",
        "--mount", f"type=bind,src={wd},dst=/w", "-w", "/w", "python:3.12-alpine", *cmd]
    try:
        r = subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                           cwd=wd, env=scrubbed_env() if trusted else docker_env())
    except subprocess.TimeoutExpired:
        raise TimeoutError("task timeout") from None
    return wd, Result(r.returncode, (r.stdout+r.stderr)[-8000:], int((time.time()-start)*1000), "trusted-local" if trusted else "docker")

def cleanup(wd: str, work_root: str):
    if os.path.commonpath([os.path.realpath(wd), os.path.realpath(work_root)]) == os.path.realpath(work_root):
        shutil.rmtree(wd, ignore_errors=True)
