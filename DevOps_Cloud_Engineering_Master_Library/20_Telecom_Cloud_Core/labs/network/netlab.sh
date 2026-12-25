#!/usr/bin/env bash
# Network lab with Linux namespaces: no switches needed. Root, Linux, iproute2, iperf3, ping. Changes nothing outside its namespaces.
#   netlab.sh separate    two planes (signaling, management) with the SAME addresses, that never meet: the idea of a VRF
#   netlab.sh ipv6        neighbours without ARP, and the reason why blocking ICMPv6 breaks IPv6
#   netlab.sh qos         a full 10 Mbit/s line: ping of voice packets before and after priority
#   netlab.sh mtu         big packets disappear when a tunnel makes the way smaller
set -eu; X=(); ns() { ip netns add "$1"; ip -n "$1" link set lo up; X+=("$1"); }; trap 'for n in "${X[@]}"; do ip netns pids "$n" | xargs -r kill 2>/dev/null; ip netns del "$n"; done' EXIT; n() { ip netns exec "$@"; }
wire() { ip link add "$2" netns "$1" type veth peer name "$4" netns "$3"; ip -n "$1" link set "$2" up; ip -n "$3" link set "$4" up; }
case ${1:-} in
separate) ns ne; ns sig; ns oam; ns sigpeer; ns oampeer; wire sig e0 sigpeer e0; wire oam e0 oampeer e0
  for p in sig oam; do ip -n $p addr add 10.0.0.1/24 dev e0; ip -n ${p}peer addr add 10.0.0.2/24 dev e0; done; ip -n sigpeer addr add 172.16.1.1/32 dev lo; ip -n sig route add 172.16.1.0/24 via 10.0.0.2
  for p in sig oam; do echo "== routing table of $p"; ip -n $p route; done; echo "== from sig to 172.16.1.1"; n sig ping -c1 -W1 172.16.1.1 | sed -n 2p; echo "== from oam to 172.16.1.1"; n oam ping -c1 -W1 172.16.1.1 2>&1 | head -1 || true ;;
ipv6) ns a; ns b; wire a e0 b e0; ip -n a addr add 2001:db8:1::1/64 dev e0 nodad; ip -n b addr add 2001:db8:1::2/64 dev e0 nodad; sleep 1; ip -n a -6 -br addr show e0; n a ping -6 -c1 2001:db8:1::2 | sed -n 2p; ip -n a -6 neigh show 2001:db8:1::2
  echo "== now somebody blocks all ICMPv6 on b"; n b ip6tables -A INPUT -p icmpv6 -j DROP; ip -n a -6 neigh flush dev e0; (n b python3 -m http.server --bind 2001:db8:1::2 80 >/dev/null 2>&1 &) ; sleep 1; n a curl -sg -m 4 -o /dev/null -w '%{http_code}\n' 'http://[2001:db8:1::2]/' || echo "TCP port 80 fails too"; ip -n a -6 neigh show 2001:db8:1::2 ;;
qos) ns a; ns b; wire a e0 b e0; ip -n a addr add 10.1.0.1/24 dev e0; ip -n b addr add 10.1.0.2/24 dev e0; n b iperf3 -s -D >/dev/null
  voice() { n a iperf3 -c 10.1.0.2 -P 12 -t 8 >/dev/null 2>&1 & sleep 3; n a ping -Q 0xb8 -i 0.2 -c 20 10.1.0.2 | tail -1; wait $!; }
  n a tc qdisc add dev e0 root handle 1: tbf rate 10mbit burst 16k limit 400k; echo "== one queue for everything"; voice
  n a tc qdisc add dev e0 parent 1: handle 2: prio bands 3; n a tc filter add dev e0 parent 2: protocol ip prio 1 u32 match ip tos 0xb8 0xfc flowid 2:1; n a tc filter add dev e0 parent 2: protocol ip prio 2 u32 match u32 0 0 flowid 2:3; echo "== voice (DSCP 46) has its own first queue"; voice; n a tc -s class show dev e0 | grep -A1 "prio 2:[13]" | grep -v "^--" ;;
mtu) ns a; ns r; ns b; wire a e0 r e0; wire r e1 b e0; ip -n a addr add 10.1.1.1/24 dev e0; ip -n r addr add 10.1.1.2/24 dev e0; ip -n r addr add 10.1.2.2/24 dev e1; ip -n b addr add 10.1.2.1/24 dev e0; ip -n a route add default via 10.1.1.2; ip -n b route add default via 10.1.2.2; n r sysctl -qw net.ipv4.ip_forward=1; ip -n r link set e1 mtu 1400
  for s in 1300 1472; do echo "== ping with $s bytes, not to be fragmented"; n a ping -M do -c1 -W1 -s $s 10.1.2.1 2>&1 | sed -n '2p'; done; ip -n a route flush cache; echo "== the router's message is blocked by a firewall"; n r iptables -A OUTPUT -p icmp --icmp-type fragmentation-needed -j DROP; n a ping -M do -c1 -W1 -s 1472 10.1.2.1 | tail -2 | head -1 ;;
*) sed -n 2,7p "$0"; exit 2 ;; esac
