# Telecom labs

Four labs that run on one Ubuntu 24.04 VM. **All cases were run and checked** (December 2026, Ubuntu 24.04, kernel 6.8, 4 CPUs, 4 GB). Only free software, invented numbers, test network code 999-70. Never connect them to a company network.

| | `sip` | `sigtran` | `core5g` | `network` |
|---|---|---|---|---|
| **1. Goal** | Read registration, call and voice | Read SS7 over IP | Follow a phone through a 5G core | Planes, QoS, IPv6, MTU |
| **2. Architecture** | One container: Kamailio, 2 small phones | STP (Osmocom), 2 exchanges in Python | 11 functions of Open5GS, database, UERANSIM radio and phone | Linux namespaces |
| **3. Needs** | Docker, 1 GB | Kernel module `sctp`, `osmo-stp`, `tshark`, root | Module `sctp`, Docker Compose, `tshark`, 4 GB, root | `iproute2`, `iperf3`, `ping`, `curl`, `iptables`, `python3`, root |
| **4. Topology** | A 127.0.0.21, server .10, B .22 | A and B connect to 127.0.0.1:2905 | 10.70.0.0/24, see `compose.yaml` | made by the script |
| **5. Install** | `docker build -t mm-sip .` | `apt install osmo-stp tshark` | `apt install docker.io docker-compose-v2 tshark` | `apt install iperf3 iputils-ping` |
| **6. Configuration** | `kamailio.cfg`, 35 lines | in `ss7.sh` | `compose.yaml`, `gnb.yaml`, `ue.yaml.tmpl` | none |
| **7. Test** | `docker run --rm mm-sip call show` | `ss7.sh call` | `core5g.sh up`, then `attach` | `netlab.sh separate` |
| **8. Faults** | busy, notregistered, wrongpassword, dead, codec, oneway, cancel, incomplete | unknown, peerdown, nostp | unknown, wrongkey, baddnn, upfdown, amfdown | mtu, ipv6, qos |
| **9. Expected** | Document 53, ch. 6 and 7 | ch. 4 | ch. 9, 11, 12 | Document 55, ch. 6 |
| **10. Clean up** | `docker rmi mm-sip` | stops by itself. `apt remove osmo-stp` | `core5g.sh down` (deletes the lab database) | removes itself |

**Unknown fault:** ask a colleague to start one case and give you only the capture `/tmp/core5g.pcap`. Or:

```bash
c=$(shuf -n1 -e busy notregistered dead codec oneway cancel); docker run --rm mm-sip $c show 2>&1 | grep -v "^== "; read -p "Your answer: " a; echo "It was: $c"
```

| Problem at the start | Reason |
|---|---|
| `This kernel has no SCTP` | Some cloud kernels do not contain it. `apt install linux-modules-extra-$(uname -r)`, or use a normal VM |
| 5G functions stop at once | Less than 3 GB memory, or an old network 10.70.0.0/24 exists: `docker network ls` |
| Capture is empty | `tshark` needs root |

Key and OPc in `core5g` are the public example values of the Open5GS documentation. **Never** put values of a real SIM into a file.

**Kubernetes for network functions** (`kubernetes`, Document 55): needs Docker, `kind` and `kubectl`. `kind create cluster --name core55 --config kind.yaml`, `kubectl apply -f udr.yaml`, `./udr_lab.sh` (2 minutes). Clean up: `kind delete cluster --name core55`. The script stops if another cluster is selected.
