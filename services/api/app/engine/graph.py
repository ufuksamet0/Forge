"""Graph runners behind a typed interface. LocalRunner is default;
LangGraphRunner is used when FORGE_GRAPH=langgraph and langgraph is installed.
Temporal server integration queued (no server here); interface keeps the seam."""
from __future__ import annotations
import os

def _langgraph():
    if os.environ.get("FORGE_GRAPH", "local") != "langgraph":
        return None
    try:
        import langgraph  # noqa
        return langgraph
    except Exception:
        return None

def run_ordered(tasks: list[str], deps: list[tuple[str, str]], fn) -> list[str]:
    """Execute fn(name) for each task in topo order. Returns execution order."""
    from .dag import order
    if _langgraph() is None:
        ordered = order(tasks, deps)
        for n in ordered:
            fn(n)
        return ordered
    return _run_langgraph(tasks, deps, fn)

def _run_langgraph(tasks, deps, fn) -> list[str]:
    from langgraph.graph import StateGraph, START, END
    from typing import TypedDict

    class S(TypedDict):
        done: list

    g = StateGraph(S)
    succ: dict[str, list[str]] = {t: [] for t in tasks}
    pred: dict[str, list[str]] = {t: [] for t in tasks}
    for b, a in deps:
        succ[b].append(a)
        pred[a].append(b)

    def mk(n):
        def node(state: S):
            fn(n)
            return {"done": state.get("done", []) + [n]}
        return node

    for t in tasks:
        g.add_node(t, mk(t))
    for t in tasks:
        if not pred[t]:
            g.add_edge(START, t)
        if not succ[t]:
            g.add_edge(t, END)
    for b, a in deps:
        g.add_edge(b, a)
    compiled = g.compile()
    out = compiled.invoke({"done": []})
    return list(out.get("done", []))

def backend_name() -> str:
    return "langgraph" if _langgraph() is not None else "local"
