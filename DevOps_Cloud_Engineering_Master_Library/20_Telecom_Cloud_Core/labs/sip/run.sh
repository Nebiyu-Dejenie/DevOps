#!/usr/bin/env bash
# SIP lab inside one container.   docker run --rm mm-sip CASE [show]      show = also print the signaling ladder from a packet capture
# CASES: call busy notregistered wrongpassword dead codec oneway cancel incomplete all
set -u; cd /lab; P="python3 sip_phone.py"; A="999000001 127.0.0.21"; B="999000002 127.0.0.22"; CAP=/tmp/lab.pcap
kamailio -f kamailio.cfg -DD -E -m 64 -M 8 >/tmp/kam.log 2>&1 & for _ in $(seq 50); do grep -q "" <(ss -lun 2>/dev/null | grep 127.0.0.10:5060) && break; grep -q ':13C4' /proc/net/udp && break; sleep .1; done; sleep .5
one() { echo "== $1"; [ "${SHOW:-}" ] && { tshark -q -i lo -w $CAP -f 'udp and not port 53' 2>/dev/null & T=$!; sleep 1.5; }
  case $1 in
    call) $P $A register; $P $B register; $P $B answer & sleep .5; $P $A call 999000002; wait $! ;;
    busy) $P $A register; $P $B register; $P $B answer --busy & sleep .5; $P $A call 999000002; wait $! ;;
    notregistered) $P $A register; $P $A call 999000099 ;;
    wrongpassword) $P $A register --password wrong ;;
    dead) $P $A register; $P $B register; echo "(phone B loses its network now)"; $P $A call 999000002 ;;
    codec) $P $A register; $P $B register; $P $B answer --codec 18 & sleep .5; $P $A call 999000002 --codec 8; kill $! 2>/dev/null ;;
    oneway) $P $A register; $P $B register; $P $B answer --media 127.0.0.99 & sleep .5; $P $A call 999000002; wait $! ;;
    cancel) $P $A register; $P $B register; $P $B answer & sleep .5; $P $A call 999000002 --cancel; kill $! 2>/dev/null ;;
    incomplete) $P $A register; $P $A call abc ;;
    *) sed -n 2,3p "$0"; exit 2 ;;
  esac
  [ "${SHOW:-}" ] && { sleep 1; kill -INT $T; wait $T 2>/dev/null; echo "-- signaling"; tshark -r $CAP -Y sip -T fields -e frame.time_relative -e ip.src -e ip.dst -e sip.Request-Line -e sip.Status-Line 2>/dev/null | awk -F'\t' 'BEGIN{n["127.0.0.10"]="PROXY";n["127.0.0.21"]="A";n["127.0.0.22"]="B"}{printf "%6.2f  %-5s -> %-5s  %s%s\n",$1,n[$2],n[$3],$4,$5}' | sed 's/ SIP\/2.0$//'; echo "-- voice (RTP)"; tshark -r $CAP -d udp.port==40000,rtp -q -z rtp,streams 2>/dev/null | sed -n '3,6p' | cut -c1-170; }; }
SHOW=${2:-}; if [ "${1:-}" = all ]; then for c in call busy notregistered wrongpassword dead codec oneway cancel incomplete; do one $c; done; else one "${1:-help}"; fi
