---
title: "Enterprise Networking: Fundamentals, Subnetting, Switching, Routing and Troubleshooting"
subtitle: "Documents 40, 41 and 42"
---

# Part A. Foundations

## 1. What a network does

**One sentence:** a network moves small packets of data from one address to another, and each layer has one job.

**Analogy: the postal service.** Your letter (data) goes into an envelope with a person's name (**port**), a street address (**IP address**), and each delivery van only knows the next stop (**MAC address**). The letter does not change. The van changes at each stop.

![Layers](../assets/net_layers.svg)

| OSI layer | TCP/IP layer | Job | Examples | When it breaks |
|---|---|---|---|---|
| 7–5 Application, Presentation, Session | Application | Meaning of the data | HTTP, DNS, TLS, SSH | 500 errors, certificate errors |
| 4 Transport | Transport | Which program, reliable or not | TCP, UDP, ports | "Connection refused" |
| 3 Network | Internet | Which computer, which route | IP, ICMP | "Network is unreachable" |
| 2 Data link | Link | Next device on this network | Ethernet, MAC, VLAN | ARP shows `INCOMPLETE` |
| 1 Physical | Link | Bits on a cable | Copper, fibre, optics | Link is down, CRC errors |

**Memory:** from layer 1 to 7: *Please Do Not Throw Sausage Pizza Away*.

**What happens when a phone app opens `https://api.example.com`:**

1. **DNS** changes the name to an IP address.
2. The phone compares the address with its own subnet. It is not local, so the packet goes to the **default gateway**.
3. **ARP** (Address Resolution Protocol) finds the gateway's MAC address.
4. Routers forward the packet, one hop at a time.
5. **TCP** opens a connection with three packets: SYN, SYN-ACK, ACK.
6. **TLS** checks the certificate and starts encryption.
7. **HTTP** carries the request.

A fault at any step looks the same to a customer: "the app does not work". Your job is to find *which step*.

## 2. Vocabulary

| Term | Simple meaning |
|---|---|
| MAC address | Hardware address, used only inside one local network |
| IP address | Logical address, used across networks |
| Subnet | A group of addresses that can talk directly, without a router |
| Default gateway | The router that takes packets for all other networks |
| ARP | "Who has this IP? Tell me your MAC." Local network only |
| TCP | Connection, order, delivery is confirmed. Payments, web, SSH |
| UDP | No connection and no confirmation, but fast. DNS queries, voice, time |
| ICMP | Control messages. `ping` uses it |
| NAT / PAT | Changes addresses / also changes ports, so many devices share one public IP |
| MTU | Largest packet on a link, usually 1500 bytes |
| Broadcast domain | All devices that receive a broadcast: one VLAN |
| Collision domain | Old shared-cable problem. On a modern full-duplex switch each port is separate |

**Private address ranges:** `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`. They are not routed on the internet.

**Ports to know by heart:** 22 SSH, 25 SMTP, 53 DNS, 67/68 DHCP, 80 HTTP, 123 NTP, 161/162 SNMP, 389/636 LDAP/LDAPS, 443 HTTPS, 514 syslog, 623 IPMI, 1521 Oracle, 3306 MySQL, 3389 RDP, 5432 PostgreSQL, 6379 Redis, 9092 Kafka.

**IPv6 in short:** 128 bits, written in hexadecimal: `2001:db8::10`. A normal LAN is `/64`. `fe80::` addresses are link-local. There is no broadcast and no ARP: Neighbor Discovery (ICMPv6) replaces them, so **never block all ICMPv6**. Check it with `ip -6 addr` and `ip -6 route`. A frequent hidden fault: DNS returns an IPv6 address, but IPv6 does not work on the path.

# Part B. Subnetting

## 3. The only idea you need

An IPv4 address has 32 bits. The prefix (`/24`) says how many bits belong to the *network*. The rest are for *hosts*.

