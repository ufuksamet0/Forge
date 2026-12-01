"""Git ops: worktrees + task branches, diffs, conflict detection, approval-gated merge."""
from __future__ import annotations
import subprocess, os

def sh(*args: str, cwd: str) -> tuple[int, str]:
    command = list(args)
    env = os.environ.copy()
    for name in tuple(env):
        if any(token in name.upper() for token in ("API_KEY", "TOKEN", "SECRET", "PASSWORD")):
            env.pop(name, None)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    if command and command[0] == "git":
        options = ["-c", "core.hooksPath="+os.devnull, "-c", "core.fsmonitor=false"]
        # Disable repository-defined executable filters during host-side git operations.
        configured = subprocess.run(["git", *options, "config", "--local", "--name-only", "--get-regexp", r"^filter\..*\.(clean|smudge|process)$"], cwd=cwd, capture_output=True, text=True, env=env, timeout=10)
        filters = {line.rsplit(".",1)[0] for line in configured.stdout.splitlines()}
        for name in filters:
            options.extend(["-c", name+".clean=cat", "-c", name+".smudge=cat", "-c", name+".process=", "-c", name+".required=false"])
        command = ["git", *options, *command[1:]]
    r = subprocess.run(command, capture_output=True, text=True, cwd=cwd, timeout=60, env=env)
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
