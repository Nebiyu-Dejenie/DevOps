---
title: "Practical Projects Portfolio"
subtitle: "28 projects, from the first Linux machine to a complete platform"
---

# How to use this portfolio

Reading gives you words. A project gives you **evidence**. This document contains your two lists: 12 DevOps projects (D1–D12) and 16 server projects (S1–S16). Where two projects are the same work, one build counts for both, and the table says so.

**Analogy.** A driving licence needs a road test. Nobody accepts "I read the book".

Rules for each project:

1. Work in your own isolated lab, never on company systems.
2. First run the prepared lab from the library. Then **change something** and build it again without the guide. Only the second build counts.
3. Collect evidence while you work, not afterwards.
4. Write honestly what is simulated. "I built this in a lab" is a good sentence in an interview. An invented production story is not.

**Tested** means that the lab ran for this library. [PROGRESS.md](../PROGRESS.md) lists where. **Your work** means that it could not be run here, because it needs Windows, your Proxmox server or hardware.

# 1. The portfolio folder

Make one **private** Git repository per project, or one with a folder per project:

```text
project-name/
  README.md         problem, architecture picture, how to start, how to test, how to go back
  src/ or infra/    code and configuration, no secrets
  tests/            automatic checks
  evidence/         output with date, screenshots without private data
  DECISIONS.md      three decisions: options, choice, reason, disadvantage
  LESSONS.md        one fault that you had: symptom, wrong idea, real cause, repair
```

`LESSONS.md` is the most valuable file. An interviewer asks "What went wrong?", and only a person who built it can answer.

## How a project is judged

| Points | Question |
|---|---|
| 0–3 | Does it start from the README alone, on an empty machine? |
| 0–3 | Do the tests prove it, including one **failure** test? |
| 0–2 | Is there a way back, and was it tried? |
| 0–2 | Is it safe: least rights, no secret in Git, only needed ports? |
| 0–2 | Can you explain each file, and three decisions? |

Passed from **9 of 12**, and no line may have 0 points.

# 2. The map

| Project | Same as | Library lab to start with | State |
|---|---|---|---|
| D1 Linux administration and automation | S1–S3 | Documents 16, 34, 47 | Tested |
| D2 Terraform | S11 | `02…/labs/terraform`, `04…/labs/aws_three_tier` | Tested, no real cloud account |
| D3 Ansible | S11 | `02…/labs/ansible` | Tested |
| D4 CI/CD pipeline | S13 | `03…/labs/pipelines`, `release` | Tested locally, no GitLab or Jenkins server |
| D5 Containers | S12 | `05…/labs/container` | Tested |
| D6 Kubernetes | | `05…/labs/kubernetes`, `helm` | Tested, one node |
| D7 Prometheus and Grafana | S9 | `06…/labs/monitoring` | Tested |
| D8 Central logging | S10 | `06…/labs/logging` | Tested |
| D9 Scanning and hardening | | `07…/labs/scan`, Document 45 | Tested |
| D10 Backup and recovery | S14 | `08…/labs` | Tested |
| D11 Hybrid monitoring and incident automation | | `06…/labs`, `02…/labs/webhook` | Parts tested |
| D12 Complete platform | S15, S16 | `12…/labs/platform_drill.sh` | Tested, one node |
| S4 Windows Server | | Document 36 | Your work |
| S5 Network with VLANs and routing | | `19…/labs/network_lab.sh` | Tested in Linux namespaces |
| S6 RAID, LVM, filesystems | | `18…/labs/raid_lab.sh`, `01…/labs/lvm_lab.sh` | Tested |
| S7 Database server and backups | | Documents 18, 50 | Tested |
| S8 Web application with Nginx | | Documents 46, 50 | Tested |

**Order for you:** S1, S2, S3, S6, S5, S7, S8, D3, D7, D8, D10, D5, D4, S4, D6, D2, D9, D11, D12, S16. One project takes about one to three weeks with three hours a day.

# 3. Server projects (S1–S16)

## S1. Linux from zero in a virtual machine

**Goal.** A server that you installed yourself, and can install again in 60 minutes.