- Addresses in a subnet = 2^(32 − prefix). Usable hosts = that number **minus 2** (network and broadcast).
- `/31` is an exception for point-to-point links: both addresses are usable (RFC 3021).

| Prefix | Mask | Block size | Usable hosts |
|---|---|---|---|
| /24 | 255.255.255.0 | 256 | 254 |
| /25 | 255.255.255.128 | 128 | 126 |
| /26 | 255.255.255.192 | 64 | 62 |
| /27 | 255.255.255.224 | 32 | 30 |
| /28 | 255.255.255.240 | 16 | 14 |
| /29 | 255.255.255.248 | 8 | 6 |
| /30 | 255.255.255.252 | 4 | 2 |
| /23 | 255.255.254.0 | 2 in octet 3 | 510 |
| /22 | 255.255.252.0 | 4 in octet 3 | 1022 |
| /20 | 255.255.240.0 | 16 in octet 3 | 4094 |

## 4. The block method (no binary needed)

1. Find the **interesting octet**: the last one where the mask is not 0.
2. **Block size** = 256 − mask value in that octet.
3. Find the multiple of the block size that is equal to or just below your number. That is the **network**.
4. The next block minus 1 is the **broadcast**. Everything between them is usable.

**Worked example, `10.20.35.77/20`** (tested with `labs/subnet_trainer.py show`):

```
Address 10.20.35.77  prefix /20  mask 255.255.240.0
1. The interesting octet is number 3 (mask value 240).
2. Block size = 256 - 240 = 16.
3. 35 falls in the block 32 to 47.
4. Network 10.20.32.0   broadcast 10.20.47.255
5. Hosts 10.20.32.1 to 10.20.47.254   usable 4094
```

## 5. Design a VLAN plan (VLSM)

VLSM (Variable Length Subnet Masking) means subnets of different sizes. **Rule: place the largest first.**

Task: from `10.50.0.0/22`, make networks for 100 application servers, 25 databases, 12 management interfaces and one router link. **Tested output:**

```
$ ./subnet_trainer.py plan 10.50.0.0/22 app=100 db=25 mgmt=12 p2p=2
name       needs  subnet             hosts                           usable
app          100  10.50.0.0/25       10.50.0.1 - 10.50.0.126         126
db            25  10.50.0.128/27     10.50.0.129 - 10.50.0.158       30
mgmt          12  10.50.0.160/28     10.50.0.161 - 10.50.0.174       14
p2p            2  10.50.0.176/30     10.50.0.177 - 10.50.0.178       2
```

**Senior view:** this answer is correct but too tight. In a real design I would use a full `/24` per VLAN, because addresses are cheap inside `10.0.0.0/8` and changing them later is expensive. I would also match the numbers (VLAN 30 = `10.50.30.0/24`), so people can read them at 3 a.m.

## 6. Practise until it is automatic

```bash
./subnet_trainer.py quiz --level 1      # /24
./subnet_trainer.py quiz --level 2      # /25 to /30
./subnet_trainer.py quiz --level 3      # /12 to /30
```

**Paper exercises:** 1) `192.168.10.130/26`: network and broadcast? 2) `172.16.77.5/21`: network? 3) How many usable hosts in a /27? 4) Are `10.1.1.60/27` and `10.1.1.66/27` in the same subnet? 5) You need 60 hosts: smallest prefix? 6) `10.0.0.0/24` must be divided into 4 equal parts: which prefix, and what is the third network?

**Answers:** 1) .128 and .191. 2) 172.16.72.0. 3) 30. 4) No: .32–.63 and .64–.95. 5) /26. 6) /26, 10.0.0.128.

# Part C. Switching and routing

## 7. Switching and VLANs

A **switch** learns which MAC address is behind each port and sends frames only there. A **VLAN** (Virtual LAN) divides one switch into several separate networks.

**Why it matters in finance:** database, application, office and management traffic must be separated. Traffic between VLANs must pass a router or firewall, and there you can control and log it.

