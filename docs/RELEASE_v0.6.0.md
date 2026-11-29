# Release v0.6.0 — Forge (2026-11-29)

Working slice: intake → DAG planning → approval → agent runs (local-demo, LangGraph-capable) → sandbox (docker/subprocess) → git review → quality gate → replay/resume + backup.

## Verify

- `cd services/api && pytest tests/ -q` → 20 passed.
- `BASE_URL=http://localhost:8090 bash scripts/demo.sh` → DEMO_OK (merged).
- `bench_matrix.py` 20 tasks → 20/20 pass (docs/evidence/bench-matrix.json).
- Web: `npm run build` ok (/, /runs, /review, /tests, /context); tsc clean; 5 real screenshots.
- PG: 001 (+002 vectors) on pgvector:pg17; docker sandbox backend=docker live.

## Deploy

Minimal: `pip install -r requirements.txt` + `uvicorn app.main:app`. Advanced: `docker-compose -f infra/docker-compose.yml up -d` + DATABASE_URL. See .env.example.

## Honest limits

No real LLM/Temporal server/gVisor/pushed remotes; pgvector plumbing only (synthetic vectors); single-node limits; video = 90s script (docs/DEMO_SCRIPT.md), not a video file.