**Architecture.** One VM, 2 CPUs, 2 GB, disk 20 GB with LVM: `/`, `/var`, `/home` separate

**Build**

1. Check the checksum of the ISO file.
2. Install by hand, write down each choice.
3. Update, set the time zone to UTC, create a named user with sudo.
4. Take a snapshot, then install a second machine with cloud-init (`02…/labs/provisioning/user-data.yaml`).

**Test.** `lsblk`, `findmnt`, `systemctl --failed` empty after a restart. **Failure:** break `/etc/fstab` with a wrong UUID and repair it from rescue mode.

**Accepted when** second installation without notes in 60 minutes; the machine starts after the planted fault.

**Read:** Documents 16, 34, 47

## S2. Static address, DNS and SSH

**Goal.** A server that is found by name and reached safely.

**Architecture.** Your PC → lab network 10.20.1.0/24 → server; DNS server of the lab

**Build**

1. Set the address with Netplan (`netplan try` goes back by itself after 120 seconds).
2. Create an A record and the reverse record.
3. Create an ed25519 key with a passphrase.
4. Switch off password login, but keep a second session open.

**Test.** `ip -br a`, `dig +short`, `ssh -v`. **Failure:** enter a wrong gateway and find the layer with the path method (Document 40–42).

**Accepted when** login works only with the key; the name works in both directions; you can say what each line of the Netplan file does.

**Read:** Documents 39, 40–42, 43

## S3. Secure server for several users

**Goal.** Three roles on one server, and each can do only their work.

**Architecture.** Groups `ops`, `dev`, `audit`; shared folder; sudo rules per command

**Build**

1. Create groups and users.
2. Folder with the setgid bit and a default ACL.
3. `ops` may restart one service, `audit` may only read logs.
4. Activate auditd for changes to `/etc/passwd` and sudo.

**Test.** Log in as each user and try **forbidden** things: read another home, restart another service, become root. **Failure:** find with `namei -l` why access is refused.

**Accepted when** every forbidden action is refused and appears in the log; no shared password exists.

**Read:** Documents 16, 45

## S4. Windows Server (your work)

**Goal.** A small Windows domain with users, DNS, DHCP and one policy.

**Architecture.** VM `dc-01` (domain controller, DNS, DHCP), VM `file-01`, one Windows client, own isolated network

**Build**

1. Install both servers from the evaluation edition.
2. Create the domain `bank.lab`.
3. Create users with `01…/labs/windows/New-LabUsers.ps1` (`-WhatIf` first).
4. One group policy: screen lock after 10 minutes.
5. File share: rights by group.

**Test.** `dcdiag`, `Get-GPResultantSetOfPolicy` or `gpresult /r`, login as a normal user. **Failure:** set the wrong DNS server on the client and explain why the login fails.

**Accepted when** A new user can work after 5 minutes; system state backup exists and was restored in the lab.

**Read:** Documents 36, 45

## S5. Company network with VLANs and routing

**Goal.** Four separated networks, and only the needed ways between them.

**Architecture.** VLANs users, app, database, management; one router with firewall; simulator (eNSP, GNS3 or Linux namespaces)

**Build**

1. Write the address plan first, with the template.
2. Build `network_lab.sh`, then the same in your simulator.
3. Allow only app → database on 5432.
4. Capture one TCP connection on both sides of the router.

**Test.** Test table: each network to each network, expected and found. **Failure:** remove one VLAN from the trunk and find it by capture.

**Accepted when** the test table has no surprise; a drawing and the plan agree with the configuration.

**Read:** Document 40–42

## S6. RAID, LVM and filesystems

**Goal.** Storage that survives one dead disk and grows while people work.

**Architecture.** Four virtual disks → RAID → volume group → two volumes

**Build**

1. Run `raid_lab.sh` and `lvm_lab.sh` in a VM.
2. Build RAID 10 yourself.
3. Fill 50 % with test files and save their checksums.

**Test.** **Failure:** mark one disk as failed, replace it, watch the rebuild. Compare all checksums. Grow a volume during a copy.

**Accepted when** no wrong checksum; you can calculate usable space of RAID 1, 5, 6, 10 from memory; you can say why RAID is not a backup.

