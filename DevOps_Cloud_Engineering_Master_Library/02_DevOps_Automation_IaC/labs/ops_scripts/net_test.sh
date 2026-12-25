#!/usr/bin/env bash
# Path test from the bottom to the top: name, route, port, TLS, HTTP. Read-only.
# Usage: bash net_test.sh HOST PORT [http|https]       Exit: number of the first layer that failed, 0 = all good
set -uo pipefail
H=${1:?host}; P=${2:?port}; S=${3:-}
A=$(getent ahosts "$H" | awk 'NR==1{print $1}'); [ -n "$A" ] || { echo "FAIL 1 name: $H is not known. Check DNS and /etc/hosts"; exit 1; }; echo "PASS 1 name: $H = $A"
R=$(ip route get "$A" 2>&1 | head -1) || { echo "FAIL 2 route: $R"; exit 2; }; echo "PASS 2 route: $R"
T0=$(date +%s%N); if ! E=$(timeout 5 bash -c ": < /dev/tcp/$A/$P" 2>&1); then
  case $E in *refused*) echo "FAIL 3 port $P: refused. The server answers, but nothing listens (or a firewall rejects)";; *unreachable*) echo "FAIL 3 port $P: no route to the host";; *) echo "FAIL 3 port $P: no answer in 5 s. Typical for a firewall that drops, or a dead host";; esac; exit 3; fi
echo "PASS 3 port $P: connected in $((($(date +%s%N) - T0) / 1000000)) ms"
[ "$S" = https ] && { X=$(timeout 8 openssl s_client -connect "$A:$P" -servername "$H" -verify_hostname "$H" </dev/null 2>/dev/null); V=$(sed -n 's/^ *Verify return code: //p' <<<"$X" | tail -1)
  [[ $V == 0* ]] || { echo "FAIL 4 TLS: ${V:-no TLS answer}"; exit 4; }; echo "PASS 4 TLS: certificate is valid until $(openssl x509 -noout -enddate <<<"$X" | cut -d= -f2)"; }
[ -n "$S" ] && { C=$(curl -s --noproxy '*' -m 10 -o /dev/null -w '%{http_code} in %{time_total} s' "$S://$H:$P/"); [[ $C == [1234]* ]] || { echo "FAIL 5 HTTP: $C"; exit 5; }; echo "PASS 5 HTTP: $C"; }
exit 0
