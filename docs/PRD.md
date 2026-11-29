# PRD — Forge

Mission: human-gated multi-agent coding workspace. Users: technical evaluators, early adopters.
Demo (<3min, no paid creds): project → import fixture repo → DAG plan → approve → local-demo run → events → pytest gate → changeset merge.
Verified now: intake, planning (cycle reject), runs (idempotent, cancellable, resumable), sandbox (docker/subprocess, scrubbed env), git (worktree/branch/diff/conflict-pause/approval merge), context index/search, quality gate (failures block merge), replay, keys/roles.
Deferred: real LLM agents, Temporal server, LangGraph, gVisor, pgvector, Tauri, push to remotes.
Licenses: FastAPI/uvicorn/SQLAlchemy/pydantic (BSD/MIT/Apache-2.0), Next.js MIT — all permissive.