| Term | Meaning |
|---|---|
| Access port | Belongs to one VLAN. For a normal server or PC |
| Trunk port | Carries many VLANs. Each frame has an **802.1Q** tag with the VLAN number |
| Native VLAN / PVID | VLAN for frames without a tag. It must be **the same on both ends** |
| Inter-VLAN routing | A router or layer 3 switch connects the VLANs |
| STP | Spanning Tree Protocol: blocks a spare link to prevent a loop. A loop can stop a whole network in seconds |
| LACP | Joins several cables into one logical link: more capacity, and it survives a cable failure |
| VRRP | Two routers share one virtual gateway address. If one fails, the other takes over |

**Example, Huawei VRP command style.** *Illustrative: not tested here, because no VRP device was available. Commands differ between product series and versions, so check the manual of your model.*

```
system-view
vlan batch 10 30
interface GigabitEthernet0/0/1
 port link-type access
 port default vlan 10
interface GigabitEthernet0/0/24
 port link-type trunk
 port trunk allow-pass vlan 10 30
interface Vlanif10
 ip address 10.10.10.1 255.255.255.0
display vlan
display interface brief
display ip routing-table
```

On some product lines and versions the changes take effect only after `commit`. `save` writes them to permanent storage, so changes without `save` are lost at a reboot.

**On Linux:**

```bash
ip link add link eth0 name eth0.10 type vlan id 10     # temporary: gone after a reboot
nmcli con add type vlan con-name vlan10 ifname eth0.10 dev eth0 id 10 ip4 10.10.10.11/24   # permanent, NetworkManager
```

## 8. Routing

A router chooses the **most specific** route (longest prefix). `10.1.1.0/24` wins over `10.0.0.0/8`, and `0.0.0.0/0` (the default route) is used last.

```bash
ip route                         # the table
ip route get 10.10.30.5          # which route will REALLY be used, and from which source address?
```

| | Static | OSPF | BGP |
|---|---|---|---|
| Who sets the routes | You, by hand | Routers inside one organisation learn from each other | Organisations and internet providers exchange routes |
| Chooses the path by | What you wrote | Lowest cost (bandwidth) | Policy and attributes such as AS path |
| Good for | Small or simple networks | Data centre or campus | Internet, cloud Direct Connect/ExpressRoute, large data centres |
| Typical fault | Nobody updated the route | Neighbour not "Full": area, timers, MTU or authentication differ | Session not "Established": TCP 179, AS number |

**Asymmetric routing** means requests and replies use different paths. Routers accept it. *Stateful firewalls* do not, because they see only half of the connection.

# Part D. Troubleshooting

## 9. The path method

Go from the application to the server, from the server to the gateway, and from there to the destination. **Stop at the first step that fails.**

| Step | Question | Command | Healthy |
|---|---|---|---|
| 1 | Is the link up? | `ip -br link`, `ethtool eth0` | `UP`, expected speed, full duplex |
| 2 | Is the address correct? | `ip -br addr` | Right IP **and prefix** |
| 3 | Is there a route? | `ip route get DEST` | The right gateway and source |
| 4 | Is the gateway reachable? | `ping GATEWAY`, `ip neigh` | Reply. State `REACHABLE` or `STALE` |
| 5 | Is the destination reachable? | `ping`, `mtr -rwc 50 DEST` | Low loss at the **last** hop |
| 6 | Does the name resolve? | `dig NAME`, `getent hosts NAME` | The expected address |
| 7 | Is the port open? | `nc -vz HOST PORT` | `succeeded` |
| 8 | Does the service answer? | `curl -v https://...` | Status 200, valid certificate |
| 9 | Still unclear? | `tcpdump` on **both** ends | You see where packets disappear |

> Ping can be blocked on purpose. "No ping" does not prove "down", so test the real port. In `mtr`, loss at a *middle* hop that does not continue to the last hop is normally only a router that limits its own answers.

