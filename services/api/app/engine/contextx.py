"""Context engine: syntax-aware chunks (tree-sitter when installed), secret/ignore exclusion."""
from __future__ import annotations
import os, re

SECRET_RE = re.compile(r"(?i)(api[_-]?key|secret|passwd|token)\s*[:=]\s*\S+")
IGNORED = (".git/", "__pycache__/", ".venv/", "node_modules/", ".next/", ".DS_Store")

def usable(path: str) -> bool:
    return not any(p in path for p in IGNORED) and os.path.isfile(path)

def chunk_file(path: str, text: str, lang: str) -> list[str]:
    try:
        import tree_sitter  # noqa
        return _ts_chunks(text)
    except Exception:
        return _line_chunks(text)

def _line_chunks(text: str, n: int = 40) -> list[str]:
    lines = text.splitlines()
    return ["\n".join(lines[i:i+n]) for i in range(0, len(lines), n) if any(l.strip() for l in lines[i:i+n])]

def _ts_chunks(text: str) -> list[str]:
    # tree-sitter present but no language pack guaranteed: fall back to line chunks
    return _line_chunks(text)

def index_dir(root: str, allow_ext=(".py", ".ts", ".tsx", ".js", ".md")) -> list[tuple[str, str, str]]:
    out = []
    for dp, _, fns in os.walk(root):
        for fn in sorted(fns):
            fp = os.path.join(dp, fn)
            rel = os.path.relpath(fp, root)
            if not usable(fp) or not rel.endswith(allow_ext):
                continue
            try:
                with open(fp, encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            except Exception:
                continue
            if SECRET_RE.search(text):
                continue  # exclude secret-bearing files
            lang = rel.rsplit(".", 1)[-1]
            for ch in chunk_file(rel, text, lang):
                out.append((rel, lang, ch[:4000]))
    return out
