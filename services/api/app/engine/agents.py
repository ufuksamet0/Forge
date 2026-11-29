"""Local-demo agent roles. Typed tools: echo | write | run. Bounded iterations.
Real LLM agents queued (no creds here); this adapter is deterministic and labeled."""
from __future__ import annotations

ROLES = ("architect", "frontend", "backend", "database", "qa", "security", "reviewer")
TOOLS = ("echo", "write", "run")

def role_for(kind: str, idx: int) -> str:
    order = ["architect", "backend", "qa", "reviewer"]
    if kind == "run":
        return "qa"
    if kind == "write":
        return "backend"
    return order[idx % len(order)]

def validate_tool(tool: str, args: dict) -> None:
    if tool not in TOOLS:
        raise ValueError(f"tool {tool} not allowlisted")
    if tool == "echo":
        t = args.get("text", "")
        if not isinstance(t, str) or not (1 <= len(t) <= 5000):
            raise ValueError("echo.text 1..5000 chars")
    elif tool == "write":
        p, c = args.get("path"), args.get("content", "")
        if not isinstance(p, str) or not p or len(p) > 256 or ".." in p or p.startswith("/"):
            raise ValueError("write.path must be relative, no ..")
        if not isinstance(c, str) or len(c) > 100000:
            raise ValueError("write.content too large")
    elif tool == "run":
        cmd = args.get("cmd", [])
        if not isinstance(cmd, list) or not cmd or len(cmd) > 16:
            raise ValueError("run.cmd 1..16 items")
        allowed = ("echo", "python3", "python", "pytest", "ls", "cat", "pwd")
        if cmd[0] not in allowed:
            raise ValueError(f"run.cmd[0] must be one of {allowed}")
