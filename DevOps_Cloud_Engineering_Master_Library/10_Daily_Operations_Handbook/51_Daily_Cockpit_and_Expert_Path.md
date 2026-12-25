---
title: "Daily Cockpit and Expert Path"
subtitle: "Document 51. One tool for the working day, 14 repair drills, and what experts see"
---

# How to use this document

The other documents teach subjects. This one makes your **day** easier and shows the **way to expert**. Three parts:

| Part | Gives you | Time |
|---|---|---|
| A. Cockpit | One command for the morning, one for each question, one for the report | 30 minutes to install |
| B. Drills | A script breaks your lab server. You repair it. It gives points | 20 minutes, three times per week |
| C. Expert knowledge | 16 effects that beginners meet and do not understand | One per day |

![The day with one tool](../assets/cockpit.svg)

**Tested:** `ops.py` with Python 3.12 against an Ubuntu 24.04 lab server and PostgreSQL 16. All 14 drills on the same server. The three experiments of part C with Docker and PostgreSQL 16. Not tested: Windows Server as target, other distributions.

> **At work, ask first.** Connecting your own tool to company systems needs a yes from your manager and from security, even when it only reads. Begin in your lab. Then show the output, and ask with chapter 2.

# Part A. The cockpit

# 1. Install it in the lab

```bash
mkdir -p ~/cockpit && cd ~/cockpit
L=~/DevOps/DevOps_Cloud_Engineering_Master_Library        # where your copy of the library is
ln -s $L/10_Daily_Operations_Handbook/ops_tool/ops.py .
python3 ops.py init          # writes ops.json with an example
nano ops.json                # your lab servers, addresses, backups, questions
python3 ops.py morning
```

It needs only Python 3.8 or newer, `ssh`, and `psql` for database questions. On the servers nothing is installed.

| Part of `ops.json` | Checks | Good to know |
|---|---|---|
| `servers` | Load, memory, disk, inodes, failed units, services, time, restart, read-only filesystem | SSH with a key. The user needs **no** root right |
| `urls` | Status, text, time, days until the certificate ends | `ca`: file of your own CA |
| `ports` | TCP connection | Proves only the kernel, not the program |
| `files` | Age and size of the newest backup file | Warns when it is suddenly much smaller |
| `sql` | One number of a read-only question, with limits | Login by `~/.pg_service.conf` and `~/.pgpass` |
| `prometheus` | Active alerts | Without Watchdog |
| `trace` | Which questions belong to one payment | For `ops.py trace` |

**Safe by design**

- The database session is *read-only* and ends after 10 seconds. Tested: a `DELETE` was refused with *cannot execute DELETE in a read-only transaction*. The better guard is still an account that has only read rights.
- SSH uses `BatchMode`: no password question, a dead server costs 8 seconds, not your morning.
- The data folder is only for you (mode 700). A note that looks like a password is **not** saved.
- It never repairs anything. It says what is wrong and where to read.

# 2. How to ask for permission

> "I would like to run a small read-only check each morning from the administration server. It logs in with my own account, reads load, disks and service states of these eight servers, and changes nothing. The code is about 220 lines, and you can read it. It would save about 25 minutes per day and find backups that are too old. May I show it to you, and who from security should look at it?"

If the answer is no: keep the tool in the lab, and use the list in Document 29 by hand. The thinking is the same.

# 3. The day

## 08:00 `ops.py morning`

**Tested output** (first run in my lab, shortened):

```text
16 of 19 checks are good, 2026-12-25 12:33 UTC, first run

WARN  srv-01 unit dnsmasq.service: unit dnsmasq.service failed
      next: journalctl -u NAME -n 50. Restart only if your runbook allows it

WARN  srv-01 time: the clock is not synchronised
      next: chronyc tracking. Wrong time breaks logins and reports
```

This was a **real** find. The DNS role of Document 50 worked, all its tests passed, and after the first restart the service was dead: its network bridge had been created by a command, not by a file. Lesson: *a server is finished when it survived a restart*.

A later run compares with the one before:

```text
CRIT  web: HTTP 404 in 77 ms, not the expected answer  [new today, -87]
WARN  srv-01 boot: running since 2026-12-25 12:35, restarted since the last check  [new today]
WARN  database backup: newest is 0 h old, 1.2 MB, much smaller than before (3.0 MB)  [new today, -1.8]
WARN  srv-01 time: the clock is not synchronised  [known]
```

Read `[new today]` first. `[known]` needs an open point with an owner, or it becomes wallpaper.

## When something is wrong

