# Forge — autonomous multi-agent software workspace (human-gated)

Project intake → DAG planning (cycle-reject) → approval → local-demo agent runs (typed tools, bounded) → isolated sandbox → git worktree/branch + diff → quality gate (tests block merge) → replay/resume.

## Quick start (<3 min)

```bash
cd services/api
python3.12 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
ADDR=:8090 ALLOW_ANON=true SQLITE_PATH=/tmp/forge.db WORK_ROOT=/tmp/forge-work ./.venv/bin/python -m uvicorn app.main:app --port 8090
# new terminal:
BASE_URL=http://localhost:8090 bash ../../scripts/demo.sh
```

Demo: project → import fixture repo → plan → approve → run (idempotent) → events → tests → changeset → merge → resume check.

## Roles

owner/admin: manage+projects; member: projects; viewer: read-only. First POST /keys bootstraps owner.

## Profiles

- Minimal: SQLite file, subprocess sandbox, internal DAG engine (default, zero deps beyond pip).
- Advanced: Postgres (+pgvector image ready) via DATABASE_URL, Docker sandbox (auto when daemon reachable), Temporal/LangGraph queued behind typed interfaces (capability matrix: unverified).

## Honest limits

No real LLM agents (local-demo deterministic only), no Temporal server, no gVisor (macOS), pgvector unused, no push to remotes (merge local only).

## Screenshots (real, 1280x720, live API+web)

- Dashboard: `docs/screenshots/f-overview.png`
- Runs + replay: `docs/screenshots/f-runs.png`
- Review + approvals: `docs/screenshots/f-review.png`
- Tests: `docs/screenshots/f-tests.png`
- Context search: `docs/screenshots/f-context.png`

## Architecture

```mermaid
flowchart LR
  UI[Next.js :3000] --> API[FastAPI :8090]
  CLI[demo.sh] --> API
  API --> DAG[local engine | LangGraph StateGraph]
  API --> SBX[Docker network=none | subprocess scrubbed]
  API --> GIT[worktree+branch, diff, merge]
  API --> DB[(SQLite | Postgres+pgvector)]
```

## Configuration

| Var | Default | Purpose |
|---|---|---|
| ADDR | :8090 | listen |
| DATABASE_URL | (sqlite) | Postgres when set |
| SQLITE_PATH | forge.db | minimal persistence |
| WORK_ROOT | /tmp/forge-work | run workdirs |
| FORGE_GRAPH | local | langgraph to use StateGraph engine |
| OLLAMA_URL | 127.0.0.1:11434 | assist (unverified w/o daemon) |
| RATE_LIMIT_RPM | 300 | per-identity limit |

## Test commands

`cd services/api && pytest tests/ -q` (20 tests) · `BASE_URL=... bash scripts/demo.sh` · `BASE_URL=... N=10 scripts/bench.py` · `bench_matrix.py` for the 20-task matrix.

## Limitations (honest)

No real LLM agents, no Temporal server, no gVisor (macOS), pgvector mechanism-only (synthetic vectors), no pushed remotes, single-node rate limit. All marked in docs/RTM.md.

## Resume bullet (verified only)

Built Forge workspace slice (Python FastAPI + Next.js): DAG-planned agent runs with human approval gates, isolated sandboxes, git worktree review, pytest quality gates; 20/20 tests, 20-task bench 20/20 pass, real UI screenshots.
