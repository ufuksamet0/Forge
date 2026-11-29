import os
from app.engine import graph

def test_local_runner_order():
    seen = []
    out = graph.run_ordered(["a", "b", "c"], [("a", "b"), ("b", "c")], seen.append)
    assert out == ["a", "b", "c"] and seen == ["a", "b", "c"]

def test_local_runner_cycle():
    import pytest
    with pytest.raises(ValueError, match="cyclic"):
        graph.run_ordered(["a", "b"], [("a", "b"), ("b", "a")], lambda n: None)

def test_langgraph_runner_if_available():
    os.environ["FORGE_GRAPH"] = "langgraph"
    try:
        seen = []
        out = graph.run_ordered(["a", "b", "c"], [("a", "b"), ("b", "c")], seen.append)
        assert out == ["a", "b", "c"] and seen == ["a", "b", "c"]
        assert graph.backend_name() == "langgraph"
    finally:
        os.environ.pop("FORGE_GRAPH", None)
    assert graph.backend_name() == "local"
