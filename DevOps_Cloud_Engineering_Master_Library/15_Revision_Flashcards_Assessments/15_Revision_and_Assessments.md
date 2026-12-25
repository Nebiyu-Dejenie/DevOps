---
title: "Revision Flashcards and Assessments"
subtitle: "317 cards, 34 weekly tests, 8 monthly projects, and how to remember"
---

# How to use this document

Learning has two enemies: **forgetting** and **self-deception**. Cards work against the first, practical tests against the second.

**Analogy.** Reading about swimming feels like progress. The water tells the truth.

| Tool | When | Where |
|---|---|---|
| Flashcards | Every day, 10 to 15 minutes | Daily engineer app, or import the CSV files into Anki |
| Weekly test | Saturday, 90 minutes | Chapter 3 |
| Monthly project | Last weekend of the month | Chapter 4 |
| Error list | After each test, 5 minutes | Chapter 5 |

# 1. How memory works

1. **Recall, do not read again.** Taking an answer *out* of your head makes the memory strong. Reading it again only makes it look familiar.
2. **Space it.** Repeat after 1, 3, 7, 16 and 35 days. Just before you forget is the best time. The app does this for you.
3. **Mix it.** Two Linux cards, one SQL card, one payment card. It is harder, and it is better.
4. **Hang it on something.** Each command gets a place in *one* story: "The wallet server at 14:05".
5. **Teach it.** Explain a card aloud to a person who is not technical. Where you stop, you do not know it.
6. **Sleep.** The memory is stored at night. One hour less study is better than one hour less sleep.

# 2. The cards

| File | Cards | Content |
|---|---|---|
| `flashcards_phase1.csv` | 47 | Linux, network, storage, SQL, DBA |
| `flashcards_phase2.csv` | 70 | Payments, apps, data, automation, containers, monitoring, security, recovery, cloud, servers |
| `flashcards_expert.csv` | 80 | What experts ask: mechanisms, first steps, traps |
| `flashcards_glossary.csv` | 120 | The terms of Document 14 |

**Write your own cards.** A card from your own mistake is worth ten of mine. Rules: one question, one answer; short; ask for the *reason* or for the *first step*; never a list of seven things.

| Bad card | Good card |
|---|---|
| "Explain RAID." | "RAID 5 with four 2 TB disks: usable space?" → 6 TB |
| "What are the options of ss?" | "How do I see which program listens on 5432?" → `ss -tlnp` |

**New in Anki:** File → Import → choose the CSV → field 1 = front, field 2 = back, field 3 = tags. Ten new cards a day are enough.

# 3. Weekly tests

90 minutes: **10 cards at random (10 points) + the task without notes (50) + the planted fault (30) + a note of 8 lines (10).** Another person plants the fault. Alone: write four faults on paper, fold them and draw one.

Passed from **80**. Below: repeat the topic next week. That is normal.

| Week | Subject | Task without notes | Planted fault | Proof |
|---|---|---|---|---|
| 1 | Linux files, rights, users | New VM. Create two users, one group folder where both can write and a third cannot read | A directory above has no x right | `namei -l`, three login tests |
| 2 | systemd, logs, packages | Own service with its own user that restarts after a crash | Wrong path in `ExecStart` | `systemctl status`, journal line with the reason |
| 3 | SSH and networking | Login by key through a jump server. Address plan for 5 networks from 10.30.0.0/22 | Wrong mask on one machine | Table of all networks, `ssh -v`, capture |
| 4 | Storage | RAID 1 from two files, LVM above it, grow it online | One disk marked as failed | `/proc/mdstat` before, during, after; checksum |
| 5 | SQL basics | 10 questions with filter, group and join on `mm_training` | A join that doubles the sum | Row count and sum before and after the join |
| 6 | SQL windows | Running total, first payment of each customer, change by month | A NULL in `NOT IN` | Query and one sentence for a manager |
| 7 | Plans and indexes | Make one slow query at least 10 times faster | An index that is not used | Two plans with BUFFERS |
| 8 | DBA daily work | Roles with least rights, health check, find a blocker | A session *idle in transaction* for 20 minutes | Output of the blocker query, note who you called |
| 9 | Recovery | Return to one minute before a deleted table | WAL file is missing at first | Time measured, rows compared |
| 10 | Payment flows | Draw five transactions with ledger lines, without notes | A transfer where the fee was forgotten | Debit = credit for each drawing |
| 11 | Reconciliation | Reconcile one day of the partner file | One record with another amount, one a day late | List of exceptions with owner and next step |
| 12 | Mobile app | Find in which of five domains a fault is | Expired certificate | Command that proves the domain |
| 13 | Payment incidents | Partner timeout: message, trace, clean-up | Customer pays twice after a timeout | Timeline, three messages, all PENDING clear |
| 14 | Linux incidents | Three faults from `incident_simulator.sh`, 15 minutes each | chosen by dice | Note with effect, cause, repair, prevention |
| 15 | Servers and hypervisor | Inventory of your physical host, backup and restore of a VM under a new number | Restore of a machine with the same address | Filled templates 01 and 02 |
| 16 | Windows Server | User, group, share with the correct rights, one policy | Wrong DNS on the client | `gpresult`, login test |
| 17 | Git | Feature branch, conflict, revert of a merged change | Secret in a commit | `git log --graph`, scanner output |
| 18 | Bash and Python | Script that reports only what is not normal | Input file is empty or broken | Tests, exit codes 0, 1, 2 |
| 19 | Ansible | Configure a new VM. Second run changes nothing | A variable is missing | `changed=0`, health check stops the play |
| 20 | Terraform and pipeline | Change through a pull request with plan and test | Manual change (drift) | Plan before and after, red and green pipeline |
| 21 | Containers | Image for your own application: small, not root, health check | Password in a layer | `docker history`, scan, test |
| 22 | Kubernetes 1 | Deploy the wallet with Helm, update under load | Wrong image tag | 0 errors in the load test, `helm history` |
| 23 | Kubernetes 2 | Four broken workloads in 30 minutes | chosen from the gallery | Cause for each in one sentence |
| 24 | Monitoring | New metric, alert, test, dashboard panel | Alert that never fires | `promtool test rules`, received message |
| 25 | Logging | Send logs of a second server, find one reference | Log server away for 5 minutes | Counted messages before and after |
| 26 | Hardening | Audit, harden, audit again | A service that no longer starts after it | Before and after, list of exceptions |
| 27 | Secrets and scanning | Database password from Vault, pipeline stops at a weak library | Vault is sealed | Two different users in the database log |
| 28 | Disaster recovery | Failover under load, measure, reconcile, fail back | The old primary comes back alone | RPO and RTO in the form, template 18 |
| 29 | Cloud | Design for three tiers with cost for one month | Security group open to the world | Plan, tests, calculation |
| 30 | IT operations | Major incident role play with two other people | A manager asks every two minutes | Messages with times, RCA without names |
| 31 | Architecture 1 | Draw the reference platform, explain each connection | One timeout in the wrong order | Recording of 15 minutes |
| 32 | Architecture 2 | 45-minute design with a new request | The budget is cut by half at minute 25 | Decision records |
| 33 | Interview | Mock interview, Document 13 | A question that you cannot answer | Score from another person |
| 34 | Final week | Project D12 on an empty machine | Three faults planted by another person | Everything rebuilt, ledger checked, report |

