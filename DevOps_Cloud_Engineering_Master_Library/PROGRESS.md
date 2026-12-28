# Progress index

## Deliverables

| # | Content | Documents | Status |
|---|---|---|---|
| **1** | Foundations, in the order you requested: competency matrix, server lifecycle, Linux, SSH, networking, database and storage | 00, 16, 17, 18, 29, 30, 31–33, 39, 40–42, 44 | **Done** |
| 2 | Mobile money: products, transaction architecture, reconciliation, troubleshooting runbooks | 19, 20, 23, 24 | **Done** |
| 3 | Mobile apps, data analysis, business analytics | 21, 22, 25 | **Done** |
| 4 | Operating systems and platforms | 34–38, 43, 45, 49, supplement 16A, advanced part of 40–42 | **Done** |
| 5 | Automation, CI/CD, application deployment | 02, 03, 46, 47 | **Done** |
| 6 | Containers, monitoring, logging | 05, 06, 48 | **Done** |
| 7 | Security, DR, cloud, IT operations, enterprise runbooks | 01, 04, 07, 08, 09, 10, 11, and 18 Word templates | **Done** |
| 8 | Integration, projects, interviews, glossary, final gap check | 12–15, 26–28, 50, new chapters in 17, 18 and 44 | **Done** |
| 9 | Telecom cloud core: fundamentals, signaling, products, telecom cloud, delivery, six-month program, operations. 18 more templates, trainer `/mentor`, second plan in the app | 52–58 | **Done**. Huawei details of the real release stay open, see below |
| 10 | Work desk: tasks, commands, codes, logs, tools, reports in one page | 59 | **Done** |
| 11 | Plan, clock, week numbers, end dates, runbooks, new tools | 60 | **Done** |

The status of each document is in the workbook, sheet *Coverage*.

## Where the labs were tested