| Question | Command |
|---|---|
| What is happening on this server? | `ops.py host app-01` |
| Name, network, certificate or application? | `ops.py url https://api.example.com/health` |
| Where is this payment? | `ops.py trace MM2604020000001` |
| What does this message mean? | `ops.py find connection refused` |
| It is big | `ops.py incident "Payments to bank B fail"` |

`ops.py url` stops at the **first** broken layer, because everything above it cannot work. **Tested output:**

```text
1 name        good       1 ms  127.0.0.1
2 connection  good       0 ms  port 10443 is open
3 TLS         FAULT     22 ms  CERTIFICATE_VERIFY_FAILED
  -> Certificate: date, name or chain. openssl s_client -connect HOST:443 -servername HOST
```

`ops.py incident` writes a file with the first message, the timeline and the check list, so that you think about the fault and not about the form. `ops.py change` does the same for a planned change.

## During the day `ops.py note`

```bash
ops.py note "10:20 partner B says: maintenance on Saturday 22:00"
ops.py note --open "Ask storage team about /var on db-01"
ops.py done 2
```

Ten seconds each. In the evening you do not have to remember, and in the yearly talk with your manager you have facts.

## 16:30 `ops.py report`

It builds the report and the handover from the day: state, open faults with next step, what was repaired, logbook, open points. **Read it once before you send it.** The machine does not know that "HTTP 404" was your own test.

## Friday `ops.py week`

What failed most often, and which disk is full in how many days. Take **one** thing from this list and remove its cause next week. That is the difference between a busy engineer and a good one.

# 4. The shell kit

`ops_tool/shell_kit.sh` makes your terminal safer. Add it to `~/.bashrc`.

| It gives | Why |
|---|---|
| **Red** prompt on production, green in the lab, yellow for unknown | Most large mistakes are correct commands on the wrong machine |
| Time and `[exit 1]` in the prompt | Your notes get times without effort |
| History with date, 20,000 lines | "What did I do on Tuesday?" |
| `rm -I`, `cp -i`, `mv -i` | One question before a loss |
| `bak FILE` | Copy with time before each change |
| `logs`, `big`, `topmem`, `ports`, `failed` | The five things you type every day |
| `times URL`, `cert HOST:443` | Where is the time? Until when is the certificate valid? |
| `psqlro` | Database session that cannot change anything |
| `record INC-5512` | Records the complete session as evidence. Never type a password into it |

# 5. Sentences for every day

| Situation | Say or write |
|---|---|
| You take a ticket | "I am looking at it now. You will hear from me by 10:30, also if I have found nothing." |
| You do not know | "I do not know yet. I will check X first, because it is the fastest to exclude." |
| You need facts | "Since when? Everybody or some? What did you see exactly? Please send the time and the reference." |
| You are blocked | "I am blocked by the missing firewall rule 5512. Who can approve it today?" |
| You refuse politely | "I cannot do this without an approved change. I can prepare it in 20 minutes, so that you only have to approve it." |
| You made a mistake | "At 14:05 I restarted the wrong service. It was away for 40 seconds. It works again. I am checking open payments now." |
| You hand over | "Two open points. First: ... risk ... next step ... by ..." |
| You disagree | "I see a risk: if A happens, we cannot go back. Can we test the way back first?" |

**Frequent mistakes in English:** "I am working here *since* 2024" → "I **have been working** here since 2024". "Please *revert* me" → "Please **reply to** me". "The server is *hanged*" → "The server **hangs**" or "**is not responding**". "I did a *mistake*" → "I **made** a mistake". "Kindly do the *needful*" → say exactly what you need.

# Part B. Break and repair

# 6. The drills

You learn to repair by repairing. In real life a fault comes twice per month, with ten people behind you. Here it comes when you want, and nobody waits.

```bash
# lab VM only, made with: server_role.sh all   (Document 50)
sudo bash 11_Runbooks_Troubleshooting/labs/drill.sh start     # breaks one thing, shows a customer ticket
sudo bash 11_Runbooks_Troubleshooting/labs/drill.sh hint      # minus 2 points
sudo bash 11_Runbooks_Troubleshooting/labs/drill.sh check     # repaired? points, minutes, reason
sudo bash 11_Runbooks_Troubleshooting/labs/drill.sh solution  # explains and repairs
```

**Tested output** (all faults broken, noticed, repaired and proven in one run):

```text
  PASS  website      4 s
  PASS  firewall     25 s
  PASS  forbidden    7 s
  PASS  certificate  11 s
  PASS  secret       28 s
  PASS  memory       37 s
  PASS  balancer     18 s
  PASS  lock         32 s
  PASS  connections  32 s
  PASS  dns          5 s
  PASS  deleted      6 s
  PASS  backup       16 s
  PASS  login        9 s
  PASS  monitoring   37 s
```

