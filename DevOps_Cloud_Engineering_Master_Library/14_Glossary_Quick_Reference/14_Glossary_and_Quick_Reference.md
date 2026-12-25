---
title: "Glossary and Quick Reference"
subtitle: "120 terms, error messages, ports, numbers and commands on a few pages"
---

# How to use this document

Keep it open while you work. It is not for learning from zero: the last column names the document with the full explanation.

**Exercise.** Choose five terms each day, cover the right side, and explain them aloud in one sentence with an example from a payment. That is the way to active vocabulary.

# 1. Glossary

| Term | Meaning in simple English | Document |
|---|---|---|
| **ACID** | Atomicity, Consistency, Isolation, Durability: the four promises of a database transaction | 17 |
| **ACL** | Access Control List: extra rights for single users or groups on a file or network | 16 |
| **Active Directory (AD)** | Microsoft's central directory of users, computers and policies | 36 |
| **Agent (mobile money)** | A person or shop that exchanges cash and electronic money | 19 |
| **Ansible** | A tool that describes the wanted state of servers and applies it by SSH | 02 |
| **API** | Application Programming Interface: the agreed way in which programs talk | 02 |
| **Artifact** | The finished result of a build, for example a container image. Built once, used in every environment | 03 |
| **Bastion, jump server** | The only server through which administrators reach the inside network | 39 |
| **BGP** | Border Gateway Protocol: routing between organisations | 40–42 |
| **BIA** | Business Impact Analysis: what does an outage of each service cost? | 08 |
| **Blue-green** | Two complete environments. The new one is tested, then all traffic changes | 03 |
| **Bonding, LACP** | Several network cables work as one | 40–42 |
| **Canary** | A small part of the customers gets the new version first | 03 |
| **Certificate (TLS)** | A signed document that connects a name with a public key | 43 |
| **cgroup** | Linux function that limits CPU and memory of a group of processes | 05 |
| **CI/CD** | Continuous Integration and Continuous Delivery or Deployment | 03 |
| **Circuit breaker** | Stops calls to a broken partner for some time, so that we do not break as well | 28 |
| **cloud-init** | Configures a new virtual machine at its first start | 47 |
| **CMDB** | Configuration Management Database: list of systems and their connections | 09 |
| **Container** | Processes with their own view of files, network and limits. It shares the kernel of the host | 05 |
| **CVE, CVSS** | Number of a known weakness, and its score from 0 to 10 | 07 |
| **Deadlock** | Two transactions wait for each other | 18 |
| **DHCP** | Dynamic Host Configuration Protocol: gives addresses automatically | 43 |
| **DNS** | Domain Name System: names to addresses | 43 |
| **Double entry** | Each movement of money has a debit and an equal credit | 19 |
| **Drift** | The real system differs from the code | 02 |
| **eNSP** | Huawei's network simulator for exercises | 40–42 |
| **Error budget** | The amount of failure that the SLO allows | 06 |
| **EulerOS, openEuler** | Huawei's commercial Linux, and the open community distribution | 35 |
| **Failover, failback** | Change to the standby, and the planned return | 08 |
| **Filesystem** | The order in which files are stored on a disk, for example ext4 or XFS | 16 |
| **FinOps** | Technical and finance people manage cloud cost together | 04 |
| **Firmware** | Software inside the hardware | 31–33 |
| **FusionServer, TaiShan** | Huawei server families for x86-64 and for ARM64 (Kunpeng) | 31–33 |
| **GitOps** | Git holds the wanted state, an agent makes it real | 03 |
| **Golden signals** | Latency, traffic, errors, saturation | 06 |
| **GPO** | Group Policy Object: central settings for Windows computers | 36 |
| **GTID** | Global Transaction Identifier: number of a transaction in MySQL replication | 18 |
| **HA** | High Availability: the service survives the loss of one part | 04 |
| **Hardening** | Removing everything that an attacker could use and we do not need | 45 |
| **Helm** | Package manager for Kubernetes | 05 |
| **Hypervisor** | Software that runs virtual machines | 38 |
| **IaC** | Infrastructure as Code | 02 |
| **IAM** | Identity and Access Management: who may do what | 07 |
| **iBMC** | Huawei's management controller in a server. It works when the server is off | 31–33 |
| **Idempotent** | Repeating it does not change the result again | 20 |
| **Incident, problem** | An interruption now, and its underlying cause | 09 |
| **Ingress** | Entrance for web traffic into a Kubernetes cluster | 05 |
| **Inode** | The record of a file without its name | 16 |
| **IOPS** | Input/output operations per second | 44 |
| **IPMI, Redfish** | Old and new standard to manage server hardware by network | 31–33 |
| **iSCSI** | A raw disk over the normal network | 44 |
| **ITIL** | Collection of good practice for IT services | 09 |
| **Journal** | The log of systemd | 16 |
| **Kernel** | The core of the operating system | 16 |
| **KYC** | Know Your Customer: checking the identity of customers | 19 |
| **LDAP** | Lightweight Directory Access Protocol: asks a directory of users | 43 |
| **Ledger** | The book of all movements of money. Only new lines, no changes | 19 |
| **Liveness, readiness** | Is the process alive? May it get traffic? | 05 |
| **LUN** | Logical Unit Number: one disk offered by a storage system | 44 |
| **LVM** | Logical Volume Manager: flexible disk parts | 44 |
| **MFA** | Multi-Factor Authentication: password plus a second proof | 07 |
| **MSISDN** | The full phone number | 19 |
| **mTLS** | Both sides show a certificate | 43 |
| **MTTR, MTTD** | Mean time to restore, mean time to detect | 09 |
| **MTU** | Largest packet that a network carries, often 1500 bytes | 40–42 |
| **Multipath** | Several ways to the same disk | 44 |
| **Namespace** | A separated view (Linux), or a separated area (Kubernetes) | 05 |
| **NAT** | Network Address Translation: changes addresses at a border | 40–42 |
| **NFS, SMB** | File sharing for Linux/UNIX, and for Windows | 44 |
| **NTP** | Network Time Protocol: the correct time | 43 |
| **OOM killer** | The kernel ends a process when the memory is empty | 16 |
| **OpenSearch** | Search system for logs | 06 |
| **OSPF** | Open Shortest Path First: routing inside a company | 40–42 |
| **Outbox** | A table with messages to send, written in the same transaction as the business data | 28 |
| **P2P** | Person to person transfer | 19 |
| **PITR** | Point-in-Time Recovery: return to a chosen second | 18 |
| **Pod** | The smallest unit of Kubernetes: one or more containers together | 05 |
| **Prometheus** | Collects numbers over time and checks alert rules | 06 |
| **PXE** | Starting a machine from the network | 47 |
| **RAID** | Redundant Array of Independent Disks | 44 |
| **RBAC** | Role-Based Access Control | 07 |
| **RCA** | Root Cause Analysis | 11 |
| **Reconciliation** | Comparing our records with those of the partner | 24 |
| **Regression** | Something that worked before is broken after a change | 03 |
| **Reversal** | A new movement in the opposite direction, linked to the original | 20 |
| **Reverse proxy** | A server that receives calls for the servers behind it | 46 |
| **RPO** | Recovery Point Objective: how much data may be lost, in time | 08 |
| **RTO** | Recovery Time Objective: how long may it be down | 08 |
| **Runbook** | A tested instruction for one kind of fault | 11 |
| **SAN, NAS** | Network for disks, server for files | 44 |
| **SELinux** | Security-Enhanced Linux: extra rules by labels | 34 |
| **Service mesh** | Proxies beside each service. Optional, for large systems | 05 |
| **Settlement** | The real payment between the parties after counting | 24 |
| **Silent failure** | A fault without any error message | 06 |
| **SLA, SLO, SLI** | Promise to the customer, our own goal, and the measured value | 06 |
| **Snapshot** | State of a disk at one moment. Not a backup | 38 |
| **SNMP** | Simple Network Management Protocol: values from network devices | 48 |
| **Split brain** | Two servers both believe that they are the primary | 08 |
| **SSH** | Secure Shell | 39 |
| **Standby, replica** | A copy of the database that is kept current | 18 |
| **Subnet** | A part of a network | 40–42 |
| **Suspense account** | A waiting place for money whose final target is not clear yet | 19 |
| **systemd** | Starts and watches services in most Linux systems | 16 |
| **Tag, label** | A small text for search, cost or selection | 04 |
| **Terraform** | Creates infrastructure from code and keeps a state file | 02 |
| **TLS** | Transport Layer Security: encryption on the way | 43 |
| **Toil** | Manual work that repeats and leaves nothing better | 09 |
| **UEFI, BIOS** | New and old software that starts the hardware | 31–33 |
| **USSD** | Unstructured Supplementary Service Data: menus like `*123#` on every phone | 19 |
| **VACUUM** | Cleaning of old row versions in PostgreSQL | 18 |
| **Vault** | A safe for secrets | 07 |
| **VLAN** | Virtual LAN: separated networks on the same switches | 40–42 |
| **VPN, IPsec** | Encrypted tunnel through another network | 43 |
| **VRP** | Versatile Routing Platform: the operating system of Huawei network devices | 40–42 |
| **WAF** | Web Application Firewall: checks the content of web requests | 07 |
| **WAL** | Write-Ahead Log: changes are written there first | 18 |
| **Webhook** | The other system calls us when something happens | 02 |
| **Zero trust** | Being inside the network is not a proof. Each access is checked | 07 |
| **Zone (cloud)** | One or more data centres with their own power inside a region | 04 |

