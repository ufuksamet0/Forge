# ARCHITECTURE — Forge

```mermaid
flowchart LR
  UI[Next.js] --> API[FastAPI monolith :8090]
  CLI[demo.sh] --> API
  API --> DAG[internal/engine/dag]
  API --> RUN[background worker threads]
  RUN --> SBX[docker network=none | subprocess scrubbed]
  RUN --> GIT[worktree+branch, diff, merge]
  API --> CTX[index/search]
  API --> Q[pytest gate]
  API --> DB[(SQLite file | Postgres)]
```
Trust: internet → API (keys, scopes, validation, audit) → sandbox (no secrets, no docker.sock, quotas) → repo worktree only. Future: Temporal/LangGraph behind Graph/Workflow interfaces.
Tradeoffs: threads (not Temporal) for cancellable runs — GIL fine for IO-bound orchestration; SQLite WAL for single-node; memory-fallback chunker when tree-sitter packs absent.
