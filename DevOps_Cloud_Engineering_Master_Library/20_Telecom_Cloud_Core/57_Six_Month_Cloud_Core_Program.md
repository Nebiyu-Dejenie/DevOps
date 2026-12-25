---
title: "Six-Month Cloud Core Program"
subtitle: "Document 57. Start here: assessment, roadmap, lab, daily routine, first seven days, and the complete lesson of day 1"
---

# How to use this document

This is the **entrance** to folder 20. It turns the library into a program for a future Cloud Core delivery engineer.

| You want | Go to |
|---|---|
| Begin today | Chapter 9, Day 1. 60 to 90 minutes |
| Know what to learn, in which order | Chapters 2 and 3 |
| Build the lab cheaply | Chapter 4 |
| Be asked, tested and corrected by Claude | Chapter 6: `/mentor` |
| A plan day by day | Daily app, page *Today*, plan *Cloud Core* |

**Three rules of the program**

1. **Evidence, not weeks.** You go to the next phase when the gate test is passed, not when four weeks are over.
2. **Three kinds of knowledge**, always named: *theory* (I read it), *lab* (I did it), *production* (I did it at work, with approval). Never call the first the third.
3. **One subject per day.** A tired hour with one subject is better than three hours with five.

# 1. An honest assessment

Do this before week 1, alone, with a pencil. Nobody else sees it.

A computer science degree and contact with many tools is a **good base and a small danger**. The base: you can read code, you know how systems are built. The danger: *having seen* Kubernetes, Ansible or Grafana feels like *knowing* them. A name on a list of skills is a question that you will be asked.

**The three-minute test.** Take any tool of your own list. Can you, without internet, (1) say which problem it solves, (2) draw its parts, (3) do one task, (4) find one fault? Four times yes = skill. Only the first = you have heard of it. That is no shame, it is information.

| Area | What the job needs | Typical state of a software graduate | Priority |
|---|---|---|---|
| Linux, SSH | Daily, blind | Used it, no routine under pressure | **1** |
| Networks | Addressing, routing, captures | School knowledge, few captures | **1** |
| Telecom fundamentals | The language of the team | New | **2** |
| Signaling | Where faults are found | New | **2** |
| Databases | Read safely, backup, replication | Good SQL, little administration | **3** |
| Virtualisation, containers | Platform of the core | Good contact, few faults repaired | **3** |
| Supplier products | The real work | New, needs company access | **4**, after 1 and 2 |
| Delivery documents | HLD, LLD, MOP | New | **4** |
| Monitoring, automation | Saves time | Good contact | **5** |
| Technical English, customers | Every day | Needs practice | every day, 10 minutes |
| React, Next.js | Secondary | Good | **last**, chapter 10 |

**Why this order?** Products are learned fast by a person who knows Linux, networks and call flows. Without them, a product course is a list of screens.

# 2. The roadmap: 24 weeks, six gates

![Six phases with gates](../assets/pr_road.svg)

| Weeks | Phase | Documents | Gate: what you must show |
|---|---|---|---|
| 1–4 | **Foundations** | 16, 39, 40, 17, 52 | An unknown Linux server inspected in 15 minutes with a written report; subnets without calculator; read-only SQL; 2G to 5G drawn from memory |
| 5–8 | **Enterprise infrastructure** | 45, 44, 41, 18, 38, 04, 48 | 8 of 14 drills repaired below 10 minutes; database restored; two VMs on separate networks; one alert that you made yourself |
| 9–12 | **Telecom** | 52, 53 | All SIP and SS7 cases; one unknown case named from the capture in 10 minutes |
| 13–16 | **Products and platform** | 54, 55, 05 | 5G lab in two VMs; layer picture of the real site; 20 read-only commands from the manual, seen by a mentor |
| 17–20 | **Delivery and operations** | 56, 58, 09, 11 | Complete documents for the lab core; another person executes your MOP without questions |
| 21–24 | **Advanced, readiness** | 08, 10, 51, 53, 58 | Disaster exercise with measured time; capacity plan; mock project defence, 45 minutes |