| Lab | Tested on | Result |
|---|---|---|
| Training database, business queries, integrity checks, exercises | PostgreSQL 16.16 | Pass, all planted faults found |
| Read-only role, tuning, deadlock, health check, backup with restore, PITR | PostgreSQL 16.16 | Pass |
| MySQL load and queries | MySQL 8.0.46 | Pass, same results as PostgreSQL |
| SSH lab | OpenSSH 9.6, Ubuntu 24.04 | Pass |
| Network lab with VLAN tags | Ubuntu 24.04 VM, kernel 6.8 | Pass |
| LVM, RAID, service, incident simulator, server health check | Ubuntu 24.04 VM, kernel 6.8 | Pass |
| Demo wallet API (10 tests, 30 crossing transfers), partner timeout, signed callback | Python 3.12, PostgreSQL 16 | Pass. A real deadlock was found and corrected (Document 20, 5.5) |
| Runbook queries R1–R10, reconciliation tool | PostgreSQL 16, Python 3.12 | Pass, 35 planted exceptions, bridge closes to zero |
| Database optimization O1–O9: partitioning, materialized view, trigger, batch procedure, migration, isolation levels, replication and failover, pooling, Redis | PostgreSQL 16, PgBouncer, Redis 7 | Pass |
| Data analysis with pandas, business queries B1–B8 | Python 3.12, pandas 3 | Pass, the planted outage was found without hints |
| Four TLS certificate faults | OpenSSL 3, curl | Pass |
| OSPF, BGP, VRRP and PAT with failures | FRRouting, network namespaces | Pass. A wrong ARP answer of the backup router was found and corrected |
| LACP and STP | Ubuntu 24.04 VM | Pass |
| DNS, DHCP, NTP, LDAP | BIND 9.18, Kea, chrony, OpenLDAP | Pass |
| Hardening: audit, apply, undo, lock-out protection | Ubuntu 24.04 VM | Pass, 8 findings reduced to 3 |
| RPM and SELinux tools | Oracle Linux 9.9 container | Pass |
| System identification | Containers of Rocky 9, Oracle 9, Debian 12, Ubuntu 24.04, openSUSE 15.6, openEuler 24.03 | Pass |
| Windows health script | PowerShell 7.4 on Linux, without the Windows-only checks | Pass, partly |
| Redfish inventory | Built-in simulator | Pass, simulated data only |
| Terraform module with tests, drift, refused mistake | Terraform 1.9, providers local, random, tls (no cloud account) | Pass |
| Ansible deployment of the wallet API with a systemd sandbox and TLS | Ubuntu 24.04 VM | Pass. Second run: 0 changes |
| Webhook receiver, CloudFormation syntax | Python 3, cfn-lint | Pass |
| Git situations, pipeline with rollback | Git, Bash | Pass |
| Recreate, rolling, blue-green, canary under load | HAProxy 2.8 | Pass |
| Java, Node.js, Python, .NET start and stop; Nginx, Apache, HAProxy | Java 21, Node 22, Python 3, .NET 8 | Pass |
| 11 operation scripts, cloud-init and Kickstart syntax | Ubuntu 24.04, PostgreSQL 16 | Pass. No installation by PXE was done |
| Containers (`05/labs/container`) | Docker 2-stage image, Compose, 9 checks | Pass |
| Kubernetes release, network rules, database failure (`release_lab.sh`) | kind, Kubernetes 1.31.4, one node | Pass: 3,427 requests during an update, 0 errors |
| Autoscaling, failure gallery, GitOps with Flux | same cluster | Pass |
| Monitoring chain and alert unit tests (`06/labs/monitoring`) | Prometheus 2.55.1, Alertmanager 0.27.0, Grafana 11.4.0 | Pass |
| Central logging, log investigation, SNMP v3, capacity forecast | rsyslog, OpenSearch 2.18.0, net-snmp | Pass |
| Vault: unseal, policies, dynamic database passwords, audit (`07/labs/vault`) | Vault 1.18.3, PostgreSQL 16 | Pass |
| Web application firewall, three scanners (`07/labs/waf`, `scan`) | Nginx, ModSecurity, gitleaks, pip-audit, checkov | Pass |
| Disaster drill: failover, RPO and RTO measured, failback (`08/labs/dr_drill.sh`) | two temporary PostgreSQL 16 servers | Pass |
| Encrypted backup, ransomware case, restore (`08/labs/backup_lab.sh`) | restic 0.16.4 | Pass |
| AWS design (`04/labs/aws_three_tier`) | `terraform validate`, 3 tests with a simulated provider. **Not** created in a real account | Pass |
| Twelve server roles, second run of all roles, restore test (`12/labs/servers/server_role.sh`) | New empty Ubuntu 24.04 VM | Pass. Windows and virtual machines inside the host: not run |
| One payment through nine layers (`trace_payment.sh`) | same VM | Pass |
| Total loss and rebuild of the platform (`12/labs/platform_drill.sh`) | kind, Kubernetes 1.31.4, Flux 2.4.0 | Pass: 27 s, 25 payments after the backup found as missing |
| MySQL replication with GTID, backup, removal of one mistake | MySQL 8.4 containers | Pass |
| NFS, SMB, iSCSI with two paths, one cut during a write | Ubuntu 24.04 VM | Pass |
| Normal forms, solutions of the SQL test (Document 27) | PostgreSQL 16 | Pass |
| Daily tool `ops.py`, all commands, refused writes, faults found (`10/ops_tool`) | Python 3.12, Ubuntu 24.04 VM, PostgreSQL 16 | Pass. It found a real fault: DNS server dead after a restart. Repaired in `server_role.sh` |
| Shell kit (`10/ops_tool/shell_kit.sh`) | Bash 5.2 | Pass |
| 14 break-and-repair drills (`11/labs/drill.sh`): broken, noticed, repaired | Ubuntu 24.04 VM | Pass, all 14 |
| Three expert experiments (`11/labs/expert_lab.sh`) | Python, Docker, PostgreSQL 16 | Pass |
| SIP lab: good call and 8 faults (`20/labs/sip`) | Kamailio, container | Pass, all 9 |
| SS7 over IP: call and 3 faults (`20/labs/sigtran`) | osmo-stp, Ubuntu 24.04 VM | Pass, all 4 |
| 5G core with simulated phone: attach, 5 faults, Diameter (`20/labs/core5g`) | Open5GS 2.7.2, UERANSIM 3.2.6, VM with 4 GB | Pass, about 0.9 GB memory used |
| VRF, QoS, IPv6, MTU (`20/labs/network`) | Network namespaces | Pass. Voice delay 290 ms without and 0.5 ms with priority |
| Method of procedure of Document 56, with rollback | same VM, 5G core | Pass. Two corrections came from the test |
| Work desk: command check, codes, log reader, hiding private data, calculators (`10/daily_app/test_desk.js`) | Node 22 | Pass, 1,005 cases. The first hard test showed 48 dangerous commands as read-only: all corrected. A new set of 360 afterwards showed 2: corrected |
| Kubernetes for network functions (`20/labs/kubernetes/udr_lab.sh`) | kind, Kubernetes 1.31.4, three nodes, stand-in program | Pass: 1,921 requests during an update, 0 errors. The network rule worked only after a component that enforces it was added |
| Hiding private data (`test_desk.js`, four sets, 305 texts) | Node 22 | First version leaked in 75 of 121 texts, rules alone in 58 of 114 new ones. Now unknown words are hidden too: 1 of 30 new texts, corrected. All sets pass |
| Calculators against Python (`ipaddress`, `stat`, `croniter`) | 4,000 networks, 4,096 file rights, 1,500 schedules | Pass, 0 differences |
| Work desk in the browser: tasks, incident and change clocks, search, backup and restore, offline file | Chromium, 1100 and 360 px wide, Claude simulated | Pass, 136 checks each |
| Daily engineer app | Chromium, 1100 and 360 px wide, with a simulated Claude account | Pass |
| Planning, capture of one line, calendar file (`10/daily_app/test_work.js`) | Node 22, calendar read with Python `icalendar` | Pass, 60 cases. First unseen set: 54 of 64 lines understood. Corrected, second unseen set: 38 of 40 |
| Server check, query plans, certificates, two lists, commands, runbooks (`10/daily_app/test_read.js`) | Node 22 with real output of 4 systems and PostgreSQL 16 | Pass, 175 cases. Two lists: 400 random pairs against Python, first 105 wrong, corrected to 0. 400 attacks on the command builder: 0 executed |
| New pages Plan, Week, End dates, Runbooks | Chromium, 1100 and 360 px, also with a simulated Claude account | Pass, 266 checks for each version, and 6 with the account |

