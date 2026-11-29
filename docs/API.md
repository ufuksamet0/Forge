# API — Forge (base :8090, problem-details + X-Request-ID)

| Method/Path | Auth | Codes |
|---|---|---|
| GET /healthz /readyz /metrics | none | 200 |
| POST /projects, POST /projects/{id}/import | projects (bootstrap 1st) | 201/400/401/404/422 |
| POST /plans (DAG validate) | projects | 201/400/404/422(cycle) |
| POST /plans/{id}/approve | manage | 200/403/404/409 |
| POST /runs (idempotent) → 202 + bg worker | projects | 202/404/409 |
| GET /runs/{id}, POST cancel/resume, GET events | key for mutating | 200/404/409 |
| POST /sandboxes, GET /sandboxes/{id}/logs | projects | 201/422/503 |
| GET /runs/{id}/changeset, GET /changesets/{id}, POST approve | approve=manage | 200/403/404/409(conflict/tests) |
| POST /index/jobs, POST /context/search | projects | 201/200 |
| POST /tests/runs, GET /tests/runs/{id} | projects | 200/201/422 |
| POST /keys (bootstrap owner), GET/DELETE | manage after bootstrap | 201/200/204/403 |
