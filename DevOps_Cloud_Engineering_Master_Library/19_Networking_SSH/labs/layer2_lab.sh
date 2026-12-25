#!/usr/bin/env bash
# Documents 40-42: link aggregation (LACP) and loop prevention (STP) in namespaces. Needs root and the kernel modules bonding and bridge (use a VM).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "root needed"; exit 1; }
modprobe bonding max_bonds=0; modprobe bridge
stop() { for n in l2-srv l2-sw l2-a l2-b l2-c; do ip netns del $n 2>/dev/null || true; done; }
trap stop EXIT; stop
echo "=== LACP: a server with two cables to one switch"
for n in l2-srv l2-sw; do ip netns add $n; ip -n $n link add bond0 type bond mode 802.3ad miimon 100 lacp_rate fast xmit_hash_policy layer3+4; done
for i in 1 2; do ip link add port$i netns l2-srv type veth peer name port$i netns l2-sw; for n in l2-srv l2-sw; do ip -n $n link set port$i master bond0; done; done
i=1; for n in l2-srv l2-sw; do ip -n $n addr add 10.9.9.$i/24 dev bond0; ip -n $n link set bond0 up; i=2; done
show() { ip netns exec l2-srv cat /proc/net/bonding/bond0 | grep -E 'Bonding Mode|Number of ports|Slave Interface|^MII Status|Partner Mac' | sed 's/^[ \t]*//' | paste -sd'|' | sed 's/|/ | /g'; }
for _ in $(seq 12); do sleep 1; ip netns exec l2-srv grep -q 'Number of ports: 2' /proc/net/bonding/bond0 && break; done; show
ip netns exec l2-srv ping -c1 -W2 10.9.9.2 | grep loss; ip -n l2-sw link set port1 down; sleep 1; echo "one cable removed:"; show; ip netns exec l2-srv ping -c1 -W2 10.9.9.2 | grep loss
echo "=== STP: three switches in a triangle"
for n in a b c; do ip netns add l2-$n; ip -n l2-$n link add br0 type bridge stp_state 1 forward_delay 200 hello_time 100 max_age 600 priority $([ $n = a ] && echo 4096 || echo 32768); ip -n l2-$n link set br0 up; done
cable() { ip link add "to-$2" netns "l2-$1" type veth peer name "to-$1" netns "l2-$2"; ip -n "l2-$1" link set "to-$2" master br0 up; ip -n "l2-$2" link set "to-$1" master br0 up; }
cable a b; cable a c; cable b c; sleep 8
ports() { for n in a b c; do echo "switch $n: $(ip netns exec l2-$n bridge -d link show 2>/dev/null | grep -oE 'to-[abc]@?[^ ]*|state [a-z]+' | sed 's/@.*//; s/state //' | paste -sd' ')"; done; }
ports; ip -n l2-a link set to-b down; t=$(date +%s); until ports | grep 'switch c' | grep -q 'to-b: forwarding'; do sleep 0.5; [ $(($(date +%s)-t)) -lt 40 ] || break; done
echo "cable a-b removed, the reserve path is open after $(($(date +%s)-t)) s (max age 6 s + 2 x forward delay 2 s in this lab; 20 + 2 x 15 s by default):"; ports
echo "=== done, everything is removed"