# 2. Dictionary of error messages

| Message | What it really says | First step |
|---|---|---|
| `Connection refused` | The machine answers, but nobody listens on this port | `ss -tlnp` on the server |
| `Connection timed out` | No answer: route, firewall, machine off | `nc -vz`, then a capture |
| `No route to host` | No way, or a firewall says no by ICMP | `ip route get` |
| `Connection reset by peer` | The other side ended it: crash, limit, proxy | Log of the other side at this second |
| `Name or service not known` | DNS | `getent hosts NAME`, `dig` |
| `Permission denied (publickey)` | Wrong key, wrong user, or wrong file rights on the server | `ssh -v`, log on the server |
| `Host key verification failed` | The server has a new identity: new installation or an attack | Ask first, do not delete at once |
| `No space left on device` | Blocks **or** inodes are used up | `df -h`, `df -i` |
| `Read-only file system` | The kernel protects itself after a disk error | `dmesg`, do **not** simply remount |
| `Too many open files` | Limit of the process | `/proc/PID/limits`, look for a leak |
| `Cannot allocate memory` | Memory or process limit | `free -m`, cgroup limit |
| `Text file busy` | A running program is being overwritten | Write a new file, then rename |
| `certificate has expired` | Date of the certificate or of the client | `openssl x509 -dates`, `date` |
| `unable to get local issuer certificate` | The chain is not complete, or the CA is unknown | `openssl s_client -showcerts` |
| `502 Bad Gateway` | The proxy got no valid answer from the application | Is the application running? |
| `503 Service Unavailable` | Nobody is ready, or overload | Health checks, limits |
| `504 Gateway Timeout` | The application is too slow for the proxy | Slow query, partner |
| `429 Too Many Requests` | Limit reached | Client loop? Limit correct? |
| `too many clients already` | All database connections are used | `pg_stat_activity` by state |
| `could not serialize access` | Two transactions touched the same data | The application must repeat |
| `deadlock detected` | Circular waiting | Same lock order, then repeat |
| `could not resize shared memory segment` | Container has a small `/dev/shm` | Set `shm_size` |
| `CrashLoopBackOff` | The container starts and ends again and again | `kubectl logs --previous` |
| `ImagePullBackOff` | Name, tag, rights or network of the image store | `kubectl describe pod` |
| `OOMKilled, exit code 137` | Memory limit reached | Real use against the limit |
| `Error acquiring the state lock` | Another Terraform run is active or was interrupted | Ask who, then unlock carefully |
| `UNREACHABLE! (Ansible)` | SSH does not work | `ansible -m ping`, `ssh -v` |