## 10. Lab: six network faults

**Script:** `labs/network_lab.sh` (root, lab VM). It builds three hosts in three VLANs and one router inside Linux *network namespaces*, then breaks them one at a time. Your real network is not changed.

![Lab topology](../assets/net_lab.svg)

**Tested output** (Ubuntu 24.04 VM, with real 802.1Q tags):

```
### 1. Build hosts, 802.1Q VLAN sub-interfaces and the router
lo               UNKNOWN        127.0.0.1/8 
e0@if2           UP             
e0.10@e0         UP             10.10.10.11/24 
routes on app:
default via 10.10.10.1 dev e0.10 
10.10.10.0/24 dev e0.10 proto kernel scope link src 10.10.10.11 

### 2. Healthy path: gateway, other VLAN, DNS, TCP
app -> 10.10.10.1: OK
app -> 10.10.30.5: OK
DNS: db.lab = 10.10.30.5
app -> 10.10.30.5:5432: open
traceroute to 10.10.30.5 (10.10.30.5), 30 hops max, 60 byte packets
 1  10.10.10.1  3.293 ms
 2  10.10.30.5  0.876 ms

### 3. See the 802.1Q tag on the wire (tcpdump on the trunk port)
9e:8f:ed:68:7e:1c > d6:3b:03:fa:76:10, ethertype 802.1Q (0x8100), length 102: vlan 10, p 0, ethertype IPv4 (0x0800), 10.10.10.11 > 10.10.30.5: ICMP echo request, id 2957, seq 1, length 64

### 4. FAULT A: missing default gateway
app -> 10.10.10.1: OK
app -> 10.10.30.5: FAIL (Network is unreachable)
evidence: RTNETLINK answers: Network is unreachable
app -> 10.10.30.5: OK

### 5. FAULT B: wrong subnet mask (/16 instead of /24)
app -> 10.10.30.5: FAIL (100% packet loss)
evidence: 10.10.30.5 dev e0.10 src 10.10.10.11 uid 0 
10.10.30.5 dev e0.10 INCOMPLETE 
app -> 10.10.30.5: OK

### 6. FAULT C: the router firewall DROPS the port, then REJECTS it. Compare the symptoms
ops -> 10.10.30.5: OK
ops -> 10.10.30.5:5432: TIMED OUT (packets dropped?)
app -> 10.10.30.5:5432: open
ops -> 10.10.30.5:5432: Connection refused

### 7. FAULT D: service down (host is up, nothing listens)
app -> 10.10.30.5:5433: Connection refused
evidence on srv:
LISTEN 10.10.30.5:53
LISTEN 10.10.30.5:5432

### 8. FAULT E: DNS server gone, but the network is fine
;; communications error to 10.10.30.5#53: connection refused
app -> 10.10.30.5: OK
app -> 10.10.30.5:5432: open

### 9. FAULT F: return route missing on the server (asymmetric problem)
app -> 10.10.30.5: FAIL (100% packet loss)
requests arrive at srv, no replies leave:
IP 10.10.10.11 > 10.10.30.5: ICMP echo request, id 3117, seq 1, length 64
IP 10.10.10.11 > 10.10.30.5: ICMP echo request, id 3117, seq 2, length 64

Lab complete (cleanup runs automatically)
```

## 11. Read the evidence

