"""Quality gate: run pytest from the repo root (conftest-aware), capture artifacts."""
from __future__ import annotations
import os, subprocess
from .sandbox import docker_available, scrubbed_env, docker_command, docker_env

def _run_dir(path: str) -> tuple[str, str]:
    """Return (cwd, target) so a repo-root conftest.py always loads."""
    p = os.path.realpath(path.rstrip(os.sep))
    if os.path.basename(p) == "tests" and os.path.isdir(os.path.dirname(p)):
        return os.path.dirname(p), "tests"
    return p, "."

def run_pytest(path: str, timeout: int = 120) -> tuple[bool, str]:
    cwd, target = _run_dir(path)
    try:
        command = ["python3", "-m", "pytest", "-q", "-p", "no:cacheprovider", target]
        if os.getenv("FORGE_SANDBOX") != "trusted-local":
            if not docker_available():
                return False, "Docker sandbox unavailable; tests were not executed on the host"
            command = docker_command() + ["run", "--rm", "--network=none", "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=128", "--memory=512m", "--cpus=1", "--user="+str(getattr(os, "getuid", lambda:1000)())+":"+str(getattr(os, "getgid", lambda:1000)()), "-e", "PYTHONDONTWRITEBYTECODE=1", "--mount", "type=bind,src="+cwd+",dst=/w,readonly", "--tmpfs", "/tmp", "-w", "/w", os.getenv("FORGE_TEST_IMAGE", "forge-test:local"), *command]
        r = subprocess.run(command,
                           capture_output=True, text=True, timeout=timeout, cwd=cwd, env=scrubbed_env() if os.getenv("FORGE_SANDBOX") == "trusted-local" else docker_env())
    except subprocess.TimeoutExpired:
        return False, "pytest timeout"
    out = (r.stdout + r.stderr)[-8000:]
    return r.returncode == 0, out