# 3. Ports

| Port | Service | Port | Service |
|---|---|---|---|
| 22 | SSH, SFTP | 1433 | Microsoft SQL Server |
| 25, 587 | Mail (SMTP) | 1521 | Oracle |
| 53 | DNS (UDP and TCP) | 3306 | MySQL |
| 67, 68 UDP | DHCP | 5432 | PostgreSQL |
| 80, 443 | HTTP, HTTPS | 6379 | Redis |
| 88 | Kerberos | 27017 | MongoDB |
| 123 UDP | NTP | 9092 | Kafka |
| 161, 162 UDP | SNMP, traps | 5672 | RabbitMQ |
| 389, 636 | LDAP, LDAPS | 9200 | OpenSearch |
| 445 | SMB | 6443 | Kubernetes API |
| 514, 6514 | Syslog, syslog with TLS | 9090, 9100 | Prometheus, node exporter |
| 2049 | NFS | 3389 | RDP |
| 3260 | iSCSI | 5985, 5986 | WinRM (HTTP, HTTPS) |
| 500, 4500 UDP | IPsec | 8006 | Proxmox web page |

These are defaults. The real port is in the configuration.

# 4. Numbers that you should know

| Availability | Down per year | Down per 30 days |
|---|---|---|
| 99 % | 3.65 days | 7.2 hours |
| 99.9 % | 8.8 hours | 43 minutes |
| 99.95 % | 4.4 hours | 22 minutes |
| 99.99 % | 53 minutes | 4.3 minutes |