The weeks follow the phases of the roadmap (Document 00). If the gate of a phase is not passed, stay there. The calendar is not the boss.

# 4. Monthly projects

| Month | Project | Content | Accepted when |
|---|---|---|---|
| 1 | One server, complete | A VM installed twice, hardened, documented, with LVM and SSH through a jump server | A stranger logs in using only your document |
| 2 | Data you can trust | PostgreSQL with roles, backup, point-in-time recovery, five business questions | Restore to a minute that another person chooses |
| 3 | One business day | Wallet API with partner, 500 payments, one incident, reconciliation, daily report | Every payment is explained, ledger 0.00 |
| 4 | Small company network | Three VLANs, DNS, DHCP, Linux and Windows server, inventory | Test table without a surprise |
| 5 | Everything as code | The server of month 1 from Git: Terraform or template, Ansible, pipeline | Destroyed and rebuilt in front of you |
| 6 | Platform | Wallet in Kubernetes with monitoring, logs, alert, release and rollback | Alert arrives before the tester calls |
| 7 | Bad day | Hardened platform, secrets from Vault, loss of the primary, restore | RPO and RTO measured, form signed |
| 8 | Final project | D12 / S16 with design defence | At least 9 of 12 points in each part, judged by another person |

Points and folder rules are in Document 12.

# 5. Error list: your most valuable page

| Date | I thought | Correct | Why did I think that? | Card written | Repeated on |
|---|---|---|---|---|---|
| *example* | A standby is a backup | It copies a wrong DELETE at once | I mixed availability and recovery | yes | +7, +30 days |
| | | | | | |
| | | | | | |

Read this page before each interview and before each night shift.

# 6. Score sheet

| Week | Cards /10 | Task /50 | Fault /30 | Note /10 | Sum | Gap | Repeat on |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |
| 4 | | | | | | | |

Copy the result to the workbook (`Competency_Matrix_and_Tracker.xlsx`), sheet *Skills Tracker*, with a link to the evidence. **No evidence, no level above 1.**

# 7. Final examination: one day

| Time | Part | Points |
|---|---|---|
| 09:00–10:00 | 50 cards, mixed | 50 |
| 10:00–12:30 | Build: empty machine to working wallet platform | 100 |
| 13:30–15:00 | Three planted faults: Linux or network, database, payments | 100 |
| 15:00–15:45 | Design defence | 50 |
| 15:45–16:30 | Incident report and message to the management | 50 |

Passed from 280 of 350, and at least half of the points in each part. The examiner must be another person. A test that you correct yourself is practice, not an examination.

# 8. Assessment of this document

☐ I did cards on 20 of the last 30 days

☐ Four weekly tests in a row with 80 or more

☐ My error list has ten entries, and I repeated each one

☐ One monthly project was judged by another person

# References

- Make It Stick (Brown, Roediger, McDaniel): recall and spacing explained
- Anki manual: https://docs.ankiweb.net/
