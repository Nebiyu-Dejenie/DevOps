#!/usr/bin/env bash
# Web application firewall: Nginx + ModSecurity + OWASP Core Rule Set, first only watching, then blocking. Needs packages libnginx-mod-http-modsecurity, modsecurity-crs. About 5 seconds.
set -euo pipefail
D=$(mktemp -d); trap 'kill "$(cat "$D/pid" 2>/dev/null)" "${A:-}" 2>/dev/null || true; rm -rf "$D"' EXIT; export no_proxy='*'; mkdir "$D/www"; chmod 755 "$D"; echo '{"status":"ok"}' > "$D/www/index.html"
(cd "$D/www" && exec python3 -m http.server 18101 --bind 127.0.0.1 >/dev/null 2>&1) & A=$!
conf() { cat > "$D/modsec.conf" <<C
SecRuleEngine $1
SecRequestBodyAccess On
SecAuditEngine Off
SecTmpDir $D
SecDataDir $D
Include /etc/modsecurity/crs/crs-setup.conf
Include /usr/share/modsecurity-crs/rules/*.conf
C
cat > "$D/nginx.conf" <<C
load_module /usr/lib/nginx/modules/ngx_http_modsecurity_module.so;
pid $D/pid; error_log $D/error.log info;
events {}
http { access_log off; client_body_temp_path $D/b; proxy_temp_path $D/p; fastcgi_temp_path $D/f; uwsgi_temp_path $D/u; scgi_temp_path $D/s;
  server { listen 127.0.0.1:18100; modsecurity on; modsecurity_rules_file $D/modsec.conf; location / { proxy_pass http://127.0.0.1:18101/; } } }
C
}
ask() { printf '  %-34s HTTP %s\n' "$1" "$(curl -s -o /dev/null -w '%{http_code}' -H 'User-Agent: Mozilla/5.0' -H 'Accept: */*' "${@:2}")"; }
test_all() { ask "normal request" -G http://127.0.0.1:18100/ -d q=salary; ask "SQL injection" -G http://127.0.0.1:18100/ --data-urlencode "id=1' OR '1'='1' UNION SELECT password FROM users--"; ask "script injection (XSS)" -G http://127.0.0.1:18100/ --data-urlencode "name=<script>alert(1)</script>"; ask "path traversal" -G http://127.0.0.1:18100/ --data-urlencode "file=../../../../etc/passwd"; ask "customer called O'Brien" -G http://127.0.0.1:18100/ --data-urlencode "name=O'Brien"; }
conf DetectionOnly; nginx -c "$D/nginx.conf"; sleep 1; echo "=== watching only"; test_all; echo "  attacks written to the log: $(grep -c 'Inbound Anomaly Score Exceeded' "$D/error.log")"
conf On; nginx -c "$D/nginx.conf" -s reload; sleep 1; echo "=== blocking"; test_all; echo "=== why? (log of the SQL injection)"; grep -oE '\[id "942[0-9]+"\].{0,60}\[msg "[^"]+"' "$D/error.log" | sed -E 's/.*\[id "([0-9]+)".*msg "([^"]+)"/  rule \1: \2/' | sort -u | head -3
