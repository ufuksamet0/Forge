"""Quality gate: run pytest from the repo root (conftest-aware), capture artifacts."""
from __future__ import annotations
import os, subprocess

def _run_dir(path: str) -> tuple[str, str]:
    """Return (cwd, target) so a repo-root conftest.py always loads."""
    p = os.path.realpath(path.rstrip(os.sep))
    if os.path.basename(p) == "tests" and os.path.isdir(os.path.dirname(p)):
        return os.path.dirname(p), "tests"
    return p, "."

def run_pytest(path: str, timeout: int = 120) -> tuple[bool, str]:
    cwd, target = _run_dir(path)
    try:
        r = subprocess.run(["python3", "-m", "pytest", "-q", target],
                           capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired:
        return False, "pytest timeout"
    out = (r.stdout + r.stderr)[-8000:]
    return r.returncode == 0, out