## Week by week

| Week | Subject | Practical result |
|---|---|---|
| 1 | Terminal, SSH, files, permissions | Report on one server |
| 2 | Services, logs, storage, processes | Five drills |
| 3 | IP, subnets, DNS, TCP, first capture | Capture of a web request explained |
| 4 | SQL reading, 2G to 5G picture | **Gate 1** |
| 5 | Hardening, users, time, updates | Before/after hardening |
| 6 | VLAN, routing, firewall, VPN, VRF, QoS, IPv6, MTU | Four network labs |
| 7 | PostgreSQL administration, backup, replication | Restore with measured time |
| 8 | Virtualisation, monitoring | **Gate 2** |
| 9 | Elements and identities, 2G to 4G | Drawing, cards |
| 10 | SIP, SDP, RTP, IMS | 9 SIP cases |
| 11 | SS7, SIGTRAN, Diameter | 4 SS7 cases |
| 12 | 5G core | 7 core cases, **Gate 3** |
| 13 | Product families, your own products | Answers of Document 54, chapter 1 |
| 14 | NFV, OpenStack, platform | NFV picture with your lab |
| 15 | Kubernetes for network functions | StatefulSet, NetworkPolicy in a small cluster |
| 16 | Reading product manuals, alarms, KPIs | **Gate 4** |
| 17 | Requirements, survey, HLD | Two documents |
| 18 | LLD, flows, risks, MOP | MOP executed by a friend |
| 19 | Test, commissioning, cutover | Eight tests, one failure solved |
| 20 | Incidents, customers, handover | **Gate 5** |
| 21 | Automation of checks | Ansible or `ops.py` for the lab core |
| 22 | Capacity, optimisation | Calculation, one measured improvement |
| 23 | Disaster recovery, upgrade with rollback | Exercise with stopwatch |
| 24 | Portfolio, interview, defence | **Gate 6** |

**Behind the plan?** Do not jump. Remove one lab, never the gate. Busy week at work: do only the *minimum day* (chapter 5).

# 3. What to learn first, and why

**First four weeks: Linux and network, 70% of the time.** Reason: every core function, whatever the supplier, is a process on Linux that talks over IP. A fault that you can find with `ss`, `journalctl` and `tcpdump` needs no product course.

**Second: call flows.** They are the same at every operator in the world, and they do not become old when a product is renamed.

**Third: your products.** Then you ask good questions, and your mentor enjoys explaining.

# 4. The lab, for very little money

![Lab in three steps](../assets/pr_lab.svg)

| Step | Weeks | Machine | Use |
|---|---|---|---|
| **1. One VM** | 1–4 | 2 CPUs, 2 GB, 20 GB, Ubuntu Server 24.04, on your Proxmox or in VirtualBox | Linux, SSH, SQL, drills |
| **2. Three VMs** | 5–12 | + VM *peer* (2 GB), + VM *mon* (2 GB) | Networks, replication, monitoring, SIP, SS7 |
| **3. Core lab** | 12–24 | + VM *core* (4 CPUs, 4 GB), + VM *up* (2 GB) for the user plane | 5G core, delivery project |

Together about 14 GB memory and 120 GB disk, on **one** used PC. If you have only 8 GB: never run all together. Tested here: the complete 5G core used **about 0.9 GB** in a VM with 4 GB. All software is free. **Cloud accounts are not needed.**

**Rules of the lab:** own bridge without connection to the company network. No real customer data. Snapshot before each new subject. Test network code 999-70. No radio equipment that transmits: that needs a licence.

| Lab | Where | What it teaches | Ready to run |
|---|---|---|---|
| Linux faults | `11_…/labs/drill.sh` | 14 faults with points | tested |
| Network planes, QoS, IPv6, MTU | `20_…/labs/network/netlab.sh` | Chapter 6 of Document 55 | tested |
| SIP and voice | `20_…/labs/sip` | Registration, call, 7 faults | tested |
| SS7 over IP | `20_…/labs/sigtran/ss7.sh` | M3UA, ISUP call, 3 faults | tested |
| 5G core | `20_…/labs/core5g/core5g.sh` | Registration, session, 5 faults, Diameter | tested |
| Databases, web, Docker, Ansible, monitoring, backup | Documents 17, 18, 46, 05, 47, 48, 08 | – | tested, see each document |