**What a drill feels like** (tested, shortened):

```text
TICKET
07:55, a new colleague: 'The server refuses my SSH key. The key is correct, it works on the other servers.'
...
REPAIRED in 1 minutes, 8 points.
Why: The home directory was writable for everybody, so SSH ignores the key (StrictModes). ...
```

**The check is strict.** It also refuses a wrong repair: `chmod 777`, a switched-off firewall, a removed health check, or a rule that is gone after the next restart.

**Do each drill three times**

| Round | Rule | Goal |
|---|---|---|
| 1 | Notes and hints are allowed. Write the steps down | Understand |
| 2 | Only your own notes | Below 10 minutes |
| 3 | No notes, `start random`, and speak aloud what you think | Below 5 minutes, like in an interview |

After each one write three lines: *what I looked at first, what would have been faster, how monitoring could have told me.* Then make one card from it.

# Part C. What experts see

# 7. Three experiments

Do them yourself with `11_Runbooks_Troubleshooting/labs/expert_lab.sh`.

## Experiment 1: 95 % busy is not "5 % free"

**Tested output** (simulation, one worker, random arrivals, 10 ms of work):

```text
load   average time in the system, one request needs 10 ms of work
 50%       20 ms   (theory: 20 ms)
 80%       51 ms   (theory: 50 ms)
 90%      102 ms   (theory: 100 ms)
 95%      197 ms   (theory: 200 ms)
```

**Why:** work does not arrive evenly. The formula for one worker is *time = work / (1 − load)*. From 80 % to 95 % you get 19 % more work done, and the customer waits four times longer. With several workers the curve is softer, but it has the same form. **Use it:** plan for about 70 % at the daily peak, and when somebody says "there are still 10 % free", show this table.

## Experiment 2: slow although the CPU is not full

A container with a limit of 1 CPU gets 100 ms of CPU time in each period of 100 ms. With 8 busy threads this is used up after 12.5 ms. Then **all** threads stand still for 87.5 ms.

**Tested output:**

```text
limit 1 CPU, 1 busy threads:     nr_periods 63   nr_throttled 0
limit 1 CPU, 8 busy threads:     nr_periods 51   nr_throttled 51
```

**Use it:** when p99 is bad and the average CPU is fine, read `cpu.stat` or `container_cpu_cfs_throttled_periods_total`. Repair: fewer threads, or a higher limit.

## Experiment 3: one harmless change stops everything

A long report only **reads** a table. Then somebody adds a column. This needs a short exclusive lock and waits for the report. From now on **every new reader waits behind the change**.

**Tested output** (PostgreSQL 16):

```text
a simple SELECT behind the waiting ALTER: 6036 ms
with lock_timeout: ERROR:  canceling statement due to lock timeout
the same SELECT: 31 ms
```

**Use it:** every change of a table in production begins with `SET lock_timeout = '2s'` and is repeated when it fails. No customer notices it.

# 8. Thirteen more effects

| Effect | What happens | How you prove it | What helps |
|---|---|---|---|
| **Retry storm** | Three layers, each tries 3 times: 27 calls for one wish. The weak service never comes back | Calls per customer action rise during the fault | Retry in **one** layer, longer waits with chance, stop when many fail (circuit breaker) |
| **Wrong timeouts** | The customer gives up after 5 s, the server works on for 30 s | 499 in nginx, and SUCCESS in the database | Outside longer than inside: app 15 s, proxy 12 s, database 10 s |
| **Pool too large** | 500 connections, everybody slow | Many active sessions, CPU queue | Needed connections = calls per second × duration: 300 × 0.02 s = **6**. Take a little more, not 500 |
| **No ports left** | Linux has 28,232 ports for outgoing calls by default. A closed one rests 60 s. More than about 470 new connections per second to one target fail | `ss -s`, *Cannot assign requested address* | Keep-alive, pool |
| **Connection table full** | The firewall remembers each connection. When the table is full, new packets are dropped | `nf_conntrack: table full` in the kernel log | Bigger table, shorter times, fewer short connections |
| **Kubernetes DNS** | `ndots:5`: for `api.partner.com` the pod first asks for three or more names inside the cluster | CoreDNS shows many NXDOMAIN | Write the name with a dot at the end, or set `ndots: 2` |
| **End of a pod** | The pod gets the stop signal **while** other nodes still send traffic to it | Some 502 at each release | `preStop` wait of 5–10 s, and the program finishes its open calls |
| **Cache stampede** | A popular entry ends, 1,000 calls ask the database at once | Peaks at regular times | Different end times, one call renews and the others wait |
| **Neighbour on the host** | Another VM takes the CPU | `st` in `vmstat` above some percent | Move the VM, reserve CPU |
| **Even number of voters** | 4 nodes need 3 votes, so they survive **one** loss, the same as 3 nodes | Count: majority = n/2 + 1 | 3 or 5, in three places |
| **Split brain** | Two servers both think that they are the main one, and both accept payments | Two different truths | Majority vote, and switch the old one off (fencing) **before** the new one starts |
| **Too many time series** | A label with the customer number makes a million series | `topk(10, count by (__name__) ({__name__=~".+"}))` in the lab | Only labels with few values. Details belong in logs |
| **Wraparound in PostgreSQL** | A transaction or slot that is forgotten for weeks stops the cleaning. In the end the database refuses writes | `age(datfrozenxid)`, alarm above 500 million | End old transactions, delete dead slots, watch autovacuum |