| Fault | Symptom | The proof | Fix |
|---|---|---|---|
| A. No default gateway | Local works, remote says "Network is unreachable" **immediately** | `ip route` has no `default` | Add the gateway and make it permanent |
| B. Wrong mask | Some networks work, others lose 100% | `ip route get` shows **no `via`**; ARP is `INCOMPLETE`: the host looks for a remote address on its own network | Correct the prefix |
| C1. Firewall drops | Ping works, the port **times out** | The other client can connect; the firewall counter increases | Correct the rule, with approval |
| C2. Firewall rejects | "Connection refused", the same as a stopped service | The service does listen (`ss -ltn` on the server) | The same |
| D. Service down | "Connection refused" | `ss -ltn` on the server does not show the port | Start the service |
| E. DNS down | Names fail, IP addresses work | `dig @SERVER` fails, `ping IP` works | Restore DNS, use two DNS servers |
| F. No return route | 100% loss, but the server **receives** the requests | `tcpdump` on the server: requests only, no replies | Add the route on the *server's* side |

**Timeout or refused?** This difference saves the most time. *Refused* is an answer: something said no. *Timeout* is silence: a drop, a wrong route, or a dead host.

## 12. More faults you will meet

- **Duplicate IP address.** The connection works, then stops, then works. The MAC address for one IP changes. Test: `arping -D -I eth0 10.0.0.5` (`-D` = duplicate detection). *Fix:* find the second device by its MAC in the switch table.
- **MTU problem, very common with VPNs.** Ping and small requests work, large answers hang. Test: `ping -M do -s 1472 HOST` (1472 + 28 bytes of headers = 1500). Reduce the size until it works. *Fix:* set a correct MTU or TCP MSS clamping, and do not block ICMP "fragmentation needed".
- **VLAN mismatch.** The link is up, but ARP gets no answer, even from the gateway. Check the access VLAN, the allowed VLANs on the trunk, and the native VLAN.
- **Loop.** All devices become slow at once, switch lights blink constantly, CPU on the switches is high. Remove the last cable that was added. Then check STP.
- **Packet loss with errors.** `ip -s link` and `ethtool -S eth0 | grep -iE 'err|crc|drop'`. Rising CRC errors mean a cable, an optic or a port.
- **VPN (IPsec) down.** Phase 1 fails: different keys, algorithms or blocked UDP 500/4500. Phase 1 works but Phase 2 fails: the traffic selectors (subnets) differ. Tunnel is up but no traffic: routes, firewall or NAT.

**`tcpdump` in five patterns:**

```bash
tcpdump -ni any host 10.10.30.5 and port 5432          # one conversation
tcpdump -ni eth0 'tcp[tcpflags] & tcp-syn != 0'        # new connections only
tcpdump -ni eth0 -w /tmp/case123.pcap -C 50 -W 4 ...   # save for Wireshark, max. 4 files of 50 MB
```

SYN without an answer = dropped. SYN then RST = refused. SYN, SYN-ACK, ACK, then silence = the application is slow. **A capture can contain customer data:** limit it, protect it, delete it.

## 13. DNS in practice

```bash
dig +short api.example.com            # just the answer
dig api.example.com @10.0.0.53        # ask one particular server
dig +trace api.example.com            # follow the chain from the root
resolvectl status                     # which DNS servers this host uses (systemd-resolved)
getent hosts api.example.com          # what APPLICATIONS see: includes /etc/hosts
```

`dig` ignores `/etc/hosts`, but applications do not. If `dig` and `getent` disagree, look there. `NXDOMAIN` = the name does not exist. `SERVFAIL` = the DNS server had a problem. Timeout = you did not reach it. Before a planned address change, reduce the TTL one day earlier.

# Part E. Advanced switching and routing

> **Labs in this part:** `labs/layer2_lab.sh` (LACP, STP) and `labs/routing_lab.sh` (OSPF, BGP, VRRP, PAT) were **tested**: the first in an Ubuntu 24.04 VM, the second with FRRouting in network namespaces. Huawei VRP commands are **illustrative**: they follow the general VRP style, but views and options differ between models and versions. Check them in the command reference of your device.

## 14. Two cables, one connection: LACP

**One sentence:** link aggregation joins several cables into one logical connection, and LACP (*Link Aggregation Control Protocol*, 802.3ad/802.1AX) checks that both ends agree.