Goal, topology, installation, tests, faults, expected results and cleanup of the four telecom labs are in `20_Telecom_Cloud_Core/labs/README.md`.

**What you cannot simulate at home:** Huawei core products, their management system and MML commands, charging systems, HSS with real SIM keys, real radio, E1/TDM lines, −48 V power. For these you need **authorized** training, company access or a mentor. Do not search for leaked software or manuals.

# 5. The daily routine

**Normal day, 75 minutes**

| Part | Minutes | Content |
|---|---|---|
| A. Knowledge | 20 | One chapter. Close it, and say it in three sentences |
| B. Real task | 5 | *Where do I see this at work?* One example |
| C. Lab | 25 | Type everything yourself |
| D. Fault | 10 | One drill or one fault case |
| E. Report | 5 | Five lines in English, as if to a customer or senior |
| F. Test | 5 | Five questions, answered aloud |
| G. Record | 5 | What worked, what was wrong, what to repeat |

**Minimum day, 15 minutes:** cards (5), one command with all 10 points (5), one line in the record (5). A minimum day keeps the habit. Two weeks with only minimum days: talk about your time with your manager.

**Friday:** no new subject. Repeat the three weakest points. **Sunday:** 10 minutes of planning.

**At work, every task is a lesson.** Write before you begin: *What does it mean? Which system? What do I need to know? Is it read-only, low risk, needs approval, or high risk?* Document 58 has the 14-point sheet.

# 6. `/mentor`: Claude as trainer and assistant

In Claude Code, inside a copy of this repository, type `/mentor` and a word:

| Command | You receive |
|---|---|
| `/mentor start` | The program from the beginning, one question about your state |
| `/mentor today` | The lesson of today with parts A to G |
| `/mentor learn TOPIC` | One subject from beginner to advanced |
| `/mentor linux`, `ssh`, `database`, `network`, `cloudcore`, `huawei`, `signaling` | Focus on this area |
| `/mentor practice` | A task without solution. You work, then it corrects |
| `/mentor incident TEXT` | Help with a real or simulated incident. Urgent: quick plan first |
| `/mentor command 'ss -tlnp'` | All 10 points of one command |
| `/mentor config`, `deploy`, `monitor`, `mop`, `rca`, `customer` | Work with you on this document or task |
| `/mentor interview`, `quiz`, `review` | Interview, test, honest look at your record |
| `/mentor dailywork TEXT` | The 14 points for a real task |

In another chat, first paste the text of `.claude/skills/mentor/SKILL.md` (top folder of the repository).

**Before you paste anything from work:** remove names, addresses, numbers, passwords and customer data, and check that your company allows it.

# 7. How progress is measured

| Score | Meaning | Needed evidence |
|---|---|---|
| 0 | Not started | – |
| 1 | Basic awareness | You explain what it is for |
| 2 | Understands the concepts | You draw it and answer five questions |
| 3 | Can complete a guided lab | Lab log |
| 4 | Independent in a controlled environment | An **unknown** fault solved without help, with time |
| 5 | Can troubleshoot, explain, document and guide others | Someone learned it from you, or real work under approval |

**No score without evidence. No 4 for something that you have only read.** Scores also go **down**: after three months without use, test again.

**Eleven areas, scored separately:** Linux, networking, databases, telecom, Huawei Cloud Core, cloud, containers, DevOps, monitoring, delivery, communication.

**Progress record**: at the end of each session, 10 lines that can be pasted into the next conversation:

```text
PROGRESS RECORD            date:            week:        phase:
Completed today:           (topic, kind: theory / lab / production)
Evidence:                  (file, time, result)
Scores changed:            Linux 2 -> 3 because …
Current topic:
Weak areas:
Mistakes I made:           (and what I do differently)
To repeat, with date:
Documents produced:
Next training task:
```

