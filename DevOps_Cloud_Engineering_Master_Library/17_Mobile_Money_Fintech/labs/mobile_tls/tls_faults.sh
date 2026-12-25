#!/usr/bin/env bash
# Document 21, lab M2: see four certificate faults that make a mobile app "offline". Local machine only, own temporary directory.
set -euo pipefail
D=$(mktemp -d); trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$D"' EXIT; cd "$D"
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout ca.key -out ca.crt -days 30 -subj "/CN=Lab CA" 2>/dev/null
make_cert() { # name, DNS name, start, end
  openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout "$1.key" -out "$1.csr" -subj "/CN=$2" 2>/dev/null
  mkdir "$1.d"; : > "$1.d/index"; echo 01 > "$1.d/serial"
  printf '[ca]\ndefault_ca=d\n[d]\ndatabase=%s/index\nserial=%s/serial\nnew_certs_dir=%s\ndefault_md=sha256\npolicy=p\nx509_extensions=e\n[p]\ncommonName=supplied\n[e]\nsubjectAltName=DNS:%s\n' "$1.d" "$1.d" "$1.d" "$2" > "$1.cnf"
  openssl ca -batch -config "$1.cnf" -cert ca.crt -keyfile ca.key -in "$1.csr" -out "$1.crt" -startdate "$3" -enddate "$4" -notext 2>/dev/null
}
y=$(date -u +%y); now=$(date -u +%y%m%d000000Z); next=$(printf '%02d1231235959Z' $((10#$y + 1)))
make_cert good api.example.test "$now" "$next"
make_cert expired api.example.test "$(printf '%02d0101000000Z' $((10#$y - 1)))" "$(printf '%02d0201000000Z' $((10#$y - 1)))"
make_cert wrong www.other.test "$now" "$next"
port=9440
try() { # title, certificate, trusted CA (or none)
  port=$((port + 1)); openssl s_server -quiet -accept 127.0.0.1:$port -cert "$2.crt" -key "$2.key" -www >/dev/null 2>&1 & sleep 0.4
  printf '%-26s ' "$1"; set +e; msg=$(curl -sS --noproxy '*' -m 4 ${3:+--cacert "$3"} --resolve api.example.test:$port:127.0.0.1 -o /dev/null -w 'HTTP %{http_code}' https://api.example.test:$port/ 2>&1); set -e; echo "$msg" | grep -v '^More details' | head -1
}
try "1. good certificate" good ca.crt
try "2. expired" expired ca.crt
try "3. wrong name" wrong ca.crt
try "4. unknown issuer" good
echo; echo "How to read the dates:"; openssl x509 -in expired.crt -noout -subject -dates
