"""Deterministic SYNTHETIC embeddings for local demo (clearly labeled, not a real model).
SHA256 -> 8 floats in [-1,1]. Used for pgvector cosine search when PG available;
SQLite path keeps substring search. Never presented as model quality."""
import hashlib

def embed(text: str) -> list[float]:
    h = hashlib.sha256(b"forge-demo-embed:" + text.encode()).digest()
    out = []
    for i in range(8):
        v = h[i*2] * 256 + h[i*2+1]
        out.append(v / 32767.5 - 1.0)
    return out

def cosine(a: list[float], b: list[float]) -> float:
    import math
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a)) or 1.0
    nb = math.sqrt(sum(y*y for y in b)) or 1.0
    return dot / (na * nb)