> **Analogy.** Two lanes on one road. If one lane is closed, the traffic uses the other. But one single car does not become faster because there are two lanes: **one connection normally uses one cable**.

**Tested output:**

```
Bonding Mode: IEEE 802.3ad Dynamic link aggregation | MII Status: up | Number of ports: 2 | Partner Mac Address: 52:f4:3c:47:a6:ea
one cable removed:
... | Number of ports: 1 | ... | Slave Interface: port1 | MII Status: down | Slave Interface: port2 | MII Status: up
1 packets transmitted, 1 received, 0% packet loss
```

**Read it:** `Number of ports: 2` is the important value. If it is 1 although both cables are connected, the ends do not agree. A partner MAC of `00:00:00:00:00:00` means that the switch does not speak LACP on these ports.

| Huawei VRP (illustrative) | Linux |
|---|---|
| `interface Eth-Trunk 1` / `mode lacp` / `trunkport GigabitEthernet 0/0/1 to 0/0/2` | `mode 802.3ad` in netplan or `nmcli` |
| `display eth-trunk 1` | `cat /proc/net/bonding/bond0` |

Two cables to **two** switches need a special function (stack, M-LAG), or the simple mode `active-backup`.

## 15. No loops: STP

A ring of switches without protection repeats each broadcast for ever. In seconds, the network stops: a **broadcast storm**. **STP** (*Spanning Tree Protocol*) blocks one port and opens it only when another path fails.

The switch with the *lowest* priority becomes the **root**. Set it by hand on the central switch. Otherwise the oldest switch may win by chance.

**Tested output,** three switches in a triangle:

```
switch a: to-b: forwarding to-c forwarding
switch b: to-a: forwarding to-c: forwarding
switch c: to-a forwarding to-b: blocking
cable a-b removed, the reserve path is open after 8 s (max age 6 s + 2 x forward delay 2 s in this lab; 20 + 2 x 15 s by default)
switch c: to-a forwarding to-b: forwarding
```

**Lesson:** with the old standard values, this failure can take up to 50 seconds. **RSTP** (rapid) and **MSTP** (several VLAN groups) need normally about a second or less with point-to-point links. Never switch STP off "because it is slow".

**Protection for ports to PCs:** *edge port* (starts at once) together with *BPDU protection* (the port is closed if somebody connects a switch).

**Signs of a loop:** all lamps blink in the same rhythm, switch CPU 100%, `MAC flapping` in the log. First action: remove the last cable that was connected.

## 16. Routers that talk to each other: OSPF and BGP

![The routing lab](../assets/routing_lab.svg)

**Static route:** you write the way by hand. Good for few networks. **Dynamic routing:** routers tell each other what they know, and calculate again after a failure.

| | OSPF | BGP |
|---|---|---|
| Used | *Inside* one organisation | *Between* organisations, internet, large data centres |
| Idea | Every router knows the complete map and calculates the cheapest path (Dijkstra) | Neighbours tell paths. *Policy* decides |
| Neighbours | Found automatically in the area | Configured by hand, TCP 179 |
| Speed | Quick | Slower, very many routes |
| Key word | **Cost, area** | **AS number, AS path, filter** |

**AS** (*Autonomous System*) = a network under one administration. **eBGP** = between two AS, **iBGP** = inside one.

**Tested output, OSPF and BGP:**

```
Neighbor ID     Pri State           Up Time         Dead Time Address         Interface
1.1.1.1           1 Full/Backup     0.450s             2.997s 10.0.13.1       to-r1
2.2.2.2           1 Full/Backup     5.449s             2.665s 10.0.23.1       to-r2

R1:  Known via "ospf", distance 110, metric 20, best
     * 10.0.13.2, via to-r3

BGP on R3 (the filter hides 10.99.0.0/16)
*> 198.51.100.0/24  203.0.113.1        0             0 65020 i
```

