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
