#!/bin/bash
# Forge E2E (<3 min): intake → plan → approve → run → events → tests → changeset → merge.
set -euo pipefail
BASE="${BASE_URL:-http://localhost:8090}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
echo "== health =="; curl -sf "$BASE/healthz"; echo
KEY_JSON=$(curl -sf -X POST "$BASE/keys" -H 'Content-Type: application/json' -d '{"name":"demo-owner"}' || true)
echo "$KEY_JSON" | head -c 160; echo
KEY=$(echo "$KEY_JSON" | python3 -c "import sys,json;print(json.load(sys.stdin).get('api_key',''))" 2>/dev/null || true)
if [ -z "${KEY:-}" ]; then echo "(keys exist, using existing owner is manual)"; exit 1; fi
H=(-H "X-API-Key: $KEY" -H 'Content-Type: application/json')
REPO=$(mktemp -d)/repo; mkdir -p "$REPO"
cp -r "$ROOT/fixtures/demo-repo/." "$REPO"/
git -C "$REPO" init -q; git -C "$REPO" config user.email t@t; git -C "$REPO" config user.name t
git -C "$REPO" add .; git -C "$REPO" commit -qm init
echo "== project =="; PROJ=$(curl -sf -X POST "$BASE/projects" "${H[@]}" -d '{"name":"demo"}'); echo "$PROJ"; PID=$(echo "$PROJ" | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
echo "== import =="; curl -sf -X POST "$BASE/projects/$PID/import" "${H[@]}" -d "{\"path\":\"$REPO\",\"requirements\":[\"ship\"]}"; echo
echo "== plan =="; PLAN=$(curl -sf -X POST "$BASE/plans" "${H[@]}" -d "{\"project_id\":\"$PID\",\"tasks\":[{\"name\":\"lint\",\"kind\":\"echo\",\"payload\":{\"text\":\"lint ok\"}},{\"name\":\"test\",\"kind\":\"run\",\"payload\":{\"cmd\":[\"python3\",\"-m\",\"pytest\",\"-q\",\"tests\"]}},{\"name\":\"note\",\"kind\":\"write\",\"payload\":{\"path\":\"note.txt\",\"content\":\"hi\"}}],\"deps\":[[\"lint\",\"test\"],[\"test\",\"note\"]]}"); echo "$PLAN" | head -c 300; echo; PLID=$(echo "$PLAN" | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
echo "== approve =="; curl -sf -X POST "$BASE/plans/$PLID/approve" "${H[@]}" -d '{"approve":true}'; echo
echo "== run =="; RUN=$(curl -sf -X POST "$BASE/runs" "${H[@]}" -d "{\"plan_id\":\"$PLID\",\"idempotency_key\":\"demo1\"}"); echo "$RUN"; RID=$(echo "$RUN" | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
for i in $(seq 1 60); do ST=$(curl -sf "$BASE/runs/$RID" "${H[@]}" | python3 -c "import sys,json;print(json.load(sys.stdin)['status'])"); echo "status=$ST"; [ "$ST" = succeeded ] && break; [ "$ST" = failed ] && break; sleep 2; done
echo "== events =="; curl -sf "$BASE/runs/$RID/events" "${H[@]}" | head -c 400; echo
echo "== tests =="; curl -sf -X POST "$BASE/tests/runs" "${H[@]}" -d "{\"run_id\":\"$RID\",\"path\":\"$REPO/tests\"}"; echo
echo "== changeset+merge =="; CSID=$(curl -sf "$BASE/runs/$RID/changeset" "${H[@]}" | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])"); echo "changeset=$CSID"; curl -sf "$BASE/changesets/$CSID" "${H[@]}" | head -c 400; echo; curl -sf -X POST "$BASE/changesets/$CSID/approve" "${H[@]}" -d '{"approve":true}'; echo
echo DEMO_OK
