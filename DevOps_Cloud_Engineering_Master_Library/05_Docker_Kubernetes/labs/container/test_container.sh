#!/usr/bin/env bash
# Starts the compose project, proves behaviour and limits, removes everything. Needs docker compose and the image wallet-api:1.0.0. About 40 seconds.
set -euo pipefail
cd "$(dirname "$0")"; E=$(mktemp); printf 'DB_PASSWORD=%s\nCALLBACK_SECRET=%s\n' "$(openssl rand -hex 12)" "$(openssl rand -hex 12)" > "$E"
dc() { docker compose --env-file "$E" --progress quiet "$@"; }; trap 'dc down -v; rm -f "$E"' EXIT
step() { printf '\n=== %s\n' "$*"; }; q() { curl -s --noproxy '*' -m 10 "http://127.0.0.1:8088$1" "${@:2}"; echo; }
dc up -d --wait; step "1. all services are healthy"; dc ps --format '{{.Service}} {{.Status}}'
step "2. a payment, and the same payment again"; for _ in 1 2; do q /v1/transactions -H 'Idempotency-Key: demo-1' -H 'Content-Type: application/json' -d '{"src":100,"dst":101,"amount":25}'; done; q /v1/wallets/100
step "3. limits of the container"; A=$(dc ps -q api); docker exec "$A" python3 -c "import os; print('user', os.getuid())"
docker exec "$A" python3 -c "open('/app/x','w')" 2>&1 | tail -1 || true; docker exec "$A" python3 -c "import socket; socket.create_connection(('db',5432),2); print('database: reachable')"
docker exec "$(dc ps -q web)" sh -c 'nc -z -w2 db 5432 2>/dev/null && echo "web server reaches the database: BAD" || echo "web server cannot reach the database"'
step "4. the database container is deleted, the data stays in the volume"; dc rm -sf db >/dev/null; sleep 1; q /health/ready -o /dev/null -w 'ready while the database is away: HTTP %{http_code}'; dc up -d --wait db; sleep 2; q /v1/wallets/100
step "5. a process in the container needs too much memory"; docker run --rm --name lab-oom -m 64m --memory-swap 64m wallet-api:1.0.0 python3 -c "x=bytearray(200_000_000)" || echo "exit code $? (128 + 9 = killed)"
step "6. clean stop"; T=$(date +%s%N); docker stop -t 30 "$A" >/dev/null; echo "stopped in $((($(date +%s%N) - T) / 1000000)) ms, exit code $(docker inspect -f '{{.State.ExitCode}}' "$A"), last log: $(docker logs --tail 1 "$A" 2>&1)"
