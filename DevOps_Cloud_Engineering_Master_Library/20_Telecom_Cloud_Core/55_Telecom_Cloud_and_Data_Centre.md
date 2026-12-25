---
title: "Telecom Cloud and Data Centre"
subtitle: "Document 55. NFV, OpenStack, containers for network functions, telecom networks, and the room where it all stands"
---

# How to use this document

Earlier documents teach Linux, virtual machines, Docker, Kubernetes and networks for normal applications. This one adds what is **different when the application is a telephone network**.

| You need first | Document |
|---|---|
| Virtualisation, Proxmox, VMware, KVM | 38 |
| Docker, Kubernetes basics | 05 |
| IP, VLAN, OSPF, BGP, IPsec | 40, 41 |
| Cloud models, high availability, disaster recovery | 04, 08 |

**Tested:** the network labs of chapter 6 (Ubuntu 24.04), and the 5G functions as containers. **Illustrative:** OpenStack and Kubernetes examples, marked in the text.

# 1. Why telecom is special

| Normal web application | Core network function |
|---|---|
| One second delay is annoying | 100 ms delay breaks voice |
| A restart loses a page view | A restart can lose 100,000 sessions, and all come back at once |
| One network card | Five to eight separate networks |
| TCP and HTTP | SCTP, GTP, UDP with millions of small packets |
| Update each day | Update in a planned night, with the supplier |
| "99.9% is good" | Goal often 99.999%: 5 minutes per **year** |

# 2. NFV: the model that everybody uses

**NFV**, *Network Functions Virtualisation*, separates the function from the hardware. The model comes from ETSI, the European standards institute, and is also used in Huawei documents (Document 54).

![The ETSI NFV model](../assets/nfv.svg)

| Word | Full name | Job | In your homelab |
|---|---|---|---|
| **VNF** | Virtualised Network Function | A function as virtual machines | Open5GS in a VM |
| **CNF** | Cloud-native (containerised) Network Function | A function as containers | Open5GS in `labs/core5g` |
| **NFVI** | NFV Infrastructure | Servers, storage, network, hypervisor | Proxmox host |
| **VIM** | Virtualised Infrastructure Manager | Gives machines, networks, disks. Usually OpenStack | Proxmox API |
| **VNFM** | VNF Manager | Creates, heals, scales **one** function | Compose, your scripts |
| **NFVO** | NFV Orchestrator | Builds a complete **service** from many functions | Ansible, Terraform |
| **MANO** | Management and Orchestration | VIM + VNFM + NFVO | all together |
| **EM, OSS, BSS** | Element Manager; Operations / Business Support System | Manages one function; the operator's tools; customers and bills | Grafana; – |

**Interview sentence:** "NFVI is where it runs, VNF is what runs, MANO is who arranges it."

# 3. OpenStack in one hour

**OpenStack** is free software that makes a private cloud from many servers. Proxmox manages virtual machines for an administrator. OpenStack gives **customers and programs** an API with projects, limits and networks.

| Service | Job | Compare with Proxmox |
|---|---|---|
| **Keystone** | Login, projects, roles | Datacenter permissions |
| **Nova** | Virtual machines, choice of the host | qm |
| **Neutron** | Networks, routers, security groups, floating addresses | bridges, SDN |
| **Cinder** | Block storage | storage, Ceph |
| **Glance** | Images | templates |
| **Swift** | Object storage | – |
| **Heat** | Deployment from a file | Terraform |
| **Horizon** | Web page | web page |

**Illustrative**, reading commands with the official client:

```bash
openstack server list --all-projects --status ERROR
openstack server show app-01 -c status -c 'OS-EXT-SRV-ATTR:host' -c fault
openstack compute service list          # is one compute host "down"?
openstack network agent list            # is a network agent dead?
openstack hypervisor stats show
```

**A machine stays in ERROR: the way of the request.** API → Keystone (rights) → scheduler (*No valid host was found*: not enough CPU, memory, huge pages, or a placement rule cannot be met) → compute host (image, disk) → Neutron (port, address). Read the `fault` field first, then the log of the service with the **request ID**.

**Rules for telecom machines**

| Term | Meaning | Why |
|---|---|---|
| **Anti-affinity** | Two instances of a pair never on the same host | One dead host must not take both |
| **Host aggregate, zone** | Group of hosts with the same property | User plane only on hosts with fast cards |
| **Flavor** | Size of a machine: CPUs, memory, extra properties | Exactly as the supplier says |
| **Evacuate, live migration** | Move machines after / before a host failure | Not all telecom machines allow live migration. [CONFIRM] |

# 4. Fast packets: CPU and memory

A user plane function moves millions of packets per second. The normal way through the kernel is too slow. Five words that you will meet in every design:

