# 02-Forge — eksik ve doğrulama envanteri

Bu kayıt uygulama sırasında güncellenir. Aşağıdaki metin eşleşmeleri tek başına hata kanıtı değildir; test veya demo profilinde bilinçli kullanılan örnekler de bulunabilir.

## İncelenen ürün eksikleri

- [ ] İptal sırasında SQLite yazma kilidi
- [ ] Gerçek sağlayıcıyla görev önerisi
- [ ] Docker yokken host üzerinde sessiz çalıştırma
- [ ] İzole test yürütme ve aynı commit için merge kapısı
- [ ] Tarayıcıdan proje/plan/run/review akışı

## Kaynakta incelenecek işaretler

- `scripts/bench.py:22` — `fx = "/Users/ufuksamet/Desktop/CV/02-Forge/fixtures/demo-repo"`
- `scripts/bench_matrix.py:2` — `"""20-task reproducible bench matrix (local-demo, no paid deps).`
- `scripts/bench_matrix.py:25` — `fx = "/Users/ufuksamet/Desktop/CV/02-Forge/fixtures/demo-repo"`
- `services/api/app/models.py:52` — `status: Mapped[str] = mapped_column(String, nullable=False, default="queued")`
- `services/api/app/models.py:72` — `status: Mapped[str] = mapped_column(String, nullable=False, default="queued")  # queued|running|succeeded|failed|cancelled|paused`
- `services/api/app/models.py:82` — `status: Mapped[str] = mapped_column(String, nullable=False, default="queued")`
- `services/api/app/models.py:153` — `status: Mapped[str] = mapped_column(String, nullable=False, default="queued")`
- `services/api/app/models.py:162` — `status: Mapped[str] = mapped_column(String, nullable=False, default="queued")  # queued|passed|failed`
- `services/api/app/ai_client.py:32` — `return os.getenv('AI_MODE', 'demo') == 'provider'`
- `services/api/app/routers/runs_sandbox.py:229` — `_emit(s, run.id, "queued", {})`
- `services/api/app/routers/runs_sandbox.py:234` — `return ok({"id": run.id, "status": "queued"}, c, 202)`
- `services/api/app/routers/runs_sandbox.py:255` — `if run.status not in ("queued", "running"):`
- `services/api/app/routers/runs_sandbox.py:274` — `run.status, run.failure = "queued", ""`
- `services/api/app/routers/runs_sandbox.py:280` — `return ok({"id": rid, "status": "queued", "resumed": True}, c, 202)`
- `services/api/app/routers/replay_auth.py:149` — `"queued": s.query(models.Run).filter_by(status="queued").count(),`
- `services/api/app/engine/embed.py:1` — `"""Deterministic SYNTHETIC embeddings for local demo (clearly labeled, not a real model).`
- `services/api/app/engine/embed.py:7` — `h = hashlib.sha256(b"forge-demo-embed:" + text.encode()).digest()`
- `services/api/app/engine/graph.py:3` — `Temporal server integration queued (no server here); interface keeps the seam."""`
- `services/api/app/engine/dag.py:1` — `"""DAG engine: topo order, cycle rejection. LangGraph adapter queued behind this interface."""`
- `services/api/app/engine/agents.py:1` — `"""Local-demo agent roles. Typed tools: echo | write | run. Bounded iterations.`
- `services/api/app/engine/agents.py:2` — `Real LLM agents queued (no creds here); this adapter is deterministic and labeled."""`
- `services/api/app/engine/ollama.py:2` — `stub-verified via httptest-style server in tests. Never faked as live."""`
- `services/api/app/engine/ollama.py:32` — `"""Minimal stub for tests (no external deps)."""`
- `services/api/tests/test_ollama.py:9` — `body = j.dumps({"models": [{"name": "stub-llm"}]}).encode()`
- `services/api/tests/test_ollama.py:43` — `assert _with_base(url, ollama.tags) == ["stub-llm"]`
- `services/api/tests/test_ollama.py:47` — `out = _with_base(url, ollama.chat, "stub-llm", "hi")`
- `services/api/tests/test_embed.py:14` — `# Synthetic hash vectors carry NO paraphrase semantics (SHA256 avalanche) —`
- `services/api/tests/test_embed.py:16` — `# Real embedding adapter queued. Exact text must be distance ~0 nearest.`