Keep it **private**: in the daily app (page *Proof*), or in template 36. Not in a public repository.

# 8. The first seven days

| Day | Subject | Practical task | Finished when |
|---|---|---|---|
| **1** | SSH, terminal, look at a server | Chapter 9 | Your report has 8 facts and one question |
| **2** | Files, directories, permissions (Doc. 16, ch. 3–4) | Find all files in `/etc` changed in the last 2 days. Explain `-rw-r-----` | You predict who can read a file, then prove it with a second user |
| **3** | SSH keys (Doc. 39) | Key with passphrase, name in `~/.ssh/config`, login by password off, **second session open** | Login with key works, password is refused, you know the way back |
| **4** | Services and logs (Doc. 16) | Install nginx, stop it, break its configuration, find the reason in the journal | `nginx -t` before each reload is a habit |
| **5** | Disk and processes | `drill.sh` cases for disk and CPU | Two drills repaired below 15 minutes |
| **6** | IP and names (Doc. 40, 43) | Your own address, gateway, DNS; way of a name to an address; 5 subnets by hand | 5 of 5 subnets right |
| **7** | Repeat and report | No new subject. Inspect another machine, one page report in English | A friend understands the report without asking |

# 9. Day 1: your first server

**Goal:** you connect to a server, find out where you are, judge its health in 15 minutes, change **nothing**, and write a report.

**You need:** the lab VM of step 1, and a terminal (Linux, macOS, or PowerShell on Windows). **Time:** 75 minutes.

## A. Knowledge: what happens

A **server** is a computer that gives a service to others and mostly has no screen. The **terminal** is a window for text. In it runs the **shell** (`bash`): it reads your line, starts the program, shows the answer. **SSH**, *Secure Shell*, gives you such a window on a computer far away, encrypted.

![From your keyboard to the server](../assets/pr_ssh.svg)

**Analogy:** SSH is a locked glass tunnel between two rooms. The first question is not "who are you?" but **"is this really the correct room?"** That is the *host key*.

**The line in front of your cursor is a warning sign:** `lab@srv-01:~$` = who @ where : in which directory. `$` = normal user. `#` = root, who may destroy everything. **Read it before each command.** Most famous accidents were correct commands on the wrong server.

## B. In real life

At 08:10 a colleague says: "Please look at srv-01, users say it is slow." Nobody has told you what it does. The eight commands below are your first ten minutes, on every Linux server of every supplier. All eight only **read**.

## C. Eight commands, ten points each

All outputs are **tested output** from the lab server of this library, Ubuntu 24.04.

**Command 1: `ssh lab@10.50.0.10`**

| Point | |
|---|---|
| 1. What it does | Opens an encrypted terminal on another computer |
| 2. Why at work | The normal way to every Linux server |
| 3. Form | `ssh [-p PORT] [-i KEY] USER@HOST` |
| 4. Parameters | `-p` port if not 22. `-i` which key. `-v` shows each step, for fault finding. `-J` through a jump server |
| 5. Example at work | `ssh -J me@jump ops@core-01`: from outside, only by the guarded door |
| 6. Output | First time: `The authenticity of host … can't be established. ED25519 key fingerprint is SHA256:…` |
| 7. How to read it | First contact only. **Compare the fingerprint**, then `yes`. If the message says *REMOTE HOST IDENTIFICATION HAS CHANGED*: stop and ask. New server, or an attack |
| 8. Common errors | *Connection refused*: host lives, nobody listens. *Timed out*: network or firewall. *Permission denied*: name, key or password. Three different problems! |
| 9. If it looks bad | `ssh -v` and look at the last line before the error |
| 10. Safe in production? | Reading: yes. But **you are now inside**. Each next command counts there |

**Command 2: `id`**

