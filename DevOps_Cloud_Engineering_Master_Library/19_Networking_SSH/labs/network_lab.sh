#!/usr/bin/env bash
# Network lab in Linux namespaces: 2 VLANs, a router, DNS, and planted faults.
# Everything lives in private namespaces, so the host's network is not changed.
# If the kernel has no 802.1Q module, the lab uses plain routed links and says so.
# Needs root, ping, iproute2, nftables, tcpdump, dnsmasq, dig, traceroute. Use a lab VM.
#
#  app (VLAN 10, 10.10.10.11/24) --trunk--\
#                                          router (.1 in every network) -- srv: db + dns 10.10.30.5/24
#  ops (VLAN 20, 10.10.20.21/24) --trunk--/
set -uo pipefail
[[ $EUID -eq 0 ]] || { echo "Run as root in a lab VM." >&2; exit 1; }
NS="l-app l-ops l-rtr l-srv"; T=$(mktemp -d)
cleanup() { for n in $NS; do ip netns pids "$n" 2>/dev/null | xargs -r kill 2>/dev/null; ip netns del "$n" 2>/dev/null; done; rm -rf "$T"; }
cleanup; T=$(mktemp -d); trap cleanup EXIT
in_() { local n=$1; shift; ip netns exec "l-$n" "$@"; }
step() { echo; echo "### $*"; }
png() { if in_ "$1" ping -c2 -i0.2 -W1 "$2" >"$T/p" 2>&1; then echo "$1 -> $2: OK"; else echo "$1 -> $2: FAIL ($(grep -oE 'Destination.*|Network is unreachable|100% packet loss' "$T/p" | head -1))"; fi; }
tcp() { local r; r=$(in_ "$1" timeout 2 bash -c "exec 3<>/dev/tcp/$2/$3" 2>&1); case $? in 0) echo "$1 -> $2:$3: open";; 124) echo "$1 -> $2:$3: TIMED OUT (packets dropped?)";; *) echo "$1 -> $2:$3: ${r##*: }";; esac; }

VLAN=1; ip netns add l-app
ip -n l-app link add v0 type veth peer name v1; ip -n l-app link add link v0 name v0.9 type vlan id 9 2>/dev/null || VLAN=0; ip netns del l-app
[[ $VLAN == 1 ]] || echo "NOTE: no 802.1Q support in this kernel. Using plain links; step 3 shows no VLAN tag."
step "1. Build hosts, 802.1Q VLAN sub-interfaces and the router"
for n in $NS; do ip netns add "$n"; ip -n "$n" link set lo up; done
in_ rtr sysctl -qw net.ipv4.ip_forward=1
link() { # host vlan address/prefix gateway
  ip link add e0 netns "l-$1" type veth peer name "p-$1" netns l-rtr
  ip -n "l-$1" link set e0 up; ip -n l-rtr link set "p-$1" up
  if [[ $VLAN == 1 ]]; then
    ip -n "l-$1" link add link e0 name "e0.$2" type vlan id "$2"; ip -n l-rtr link add link "p-$1" name "vlan$2" type vlan id "$2"
  else
    ip -n "l-$1" link set e0 down; ip -n "l-$1" link set e0 name "e0.$2"
    ip -n l-rtr link set "p-$1" down; ip -n l-rtr link set "p-$1" name "vlan$2"
  fi
  ip -n "l-$1" addr add "$3" dev "e0.$2"; ip -n l-rtr addr add "$4/24" dev "vlan$2"
  ip -n "l-$1" link set "e0.$2" up; ip -n l-rtr link set "vlan$2" up
  ip -n "l-$1" route add default via "$4"
}
link app 10 10.10.10.11/24 10.10.10.1; link ops 20 10.10.20.21/24 10.10.20.1; link srv 30 10.10.30.5/24 10.10.30.1
in_ srv dnsmasq --no-daemon --no-resolv --no-hosts --address=/db.lab/10.10.30.5 --listen-address=10.10.30.5 --bind-interfaces >/dev/null 2>&1 &
in_ srv python3 -m http.server 5432 --bind 10.10.30.5 --directory "$T" >/dev/null 2>&1 &
for _ in $(seq 60); do [[ $(in_ srv ss -Hltn | grep -cE ':(53|5432) ') -ge 2 ]] && break; sleep 0.5; done   # wait for both services
ip -n l-app -br addr; echo "routes on app:"; ip -n l-app route

