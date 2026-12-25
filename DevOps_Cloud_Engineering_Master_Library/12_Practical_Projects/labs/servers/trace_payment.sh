#!/usr/bin/env bash
# One payment, seen from every layer. Run it on the lab machine after "server_role.sh all". It makes ONE invented payment of 25.00 from wallet 100 to 101.
set -euo pipefail
[ "$(id -u)" = 0 ] && [ -e /etc/lab-machine ] || { echo "Needs root and /etc/lab-machine"; exit 2; }
RID=trace-$RANDOM$RANDOM; KEY=$(cat /proc/sys/kernel/random/uuid); H=$(mktemp); chmod 600 "$H"; printf 'X-Api-Key: %s\n' "$(cat /etc/lab-secrets/apikey)" > "$H"; trap 'rm -f "$H"' EXIT
say() { printf '\n%s\n' "== $*"; }; q() { runuser -u postgres -- psql -X -d wallet "$@"; }; metric() { curl -s http://127.0.0.1:8085/metrics | awk '/^wallet_transactions_total/ {s += $NF} END {print s + 0}'; }
B=$(metric)
say "1 customer: DNS name, TLS, time per step"; A=$(curl -s --cacert /etc/ssl/lab/cert.pem --resolve api.bank.lab:8443:127.0.0.1 -H @"$H" -H "Idempotency-Key: $KEY" -H "X-Request-ID: $RID" -H 'Content-Type: application/json' -d '{"src":100,"dst":101,"amount":25}' -w '\n   status %{http_code}, tcp %{time_connect} s, tls %{time_appconnect} s, complete %{time_total} s' https://api.bank.lab:8443/v1/transactions); echo "$A" | cut -c1-200; REF=$(echo "$A" | grep -oE 'TX[0-9A-F]+' | head -1); sleep 2
say "2 edge: gateway log (who, status, time)"; tail -1 /var/log/nginx/api.log
say "3 application: the same request number"; journalctl -u wallet@8085 -n 50 -o cat --no-pager | grep "$RID"
say "4 database: status"; q -Atc "select ref, status, amount, created_at::time(3), completed_at::time(3) from transactions where ref = '$REF'"
say "5 ledger: debit and credit"; q -Atc "select wallet_id, direction, amount from ledger where ref = '$REF' order by entry_id"
say "6 monitoring: counter before and after"; echo "$B -> $(metric)"
say "7 central log: findable without login on the application server"; grep -rl "$RID" /var/log/central/ || echo "not yet"
say "8 operating system: who holds the connection to the database"; ss -tnp state established '( dport = :5432 )' | awk 'NR > 1 {print $4, $5}' | head -2
say "9 the same key again: no second payment"; curl -s --cacert /etc/ssl/lab/cert.pem --resolve api.bank.lab:8443:127.0.0.1 -H @"$H" -H "Idempotency-Key: $KEY" -H 'Content-Type: application/json' -d '{"src":100,"dst":101,"amount":25}' https://api.bank.lab:8443/v1/transactions | cut -c1-160; echo; echo "rows with this key: $(q -Atc "select count(*) from transactions where idempotency_key = '$KEY'")"