| Point | |
|---|---|
| 1. What it does | Shows who you are and your groups |
| 2. Why at work | Rights decide what you can see. Prevents wrong conclusions |
| 3. Form | `id [USER]` |
| 4. Parameters | none needed. `id ops` for another person |
| 5. Example at work | A colleague cannot read a log: compare his groups |
| 6. Output | `uid=1000(lab) gid=1000(lab) groups=1000(lab)` |
| 7. How to read it | uid 0 = root. No group `sudo` or `adm`: you may not read many logs |
| 8. Common errors | Working as root because it is easier |
| 9. If it looks bad | Ask for the missing group with a ticket |
| 10. Safe in production? | Yes |

**Command 3: `hostnamectl`**

| Point | |
|---|---|
| 1. What it does | Name, system, kernel, architecture, machine type |
| 2. Why at work | You must know **what** it is before you use any manual |
| 3. Form | `hostnamectl` |
| 4. Parameters | none |
| 5. Example at work | Before installing a driver: x86-64 or ARM64? |
| 6. Output | `Static hostname: srv-01` · `Chassis: vm` · `Operating System: Ubuntu 24.04.5 LTS` · `Kernel: Linux 6.8.0-155-generic` · `Architecture: x86-64` |
| 7. How to read it | A virtual machine: hardware faults are on the host. `Architecture` decides which programs fit |
| 8. Common errors | Older or small systems do not have it: `cat /etc/os-release; uname -m` |
| 9. If it looks bad | Name differs from the inventory: you may be on the wrong server. Stop |
| 10. Safe in production? | Yes. With `set-hostname` it changes: do not |

**Command 4: `uptime`**

| Point | |
|---|---|
| 1. What it does | How long it runs, who is there, load |
| 2. Why at work | The fastest look at a server |
| 3. Form | `uptime` |
| 4. Parameters | none. `nproc` shows the number of CPUs |
| 5. Example at work | "Slow since 09:00" and uptime 20 minutes: it restarted. Now the question is why |
| 6. Output | `18:58:04 up 41 min, 4 users, load average: 1.43, 0.69, 1.18` |
| 7. How to read it | Load = programs that work or wait, average of 1, 5, 15 minutes. **Divide by CPUs:** 1.43 / 4 = 0.36, calm. First number larger than the last: it is rising |
| 8. Common errors | "Load is percent": no. High load with idle CPU = waiting for disk |
| 9. If it looks bad | `top`, then `vmstat 1 5` |
| 10. Safe in production? | Yes |

**Command 5: `free -h`**

| Point | |
|---|---|
| 1. What it does | Memory in use |
| 2. Why at work | Full memory kills programs |
| 3. Form | `free [-h] [-s SECONDS]` |
| 4. Parameters | `-h` readable units |
| 5. Example at work | Database slow at noon: is it swapping? |
| 6. Output | `Mem: 3.8Gi total, 908Mi used, 294Mi free, 2.9Gi buff/cache, 2.9Gi available` |
| 7. How to read it | Only **available** counts. `free` small is normal, Linux uses the rest as cache |
| 8. Common errors | Alarm because of 294 MB *free* |
| 9. If it looks bad | `ps aux --sort=-rss \| head`, and `journalctl -k \| grep -i oom` |
| 10. Safe in production? | Yes |

**Command 6: `df -h ; df -i /`**

| Point | |
|---|---|
| 1. What it does | Free space, and free inodes (number of files) |
| 2. Why at work | A full disk stops databases and logs |
| 3. Form | `df [-h] [-i] [PATH]` |
| 4. Parameters | `-h` readable, `-i` inodes, `-T` type of filesystem |
| 5. Example at work | "No space left" at 60%: look at `-i` |
| 6. Output | `/dev/root 11G 4.4G 6.3G 42% /` and inodes `4%` |
| 7. How to read it | Above 80% plan, above 90% act. Look at the line of the correct path |
| 8. Common errors | Deleting before knowing **what** grows. Deleted but open files stay on the disk |
| 9. If it looks bad | `du -xh --max-depth=1 /var \| sort -h` |
| 10. Safe in production? | Yes. `du` on a very large disk makes load |

