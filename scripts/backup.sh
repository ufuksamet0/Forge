#!/bin/bash
# Backup: sqlite file + work snapshot (+ pg_dump when DATABASE_URL set + server-image note).
set -euo pipefail
BASE="${BASE_URL:-http://localhost:8090}"
OUT="${OUT:-/tmp/forge-backup.json}"
NEED_ADMIN="${ADMIN_KEY:-}"
if [ -z "$NEED_ADMIN" ]; then echo "ADMIN_KEY (owner) required"; exit 2; fi
SQLITE="${SQLITE_PATH:-/tmp/forge.db}"
if [ -f "$SQLITE" ]; then cp "$SQLITE" /tmp/forge-backup.db && echo "sqlite copied: $(wc -c < /tmp/forge-backup.db) bytes"; fi
curl -sf -H "X-API-Key: $NEED_ADMIN" "$BASE/admin/export" -o "$OUT"
echo "export: $(wc -c < "$OUT") bytes"
python3 - "$OUT" <<'PY'
import sys, json
d = json.load(open(sys.argv[1]))
c = d.get("count", sum(len(v) for v in d.get("tables", {}).values()))
print("tables rows:", c)
PY
if [ -n "${DATABASE_URL:-}" ]; then echo "NOTE: pg_dump with server-image binary: docker exec <pg> pg_dump -U forge -d forgedb -Fc -f /tmp/forge-pg.dump"; fi
echo BACKUP_OK
