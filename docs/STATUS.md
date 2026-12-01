# Forge — STATUS

> Sequential rule: 01-NexusAI RELEASED v0.6.0. 02-Forge ACTIVE. 03-Sentinel..10-Aegis BLOCKED until 02 sign-off.

## Current phase: Phase 0 → Phase 1 (2026-11-29)

Spec: `02-forge.md` (122 lines) — authoritative. Repo was empty except spec.

## Environment (actual)

- python3.12.14 + pip 26.2.1 — venv for api.
- node (v26.5.0 per sys; v22.23.3 in other shell — record both, use active).
- git 2.54.0 Apple Git. docker Engine 29.9.0 via colima, daemon reachable (`bot-database-1` foreign, untouched).
- gVisor: NOT available on macOS — sandbox uses Docker (preferred) or subprocess fallback; gVisor marked unsupported.

## Scope cut (vertical slice, <3min, no paid creds)

1. Intake: create project + import fixture repo (baseline commit recorded).
2. Planning: requirements → DAG (cycle reject) + budget estimate + approval gate.
3. Agent runtime: local-demo roles (architect/backend/qa/reviewer) with typed tool calls (echo/write/run), bounded iterations, persisted steps.
4. Sandbox: per-task isolated dir, env scrub (no host secrets), timeout/quotas, default-deny egress (Docker network=none; subprocess fallback documents macOS limits).
5. Git: worktree + task branch per run, diff/changeset, merge-conflict pause, approval before merge.
6. Context: syntax-aware chunk index (tree-sitter when installed, line-fallback otherwise), secret/ignore exclusion, commit provenance.
7. Quality gate: run fixture pytest; failures block completion; artifacts captured.
8. Replay: ordered events + checkpoints; resume without duplicate side effects (idempotency keys).

## Architecture (modular monolith first)

- `services/api` FastAPI monolith (routers per module) + internal worker (asyncio+threads). Temporal/LangGraph: queued adapters behind typed interfaces (Graph/Workflow), NOT silently emulated — internal engines now, capability matrix marks Temporal/LangGraph unverified.
- Persistence: SQLite file default (zero-dep local), Postgres (+pgvector when available) advanced profile. Migrations for PG; SQLAlchemy metadata creates SQLite.
- Web: Next.js + Monaco/xterm (dynamic import), dashboard/runs/review/tests pages.

## Gates

- [ ] P1 scaffold + CI + config + persistence + keys. Gate: pytest green.
- [ ] P2 vertical slice E2E demo.sh green.
- [ ] P3 remaining in dependency order. P4 real providers/HW. P5 a11y/perf/sec/backup. P6 bench+shots+release.

## Phase 2 CLOSED (2026-11-29)

- `pytest tests/ -q` → 7 passed (dag cycle, e2e+replay+idempotent+resume-409, unapproved-blocked, secret/path/network blocks, cancel-kills, failed-tests-block-merge, problem envelope).
- Live E2E `scripts/demo.sh` → DEMO_OK: project → import (baseline commit) → plan (est 8c) → approve → run succeeded → events (9 seq) → tests passed → changeset merged.
- Fixes during phase: run.id flush before events; SQLite WAL+busy_timeout for thread writes; _finalize_changeset commit; quality runner cwd=repo-root (conftest loads); fixture conftest.py; POST /runs/{id}/changeset endpoint; demo.sh ROOT-relative fixture path.
- Web: tsc clean, `npm run build` ok (/, /runs, /review, /tests).
- PG: 001_init.sql 26 CREATEs → 23 tables on pgvector:pg17 ephemeral; compose config valid (both docker-compose and docker compose).
- Remaining: Phase 3 (PG wiring verify, docker-sandbox e2e, artifacts download, backup export/import, web shots), Phase 4 (LLM/Temporal/LangGraph), Phase 5 (a11y/perf/sec), Phase 6 (20-task bench, shots, recording, release).
- 03-Sentinel..10-Aegis BLOCKED until 02 sign-off.

## Phase 3 progress (2026-11-29)
- psycopg2-binary added (PG driver was missing — honest gap, fixed).
- PG wiring VERIFIED: ephemeral pgvector:pg17, 001_init.sql 26 CREATEs; full demo.sh on DATABASE_URL → DEMO_OK (tests passed → merged); PG counts 1/1/1/3/1/1/1; restart → bootstrap 401 (keys persisted).
- Docker sandbox VERIFIED: POST /sandboxes echo → backend docker, exit 0 (image pulled on demand).
- New: GET /runs/{id}/changeset, GET /tests/runs/{id}/artifact (attachment), GET/POST /admin/export+import (manage). Tests 8/8 green.
- Remaining: web build+shots (running), docs close.

## Phase 3 CLOSED (2026-11-29)
- 8 pytest green (added artifact-download + export/import/member-403 test).
- PG e2e on pgvector:pg17 + restart persistence; docker sandbox backend=docker live.
- Web: context page (provenance search) added, build ok (/, /runs, /review, /tests, /context), 5 real screenshots (docs/screenshots/f-*.png, 1280x720, live API).
- OpenAPI + README + CHANGELOG updated (0.3.0).
- Remaining: Phase 4 (LLM/Temporal/LangGraph/pgvector-semantic), Phase 5 (a11y/perf/sec/backup), Phase 6 (20-task bench, demo recording, release).