**Read:** Documents 44, 16

## S7. Database server with backups

**Goal.** A PostgreSQL server that can return to any minute of yesterday.

**Architecture.** VM with PostgreSQL 16, separate data volume, backup to another machine

**Build**

1. Run the role `db` (Document 50) or install by hand.
2. Application account with few rights.
3. Base backup plus WAL archive (Document 18).
4. Timer for the backup, alarm when it is older than 26 hours.

**Test.** **Failure:** delete a table at a known time and restore to one minute before. Measure the time.

**Accepted when** restored to the correct minute, rows compared; the backup account cannot change data.

**Read:** Documents 18, 08

## S8. Web application with Nginx and systemd

**Goal.** An API that starts alone, restarts after a crash and speaks HTTPS.

**Architecture.** Client → Nginx (TLS) → application on 127.0.0.1 → database

**Build**

1. Run the roles `web`, `db`, `app`, `api` (Document 50).
2. Read each line of the unit file.
3. Then build the same for your own small application.

**Test.** `curl` with and without key; restart the server. **Failure:** kill the process, stop the database, let the certificate run out in the lab.

**Accepted when** the service returns after `kill -9`; database away gives 503, not a hanging page; no port except 22, 80, 443 and 8443 is open.

**Read:** Documents 46, 50

## S9. Central monitoring

**Goal.** You know about a fault before the customer calls.

**Architecture.** Exporters on each server → Prometheus → Alertmanager → message; Grafana

**Build**

1. Same build as D7.
2. Add a second VM as a target.
3. Alert for a service, for disk space and for the age of the backup.

**Test.** **Failure:** stop a service, fill a disk in the lab, stop Prometheus itself.

**Accepted when** each alert arrived, named the server and had a next step.

**Read:** Documents 06, 48

## S10. Central logging

**Goal.** One place for the logs of all servers, also when a server is gone.

**Architecture.** rsyslog on each server → log server → search

**Build**

1. Same build as D8.
2. Send by TCP with a disk queue.
3. One file per host and program, rotation after 30 days.

**Test.** **Failure:** stop the log server for 5 minutes, write 200 messages, start it again and count.

**Accepted when** 200 of 200 messages; you find one payment reference in 30 seconds; no personal data in the log.

**Read:** Documents 06, 45

## S11. Automatic provisioning

**Goal.** A finished server without a hand on the keyboard.

**Architecture.** Template + cloud-init → Terraform creates the VM → Ansible configures it

**Build**

1. Same tools as D2 and D3.
2. On Proxmox: template first, then the provider (check version and rights in its documentation).

**Test.** Destroy and create three times. **Failure:** change a file by hand and let Ansible find the drift.

**Accepted when** from nothing to a working service in one command; second run reports 0 changes.

**Read:** Documents 02, 47, 38

## S12. Application in Docker

**Goal.** The same application, but it takes its environment along.

**Architecture.** Compose: proxy, API, database; two networks

**Build**

1. Same build as D5.

**Test.** Container restart keeps the data. **Failure:** remove the volume in the lab and restore from the backup.

**Accepted when** image runs without root, under 200 MB or with a reason why not; database is not reachable from outside.

**Read:** Document 05

## S13. Deployment by CI/CD

**Goal.** A change reaches the server only after its tests.

**Architecture.** Git → tests → image → test system → approval → production lab

**Build**

1. Same build as D4.

**Test.** **Failure:** push a version with a bug: tests must stop it. Push one that starts badly: the release must go back.

**Accepted when** nobody logs in to the server to deploy; way back under 2 minutes, measured.

**Read:** Document 03

## S14. Backup and disaster recovery

**Goal.** Proof, with a clock, that the business can come back.

**Architecture.** Primary → standby; backup on a separate machine with its own account

**Build**

1. Same build as D10.
2. Write the plan with template 18 first.

**Test.** **Failure:** switch off the primary during load. Later restore from the backup only.

**Accepted when** RPO and RTO measured and compared with the goal; no two primaries at the same time.

**Read:** Document 08

## S15. Simulated mobile money platform