step "2. Healthy path: gateway, other VLAN, DNS, TCP"
png app 10.10.10.1; png app 10.10.30.5; echo "DNS: db.lab = $(in_ app dig +short +time=1 +tries=1 @10.10.30.5 db.lab)"; tcp app 10.10.30.5 5432
in_ app traceroute -n -q1 -w1 10.10.30.5

step "3. See the 802.1Q tag on the wire (tcpdump on the trunk port)"
in_ rtr timeout 2 tcpdump -c1 -nne -i "$([[ $VLAN == 1 ]] && echo p-app || echo vlan10)" "$([[ $VLAN == 1 ]] && echo "vlan and icmp" || echo icmp)" 2>/dev/null >"$T/cap" & sleep 0.7; in_ app ping -c1 -W1 10.10.30.5 >/dev/null; wait $!; cut -d' ' -f2- "$T/cap"

step "4. FAULT A: missing default gateway"
ip -n l-app route del default; png app 10.10.10.1; png app 10.10.30.5; echo "evidence: $(ip -n l-app route get 10.10.30.5 2>&1)"
ip -n l-app route add default via 10.10.10.1; png app 10.10.30.5

step "5. FAULT B: wrong subnet mask (/16 instead of /24)"
ip -n l-app addr del 10.10.10.11/24 dev e0.10; ip -n l-app addr add 10.10.10.11/16 dev e0.10; ip -n l-app route replace default via 10.10.10.1
png app 10.10.30.5; echo "evidence: $(ip -n l-app route get 10.10.30.5 | head -1)"; ip -n l-app neigh show 10.10.30.5
ip -n l-app addr flush dev e0.10; ip -n l-app addr add 10.10.10.11/24 dev e0.10; ip -n l-app route replace default via 10.10.10.1; png app 10.10.30.5

step "6. FAULT C: the router firewall DROPS the port, then REJECTS it. Compare the symptoms"
in_ rtr nft -f - <<'N'
table inet lab { chain fw_lab { type filter hook forward priority 0; policy accept; tcp dport 5432 ip saddr 10.10.20.0/24 drop; }; }
N
png ops 10.10.30.5; tcp ops 10.10.30.5 5432; tcp app 10.10.30.5 5432
in_ rtr nft flush chain inet lab fw_lab; in_ rtr nft add rule inet lab fw_lab ip saddr 10.10.20.0/24 tcp dport 5432 reject with tcp reset; tcp ops 10.10.30.5 5432
in_ rtr nft delete table inet lab

step "7. FAULT D: service down (host is up, nothing listens)"
tcp app 10.10.30.5 5433; echo "evidence on srv:"; in_ srv ss -Hltn | awk '{print $1,$4}'

step "8. FAULT E: DNS server gone, but the network is fine"
in_ srv pkill -f 'address=/db.lab' ; sleep 0.3
in_ app dig +time=1 +tries=1 @10.10.30.5 db.lab 2>&1 | grep -E 'refused|timed out|no servers' | head -1; png app 10.10.30.5; tcp app 10.10.30.5 5432

step "9. FAULT F: return route missing on the server (asymmetric problem)"
ip -n l-srv route del default; png app 10.10.30.5
in_ srv timeout 2 tcpdump -c2 -nn -i e0.30 icmp 2>/dev/null >"$T/cap" & sleep 0.5; in_ app ping -c2 -i0.3 -W1 10.10.30.5 >/dev/null; wait $!
echo "requests arrive at srv, no replies leave:"; cut -d' ' -f2- "$T/cap"
echo; echo "Lab complete (cleanup runs automatically)"
