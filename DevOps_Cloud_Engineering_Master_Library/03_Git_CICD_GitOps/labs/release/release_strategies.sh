#!/usr/bin/env bash
# Recreate, rolling, blue-green and canary releases behind HAProxy, each one under load. Needs haproxy, python3, socat or nc -U.
# Uses only 127.0.0.1 ports 9100-9109 and a temporary directory.
set -euo pipefail
SRC=$(cd "$(dirname "$0")" && pwd); D=$(mktemp -d); declare -A PID=()
trap 'kill "${PID[@]}" 2>/dev/null || true; wait 2>/dev/null; rm -rf "$D"' EXIT; cd "$D"; cp "$SRC/haproxy.cfg" .; echo "live blue" > live.map
step() { printf '\n=== %s\n' "$*"; }
app() { VERSION=$2 ERROR_RATE=${3:-0} PORT=$1 python3 "$SRC/app.py" & PID[$1]=$!; }
stop() { kill "${PID[$1]}"; wait "${PID[$1]}" 2>/dev/null || true; unset "PID[$1]"; }
ha() { python3 - "$1" <<'P'
import socket, sys
s = socket.socket(socket.AF_UNIX); s.connect("haproxy.sock"); s.sendall((sys.argv[1] + "\n").encode()); print(s.makefile().read().strip(), end="")
P
}
healthy() { for _ in $(seq 40); do curl -s --noproxy '*' -o /dev/null "http://127.0.0.1:$1/health" && return; sleep 0.1; done; echo "port $1 is not healthy"; exit 1; }
load() { python3 "$SRC/load.py" "$1" & LOAD=$!; sleep 0.7; }
app 9101 v1; app 9102 v1; healthy 9101; healthy 9102
haproxy -c -f haproxy.cfg >/dev/null; haproxy -db -f haproxy.cfg 2>/dev/null & PID[ha]=$!; sleep 1.2

step "1. Recreate: stop everything, start the new version"
load 4; stop 9101; stop 9102; sleep 1; app 9101 v2; app 9102 v2; wait $LOAD || echo "   customers saw errors"

step "2. Rolling with draining: one server after the other"
load 5; for s in blue1:9101 blue2:9102; do ha "set server blue/${s%:*} state drain"; sleep 0.4; stop "${s#*:}"; app "${s#*:}" v3; healthy "${s#*:}"; ha "set server blue/${s%:*} state ready"; sleep 0.9; done; wait $LOAD && echo "   no customer saw an error"

step "3. Blue-green: start v4 beside v3, test it, switch, switch back"
app 9103 v4; app 9104 v4; healthy 9103; healthy 9104; sleep 0.8; load 4
ha "set map ./live.map live green"; sleep 1.2; T=$(date +%s%N); ha "set map ./live.map live blue"; echo "   rollback command took $(( ($(date +%s%N) - T) / 1000000 )) ms"; wait $LOAD && echo "   no customer saw an error"

step "4. Canary: v5 has a hidden fault (20% errors). It receives 5%, then the rule decides"
app 9109 v5 0.2; healthy 9109; sleep 0.8; ha "set weight blue/canary 10"; python3 "$SRC/load.py" 4 > canary.txt || true; cat canary.txt
E=$(sed -nE 's/.*v5: ([0-9]+) requests \([0-9]+%\), ([0-9]+) errors.*/\1 \2/p' canary.txt); read -r N F <<<"$E"
if [ "$N" -ge 30 ] && [ $((F * 100)) -gt "$N" ]; then ha "set weight blue/canary 0"; echo "   error rate $((F * 100 / N))% is above 1%: canary removed"; else echo "   canary is good: raise the weight"; fi
sleep 0.3; python3 "$SRC/load.py" 2