**Goal.** All layers together with invented money.

**Architecture.** The fictional platform of Document 28; nothing here describes a real Huawei system

**Build**

1. Run `platform_drill.sh` (chapter 5).
2. Add the partner simulator of Document 20.
3. Add reconciliation of Document 24.
4. Add the alerts of Document 06.

**Test.** **Failure:** partner does not answer for 5 minutes under load. Find each payment again and clear it.

**Accepted when** sum of the ledger 0.00; every PENDING payment explained; daily report written for that day.

**Read:** Documents 20, 23, 24, 28

## S16. Hybrid enterprise infrastructure

**Goal.** Physical, virtual, network, database, monitoring and automation as one system.

**Architecture.** Proxmox host (physical) with VMs in three VLANs; Kubernetes in a VM; database VM; monitoring VM; optional small cloud part behind a VPN

**Build**

1. Address and VLAN plan.
2. VMs by Terraform, configuration by Ansible.
3. Roles of Document 50.
4. Monitoring sees **all**: host, VMs, network, database, application.
5. Optional: cloud part, with a cost limit and an end date.

**Test.** **Failure day:** another person plants three faults in different layers. You have 90 minutes.

**Accepted when** everything except the physical host can be rebuilt from Git and backup; inventory, network plan and runbooks are current.

**Read:** Documents 26, 28, 38, 50


# 4. DevOps projects (D1–D12)

## D1. Linux administration and automation

**Goal.** Daily checks run alone, and a person sees only what is not normal.

**Architecture.** Timer → scripts → report file → message only for problems

**Build**

1. Do S1 to S3.
2. Read the scripts in `02…/labs/ops_scripts`.
3. Schedule the daily report with a systemd timer.
4. Write one own script with `set -euo pipefail` and a `--dry-run`.

**Test.** ShellCheck without warnings; script with wrong input. **Failure:** full disk, service off, no rights.

**Accepted when** the report found the planted fault; the script never deletes without showing first.

**Read:** Documents 16, 47

## D2. Infrastructure with Terraform

**Goal.** Infrastructure is a text that can be read, tested and repeated.

**Architecture.** Code → plan → review → apply; state in a safe place with a lock

**Build**

1. Run the local Terraform lab.
2. Read `aws_three_tier` and its three tests.
3. Run `terraform test` (simulated provider, no account, no cost).
4. Only with your own account and a budget alarm: create the smallest part, then destroy it.

**Test.** `fmt`, `validate`, `test`, a scanner. **Failure:** change something by hand and read the plan.

**Accepted when** the plan is understood line by line before apply; `prevent_destroy` protects data; `destroy` leaves nothing that costs money.

**Read:** Documents 02, 04

## D3. Configuration with Ansible

**Goal.** Ten servers are as easy as one, and all are equal.

**Architecture.** Your PC → SSH → servers; roles `common`, `wallet_api`, `web`

**Build**

1. Run the playbook against a VM.
2. Encrypt variables with Ansible Vault.
3. Add your own role with a handler.

**Test.** `--check --diff` first, second run 0 changes. **Failure:** break a variable: the health check must stop the play before the second server.

**Accepted when** second run shows `changed=0`; no secret in clear text; one server at a time (`serial`).

**Read:** Document 02

## D4. CI/CD pipeline

**Goal.** Every change goes the same way, and a bad one is stopped early.

**Architecture.** Commit → lint → tests → image → scan → test system → approval → release

**Build**

1. Run `pipeline.sh` on your machine.
2. Read the same steps for GitHub Actions, GitLab and Jenkins.
3. Compare four release strategies with `release_strategies.sh`.

**Test.** **Failure:** wrong test, weak library, secret in the code: each one must stop the pipeline at the correct stage.

**Accepted when** the same image goes through all stages; errors during release are measured; the way back works.

**Read:** Documents 03, 07

## D5. Containers

**Goal.** A small, safe image and a Compose platform.

**Architecture.** Two networks: front (proxy, API) and back (API, database)

**Build**

1. Compare `Dockerfile` with `Dockerfile.bad`.
2. Run `test_container.sh`.
3. Write the Dockerfile for your own application without looking.

