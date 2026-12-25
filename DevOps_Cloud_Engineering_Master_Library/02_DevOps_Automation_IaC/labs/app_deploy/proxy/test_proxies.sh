#!/usr/bin/env bash
# Nginx, Apache and HAProxy in front of two servers: configuration test, TLS, 300 requests while one server dies. Ports 9211-9223, temporary directory.
set -euo pipefail
S=$(cd "$(dirname "$0")" && pwd); D=$(mktemp -d); chmod 755 "$D"; P=(); trap 'kill "${P[@]}" 2>/dev/null || true; wait 2>/dev/null; rm -rf "$D"' EXIT; cd "$D"; cp "$S"/*.conf "$S"/*.cfg .
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 2 -subj /CN=app.bank.lab -addext subjectAltName=DNS:app.bank.lab -keyout web.key -out web.crt 2>/dev/null; cat web.crt web.key > web.pem
app() { PORT=$1 python3 "$S/../python/app.py" >/dev/null 2>&1 & eval "A$1=\$!"; P+=($!); }; app 9211; app 9212
export DIR=$D MODS=/usr/lib/apache2/modules
nginx -t -q -p "$D" -c nginx.conf && echo "nginx configuration ok"; apache2 -t -f "$D/apache.conf" 2>&1 | tail -1; haproxy -c -f haproxy.cfg | tail -1
nginx -p "$D" -c nginx.conf -g 'daemon off;' 2>/dev/null & P+=($!); apache2 -f "$D/apache.conf" -DFOREGROUND 2>/dev/null & P+=($!); haproxy -db -f haproxy.cfg 2>/dev/null & P+=($!); sleep 2
q() { curl -s --noproxy '*' -m 5 --cacert web.crt --resolve "app.bank.lab:$1:127.0.0.1" -o /dev/null -w '%{http_code}\n' "https://app.bank.lab:$1/" "${@:2}" || true; }
for x in nginx:9221 apache:9222 haproxy:9223; do p=${x#*:}; echo "${x%:*}: TLS 1.3 $(q "$p" --tls-max 1.3), TLS 1.1 $(q "$p" --tls-max 1.1 | sed 's/000/refused/')"; done
for x in nginx:9221 apache:9222 haproxy:9223; do for i in $(seq 100); do [ "$i" = 30 ] && [ "$x" = nginx:9221 ] && kill "$A9211"; q "${x#*:}"; done > "r.${x%:*}" & W[${x#*:}]=$!; done; wait "${W[@]}"
for x in nginx apache haproxy; do echo "$x, one of two servers dies: $(sort "r.$x" | uniq -c | awk '{printf "%s x HTTP %s  ", $1, $2}')"; done
kill "$A9212"; sleep 1.5; for x in nginx:9221 apache:9222 haproxy:9223; do echo "${x%:*}, both servers dead: HTTP $(q "${x#*:}")"; done