**Not tested:** any Huawei core product, OpenStack, an IMS core, real radio, a real network function on Kubernetes, SCTP services and Multus, Zabbix, Android and iOS builds, a complete installation of any distribution other than Ubuntu (other systems only as containers), ARM64, Proxmox itself, Huawei hardware, iBMC, SmartKit, VRP switches, Windows Server, AIX, Solaris and Oracle Database. Commands for these are marked in the documents.

## Depth check

Each document was checked for picture, mechanism, analogy, expert questions and practice. 14 documents had no picture and did not explain *how it works inside*. They now have a chapter "Inside" (01, 09, 21, 22, 25, 26, 34, 35, 36, 37, 45, 47, 48, 49). These chapters explain, they are not test reports: commands in them for AIX, Solaris, Windows, ARM64 and Huawei hardware were **not** run here. New: Document 51, 80 expert cards, 104 lines for *Find*, 12 more plan days in the app.

## Final gap check

All 1,052 different bullet points of the request were compared with the text of the library. The words that were missing were looked at one by one. Two real gaps were found and closed: normal forms with relational and non-relational databases (Document 17, 14A), and the promised labs for MySQL replication (Document 18, D5) and network storage (Document 44, 7A). A word search proves that a subject is **present**. It does not prove that it is deep enough for your real environment. Only your exercises and your workbook can show that.

## Open points

1. The text of both job descriptions is missing. The matrix uses the responsibilities in your written request.
2. Huawei-specific details marked **[VERIFY]** must be checked in the manual of your model. The support site of Huawei refuses automatic reading, so product manuals of the cloud core could **not** be opened. Document 54 marks each statement: A confirmed on an official page, B only from a search result, C must be asked.
3. The official PostgreSQL 16 pages on memory, point-in-time recovery, locking, client authentication, vacuuming and synchronous replication were opened, and the main statements in Document 18 were compared with them. For openEuler 24.03 LTS SP3, the official pages on installation, Kickstart, hardening, SysCare, sysmonitor, A-Tune and KAE were opened. Huawei's support site refused automated access (HTTP 403), so open the Huawei links in your browser and check those details yourself. Other reference links were not opened.
4. The sheet *To Confirm* lists 12 facts about your real environment. Fill it in from authorised sources, and **not in this public repository**.