| Thing | About |
|---|---|
| Read from memory | 100 nanoseconds |
| Read from NVMe | 0.1 milliseconds |
| Read from a turning disk | 5–10 milliseconds |
| Way there and back in one data centre | 0.5 milliseconds |
| Way there and back over 1,000 km of fibre | 10 milliseconds, in practice more |
| 1 Gbit/s | at best 110–118 MB/s |
| Copy 1 TB over 1 Gbit/s | about 2.5 hours |
| 1 million events per day | about 12 per second on average |

| Prefix | Addresses for devices | Mask |
|---|---|---|
| /24 | 254 | 255.255.255.0 |
| /25 | 126 | 255.255.255.128 |
| /26 | 62 | 255.255.255.192 |
| /27 | 30 | 255.255.255.224 |
| /28 | 14 | 255.255.255.240 |
| /30 | 2 | 255.255.255.252 |

| Mode | Meaning | Use |
|---|---|---|
| 600 | Only the owner reads and writes | Private key |
| 640 | Group may read | Secret file for a service |
| 644 | All may read | Normal configuration |
| 755 | All may enter and run | Program, directory |
| 2770 | Shared folder of a group | Team folder |

RAID with n disks of size s: RAID 1 → s · RAID 5 → (n − 1) × s · RAID 6 → (n − 2) × s · RAID 10 → n × s / 2.

# 5. Commands for the first minutes

All of them only read.

## Linux, first look

```bash
uptime; who; last -x | head          # since when, who, restarts
systemctl --failed                   # services that do not run
journalctl -p err -b --no-pager | tail -30
df -h; df -i; free -m; vmstat 1 5    # space, inodes, memory, waiting
ps aux --sort=-%mem | head; ss -tlnp # largest processes, open ports
```

## Files and text