**Test.** User is not root, file system is read-only, health check works. **Failure:** kill the API, stop the database.

**Accepted when** you can explain each line; no secret in the image (`docker history`); data survives `docker compose down`.

**Read:** Document 05

## D6. Kubernetes

**Goal.** Run, update and repair an application in a cluster.

**Architecture.** Ingress → service → 2+ pods → database with a persistent volume; network rules

**Build**

1. Lab K1.
2. Helm release and rollback under load.
3. Failure gallery with seven broken workloads.
4. Autoscaling lab.

**Test.** **Failure:** bad image, failed probe, too little memory, refused network.

**Accepted when** 7 of 7 faults found with the four commands of Document 05; update with 0 errors under load.

**Read:** Document 05

## D7. Prometheus and Grafana

**Goal.** Answers, not only graphs.

**Architecture.** Application metrics, exporters → Prometheus → rules → Alertmanager → receiver; Grafana

**Build**

1. Run `monitoring_lab.sh`.
2. Write one rule **with** a unit test.
3. Build a dashboard with six panels from the questions of the shift.

**Test.** `promtool test rules`. **Failure:** let the partner fail and measure the time until the alert.

**Accepted when** each alert has an owner, a runbook link and a test; the dashboard answers "Are customers affected?" in 10 seconds.

**Read:** Document 06

## D8. Central logs with OpenSearch

**Goal.** From a payment reference to its story in one minute.

**Architecture.** Application (JSON) → rsyslog or agent → OpenSearch → search and dashboard

**Build**

1. Run `central_log_lab.sh`, then `opensearch_lab.py`.
2. Define the fields first.
3. Delete old data by a rule, not by hand.

**Test.** **Failure:** log server away; field with a wrong type; full disk of the log server.

**Accepted when** nothing lost in the outage; no phone number or token stored; storage for 90 days calculated.

**Read:** Document 06

## D9. Scanning and hardening

**Goal.** Known holes are found by a machine, and closed by a plan.

**Architecture.** Scanners for code, libraries, images, infrastructure → report → tickets

**Build**

1. Run `scan_all.sh`.
2. Harden a VM with Document 45, audit before and after.
3. Judge each finding: repair, accept with an end date, or false alarm.

**Test.** **Failure:** put a test secret into a commit: the pipeline must stop. Remember that scanners miss things.

**Accepted when** before and after compared; every exception has an owner and a date; services still work after the hardening.

**Read:** Documents 07, 45

## D10. Backup and recovery automation

**Goal.** Backups that are tested by a machine every week.

**Architecture.** Timer → dump → encrypted store (3-2-1) → automatic restore test → metric with the time

**Build**

1. Run `backup_lab.sh` and `dr_drill.sh`.
2. Role `backup` of Document 50.
3. Write the result of the restore test as a metric.

**Test.** **Failure:** damaged backup file, wrong password, full target, primary lost.

**Accepted when** alarm after a missed backup; measured RPO and RTO in a table over several weeks.

**Read:** Document 08

## D11. Hybrid monitoring and incident automation

**Goal.** The first five minutes of an incident happen by themselves.

**Architecture.** Alert → webhook receiver → collect facts **(read-only)** → ticket text → person decides

**Build**

1. Connect Alertmanager to `02…/labs/webhook`.
2. Let the receiver collect: state of services, last deployment, last 50 log lines.
3. Add a second place (your PC, a VM or a cloud machine) to the monitoring.

**Test.** **Failure:** the same alert ten times must make one ticket. A wrong signature must be refused. The receiver is off: does the alert still reach a person?.

**Accepted when** facts are complete within 30 seconds; no automatic restart of payment systems; the automation has its own small rights.

**Read:** Documents 06, 02, 09

## D12. Complete DevOps platform

**Goal.** IaC, CI/CD, GitOps, monitoring, security and recovery as one system.

**Architecture.** Picture in chapter 5

**Build**

1. Run `platform_drill.sh`.
2. Connect D2 to D11 step by step, one new part per week.
3. Write the decision file: why each tool, and which you left out.

**Test.** **Failure day** as in S16, plus a complete rebuild by another person.

