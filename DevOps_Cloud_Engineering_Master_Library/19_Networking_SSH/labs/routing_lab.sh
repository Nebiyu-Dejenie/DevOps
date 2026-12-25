#!/usr/bin/env bash
# Documents 40-42: dynamic routing with FRRouting in network namespaces: OSPF with failover, BGP with a "provider", VRRP gateway, PAT.
# Needs root and the package frr. The host's own routing is not changed.
#   app(10.1.1.10) -- [VRRP 10.1.1.1] R1, R2 -- R3 -- db(10.3.3.10)      R1-R2, R1-R3, R2-R3: OSPF area 0      R3 -- ISP: eBGP
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "root needed"; exit 1; }
F=/usr/lib/frr; W=$(mktemp -d /tmp/frr.XXXX); chmod 777 "$W"; NS="lab-r1 lab-r2 lab-r3 lab-isp lab-app lab-db lab-sw"
stop() { for p in "$W"/*/*.pid; do [ -f "$p" ] && kill "$(cat "$p")" 2>/dev/null || true; done; sleep 0.5; for n in $NS; do ip netns del "$n" 2>/dev/null || true; done; rm -rf "$W"; }
trap stop EXIT
for n in $NS; do ip netns add "$n"; ip -n "$n" link set lo up; ip netns exec "$n" sysctl -qw net.ipv4.ip_forward=1 net.ipv4.conf.all.rp_filter=0 net.ipv4.conf.default.rp_filter=0; done
for n in lab-r1 lab-r2; do ip netns exec $n sysctl -qw net.ipv4.conf.all.arp_ignore=1 net.ipv4.conf.all.arp_announce=2; done   # without this, the backup router also answers ARP for the virtual address
link() { ip link add "$2" netns "$1" type veth peer name "$5" netns "$4"; [ "$3" = - ] || ip -n "$1" addr add "$3" dev "$2"; [ "$6" = - ] || ip -n "$4" addr add "$6" dev "$5"; ip -n "$1" link set "$2" up; ip -n "$4" link set "$5" up; }
link lab-r1 to-r2 10.0.12.1/30 lab-r2 to-r1 10.0.12.2/30; link lab-r1 to-r3 10.0.13.1/30 lab-r3 to-r1 10.0.13.2/30; link lab-r2 to-r3 10.0.23.1/30 lab-r3 to-r2 10.0.23.2/30
link lab-r3 to-db 10.3.3.1/24 lab-db eth0 10.3.3.10/24; link lab-r3 to-isp 203.0.113.2/30 lab-isp to-r3 203.0.113.1/30
ip -n lab-sw link add br0 type bridge; ip -n lab-sw link set br0 up
for x in r1 r2 app; do link "lab-$x" lan - lab-sw "p-$x" -; ip -n lab-sw link set "p-$x" master br0; done
ip -n lab-r1 addr add 10.1.1.2/24 dev lan; ip -n lab-r2 addr add 10.1.1.3/24 dev lan; ip -n lab-app addr add 10.1.1.10/24 dev lan
ip -n lab-app route add default via 10.1.1.1; ip -n lab-db route add default via 10.3.3.1; ip -n lab-isp addr add 198.51.100.1/24 dev lo
for r in r1 r2; do i=$([ $r = r1 ] && echo 2 || echo 3); ip -n lab-$r link add vrrp4 link lan type macvlan mode bridge; ip -n lab-$r link set vrrp4 address 00:00:5e:00:01:0a; ip -n lab-$r addr add 10.1.1.1/32 dev vrrp4; ip -n lab-$r link set vrrp4 up; done
conf() { mkdir -p "$W/$1"; cat > "$W/$1/frr.conf"; chmod 777 "$W/$1"; }
ospf="ip ospf hello-interval 1
 ip ospf dead-interval 3"
conf r1 <<X
interface to-r2
 $ospf
interface to-r3
 $ospf
 ip ospf cost 10
interface lan
 ip ospf passive
 vrrp 10
 vrrp 10 priority 200
 vrrp 10 advertisement-interval 500
 vrrp 10 ip 10.1.1.1
router ospf
 ospf router-id 1.1.1.1
 network 10.0.0.0/8 area 0
X
conf r2 <<X
interface to-r1
 $ospf
interface to-r3
 $ospf
 ip ospf cost 10
interface lan
 ip ospf passive
 vrrp 10
 vrrp 10 priority 100
 vrrp 10 advertisement-interval 500
 vrrp 10 ip 10.1.1.1
router ospf
 ospf router-id 2.2.2.2
 network 10.0.0.0/8 area 0
X
conf r3 <<X
interface to-r1
 $ospf
interface to-r2
 $ospf
interface to-db
 ip ospf passive
router ospf
 ospf router-id 3.3.3.3
 network 10.0.0.0/8 area 0
 default-information originate always
ip prefix-list OUT permit 203.0.113.0/30
ip prefix-list IN permit 198.51.100.0/24
router bgp 65010
 neighbor 203.0.113.1 remote-as 65020
 address-family ipv4 unicast
  network 203.0.113.0/30
  neighbor 203.0.113.1 prefix-list OUT out
  neighbor 203.0.113.1 prefix-list IN in
X
conf isp <<X
router bgp 65020
 no bgp ebgp-requires-policy
 neighbor 203.0.113.2 remote-as 65010
 address-family ipv4 unicast
  network 198.51.100.0/24
  network 10.99.0.0/16
ip route 10.99.0.0/16 blackhole
X
chown -R frr "$W"
run() { local r=$1; shift; for d in "$@"; do ip netns exec "lab-$r" $F/$d -d -f "$W/$r/frr.conf" -i "$W/$r/$d.pid" -z "$W/$r/z.sock" --vty_socket "$W/$r" -A 127.0.0.1 >/dev/null 2>&1; sleep 0.2; done; }
run r1 zebra ospfd vrrpd; run r2 zebra ospfd vrrpd; run r3 zebra staticd ospfd bgpd; run isp zebra staticd bgpd
v() { vtysh --vty_socket "$W/$1" -c "$2" 2>/dev/null; }
for i in $(seq 25); do sleep 1; [ "$(v r3 'show ip ospf neighbor' | grep -c Full)" = 2 ] && v r3 'show ip bgp summary' | grep -qE '65020.* 1 +1 ' && break; done
echo "=== OSPF neighbours of R3"; v r3 'show ip ospf neighbor' | grep -E 'Neighbor|Full' | cut -c1-90
echo "=== R1: the learned route to the database network"; v r1 'show ip route 10.3.3.0/24' | grep -E 'Known|via|metric'
echo "=== BGP on R3 (the filter hides 10.99.0.0/16)"; v r3 'show ip bgp' | grep -E 'Network|\*>'
echo "=== VRRP"; for r in r1 r2; do echo "$r: $(v $r 'show vrrp 10' | grep -E 'Status \(v4\)' | tr -s ' ')"; done
A="ip netns exec lab-app"; echo "=== path app -> db"; $A traceroute -n -w1 -q1 10.3.3.10 | tail -n +2
lost() { ( $A ping -n -i 0.1 -c 60 -W 1 10.3.3.10 > "$W/ping" 2>&1 || true ) & sleep 1.5; eval "$2"; wait $!; echo "$1: $(grep -oE '[0-9]+ packets.*loss' "$W/ping")"; }
lost "=== line R1-R3 cut" "ip -n lab-r3 link set to-r1 down"; $A traceroute -n -w1 -q1 10.3.3.10 | tail -n +2; ip -n lab-r3 link set to-r1 up; sleep 5
lost "=== gateway R1 loses its LAN" "ip -n lab-sw link set p-r1 down; ip -n lab-r1 link set lan down"; echo "r2: $(v r2 'show vrrp 10' | grep -E 'Status \(v4\)' | tr -s ' ')"; $A traceroute -n -w1 -q1 10.3.3.10 | tail -n +2
echo "=== PAT: private addresses to the provider"; $A ping -c1 -W1 198.51.100.1 >/dev/null 2>&1 && echo "answer without NAT" || echo "no answer: the provider has no route back to 10.1.1.0/24"
ip netns exec lab-r3 nft -f - <<'X'
table ip nat {
  chain post {
    type nat hook postrouting priority srcnat
    oifname "to-isp" masquerade
  }
}
X
$A ping -c1 -W1 198.51.100.1 | grep -E 'bytes from' ; echo "=== done, everything is removed"
