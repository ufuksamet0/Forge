# RTM — Forge (§04/§08 → impl → test → status)
| Intake/import+baseline | routers/projects_plans + gitops | test e2e | verified |
| Planning DAG/cycle/estimate + approval | dag.order + approve gate | test_cycle_rejected | verified |
| Runs idempotent/cancel/resume | routers/runs_sandbox bg threads | e2e+cancel+resume tests | verified |
| Sandbox scrub/traversal/quotas | sandbox.py | test_secret_and_path_blocked | verified (docker preferred, subprocess fallback) |
| Git worktree/diff/conflict/approval | gitops.py | e2e + conflict path (code) | verified happy-path; conflict e2e queued |
| Context index/search | contextx.py | live (demo) | verified line-fallback; tree-sitter queued |
| Quality gate blocks merge | quality.py + approve check | test_failed_tests_block_merge | verified |
| Replay/resume no-dup | events+checkpoints, skip-succeeded | e2e | verified |
| Keys/roles | auth + deps | e2e bootstrap | verified |
| LangGraph runner seam | graph.py local/StateGraph + _execute wiring | unit + langgraph demo run | verified where installed |
| pgvector semantic mechanism | 002 + embed + search | live 3/3 + ranked | verified plumbing; semantic quality synthetic-limited |
| Ollama adapter + assist | ollama.py + /plans/assist | stub tests + live 501 | verified (no daemon) |
| Temporal server / real LLM / gVisor / Tauri | — | — | unverified, queued |
| PG wiring | DATABASE_URL + 001_init.sql | ephemeral PG demo + restart | verified |
| Docker sandbox | docker run network=none | live backend=docker | verified (gVisor N/A macOS) |
| Backup export/import + artifacts | /admin/* + artifact endpoint | test + live | verified |
| Rate limit/headers/body-cap | main.py middleware | test_sec (3) | verified |
| Backup/restore | backup.sh + admin export/import | live 18/18 | verified |
| Bench | bench.py N=10 | p50 529.5 p95 533.6 | measured single-host |