**Accepted when** the README is enough for a stranger; rebuild time measured; the money check is part of the test.

**Read:** all documents


# 5. Project D12 / S15 step by step: lose everything and return

![The complete platform. Everything on the left can rebuild the green part. Only the backup can rebuild the data](../assets/platform_capstone.svg)

This lab connects Documents 03, 05, 07, 08, 20 and 24. It builds a simulated mobile money platform from Git, sends payments, makes a backup, and then **deletes the whole platform including its disks**. It uses only the namespace `platform` in your own kind cluster (Document 05, Lab K1, first).

```bash
bash 12_Practical_Projects/labs/platform_drill.sh
```

**Tested output** (kind, Kubernetes 1.31.4, Flux 2.4.0, PostgreSQL 16, shortened):

```text
===   0 s  2. the wanted state goes into Git (no secrets inside)
   5 files, commit 3c827b6
===   0 s  3. secrets come from the safe, the rest is done by the GitOps agent
   db-0 1/1 Running
   wallet-api-78c8d7fbd9-7sc6w 1/1 Running
   wallet-api-78c8d7fbd9-pf49g 1/1 Running
===  40 s  4. customers pay
   200 payments, answers: {201: 200}
   payments 202, ledger lines 404, sum of the ledger 0.00
===  45 s  5. backup, then 25 more payments that are NOT in the backup
   25 payments, answers: {201: 25}
===  47 s  6. TOTAL LOSS: somebody deletes the whole namespace, with all disks
   customers see HTTP 404
===  57 s  7. rebuild: secrets from the safe, platform from Git, data from the backup
   platform is running again, but with an EMPTY start database: payments 2, ledger lines 4, sum of the ledger 0.00
   after the restore: payments 202, ledger lines 404, sum of the ledger 0.00
   RTO measured: 27 s
===  74 s  8. the financial check decides if we may open
   payments known outside but missing inside: 25 (of 227)
   -> these go to reconciliation BEFORE customers may use the platform again
```

Four lessons:

1. **Git brings back the machine, not the money.** After the rebuild every health check was green, and the database was empty. A green light is not a business check.
2. **Three sources are needed:** Git (state), the safe (secrets) and the backup (data). If the safe runs inside the platform, you lose the key together with the house.
3. **25 customers paid and the platform forgot it.** Partner files and customer receipts still know them. Reconciliation finds them (Document 24). Better: a standby database, so that the loss is near zero (Document 08).
4. A 27-second RTO is a laboratory value with a tiny database. Restore time grows with the data. **Measure yours.**

**Your extensions:** add a standby database; add network rules and a Vault password; let an alert start the investigation; do the drill with a person who has never seen it, using only your README.

**Cleanup:** the script removes the namespace and the Flux objects when it ends.

# 6. Weekly and monthly plan

| When | What | Evidence |
|---|---|---|
| Each week | One practical assessment (Document 15), 45 minutes, without notes | Score and one gap |
| Each month | One integrated project from this portfolio, on an empty machine | Folder with README and evidence |
| Each quarter | Repeat an old project against the clock, with a planted fault | Time compared with the first run |

# 7. Present a project in five minutes

1. **Problem** (30 s): "Payments must survive the loss of a server."
2. **Design** (60 s): show the picture. Name two options that you refused, and why.
3. **Proof** (90 s): run it, then **break it** in front of the listener.
4. **Limits** (30 s): "One node, a simulated partner, no real load."
5. **Next step** (30 s): what you would change for production.

**Interview question.** *"Which project are you most proud of?"* Reasoning: they look for decisions and honesty. Answer with one failure: "My first restore was green and the database was empty. Since then my acceptance test counts payments and compares the ledger, not only the health check."

# 8. Assessment

☐ Six server projects passed with at least 9 of 12 points

☐ Six DevOps projects passed with at least 9 of 12 points

☐ D12 passed, and another person started it from my README

☐ Each project has one honest lesson

# References

- The documents in the map contain the official references for each tool.
- Flux: https://fluxcd.io/flux/ · PostgreSQL backup: https://www.postgresql.org/docs/16/backup.html