## Phase 4 CLOSED (2026-11-29)
- pgvector 0.8.7 verified: 002_vectors.sql, synthetic 8-dim embeddings (deterministic), _store_embeddings (fixed ::vector CAST + insert-order bugs), semantic search exact-match verified live (3/3 embedded, cosine-ranked). LIMIT documented: hash vectors carry no paraphrase semantics (test asserts exact-match only); real embedding adapter queued.
- LangGraph 1.2.24 installed + graph.py seam (local default, StateGraph when FORGE_GRAPH=langgraph): 3 unit tests pass; run execution refactored to _do_task (terminal/no-dup guards); forge tests 17/17 on local AND langgraph-backed e2e/cancel subset; full demo.sh DEMO_OK + merged on langgraph backend.
- Ollama adapter (tags/chat/available/probe, stub-verified 3 tests); POST /plans/assist → 501 live-verified (no daemon; never faked).
- Temporal: interface seam kept (graph runner), server integration queued (no server here) — explicit.
- Remaining: Phase 5 (a11y/perf/sec/backup), Phase 6 (20-task bench, shots, recording, release).

## Phase 5 CLOSED (2026-11-29)
- Rate limit (300rpm/40 burst, per-identity, 429+Retry-After) + CSP/Permissions-Policy headers + 5MB body cap (413); 3 sec tests green.
- Full suite 20/20 green. Bench N=10: p50 529.5ms p95 533.6ms.
- Backup: backup.sh (sqlite copy + /admin/export) + restore verified 18/18 rows, runs:1 after import. PG dump via server-image binary (documented).
- Deps: pip check clean; freeze recorded (fastapi 0.115, sqlalchemy 2.0.35, langgraph 1.2.24, psycopg2-binary added for PG).
- Web: tsc clean, build ok (5 routes incl. context). lint via next skipped (interactive, documented).
- Remaining honest gaps: OIDC, OTel export, Temporal server, real LLM/embeddings, Redis-cluster/NATS-JS durability, multi-host bench, screenshots already taken Phase 3 (5 shots), demo recording, release tag → Phase 6.

## Phase 6 CLOSED (2026-11-29) — RELEASE v0.6.0
- 20-task matrix: 20/20 pass, plan 1538ms vs baseline 2751ms, 2 interventions, 50c est, 2 violations blocked (evidence/bench-matrix.json).
- README: screenshots+arch+config+resume bullet. DEMO_SCRIPT (90s), INTERVIEW, RELEASE notes.
- Final gates: 20 pytest ok, demo DEMO_OK (merged), web build ok, 5 real screenshots.
- 02-Forge DONE per feasible acceptance. 03-Sentinel UNBLOCKED on sign-off.

## AI + Motion pass (2026-12-01)
- AI provider: CV/AIprovider.md via scripts/ai_env.sh (AI_BASE_URL/AI_API_KEY/AI_MODEL, secret never in code). Live provider: Muse Spark 1.2 Contributor at https://api.meta.ai/v1; stub fallback labeled.
- MotionUI: 120-200ms ease-out utilities + prefers-reduced-motion support (web _product/product.css or native Motion.swift for 09-Aura).

## Test env note (2026-12-01)
- `pytest` must run with `services/api/.venv/bin/python` (has langgraph 1.2.24 + deps); system python3 lacks them so `test_langgraph_runner_if_available` falls back to local. Verified: venv `23 passed`.

## Full-plan pass (2026-12-01) — backend/UI/bench, stub-safe
- Assist: `tests/test_assist.py` (empty goal 422; no-provider+no-ollama honest 503 with X-Request-ID). Live provider path unchanged, recorded blocked-pending-key (upstream 401 on 01's key).
- MotionUI: `apps/web/app/_product/product.css` += `fg-*` utilities (fade-up/shimmer/pulse/step, 120-200ms + reduced-motion). `npm run build` ok.
- Bench: `docs/evidence/bench-forge-2026-12-01.json` N=10 p50 516.8ms p95 519.2ms (echo+pytest+write plan, trusted-local sandbox).
- Fix (harness): `scripts/bench.py` + `bench_matrix.py` passed key as `body` positional (`api("GET",url,key)` -> header missing -> 401); now `api("GET",url,None,key)`. Product needed no change (TestClient proved GET 200).

## Full-pass fixups (2026-12-01)
- Assist tests isolated engine (own sqlite via monkeypatched Session/engine/SessMaker) — suite 25 passed (was order-dependent: shared singleton engine + stale WAL).
- `_clean` now removes -wal/-shm/-journal too (stale WAL poisoned reruns).
- Bench harness bug fixed (`api("GET",url,None,key)`), evidence `bench-forge-2026-12-01.json` N=10 p50 516.8ms p95 519.2ms.
- MotionUI `fg-*` + web build ok. Live assist recorded blocked-pending-key.