| Word | Simple meaning | Check on Linux (read only) |
|---|---|---|
| **NUMA** | A server with two processors is two halves. Memory of the other half is slower | `lscpu \| grep NUMA`, `numastat` |
| **CPU pinning** | A virtual CPU always has the same real CPU, alone | `taskset -pc PID` |
| **Huge pages** | Memory in blocks of 2 MB or 1 GB instead of 4 KB | `grep Huge /proc/meminfo` |
| **SR-IOV** | One network card appears as many. A machine gets its own part, without the virtual switch | `lspci \| grep -i "virtual function"` |
| **DPDK** | The program reads the card directly, without the kernel. One CPU is always at 100% | That is **normal**: count packets, not CPU |

**Two traps.** (1) `top` shows 100% for a DPDK process: no fault. (2) `tcpdump` on the host sees **nothing** when packets go by SR-IOV or DPDK. You need the capture tool of the product, or a mirror port of the switch.

**Card, CPU and memory must be in the same NUMA half.** If not, throughput falls by a third or more, without any error message.

# 5. Kubernetes for network functions

| Object | For normal applications | For network functions |
|---|---|---|
| **Deployment** | Web server without own data | Signaling workers without state |
| **StatefulSet** | Database: fixed name (`udr-0`), own disk, start in order | Functions that other elements know by name |
| **DaemonSet** | One pod on each node: log collector | Network plug-in, node monitoring, time |
| **CNI**, *Container Network Interface* | Plug-in that gives pods a network (Calico, Cilium) | **Multus** gives a pod **several** networks: N2, N3, N4, management |
| **CSI**, *Container Storage Interface* | Plug-in for disks | the same |
| **Service** | Stable address, load balancing | SCTP needs support by plug-in and load balancer |
| **NetworkPolicy** | Who may talk to whom | Only for networks that the main plug-in controls. Multus networks need their own protection |
| **PodDisruptionBudget** | At least N pods during maintenance | Protects a pair during node updates |
| **Operator** | Program that knows how to run a complex application | Supplier's lifecycle tool |

**Example.** The numbers for processor and memory are examples. The same design with a small stand-in program was tested, see below:

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata: { name: udr, namespace: core }
spec:
  serviceName: udr                       # gives the names udr-0.udr, udr-1.udr
  replicas: 2
  selector: { matchLabels: { app: udr } }
  template:
    metadata: { labels: { app: udr } }
    spec:
      terminationGracePeriodSeconds: 60  # time to say goodbye to partners
      affinity:
        podAntiAffinity:                 # never both on one node
          requiredDuringSchedulingIgnoredDuringExecution:
            - labelSelector: { matchLabels: { app: udr } }
              topologyKey: kubernetes.io/hostname
      containers:
        - name: udr
          image: registry.example.lab/udr:1.4.2          # exact version, never "latest"
          resources: { requests: { cpu: "2", memory: 4Gi }, limits: { cpu: "2", memory: 4Gi } }   # equal = guaranteed
          readinessProbe: { httpGet: { path: /ready, port: 8080 }, periodSeconds: 5 }
          volumeMounts: [{ name: data, mountPath: /data }]
  volumeClaimTemplates:
    - metadata: { name: data }
      spec: { accessModes: [ReadWriteOnce], resources: { requests: { storage: 20Gi } } }
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: udr-only-from-udm, namespace: core }
spec:
  podSelector: { matchLabels: { app: udr } }
  policyTypes: [Ingress]
  ingress:
    - from: [{ podSelector: { matchLabels: { app: udm } } }]
      ports: [{ port: 7777, protocol: TCP }]
