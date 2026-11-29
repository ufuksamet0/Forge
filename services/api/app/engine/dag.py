"""DAG engine: topo order, cycle rejection. LangGraph adapter queued behind this interface."""
from __future__ import annotations

def order(tasks: list[str], deps: list[tuple[str, str]]) -> list[str]:
    """Kahn's algorithm. deps are (before, after). Raises ValueError listing cycle."""
    from collections import defaultdict, deque
    adj: dict[str, list[str]] = defaultdict(list)
    ind: dict[str, int] = {t: 0 for t in tasks}
    for b, a in deps:
        if b not in ind or a not in ind:
            raise ValueError(f"unknown task in dep {b}->{a}")
        adj[b].append(a)
        ind[a] += 1
    q = deque(sorted([t for t, d in ind.items() if d == 0]))
    out: list[str] = []
    while q:
        n = q.popleft()
        out.append(n)
        for m in sorted(adj[n]):
            ind[m] -= 1
            if ind[m] == 0:
                q.append(m)
    if len(out) != len(tasks):
        cyc = sorted([t for t, d in ind.items() if d > 0])
        raise ValueError(f"cyclic plan: {cyc}")
    return out

def estimate(tasks: list[dict]) -> int:
    """Deterministic budget estimate in cents: per-kind fixed cost."""
    cost = {"echo": 1, "write": 2, "run": 5}
    return sum(cost.get(t.get("kind", "echo"), 1) for t in tasks)
