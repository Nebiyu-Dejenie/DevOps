#!/usr/bin/env bash
# Complete monitoring chain with three planned failures: service -> Prometheus -> rule -> Alertmanager -> notification. About 90 seconds.
# Needs: prometheus, promtool, alertmanager, node_exporter in PATH; DATABASE_URL of an EMPTY training database (schema and seed of the wallet API); python3 with psycopg2.
# Uses 127.0.0.1 ports 9310, 9380-9395 and a temporary directory.  KEEP=1 lets everything run until you press Enter (http://127.0.0.1:9390).
set -euo pipefail
S=$(cd "$(dirname "$0")" && pwd); W=$S/../../../17_Mobile_Money_Fintech/labs/wallet_api; D=$(mktemp -d); declare -A P=(); : "${DATABASE_URL:?}"
trap 'kill "${P[@]}" 2>/dev/null || true; wait 2>/dev/null; rm -rf "$D"' EXIT; export no_proxy='*' NO_PROXY='*'
step() { printf '\n=== %s  %s\n' "$(date +%T)" "$*"; }; run() { local n=$1; shift; "$@" > "$D/$n.log" 2>&1 & P[$n]=$!; }
q() { curl -s --get http://127.0.0.1:9390/api/v1/query --data-urlencode "query=$1" | python3 -c "import json,sys; r=json.load(sys.stdin)['data']['result']; print(', '.join(f\"{float(x['value'][1]):.4g}\" for x in r) or 'no data')"; }
promtool check config "$S/prometheus.yml" | tail -2; promtool test rules "$S/rules_test.yml" | tail -1; amtool check-config "$S/alertmanager.yml" | sed -n 1p
partner() { run partner env MODE="$1" PORT=9386 python3 "$W/partner_simulator.py"; }; api() { run api env PORT=9385 PARTNER_URL=http://127.0.0.1:9386 PARTNER_TIMEOUT=1 CALLBACK_SECRET=lab DATABASE_URL="$1" python3 "$W/wallet_api.py"; }
partner ok; api "$DATABASE_URL"; python3 "$S/receiver.py" & P[recv]=$!
run node node_exporter --web.listen-address=127.0.0.1:9310; run am alertmanager --config.file="$S/alertmanager.yml" --web.listen-address=127.0.0.1:9393 --cluster.listen-address= --storage.path="$D/am"
run prom prometheus --config.file="$S/prometheus.yml" --web.listen-address=127.0.0.1:9390 --storage.tsdb.path="$D/tsdb"; sleep 2
run load python3 "$S/load.py"
sleep 16; step "1. normal operation"; echo "payments per second: $(q 'sum(rate(wallet_transactions_total[15s]))')"; echo "technical errors: $(q 'sum(rate(http_requests_total{code=~"5.."}[15s])) or vector(0)')"; echo "95 % of the requests are faster than $(q 'histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{route=~"/v1/.*"}[15s])))') s"
step "2. FAILURE: the API process dies"; kill -9 "${P[api]}"; wait "${P[api]}" 2>/dev/null || true; sleep 13; step "   repair"; api "$DATABASE_URL"; sleep 10
step "3. FAILURE: the partner bank does not answer"; kill "${P[partner]}"; partner timeout; sleep 22; echo "pending payments: $(q wallet_pending_transactions), oldest: $(q wallet_oldest_pending_seconds) s, technical errors: $(q 'sum(rate(http_requests_total{code=~"5.."}[15s])) or vector(0)')"
step "4. what the monitoring knows"; curl -s http://127.0.0.1:9390/api/v1/alerts | python3 -c "import json,sys; [print('  ', a['state'], a['labels']['alertname']) for a in json.load(sys.stdin)['data']['alerts']]"
[ -z "${KEEP:-}" ] || { echo "open http://127.0.0.1:9390, then press Enter"; read -r _; }
