# BENCHMARKS — Forge. Engineering goal: 20 reproducible coding tasks; report pass rate, interventions, cost, duration, violations vs single-agent baseline. Method: record hardware/OS/versions/dataset + raw output. No fabrication — runs recorded here with provenance.

## Phase 5 run (2026-11-29, Apple M2/8GB, macOS 27.2, py3.12 venv)
- `scripts/bench.py` N=10 sequential full runs (3-task plan, fixture repo): n=10 min=514.9ms p50=529.5ms p95=533.6ms p99=533.6ms max=533.6ms (docs/evidence/bench-forge.json + provenance-forge.txt).
- Single host, no paid deps. Repro: fresh sqlite + `BASE_URL=... N=10 OUT=... scripts/bench.py`.

## Phase 6 matrix (2026-11-29, Apple M2/8GB, macOS 27.2, py3.12 venv)
- `scripts/bench_matrix.py` 20 tasks (8 echo/6 write/6 pytest, linear chain, 1 fixture repo): pass=true (20/20), plan_ms=1538.4 (single DAG run), baseline_ms=2751.3 (20 ad-hoc calls), human_interventions=2 (plan+merge approvals), est_cost_cents=50, violations_blocked=2 (curl-tool + cyclic plan), engine=local-dag. Raw: docs/evidence/bench-matrix.json.
- Baseline = same 20 tools via ad-hoc /sandboxes (no DAG). DAG run faster (amortized HTTP overhead).