**Read it.** `Full` = the neighbours have the same map. `Init` or `ExStart` for a long time = a problem: different area, mask, timers, authentication, or MTU. *Distance* 110 is the trust in the source: directly connected 0, static 1, OSPF 110 in FRR and Cisco. Huawei VRP calls it *preference*, with other values (OSPF 10, static 60).

**A filter in both directions is a duty with BGP.** The provider also offered `10.99.0.0/16`, and our prefix list refused it. Without filters, a mistake of the partner becomes your outage, and your mistake becomes an outage of the internet.

**Failure test:** 60 pings with 0.1 s distance, and the line R1–R3 was cut: **0% loss** in our lab, because both routers saw the dead link at once. If a media converter or provider network stands between them, the port stays "up", and OSPF waits for its *dead interval* (40 s by default). **BFD** (*Bidirectional Forwarding Detection*) finds this in less than a second.

```
# Huawei VRP, illustrative
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.0.0 0.255.255.255          (this is a wildcard mask: 0 = must match)
display ospf peer brief
display ip routing-table 10.3.3.10
```

## 17. The gateway that does not die: VRRP

A server knows only one default gateway. **VRRP** (*Virtual Router Redundancy Protocol*) gives two routers one shared address. The *master* answers, and the *backup* takes over.

**Tested output:**

```
r1:  Status (v4) Master      r2:  Status (v4) Backup
=== gateway R1 loses its LAN: 60 packets transmitted, 60 received, 0% packet loss
r2:  Status (v4) Master
```

**A real fault from this lab.** In the first version, VRRP said "R1 is master", but `traceroute` showed the path through R2. The reason: Linux answers ARP questions for *every* address that it knows, on every interface, so the backup router also answered for the virtual address. The settings `arp_ignore=1` and `arp_announce=2` corrected it. **Lesson: a green status is a claim. The path is the proof.**

**Second trap:** the master is alive, but its line to the outside is broken. VRRP does not notice it. *Track* the uplink, so that the priority falls.

## 18. NAT and PAT

**NAT** (*Network Address Translation*) changes an address. **PAT** (*Port Address Translation*, also "masquerade" or "NAT overload") lets many private hosts share one public address, by using different ports.

**Tested output:**

```
no answer: the provider has no route back to 10.1.1.0/24
--- after "masquerade" on R3
64 bytes from 198.51.100.1: icmp_seq=1 ttl=62 time=0.163 ms
```

| Kind | Changes | Use |
|---|---|---|
| Source NAT / PAT | Sender | Office → internet |
| Destination NAT | Receiver | Internet → server inside |
| Static 1:1 | Both directions | Partner connections with overlapping networks |

**Limits:** one public address has about 64,000 ports for each destination address and port. A payment gateway behind PAT with many short connections to one partner can use them up. NAT also hides the original sender. In an investigation you need the translation log. **NAT is not a firewall.**

## 19. IPv6 without fear

IPv6 addresses have 128 bits, written as eight groups: `2001:0db8:0020:0000:0000:0000:0000:0011` = `2001:db8:20::11`. Remove leading zeros, and replace *one* series of zero groups by `::`.

| Range | Meaning |
|---|---|
| `2000::/3` | Public (global) |
| `fe80::/10` | Link-local: only on this cable, every interface has one. Needs the interface: `ping fe80::1%eth0` |
| `fc00::/7` | Private (ULA), normally `fd...` |
| `ff00::/8` | Multicast. There is no broadcast |
| `::1` | Loopback |

A normal LAN is a **/64**. A site often receives a /48: 65,536 networks of size /64. **Neighbour Discovery** (ICMPv6) replaces ARP, so never block ICMPv6 completely. Addresses come from SLAAC (router announcement) or DHCPv6.

**Security trap:** the firewall rules are perfect for IPv4, and IPv6 is open. `ss -ltn` shows `[::]:22`. nftables with the family `inet` covers both.

## 20. Huawei VRP: the first commands (illustrative)