**Command 7: `systemctl --failed`**

| Point | |
|---|---|
| 1. What it does | Services that ended with an error |
| 2. Why at work | One line instead of 200 services |
| 3. Form | `systemctl --failed`, `systemctl status NAME` |
| 4. Parameters | `status NAME` for one service. `list-timers` for planned jobs |
| 5. Example at work | After a night of updates: did everything start? |
| 6. Output | `0 loaded units listed.` |
| 7. How to read it | 0 is good. But a service that was **never started** or was stopped by hand is not in this list |
| 8. Common errors | *Active (running)* is not proof that it works |
| 9. If it looks bad | `journalctl -u NAME -n 50 --no-pager` |
| 10. Safe in production? | `status`, `--failed`: yes. **`restart`, `stop`: change, needs approval** |

**Command 8: `ip -br a ; sudo ss -tlnp`**

| Point | |
|---|---|
| 1. What it does | Addresses, and who listens on which port |
| 2. Why at work | Half of all "it does not connect" ends here |
| 3. Form | `ss -tlnp` |
| 4. Parameters | `-t` TCP, `-l` listening, `-n` numbers, `-p` program (needs sudo). For SCTP and all: `ss -na` |
| 5. Example at work | Application cannot reach the database: does it listen on `127.0.0.1` only? |
| 6. Output | `ens3 UP 10.0.2.15/24` · `LISTEN 0.0.0.0:443 nginx` · `LISTEN 0.0.0.0:22 sshd` · `LISTEN 0.0.0.0:111 rpcbind` |
| 7. How to read it | `0.0.0.0` = everybody can try. `127.0.0.1` = only this server. A port without explanation is a question |
| 8. Common errors | *Port open here, still refused outside*: a firewall is between |
| 9. If it looks bad | `curl -v` or `nc -zv` **from the other side** |
| 10. Safe in production? | Yes, it only reads |

**And then the diary of the server:** `sudo journalctl -p err -b --no-pager | tail`. It shows errors (`-p err`) since the last start (`-b`). Three real lines from it are in part D.

**Leave:** `exit`. The server continues.

## D. Find the fault

Three real lines from the lab server. Think first, then read the answers below.

1. `Dec 25 18:17:05 srv-01 kernel: I/O error, dev fd0, sector 0`
2. `System clock synchronized: no` (from `timedatectl`)
3. `tail: cannot open '/var/log/syslog' for reading: Permission denied`

**Answers.** (1) *I/O error* sounds like a dying disk. But `fd0` is a **floppy drive** that the virtual machine only pretends to have. Harmless. The device name decides, not the frightening word. With `sda` or `vda` it would be urgent. (2) In a lab unpleasant, in a telephone network serious: billing records, certificates and log comparison need correct time. Find out which time service should run. (3) Your user has no right to read this log. **That is correct security, not a fault.** Ask for a group membership (`adm`) with a ticket. Do not use `chmod`.

## E. Your report

> **srv-01, 25 December, 18:58 UTC. Read-only check, nothing changed.**  
> Virtual machine, Ubuntu 24.04.5, 4 CPUs, 3.8 GB memory, running for 41 minutes.  
> Load 1.43 on 4 CPUs: normal. Memory: 2.9 GB available. Disk `/`: 42%, inodes 4%. No failed services.  
> Listens on ports 22, 80, 443 (nginx) and 111 (rpcbind).  
> **Two points:** time is not synchronised. Port 111 is open to all: is it needed?  
> **Question:** the server was restarted 41 minutes ago. Was this planned?

Look at the last line. **Uptime was the most important fact of the day**, and it hides in the shortest command.

## F. Five questions

1. What does the first question about the host key protect you from?
2. Load is 6. Is this bad?
3. `free` shows only 294 MB *free*. Must you worry?
4. `df -h` shows 42%, but programs say "No space left". What do you check?
5. A service is *active (running)*. Is it healthy?

