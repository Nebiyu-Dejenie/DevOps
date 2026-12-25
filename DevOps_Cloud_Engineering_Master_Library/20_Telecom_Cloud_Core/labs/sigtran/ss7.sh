#!/usr/bin/env bash
# SS7 over IP lab (SIGTRAN). Ubuntu or Debian VM, root:  apt install osmo-stp tshark ; kernel module sctp.
#   ss7.sh call | unknown | peerdown | nostp      runs one case and prints the messages from a packet capture
set -u; cd "$(dirname "$0")"; D=$(mktemp -d); CAP=$D/ss7.pcap; case ${1:-} in call|unknown|peerdown|nostp) ;; *) sed -n 2,3p "$0"; exit 2;; esac
modprobe sctp || exit 1; systemctl stop osmo-stp 2>/dev/null   # the package starts its own copy on the same port
cat > "$D/stp.cfg" <<'E'
log stderr
 logging level set-all error
cs7 instance 0
 point-code 0.23.1
 xua rkm routing-key-allocation dynamic-permitted
 listen m3ua 2905
  accept-asp-connections dynamic-permitted
E
[ "$1" = nostp ] || { osmo-stp -c "$D/stp.cfg" >"$D/stp.log" 2>&1 </dev/null & S=$!; }
tshark -q -i lo -w "$CAP" -f 'sctp' >/dev/null 2>&1 </dev/null & T=$!; for _ in $(seq 40); do [ -s "$CAP" ] && break; sleep .25; done; sleep 1
if [ "$1" = nostp ]; then python3 -c 'import socket; s=socket.socket(2,1,132); s.connect(("127.0.0.1",2905))' 2>&1 | tail -1; else python3 exchange.py "$1"; fi; sleep 1; kill -INT $T; wait $T 2>/dev/null; [ -n "${S:-}" ] && kill "$S"
echo "-- on the wire"; tshark -r "$CAP" -Y 'm3ua or sctp.chunk_type in {1,2,6,7,8,10,11,14}' -T fields -E separator=/t -e frame.time_relative -e sctp.srcport -e sctp.dstport -e _ws.col.Protocol -e _ws.col.Info 2>/dev/null | sed -E 's/^([0-9]+\.[0-9]{2})[0-9]*/\1/; s/\t2905\t/\tSTP\t/' | sed -E 's/SACK \(Ack=[0-9]+, Arwnd=[0-9]+\) ,? ?//' | cut -c1-140; rm -rf "$D"