```bash
find /var/log -mtime -1 -size +50M
grep -rn --include='*.conf' 'timeout' /etc/nginx
awk '{n[$9]++} END {for (s in n) print s, n[s]}' access.log
sort | uniq -c | sort -rn | head
sed -n '100,120p' file; tail -F file
```

## Network

```bash
ip -br a; ip r; ip route get 10.20.5.10
ping -c3 GATEWAY; nc -vz HOST 5432; dig +short NAME
curl -s -o /dev/null -w '%{http_code} dns %{time_namelookup} tcp %{time_connect} tls %{time_appconnect} first %{time_starttransfer}\n' URL
tcpdump -ni any host 10.20.5.10 and port 5432 -c 20
```

## Database (read only)

```bash
select state, count(*) from pg_stat_activity group by 1;
select pid, now()-xact_start as age, left(query,60) from pg_stat_activity where xact_start is not null order by 2 desc limit 5;
select pid, pg_blocking_pids(pid) from pg_stat_activity where cardinality(pg_blocking_pids(pid)) > 0;
select client_addr, state, replay_lag from pg_stat_replication;
```

## Containers and Kubernetes

```bash
docker ps -a; docker logs --tail 50 NAME; docker stats --no-stream
kubectl get pods -A | grep -v Running
kubectl describe pod POD | tail -15; kubectl logs POD --previous
kubectl get events --sort-by=.lastTimestamp | tail
kubectl rollout history deploy/NAME; helm history NAME
```

## Git and automation

```bash
git status; git log --oneline -5; git diff --staged
git revert COMMIT                     # undo with a new commit, safe for others
terraform plan -out=p; terraform show p
ansible-playbook site.yml --check --diff --limit one-server
```

# 6. Commands that need a second look

| Command | Risk | Safer |
|---|---|---|
| `rm -rf "$DIR"/*` | Empty variable deletes the root | `rm -rf "${DIR:?}"/*`, list first |
| `chmod -R 777` | Everybody may change everything | Find the one missing right |
| `kill -9` | No clean end | `kill`, wait, then think |
| `UPDATE` / `DELETE` without `WHERE` | All rows | `BEGIN`, `SELECT` with the same `WHERE`, change, check the number, `COMMIT` |
| `mkfs`, `dd of=` | Wrong disk: everything is gone | `lsblk -f`, serial number, second person |
| `iptables -F` with policy DROP | You lock yourself out | Timed return, console open |
| `docker system prune -a --volumes` | Deletes data volumes | `docker system df`, then single objects |
| `kubectl delete ns` | Deletes everything inside, also disks | Look at the context twice |
| `terraform destroy` | The name says it | Never in production. Read the plan |
| `git push --force` | Deletes the work of others | `--force-with-lease`, own branch only |

# 7. Which document for which question?

| Question | Document |
|---|---|
| Something is broken now | 11 (technology), 23 (payments) |
| What do I do this morning? | 10, 29, Daily engineer app |
| Install a server | 50, 34, 36, 33 |
| Why is it slow? | 01, 16, 18, 22 |
| Explain a payment | 19, 20, 28 |
| Numbers for the business | 17, 22, 25 |
| Form or template | Folder 12, `templates` |
| Prepare for an interview | 13, 27 |

# 8. Assessment

☐ 45 of 50 random terms explained aloud, each with an example

☐ 20 ports, the availability table and the subnet table from memory

☐ For ten error messages I can say the meaning and the first step without looking

# Find by error message

`quick_find.csv` holds 104 situations: *what you see → what it means → first command → document*. Three ways to use it: the page **Find** in the Daily engineer app (key `/`), `ops.py find WORDS` in the terminal, or a filter in Excel. Lines of the type *changes something* need an approved change in production. Add a line each time you solve something new: after one year this is your most valuable file.

# References

- IANA list of ports: https://www.iana.org/assignments/service-names-port-numbers/
- Linux manual pages: https://man7.org/linux/man-pages/
