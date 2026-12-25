#!/usr/bin/env bash
# Reads a device by SNMP version 3 (login and encryption). Starts an own agent on 127.0.0.1:11161 with random lab passwords. Needs snmpd and snmp.
set -euo pipefail
D=$(mktemp -d); A=$(openssl rand -hex 12); X=$(openssl rand -hex 12); trap 'kill "$P" 2>/dev/null || true; rm -rf "$D"' EXIT
printf 'agentaddress udp:127.0.0.1:11161\ncreateUser monitor SHA-256 %s AES %s\nrouser monitor authpriv\nsysName lab-switch-1\nsysLocation Rack 4 (invented)\n' "$A" "$X" > "$D/snmpd.conf"; chmod 600 "$D/snmpd.conf"
SNMP_PERSISTENT_DIR="$D" snmpd -f -Lf "$D/log" -C -c "$D/snmpd.conf" & P=$!; sleep 2
get() { snmpwalk -v3 -l authPriv -u monitor -a SHA-256 -A "$A" -x AES -X "$X" -On 127.0.0.1:11161 "$1"; }
echo "name and location:"; get 1.3.6.1.2.1.1.5; get 1.3.6.1.2.1.1.6
echo "interfaces: name, state (1 = up), received bytes (64 bit)"; paste <(get 1.3.6.1.2.1.31.1.1.1.1 | sed 's/.*STRING: //') <(get 1.3.6.1.2.1.2.2.1.8 | sed 's/.*INTEGER: //') <(get 1.3.6.1.2.1.31.1.1.1.6 | sed 's/.*Counter64: //') | head -3
echo "wrong password:"; snmpget -v3 -l authPriv -u monitor -a SHA-256 -A wrongpassword -x AES -X wrongpassword -t 1 -r 0 127.0.0.1:11161 1.3.6.1.2.1.1.5.0 2>&1 | tail -1 || true
echo "old version 2c with the famous word public:"; snmpget -v2c -c public -t 1 -r 0 127.0.0.1:11161 1.3.6.1.2.1.1.5.0 2>&1 | tail -1 || true
