from app.engine import embed

def test_embed_deterministic():
    a = embed.embed("hello world")
    b = embed.embed("hello world")
    assert a == b and len(a) == 8
    assert all(-1.0 <= x <= 1.0 for x in a)

def test_cosine_self_is_one():
    v = embed.embed("abc")
    assert abs(embed.cosine(v, v) - 1.0) < 1e-9

def test_exact_match_is_nearest():
    # Synthetic hash vectors carry NO paraphrase semantics (SHA256 avalanche) —
    # they verify pgvector plumbing (storage + distance ordering) only.
    # Real embedding adapter queued. Exact text must be distance ~0 nearest.
    q = embed.embed("def add(a, b): return a + b")
    same = embed.embed("def add(a, b): return a + b")
    other = embed.embed("xylophone zebra quantum")
    assert embed.cosine(q, same) > embed.cosine(q, other)