```

**Tested** on a cluster of three nodes (kind, Kubernetes 1.31.4) with `labs/kubernetes/udr.yaml` and `udr_lab.sh`. The program is a small stand-in, not a real network function:

| Test | Result | What it means for you |
|---|---|---|
| Delete the pod `udr-0` | Same name, same disk, record still there | The partners do not need a new configuration |
| Copy says *not ready* | Taken out of the service, **not** restarted | `0/1 Running` is not a crash. Ask the function why |
| Update both copies under load | 1,921 requests, **0 errors** | Only because the program first says *not ready* and stops 8 seconds later |
| A forbidden pod asks the database | **First it got an answer!** The rule existed, but the network plug-in did not enforce it on this machine. With `kube-router-firewall.yaml` (Document 05): *Connection refused* | A rule in the list is not protection. **Test with a forbidden client.** And a forgotten rule looks like a stopped program (other plug-ins: like a timeout) |
| Third copy, only two nodes | `Pending`: *didn't match pod anti-affinity rules* | "Never on one node" needs a spare node |
| Node 1 in maintenance | Its copy waits: *volume node affinity conflict* | **A local disk does not move.** One copy is left for the whole maintenance |
| Node 2 in maintenance too | *Cannot evict pod as it would violate the pod's disruption budget* | The budget protects you. Do not use force: repair the first node |

**Find a sick function: the same six steps each time**

```bash
kubectl get nodes; kubectl -n core get pods -o wide            # 1 node or pod? all on one node?
kubectl -n core get events --sort-by=.lastTimestamp | tail -20 # 2 what happened last
kubectl -n core describe pod udr-0 | tail -30                  # 3 why does it not start
kubectl -n core logs udr-0 --previous --tail=50                # 4 last words before the crash
kubectl -n core get endpoints udr                              # 5 is it in the service?
kubectl -n core top pod; kubectl describe node NODE | grep -A8 Allocated   # 6 resources
```

| Seen in our own container lab | Reason | General lesson |
|---|---|---|
| UPF stopped at once: `TUNSETIFF: Operation not permitted` | It needs the right to create a network device | Network functions need special rights (`NET_ADMIN`, `/dev/net/tun`). Give **exactly** these, not everything |
| SMF ended: *Assertion failed* in its Diameter part | It could not resolve the name of a neighbour that did not run | A hard crash can be a simple DNS fault. Read the lines **before** the crash |
| Station did not connect at the first start | Kernel module `sctp` was missing on the host | Containers use the kernel of the host. The image cannot bring it |

# 6. Networks of a core site

![Planes of a core site](../assets/core_net.svg)

**Separate planes** protect each other: customer traffic can never reach management, and a storage copy cannot slow down signaling.

## VRF: several routing tables in one router

**VRF**, *Virtual Routing and Forwarding*. Two customers or two planes may even use the **same addresses**. Tested with Linux namespaces, `netlab.sh separate`:

```text
== routing table of sig                       == routing table of oam
10.0.0.0/24 dev e0                            10.0.0.0/24 dev e0
172.16.1.0/24 via 10.0.0.2 dev e0
== from sig to 172.16.1.1: 64 bytes from 172.16.1.1 …
== from oam to 172.16.1.1: Network is unreachable
```

**Practical effect:** `ping 10.0.0.2` on a router without the VRF name asks the **wrong table**. "No route" is then true and useless. First question on any telecom router: *in which VRF?*

## QoS: voice first

**QoS**, *Quality of Service*. Each packet carries a class number, **DSCP**. Usual values: voice 46 (EF), signaling 24 to 40 by operator plan, normal data 0.

**Tested**, `netlab.sh qos`: a line of 10 Mbit/s, completely full with a download, and small voice packets:

| Queue | Delay of the voice packets, average |
|---|---|
| One queue for all | **290 ms** |
| Voice in its own first queue | **0.5 ms** |

The bandwidth is the same. Only the order changed. Three facts: QoS helps **only when a line is full**. Every device on the path must respect the mark. The limit for the first queue must exist, or one wrong sender blocks all others.

## IPv6

| | IPv4 | IPv6 |
|---|---|---|
| Address | `10.70.4.11/26` | `2001:db8:70:4::11/64` |
| Neighbours | ARP | Neighbour Discovery, part of **ICMPv6** |
| Always present | – | link-local `fe80::…`, only valid on one link: write `%eth0` |
| Header | 20 bytes | 40 bytes. MTU planning! |
| Too big packets | router may cut them | router never cuts, it sends *Packet Too Big* |

**Tested**, `netlab.sh ipv6`: after "block all ICMPv6", even the web page on TCP port 80 failed, and the neighbour was `FAILED`. **Never block all of ICMPv6.**

## MTU

**Tested**, `netlab.sh mtu`: a link in the middle has 1,400. A packet of 1,300 passes. One of 1,472 gets the message *Frag needed (mtu = 1400)*. When a firewall blocks this message, the packet just disappears. This is the most common "strange" fault with tunnels (GTP, VXLAN, IPsec).

```bash
ping -M do -s 1372 10.70.3.22          # 1372 + 28 = 1400. Raise it until it fails, and you know the real MTU
```

## Leaf-spine and dual connection

Modern rooms use **leaf-spine**: every rack switch (*leaf*) is connected to every *spine*. Each path has the same length, and one dead spine costs only capacity. Servers connect to **two** leaves (bond, MLAG or two routed links). For SCTP multihoming use two **different** networks, otherwise both paths share the same fault.

# 7. Availability: count it

| Availability | Down per year |
|---|---|
| 99.9% | 8 h 46 min |
| 99.99% | 53 min |
| 99.999% | 5 min 15 s |

Parts **in a row** multiply: five parts with 99.99% make 99.95%, which is 4 h 23 min. Two parallel parts with 99.9% make 99.9999% **if** they fail independently: not on the same host, power feed, switch, software fault. A common cause destroys the calculation.

| Pattern | Good for | Danger |
|---|---|---|
| Active / standby | Databases, control | The standby is not tested for months |
| Active / active | Workers | Is one side alone enough? Load each below 50% |
| N+1, pool | User plane, AMF pool | All sessions of one member come back at once |
| Two sites | Disaster | Both sites believe they are the master (*split brain*). Needs a third voter |

# 8. Capacity: a complete example

Invented operator, assumptions written down, as it must be in every design.

| Step | Calculation | Result |
|---|---|---|
| Subscribers | given | 20,000 |
| Registered in the busy hour | 80% | 16,000 |
| Active data sessions | 60% of registered | 9,600 |
| Traffic per active session, busy hour | 0.5 Mbit/s average | 4.8 Gbit/s |
| Reserve for peaks and growth | × 1.5 × 1.3 | 9.4 Gbit/s |
| Signaling | 16,000 × 12 events per hour / 3,600 | 53 events per second |
| **Storm**: all come back after a failure in 5 minutes | 16,000 / 300 | **53 registrations per second**, each about 25 service calls: 1,300 calls per second |
| User plane | one instance carries 10 Gbit/s [CONFIRM] | 1 is enough, 2 because of failure |

The storm, not the normal day, decides the size of the control plane.

# 9. The room: rack, power, cooling, cable

You will plan and check this on site surveys (Document 56).

| Subject | Rule | Example |
|---|---|---|
| **Rack** | Height in units, 1U = 4.45 cm. Heavy parts at the bottom. Depth of the server against depth of the rack | 42U rack |
| **Power** | Two feeds A and B, from **different** panels and UPS. Each alone must carry everything | 8 servers × 600 W = 4.8 kW: feed A and feed B **each** for 4.8 kW |
| **Current** | Watt / Volt | 4,800 W / 230 V = 21 A, so a 32 A feed (use at most 80% of the breaker: 25.6 A) |
| **Telecom power** | Often −48 V direct current | Different plugs, different rules. Only electricians |
| **Cooling** | Every watt becomes heat. 4.8 kW needs 4.8 kW cooling | Cold aisle in front, hot aisle behind, blind plates in empty units |
| **Grounding** | Rack and equipment on the common ground, measured | Record in the site survey |
| **Fibre** | Single-mode (yellow, long), multi-mode (aqua, short). Same type on both ends, transmit goes to receive | *Link down* after installation: crossed fibre, wrong or dirty connector |
| **Labels** | Both ends of each cable, same text as in the plan | `R4-U12-P1 > R1-U40-17` |

> **Safety.** Never open power panels. Never work alone in a data centre. Lift servers with two people. Wear a wrist strap when touching boards. Never look into a fibre. Switch off only what is on the approved list, and read the label aloud to a second person.

# 10. Interview questions

**What is the difference between VNF and CNF?** VNF runs as virtual machines, with its own operating system. CNF runs in containers, starts faster, scales in smaller parts, needs Kubernetes and special networks.

**Why anti-affinity?** Two redundant instances on one host are one instance. The rule forces different hosts, better different racks.

**The UPF process uses 100% CPU. Problem?** If it uses DPDK, no. I check dropped packets and throughput against capacity.

**Users on tunnels have hanging downloads.** MTU. I send pings of increasing size with "do not fragment", find the limit, check whether ICMP is blocked.

**How do you design power for a rack?** Total load, two independent feeds, each can carry all, 80% rule, measured cooling, and a test in which each feed is switched off once before going live.

# 11. Exercises with answers

1. Run `netlab.sh qos`. Then fill the voice queue with the download too (`iperf3 -S 0xb8`). *What happens and why?* **Answer:** voice is slow again. Priority without a limit protects nobody when all mark their packets as important.
2. Three functions in a row have 99.99%, each as an active/active pair with independent failures. *Which part is now the weakest?* **Answer:** what is not doubled: common switch, power, database, or the same software fault.
3. Move the lab core into two virtual machines, control in one, UPF in the other. *Which connections cross the border?* **Answer:** N4 (SMF–UPF), N3 (gNodeB–UPF), N6. Make rules only for these.
4. Capacity for 50,000 subscribers with the same assumptions? **Answer:** 40,000 registered, 24,000 active, 12 Gbit/s, with reserve 23.4 Gbit/s, storm 133 registrations per second.

# 12. Assessment

| Level | Proof |
|---|---|
| Aware | You draw the NFV model and name one example for each box |
| Practised | All four network labs, with your own explanation |
| Independent | The 5G lab in two VMs, planes separated, only needed ports open |
| Proficient | A capacity calculation and rack plan that a colleague checked |

**Memory note:** *Separate the planes, double the parts, count the storm.*

# References

- ETSI NFV: <https://www.etsi.org/technologies/nfv>
- OpenStack: <https://docs.openstack.org>
- Kubernetes: <https://kubernetes.io/docs/>; Multus: <https://github.com/k8snetworkplumbingwg/multus-cni>
- DPDK: <https://doc.dpdk.org/guides/>
- Next: Document 56, how such a system is delivered.