**Answers.** 1. From a false server between you and the real one. Compare the fingerprint with the person who built the server. 2. Only together with the number of CPUs: 6 on 4 CPUs = work is waiting, 6 on 32 = calm. 3. No. *Available* counts: 2.9 GB. Linux uses empty memory as cache. 4. Inodes: `df -i`. Then limits of the user or the application. 5. Not proven. It only means that the process exists. Test what the customer uses.

## G. Record

Write the 10 lines of chapter 7. Honest scores after today: Linux 1 or 2, *lab*. Not more, and that is good.

# 10. The secondary track: software

Job descriptions for such positions often also name React, Next.js, APIs and Python. **Give it one evening per week from week 9, never more**, until gate 5.

| Subject | What an operations engineer needs | Where |
|---|---|---|
| **Python** | Read a log, call an API, write a report | Document 47, `ops.py` as example |
| **REST, JSON** | Methods, status codes, headers, login by token, timeouts, idempotency | Documents 20, 21; the 5G core itself is REST |
| **React hooks** | `useState` keeps a value, `useEffect` does something after drawing, for example load data, and must clean up | below |
| **Context API** | Gives one value (user, language) to all parts without passing it by hand | below |
| **Next.js** | React with a server: pages by files, **API routes** (`app/api/…/route.ts`), **middleware** before each request, for example login check | [CONFIRM with the version of your project] |
| **Mobile maintenance** | Versions, crash reports, certificates, old app versions in use | Document 21 |

**One small example with the typical faults of operation** (illustrative):

```jsx
const User = createContext(null);                       // Context: one value for the complete tree

function Balance() {
  const user = useContext(User);
  const [state, set] = useState({ load: true });
  useEffect(() => {
    const stop = new AbortController();                 // clean up: no answer for a page that is already closed
    fetch(`/api/balance?u=${encodeURIComponent(user.id)}`, { signal: stop.signal })
      .then(r => r.ok ? r.json() : Promise.reject(r.status))
      .then(d => set({ d }), e => e.name !== "AbortError" && set({ e }));
    return () => stop.abort();
  }, [user.id]);                                        // forgotten here = endless requests, a small attack on your own server
  if (state.load) return "…";
  return state.e ? `Error ${state.e}` : state.d.amount;
}
```

**Which side is guilty? The order for each web fault:** browser, network tab: does the request leave, which status? → 4xx: request or login; 5xx: server → log of the API route with the request number → database: connection, slow question → network between both. It is the ladder of Document 53, with other names.

**A secret never goes into the browser part.** In Next.js, everything with the prefix `NEXT_PUBLIC_` is visible to everybody.

# 11. Real sources

| Source | Use | Checked |
|---|---|---|
| Huawei Carrier, core network pages | Product families | Opened in December 2026. List in Document 54 |
| Huawei support, carrier product documents | Manuals | Needs login. Not opened |
| Huawei Talent | Courses, certificates | Not opened automatically. Check yourself |
| 3GPP specifications | The truth about 4G and 5G | Free, <https://www.3gpp.org> |
| RFC editor | SIP, SCTP, Diameter | Free, <https://www.rfc-editor.org> |
| Open5GS, UERANSIM, Kamailio, Osmocom | Lab software | Used here |

# 12. Assessment of the program

| Gate | Pass | Not passed: what now |
|---|---|---|
| Each | All results of the table in chapter 2 exist, and one person has seen them | Name the **one** weakest point, one week for it, try again |
| Sixth | You defend your lab project 45 minutes in English | Record yourself, listen, repeat |

**What the program gives you, and what not.** After it, you can work on real tasks **under supervision and authorization**. It does not make you a senior engineer in six months. That needs nights, faults and customers, and the program prepares you to learn fast from them.

**Memory note:** *One subject, one lab, one fault, one report. Every day.*

# References

- Labs: `20_Telecom_Cloud_Core/labs/README.md`. Templates 19 to 36: `12_Practical_Projects/templates`
- Previous plan for DevOps: Document 00. Daily tool and drills: Document 51
- Next: Document 52 for the picture, Document 58 for daily work.
