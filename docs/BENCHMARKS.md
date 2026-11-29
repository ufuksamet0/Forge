# BENCHMARKS — Forge. Engineering goal: 20 reproducible coding tasks; report pass rate, interventions, cost, duration, violations vs single-agent baseline. Method: record hardware/OS/versions/dataset + raw output. No fabrication — runs recorded here with provenance.

## Phase 5 run (2026-11-29, Apple M2/8GB, macOS 27.2, py3.12 venv)
- `scripts/bench.py` N=10 sequential full runs (3-task plan, fixture repo): n=10 min=514.9ms p50=529.5ms p95=533.6ms p99=533.6ms max=533.6ms (docs/evidence/bench-forge.json + provenance-forge.txt).
- Single host, no paid deps. Repro: fresh sqlite + `BASE_URL=... N=10 OUT=... scripts/bench.py`.