| Goal | VRP | Cisco-style |
|---|---|---|
| Configuration mode | `system-view` | `configure terminal` |
| Show | `display ...` | `show ...` |
| Undo | `undo ...` | `no ...` |
| Interfaces | `display interface brief` | `show ip interface brief` |
| Actual configuration of this place | `display this` | none |
| Access port | `port link-type access`, `port default vlan 20` | `switchport access vlan 20` |
| Trunk | `port link-type trunk`, `port trunk allow-pass vlan 10 20` | `switchport trunk allowed vlan 10,20` |
| MAC, ARP | `display mac-address`, `display arp` | `show mac address-table`, `show arp` |
| Neighbours | `display lldp neighbor brief` | `show lldp neighbors` |
| Log | `display logbuffer` | `show logging` |
| Save | `save` | `copy run start` |

On some modern data centre devices, changes need **`commit`** before they are active. **Read-only commands (`display`) are safe. `system-view` is the door to changes: enter only with approval.** For practice, use Huawei's simulator eNSP/eNSP Pro if you have access, or the FRR and Linux labs here.

## 21. Wireshark in ten lines

Capture on the server, read on your PC: `tcpdump -ni eth0 -s 128 -c 5000 -w /tmp/c.pcap host 192.0.2.10 and port 443`. `-s 128` keeps only headers: less data, fewer secrets. **A capture can contain customer data: approval, protected storage, deletion.**

| Display filter | Shows |
|---|---|
| `tcp.flags.syn==1 && tcp.flags.ack==0` | Attempts to connect |
| `tcp.analysis.retransmission` | Lost packets |
| `tcp.flags.reset==1` | Refused or ended connections |
| `tcp.analysis.zero_window` | The *receiver* is overloaded, not the network |
| `dns.flags.rcode != 0` | DNS errors |
| `tls.alert_message` | TLS problems |

# Part F. Revise and prove it

## 22. Interview questions with reasoning

**Q1. Users say "the network is slow".** I ask for one example: who, to what, since when. Then I separate the parts with `curl -w '%{time_namelookup} %{time_connect} %{time_appconnect} %{time_starttransfer}\n' -o /dev/null -s URL`. High *connect* time is the network. High *time to first byte* with a fast connect is the application or database. Then I do not discuss opinions, but numbers.

**Q2. App server A cannot reach the database, but B can.** Same destination, so the service is up. I compare A and B: subnet, route, source address, firewall rule by source. `ip route get` on both, then `tcpdump` on the database server: does A's SYN arrive?

**Q3. How would you separate a payment platform's network?** Zones: public (load balancer, WAF), application, database, management (iBMC, hypervisor), partner links. Default deny between zones, and only listed flows allowed. Management is reachable only through a bastion with MFA. The cost is more rules to maintain, so I keep the rules in Git with an owner for each.

## 23. Assessment

Without notes: (1) ten subnet questions at level 3 in 15 minutes, with at least 9 correct; (2) draw the path of a packet from an app server to a database in another VLAN, with MAC and IP addresses at each hop; (3) build two VLANs with inter-VLAN routing in a simulator such as Huawei eNSP, GNS3 or EVE-NG; (4) change `network_lab.sh` to create one new fault, and write its diagnosis.

# Related documents

Document 43: DNS, DHCP, NTP, LDAP, RADIUS, SNMP, VPN and IPsec. Document 46: reverse proxies and load balancers. Document 45: segmentation and firewalls.

# References

- RFC 1918 (private addresses), RFC 3021 (/31 links), RFC 4632 (CIDR), RFC 8200 (IPv6): <https://www.rfc-editor.org/>
- `man ip`, `man tcpdump`, `man ss`, `man nft`
- Red Hat, Configuring and managing networking: <https://docs.redhat.com/>
- Huawei enterprise product documentation (choose your switch model): <https://support.huawei.com/enterprise/en/index.html>
