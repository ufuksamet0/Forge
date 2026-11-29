# Demo script — Forge (90 seconds)

Total 90s. Prereq: `SQLITE_PATH=/tmp/forge.db WORK_ROOT=/tmp/forge-work uvicorn app.main:app --port 8090`. No paid creds.

| t | Action | Command / screen | Expected |
|---|---|---|---|
| 0–10s | Project + import | `POST /projects`, `POST /projects/{id}/import` (fixture repo) | baseline commit recorded |
| 10–25s | DAG plan | `POST /plans` (lint→test→note + deps) → estimate 8¢ | topo order; cycle demo → 422 |
| 25–35s | Approve | `POST /plans/{id}/approve` | human gate; unapproved run → 409 |
| 35–60s | CHALLENGE: run + cancel-resume | `POST /runs` (202 bg), `GET /runs/{id}`, `events` | steps with roles, checkpoints; cancel kills subprocess; resume skips done |
| 60–75s | FAILURE/RECOVERY: quality gate | `POST /tests/runs` (fail → approve 409 blocked) then pass → approve → merged | failed tests block merge; conflict pauses |
| 75–90s | Observability + backup | `/metrics`, `/runs/{id}/events`, `backup.sh` | counters, replay, export JSON |

Unattended: `scripts/demo.sh` → DEMO_OK. Evidence: `docs/evidence/demo-*.log`, screenshots `docs/screenshots/f-*.png`.