**DNS and a move.** Lower the TTL (time to live) of the record to 60 seconds **one day before** the move, not at the moment of the move. Old answers live as long as the *old* TTL said.

# 9. From beginner to expert

| Level | You can | Proof, not feeling |
|---|---|---|
| 1 Follows | Work through a runbook without help | 14 drills, round 1 |
| 2 Works alone | Find the layer in 5 minutes, write a clear ticket | 14 drills, round 2. 20 daily reports |
| 3 Builds | Build a service with monitoring, backup, way back | Projects 1–8 (Document 12), restore test with your own times |
| 4 Explains | Say **why** it broke, with a measurement | Five RCAs. The 16 effects aloud, 60 seconds each |
| 5 Prevents | Remove a class of faults, not one fault | One alarm type that disappeared, one automation that others use |
| 6 Leads | Decide with incomplete facts and make others better | A colleague did your drill with your runbook, alone |

**A week that works** (about 6 hours beside the job)

| Day | 30 to 60 minutes |
|---|---|
| Monday | Cards, one effect of chapter 8, find a real example at work |
| Tuesday | Drill |
| Wednesday | Read one chapter, then explain it aloud |
| Thursday | Drill |
| Friday | `ops.py week`, one improvement, one runbook corrected |
| Saturday | Project, 2–3 hours |
| Sunday | Free. Sleep is part of the learning |

**Ninety days**

| Weeks | Drills | Build |
|---|---|---|
| 1–2 | Lab server (Document 50), round 1: website, forbidden, certificate, firewall, login | Cockpit works for your lab |
| 3–4 | secret, memory, balancer, dns, deleted | Ansible does what `server_role.sh` does |
| 5–6 | lock, connections, backup, monitoring | Restore on another machine, time measured |
| 7–8 | Round 2, all | Pipeline with a test, a scan and a way back |
| 9–10 | Round 2, all below 10 minutes | Kubernetes and Flux: Document 12, capstone |
| 11–12 | Round 3, random, in front of a friend | Total loss drill. Two RCAs. Portfolio in Git without secrets |

No number of days makes an expert by itself. But who has repaired 42 faults and measured three recoveries has something to show that no certificate shows.

**Habits of experts:** they look before they touch. They change one thing. They write the time. They say "I do not know" early. They ask what changed. They make the next time easier.

# 10. Revise and prove it

1. Port open, customers wait: what do you check?
2. Load 90 %, a manager wants to add another job on the server. Your answer in two sentences?
3. Which setting do you use before `ALTER TABLE`, and why?
4. Why 3 or 5 nodes and not 4?
5. What does your morning check prove, and what not?

**Answers.** 1. Accept queue (`ss -ltn`, Recv-Q), then the program behind it. 2. "At 90 % each request already waits about ten times its own work. One more job would hurt payments at noon, so I propose the night or a second server." 3. `lock_timeout`, because a waiting change blocks all readers behind it. 4. Four nodes also survive only one loss, but can break in more ways. 5. It proves the state of the listed things at one minute. It does not prove correct money or a restorable backup.

**Assessment.** You passed when: `ops.py morning` runs for your lab with at least 15 checks; you have 14 repaired drills in `drill.sh history` without *solution shown*; and you explained experiment 3 to another person who then repeated it alone.

# References

- *The USE Method*, Brendan Gregg: brendangregg.com
- *Site Reliability Engineering*, Google, free to read: sre.google/books (chapters "Handling Overload" and "Addressing Cascading Failures")
- PostgreSQL 16 manual: "Explicit Locking", "Routine Vacuuming": www.postgresql.org/docs/16
- Kubernetes documentation: "Pod Lifecycle", "DNS for Services and Pods": kubernetes.io/docs
- Linux kernel documentation: "CFS Bandwidth Control", "Control Group v2": docs.kernel.org
