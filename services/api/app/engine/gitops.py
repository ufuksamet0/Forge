"""Git ops: worktrees + task branches, diffs, conflict detection, approval-gated merge."""
from __future__ import annotations
import subprocess

def sh(*args: str, cwd: str) -> tuple[int, str]:
    r = subprocess.run(list(args), capture_output=True, text=True, cwd=cwd, timeout=60)
    return r.returncode, (r.stdout + r.stderr).strip()

def baseline_commit(repo: str) -> str:
    code, out = sh("git", "rev-parse", "HEAD", cwd=repo)
    if code != 0:
        raise RuntimeError(f"not a git repo: {out}")
    return out.strip()

def make_worktree(repo: str, wt_path: str, branch: str, base: str = "HEAD") -> None:
    code, out = sh("git", "worktree", "add", "-b", branch, wt_path, base, cwd=repo)
    if code != 0:
        raise RuntimeError(f"worktree: {out}")

def diff_of(wt: str, base: str = "HEAD") -> str:
    _, out = sh("git", "diff", base, "--", ".", cwd=wt)
    _, un = sh("git", "status", "--porcelain", cwd=wt)
    return (out + ("\n" + un if un else "")).strip()[:20000]

def try_merge(repo: str, branch: str, target: str = "HEAD") -> tuple[bool, str]:
    """Attempt merge; on conflict return (False, output) and abort. Never pushes."""
    code, out = sh("git", "merge", "--no-commit", "--no-ff", branch, cwd=repo)
    if code != 0:
        sh("git", "merge", "--abort", cwd=repo)
        return False, out
    sh("git", "commit", "--no-edit", cwd=repo)
    return True, out

def remove_worktree(repo: str, wt_path: str):
    sh("git", "worktree", "remove", "--force", wt_path, cwd=repo)
