---
title: "Master Learning Roadmap"
subtitle: "Document 00"
---

# 1. Where you are going

The goal is a person who can work **independently** in mobile money maintenance and infrastructure: administer servers, investigate a failed payment from the phone to the database, automate routine work, and explain decisions in clear English.

Your two roles are one job seen from two sides. A customer says, "My payment failed." To answer, you need:

| Question | Skill | Document |
|---|---|---|
| Did the phone reach us? | Networking, mobile app | 40–42, 21 |
| Did the service answer? | Linux, logs, monitoring | 16, 06 |
| What does the database say? | SQL, DBA | 17, 18 |
| Did the partner bank receive it? | Payment flow, reconciliation | 20, 24 |
| How do we stop it happening again? | Automation, CI/CD, monitoring | 02, 03, 06 |

# 2. Starting point

> **Important.** The two job descriptions were not attached to the request, and no matching file was found. The competency matrix therefore uses the responsibilities *described in the request*. Send the two texts (without confidential details) and each line will be checked against them.

This roadmap starts at zero, as you asked. If you already have experience, **take the assessment at the end of each document first.** If you pass it without notes, record the evidence and move on. If you do not, study the document.

# 3. Order of learning

![Roadmap](../assets/roadmap.svg)

Do not skip a box that points to your target. Kubernetes without Linux and networking knowledge becomes copying commands that you cannot repair.

# 4. The plan in phases

At three hours per day, five days a week, plus one weekly test. The durations are estimates: **the gate decides, not the calendar.**

| Phase | Weeks | Content | Gate: you may continue when... |
|---|---|---|---|
| 1. Foundations | 1–4 | Linux A, SSH, networking, storage basics | You install, connect, and repair a VM without notes |
| 2. Data | 5–9 | SQL levels 1–5, DBA, PITR | You recover a deleted table and answer 6 new business questions |
| 3. Mobile money | 10–13 | Payment flows, reconciliation, app maintenance, runbooks | You explain 12 transaction types and find all planted faults |
| 4. Production Linux and servers | 14–16 | Linux B and C, server lifecycle, Windows, hypervisors | You solve 3 random incidents in 15 minutes each |
| 5. Automation | 17–20 | Git, Bash, Python, Ansible, Terraform, CI/CD | One command rebuilds your lab server |
| 6. Platform | 21–25 | Docker, Kubernetes, monitoring, logging | A failed deployment rolls back, and an alert reaches you |
| 7. Security, DR, cloud | 26–29 | Hardening, Vault, scanning, DR test, cloud, cost | You complete a DR test with a measured RTO and RPO |
| 8. Senior level | 30–34 | Architecture, ITIL, leadership, final project, interviews | You defend your design for 45 minutes |

# 5. Your day (3 hours)

| Time | Activity | Rule |
|---|---|---|
| 30 min | Review flashcards and yesterday's mistakes | Say the answer *before* you turn the card |
| 60 min | One new concept | Close the document and explain it aloud |
| 60 min | Laboratory | Type the commands. Do not paste |
| 20 min | Recall on an empty page | No notes. Mark the gaps in red |
| 10 min | Technical report in English | Use the template below |

**Tired after work?** Do the 30-minute review and the 10-minute report. A small day is better than a missed day.

**Daily report template**

> **Date / topic:**  
> **I learned:** (two sentences)  
> **I did:** (lab, result, evidence file)  
> **I could not explain:**  
> **Tomorrow:**

# 6. The first four weeks, day by day

| | Mon | Tue | Wed | Thu | Fri | Sat (test) |
|---|---|---|---|---|---|---|
| **W1 Linux** | 16 ch. 1; build the lab VM | ch. 2: Lab L1 install | ch. 3 files | ch. 4 permissions | ch. 5 users, sudo | Repeat L1 without notes; practice questions |
| **W2 Linux** | ch. 6 processes, systemd | Lab L2 service | ch. 7–8 packages, text tools | ch. 9 Bash; read `server_healthcheck.sh` line by line | ch. 10–11 LVM, boot; Lab L3 | Repair a broken `fstab` |
| **W3 SSH, network** | 39 ch. 1–3 | 39 ch. 4–5 lab | 39 ch. 6–7 failures, hardening | 40 ch. 1–2 | 41 ch. 3–6 subnetting | 39 assessment; quiz level 2 |
| **W4 Network, storage** | 41 ch. 7–8 | 42 ch. 9–11 lab | 42 ch. 12–13 | 44 ch. 1–2 RAID lab | 44 ch. 3–7 | **Monthly project 1** |

**Monthly project 1:** build a small company in your lab: a bastion, an application VM and a database VM in three VLANs. Only the necessary ports are open. Use LVM on the database VM. Then ask a colleague to break one thing. *Accepted when:* a diagram, an IP plan, the test results and one incident report exist in Git.

# 7. Your Proxmox lab

| VM | vCPU / RAM / disk | Network | Purpose |
|---|---|---|---|
| lab-bastion | 1 / 1 GB / 15 GB | mgmt + lab | Only entry |
| lab-app01 | 2 / 2 GB / 30 GB | VLAN 10 | Application |
| lab-db01 | 2 / 4 GB / 40 GB | VLAN 30 | PostgreSQL, MySQL |
| lab-mon01 (phase 6) | 2 / 4 GB / 40 GB | VLAN 20 | Prometheus, Grafana |

**Safety rules**

1. Use a separate Linux bridge **without a physical port** (or a separate VLAN) for the lab.
2. Take a snapshot named `clean` before each lab.
3. Never use real customer data, company passwords or company IP plans in the lab or in Git.
4. Production needs an approved change. Always.

# 8. How you prove a skill

| Level | Name | Evidence that is required |
|---|---|---|
| 0 | Not started | None |
| 1 | Aware | You can explain the idea in simple words |
| 2 | Practised | You completed the lab **with** the guide |
| 3 | Independent | You repeated it **without** notes and solved a planted fault |
| 4 | Proficient | You did it with a time limit, automated it, and documented it |
| 5 | Can lead | You designed it, defended the trade-offs, and taught someone else |

**Reading alone never gives more than level 1.** In the tracker, each level from 2 upwards needs a link to evidence. The tracker shows a warning if it is missing.

**Weekly test (Saturday, 90 min):** 10 cards at random, one lab without notes, one planted fault. **Monthly:** one project with acceptance criteria. Below 80%: repeat the topic. That is normal and not a failure.

# From this plan to expert

When the lab server of Document 50 runs, use **Document 51** beside this roadmap: one tool for the working day (`ops.py`), 14 repair drills with points, 16 effects that experts know, and a plan for 90 days. Reading makes you informed. Repairing makes you an expert.

# 9. English for engineers

| Often written | Better | Why |
|---|---|---|
| "The server is not working." | "SSH to app-01 has timed out since 09:14." | Exact object, symptom and time |
| "I did restart the service." | "I restarted the service at 09:20." | Simple past, with the time |
| "The problem is solved." | "Payments have succeeded since 09:21. I will monitor until 10:00." | Evidence and next step |
| "Please do the needful." | "Please open port 5432 from 10.10.10.11 to 10.10.30.5 by 14:00." | A clear request |
| "informations, softwares, equipments" | "information, software, equipment" | These nouns have no plural |

Send your daily report for correction. Two corrections per day are enough: use them the next day.
