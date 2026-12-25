#!/usr/bin/env bash
# Deploy a small API as a hardened systemd service, then break it and diagnose it.
# Usage (root, lab VM only):  service_lab.sh install | break | fix | remove
set -euo pipefail
[[ $EUID -eq 0 && -d /run/systemd/system ]] || { echo "Needs root and systemd (use a lab VM)." >&2; exit 1; }
N=lab-wallet-api; APP=/opt/$N; UNIT=/etc/systemd/system/$N.service; ENVF=/etc/$N.env
wait_up() { for _ in $(seq 60); do curl -fsS "http://127.0.0.1:${1}/health" 2>/dev/null && { echo; return 0; }; sleep 1; done; echo "not answering on port $1"; return 1; }
case ${1:-} in
install)
  id $N >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin $N   # one user per service
  install -d -m 755 $APP
  cat > $APP/app.py <<'P'
import json, os
from http.server import BaseHTTPRequestHandler, HTTPServer

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        ok = self.path == "/health"
        body = json.dumps({"status": "UP"} if ok else {"error": "not found"}).encode()
        self.send_response(200 if ok else 404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

port = int(os.environ["PORT"])          # fails loudly if PORT is missing or wrong
print(f"listening on 127.0.0.1:{port}", flush=True)
HTTPServer(("127.0.0.1", port), H).serve_forever()
P
  echo "PORT=8085" > $ENVF; chmod 640 $ENVF
  cat > $UNIT <<U
[Unit]
Description=Lab wallet API
After=network-online.target
Wants=network-online.target
# Give up after 5 failed starts in 60 s, so the failure becomes visible
StartLimitIntervalSec=60
StartLimitBurst=5

[Service]
User=$N
EnvironmentFile=$ENVF
ExecStart=/usr/bin/python3 $APP/app.py
Restart=on-failure
RestartSec=2
# Resource limits
MemoryMax=200M
CPUQuota=50%
LimitNOFILE=4096
# Sandboxing
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes

[Install]
WantedBy=multi-user.target
U
  systemd-analyze verify $UNIT
  systemctl daemon-reload; systemctl enable --now $N; wait_up 8085; systemctl --no-pager status $N | head -8 ;;
break)
  echo "PORT=eighty" > $ENVF; systemctl restart $N || true
  echo "Broken. Diagnose with: systemctl status $N ; journalctl -u $N -n 20 ; systemctl cat $N" ;;
fix)
  echo "PORT=8085" > $ENVF; systemctl reset-failed $N || true; systemctl restart $N; wait_up 8085 ;;
remove)
  systemctl disable --now $N || true; rm -rf $UNIT $APP $ENVF; systemctl daemon-reload; systemctl reset-failed $N 2>/dev/null || true
  userdel $N 2>/dev/null || true; echo "removed" ;;
*) sed -n '2,3p' "$0"; exit 1 ;;
esac
