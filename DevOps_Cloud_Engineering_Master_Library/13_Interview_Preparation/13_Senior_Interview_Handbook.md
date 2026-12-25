---
title: "Senior Interview Preparation Handbook"
subtitle: "Engineering reasoning for DevOps, infrastructure and mobile money roles"
---

# How to use this handbook

A senior interview does not test your memory. It tests **how you think when you do not know the answer yet**. So each answer here has a short *reasoning* part: what the interviewer really wants to hear.

**Analogy.** A driving examiner does not ask for the names of the engine parts. They watch what you do when a child runs into the street.

- Cover the answer. Speak your own answer **aloud**, with a clock: 90 seconds.
- Compare. Write down the one point that you missed.
- Every subject document has more questions about its own tool. Document 27 has the Linux, SQL and DBA (database administrator) tests. This handbook is about **connecting** things.
- Never memorise a story that is not yours. Say "In my lab I measured..." when it was a lab.

# 1. Five habits that sound senior

| Habit | Weak | Strong |
|---|---|---|
| Ask before you design | "I would use Kubernetes." | "How many payments per second? How long may it be down? Who operates it at night?" |
| Name the trade-off | "Synchronous replication is better." | "It loses no payment, but each payment waits for the second site." |
| Think in evidence | "The network was slow." | "Loss was 0 %, but the TCP connection took 900 ms. So I looked at the firewall." |
| Limit the damage | "I would restart it." | "One of three servers first. Then I look at the error rate for five minutes." |
| Know your limit | Guesses | "I have not run that. I know the idea, and I would check this first." |

**Memory sentence:** *Ask, trade, prove, limit, admit.*

# 2. Technical questions

**1. A server has a load of 40, but the CPU is 90 % idle. What is happening?**

Load counts processes that want the CPU **and** processes that wait for disk or network storage (state D). I look at `vmstat 1` (columns r, b, wa) and `ps` for state D. Then `iostat -x`, or a hanging NFS server.

*Reasoning: They test if you know what a number *means*. Do not add CPUs here.*

**2. What happens between pressing Pay in the app and the answer?**

DNS gives an address. TCP and TLS (Transport Layer Security) connect to the load balancer. The API gateway checks the token and the limits. The service checks the idempotency key, locks the wallets in a fixed order, writes the payment and both ledger lines in **one** database transaction, and answers. A bank payment first becomes PENDING, and a queue or a callback finishes it.

*Reasoning: One question, all layers. Stop at the layer they like and go deeper. Mention the unclear state after a timeout: that is the senior part.*

**3. Two services must agree: money leaves the wallet, and a message goes to the partner. How?**

No distributed transaction with the partner. I write the payment and a row *to send* in the same local transaction (outbox pattern). A worker sends it with the same reference until there is an answer. The partner must be idempotent. Reconciliation catches the rest.

*Reasoning: "Exactly once" does not exist over a network. At least once + idempotency gives the same effect.*

**4. Kubernetes readiness or liveness probe: what is the danger?**

Readiness decides about traffic, liveness about a restart. If the liveness probe checks the database, a short database fault restarts **all** pods at once and makes a small fault big. Liveness checks only the process itself.

*Reasoning: They want the failure, not the definition.*

**5. Your Terraform plan wants to replace the database. What do you do?**

Stop. Read which attribute *forces replacement*. Often a changed name, a zone or a manual change. I compare the state with reality, correct the code, or import. `prevent_destroy` stays on, and production needs a second reader.

*Reasoning: Never "apply and see".*

**6. Blue-green or canary?**

Blue-green: fast way back, double capacity, all customers change at once. Canary: 1–5 % see the new version first, so it needs good metrics and enough traffic. In both cases the **database** must work with the old and the new version: expand, migrate, contract.

*Reasoning: The database sentence makes the difference.*

**7. How do you make a script safe to run twice?**

Check the state before each action, use operations that set a state (`install`, `mkdir -p`, upsert), write to a temporary file and rename it, take a lock with `flock`, and stop at the first error.

*Reasoning: Idempotency in small.*

**8. When is synchronous replication wrong?**

When the second site is far away: each commit waits for the round trip. With only one standby, a dead standby also stops all writes. Solution: at least two standbys with *any 1*, or accept a small loss knowingly.

*Reasoning: A decision with a price, signed by the business.*

**9. TCP connection works, but large transfers hang. Idea?**

Path MTU: a tunnel makes packets smaller, and a firewall drops the ICMP message *fragmentation needed*. Test: `ping -M do -s 1472`. Repair: allow this ICMP type or set the MSS on the tunnel.

*Reasoning: Classic after a new VPN.*

**10. How do you know that monitoring works?**

I test it like code: rule tests, a planned failure each month, and an alert that must **always** come (dead man's switch) from another system.

*Reasoning: Silence is not health.*

**11. What would you never automate?**

A decision with money or with data loss and an unclear state: failover without a safe majority, automatic refunds, restart of all payment nodes. I automate the collection of facts and the preparation. A person presses the button.

*Reasoning: Judgement, not speed.*

**12. x86-64 or ARM64 servers?**

Both can be right. First check: is every binary, driver, agent and container image available for ARM64, and is the operating system on the compatibility list of the server vendor? Then test with the real load and compare price and energy.

*Reasoning: No religion, a check list.*

# 3. Troubleshooting exercises

How to answer every "It is broken" question: **effect → what changed → which layer → cheapest test → smallest safe repair → proof → prevention.** Say each step aloud. The interviewer plays the system and gives you results.

**13. *"The website is slow."* You may ask me for any output.**

First: slow for whom, since when, all pages? Then the measured time per layer: DNS, connect, TLS, first byte (`curl -w`). High first byte → application → its database time → `pg_stat_activity` and the plan of the slowest query. After each result I say what it **excludes**.

*Reasoning: They count unnecessary steps. Jumping to a solution costs points.*

**14. SSH to one server fails: *Connection timed out*. To all others it works.**

Timeout means no answer: address, route, firewall, server off. *Refused* would mean that the machine answers without a service. I test ping, then `nc -vz` from a machine **in the same network**, then the console by the management controller. There I look at the address, the firewall and the disk.

*Reasoning: Different error, different layer.*

**15. After midnight 5 % of the payments fail. Nothing was deployed.**

"No deployment" is not "no change": certificates, cron jobs, backup window, log rotation, partner. 5 % smells like one of twenty workers, one node, or one partner. I group the errors by node, by partner and by type.

*Reasoning: Group by dimension before any deep look.*

**16. The disk is 100 % full, but you find only 60 % of files.**

Deleted files that a process still holds: `lsof +L1`. Restart or reopen of that service frees them. Other reason: files hidden **under** a mount point. Then prevention: log rotation with a correct signal.

*Reasoning: Small question, clear method.*

**17. Pods are Pending in a cluster with free CPU.**

`kubectl describe pod`, part Events. Free CPU is not enough: requested memory, taints, node selector, volume in another zone, quota. The scheduler counts **requests**, not real use.

*Reasoning: Read the event first, do not guess.*

**18. Database CPU 100 % since this morning.**

`pg_stat_statements`: more calls or slower calls? Slower: plan changed, statistics old after a large load. More: a new release or a loop in a client. First aid: stop the one bad query with the approval of the DBA. Not: restart, because it also empties the cache.

*Reasoning: Two paths, one number decides.*

# 4. Production incidents

**19. 22:10. Payments fail for all customers. You are on call and alone. Go.**

1. Confirm with one real check and open an incident, time noted.
2. Call the second person **now**, one for the technique and one for the communication.
3. What changed? A deployment at 22:00 → go back first, understand later.
4. First message after 10 minutes: effect, not cause.
5. Collect evidence before a restart.
6. After the repair: watch 30 minutes, clear all PENDING payments, tell everyone that it is over.

*Reasoning: Order, calm, communication, and the open payments.*

**20. The primary site is gone. The standby is 40 seconds behind. The director says: "Switch now!"**

I say in one sentence what it costs: "We are back in about 15 minutes, and up to 40 seconds of payments are missing until we reconcile." The person with the authority decides, and I write name and time. Before that: is the old primary **surely** off? Two primaries are worse than ten minutes more.

*Reasoning: Facts for a decision, not a decision for the director.*

**21. A colleague made a mistake and wants to delete the log lines.**

The logs stay, and I say why: without them we cannot repair, and it would become a real offence. I help to write the facts without guilt: *the script ran against production because both windows looked the same*. Then we remove the trap. If they insist, I inform the manager.

*Reasoning: Integrity and a blameless culture at the same time.*

**22. Customers were debited twice.**

Stop the cause first (often a repeat job or a client without an idempotency key). Freeze no evidence away. Query: which pairs, exactly. Compare with the partner file, because the partner may have paid only once. Refund by the approved reversal process with two persons, never by `UPDATE balance`. Tell the customers before they call.

*Reasoning: No direct change of balances.*

**23. The same alert wakes the team every night at 03:00 and closes itself.**

Not normal, and not to be ignored. Look at what runs at 03:00, for example the backup. Then choose: move the job, limit its speed, or correct the limit. An alert without an action must go, because it teaches people to sleep through the real one.

*Reasoning: Alert quality is safety.*

# 5. Architecture and design

Use the same 45 minutes every time:

| Minutes | Do | Say |
|---|---|---|
| 0–7 | Questions | Users, payments per second at the peak, allowed downtime (RTO) and data loss (RPO), rules, team, budget |
| 7–12 | Numbers | Peak, storage per year, bandwidth |
| 12–25 | Simple picture | Entry, application, queue, database, partner. Follow **one payment** through it |
| 25–35 | Break it | Server dies, site dies, partner hangs, bad release, stolen password |
| 35–42 | Operate it | Monitoring, backup, release, cost |
| 42–45 | Limits | "The weakest point is ... I would change it when ..." |

**24. Design a wallet service for 2 million customers and 300 payments per second at the peak.**

Numbers: 300/s with a day peak factor of about 5 → average 60/s → about 5 million a day → at 1 KB with indexes × 3 about 15 GB a day, so partitions by month and an archive. Three application nodes without state, PostgreSQL primary with two standbys (any 1 synchronous), a queue for partners, cache only for reading, **never** for the balance decision. Hot wallets (a big merchant) are the limit, not the total number: collect their credits in several rows.

*Reasoning: 300/s is not "big data". A simple design with a good database wins, and you explain *when* it would not be enough.*

**25. Move a payment platform to the cloud without a night of downtime.**

1. Rules first: may the data leave the country?
2. Connection (VPN, later a dedicated line).
3. Read-only parts first.
4. Database by replication, tested switch and **way back** with reverse replication.
5. Move customers in groups.
6. Old site stays until one month end closed correctly.

*Reasoning: The way back is the design.*

**26. Your company has one data centre and no recovery. Budget is small.**

Order by loss avoided per money: 1. backup outside, encrypted, with an account that production cannot delete, and a restore test. 2. Database standby at a second place. 3. Infrastructure as code. 4. Only then a warm second site. I show measured RTO and RPO after each step.

*Reasoning: Steps with numbers beat a dream.*

**27. Monitoring for 400 servers in two sites.**

One Prometheus per site, because a cut line must not blind us; a central view above it. Metrics for services first, then servers. About 400 × 1,000 series / 15 s ≈ 27,000 samples per second: one server can do that. Alerts go to owners. Each site watches the other.

*Reasoning: A calculation in one line impresses more than a product name.*

**28. Give developers their own test environments.**

A template in Git, created by the pipeline for each branch, with invented data, a limit for size, and an end date. Same images as production, smaller. Never a copy of production data without masking.

*Reasoning: Self-service with guard rails.*

# 6. Security and compliance

**29. A password was pushed to a public Git repository five minutes ago.**

It is **known**, also when I delete the commit: machines read public repositories within seconds. 1. Change the password now. 2. Check the logs for its use. 3. Tell security. 4. Then clean the history. 5. Scanner before the commit and in the pipeline, secrets in a store.

*Reasoning: Order: rotate first, clean later.*

**30. What does "least privilege" look like on a normal day?**

Read-only account by default, time-limited rights with a ticket for more, own accounts for services, no shared root. Rights are reviewed each quarter and removed when a person changes the team.

*Reasoning: A daily picture, not a definition.*

**31. The scanner reports 1,200 findings. Where do you start?**

Not by the number. Reachable from the internet? Known to be used by attackers? Payment data behind it? Repair available? Usually about ten remain for this week, a patch cycle takes most others, and exceptions get an owner and an end date.

*Reasoning: Risk, not lists.*

**32. ISO 27001 auditor asks: "How do you know that only authorised changes reach production?"**

I show evidence: branch protection, approval by a second person, pipeline as the only account with rights, change ticket linked to the commit, and a drift check. Then one real example from last month.

*Reasoning: Control + evidence. Do not claim a certificate that you do not have.*

**33. May we copy the production database to the test system?**

Not as it is. Personal data and balances need masking or invented data, the approval of the data owner, and a delete date. Better: a generator for test data. My training database is made like that.

*Reasoning: Offer a way, not only a no.*

# 7. Cost

**34. The cloud bill doubled in one month. What do you do?**

Group by service, account and tag, compare day by day and find the **day** of the jump. Usual reasons: forgotten test systems, data transfer between zones, logs without a limit, snapshots, a bigger machine after an incident. Then budget alarms and an owner tag that is required.

*Reasoning: Same method as an incident.*

**35. Management wants 30 % less cost for infrastructure.**

1. Remove what nobody uses.
2. Right size: many machines run under 10 % CPU.
3. Night and weekend off for test.
4. Commitment for the stable part.
5. Only then change the architecture. I also say what must **not** be cut: backup, second site, monitoring, and what an hour of downtime costs.

*Reasoning: Savings with a risk limit.*

**36. Cloud or own servers for a constant load?**

A constant load for years is often cheaper on own hardware, if people, power, spare parts and a second site are counted honestly. Changing load, a quick start or managed services speak for the cloud. I calculate three years for both and show the assumptions.

*Reasoning: Total cost, not the monthly price.*

# 8. Leadership and stakeholders

**37. A developer wants to deploy on Friday at 17:00. "It is only one line."**

I ask about the reason and the way back. No customer damage today → Monday. Real damage → emergency change with a second person, test and someone who watches. The rule is the same for all, so it is not personal.

*Reasoning: Calm rule, open door.*

**38. Your best engineer is always the one who is called at night.**

That is a risk for them and for us. They write runbooks together with a second person, the second person solves the next incident while the expert only watches, and I measure how many incidents are solved without them.

*Reasoning: Bus factor, with care.*

**39. Explain to the finance director why you need money for a standby database.**

"Last year we were down 6 hours. Each hour cost about X in fees and calls. The standby costs Y a year and reduces it to about 15 minutes." No word about WAL or replication. X and Y come from finance, not from me.

*Reasoning: Their language, their numbers.*

**40. The supplier breaks the SLA (service level agreement) for the third time.**

Facts first: ticket numbers, times, effect. Then the agreed escalation in writing, a meeting with a plan and dates, and the contract department for penalties. In parallel: how do we become less dependent?

*Reasoning: Firm, documented, not loud.*

**41. Two teams blame each other during an incident.**

One timeline for both, on one screen. I ask: "What do we *see* at 14:05 at the border between your systems?" Then one capture or one reference through both logs. Guilt is not a topic during an incident.

*Reasoning: Evidence at the border.*

**42. How do you help a junior who is slow?**

I look at one task with them. Is it knowledge, unclear order, or fear? Then small tasks with a clear end, pair work, and feedback on the work and not on the person. After four weeks we look at progress together.

*Reasoning: Diagnosis also for people.*

# 9. Behavioural questions

"Tell me about a time when..." Use **STAR-L**: Situation (1 sentence), Task (1), Action (most of the time, say **I**, not we), Result (a number), **Learning** (what you do differently today).

Prepare six stories. Each one can answer several questions:

| Your story | Fits these questions |
|---|---|
| 1. A difficult fault that you found | Problem solving, pressure, persistence |
| 2. A mistake of yours | Honesty, learning, conflict |
| 3. Something you automated | Initiative, saving time, quality |
| 4. A disagreement with a colleague or supplier | Conflict, influence |
| 5. A new subject that you learned fast | Growth, motivation |
| 6. A time when you said no, or stopped a change | Risk, courage, responsibility |

**Worksheet for each story:** date and place · what was at stake · three things that **I** did · number before and after · what I learned · what I may **not** tell (customer names, internal systems).

**Example with a lab story (honest).** "In my home lab I wanted to prove my recovery plan. My task was to bring back a small payment platform after a total loss. I rebuilt it from Git, and all health checks were green after 20 seconds. Then I compared the ledger and saw an empty database. I had restored the platform, but not the data. I added the restore to the plan, and I now count payments and compare the ledger before I say 'finished'. It took 27 seconds in the lab, but 25 payments after the backup were missing, so I also learned why a standby database is needed."

**Questions to expect:** Tell me about yourself (90 seconds: today → proof → why this role). Why do you leave? What is your weakness? Tell me about a failure. How do you handle night work? How do you learn? Why should we choose you?

**Weakness, honest form:** a real gap + what you do + state today. "I have operated Kubernetes only in a lab with one node. I practise failures there each week, and I would want a second person for my first production upgrade."

**Money questions:** ask for the range first. Give a range from research, not from your last salary, and speak about the whole package.

# 10. Questions that you ask

- What happened in your last serious incident, and what changed after it?
- How does a change go from a laptop to production, and how long does it take?
- Who is on call, how often, and how many alerts come in a night?
- When was the last restore test?
- What should be better after my first 90 days?

A good company answers these openly. No answer to the fourth one is also an answer.

# 11. Your first 90 days (often asked)

| Days | Do | Result |
|---|---|---|
| 1–30 | Listen, read, take part in shifts, no big change | System map with owners; list of the ten most frequent tickets |
| 31–60 | Repair small painful things; do a restore test | Two runbooks, one automation, measured restore time |
| 61–90 | Propose with numbers | Plan: three risks, cost, order. Agreed with the manager |

# 12. English for the interview

| Not so good | Better |
|---|---|
| I am working here since 3 years. | I have been working here for three years. |
| I did a mistake. | I made a mistake. |
| The server was not responding me. | The server was not responding (to me). |
| We discussed about the problem. | We discussed the problem. |
| I am having good knowledge in Linux. | I have good knowledge of Linux. |
| The issue has been solved yesterday. | The issue was solved yesterday. |

When you need time: "Let me think about that for a moment." When you did not understand: "Do you mean the database server or the application?" Both are professional.

# 13. Practice plan and assessment

**Two weeks before:** day 1–5 one chapter a day aloud · day 6 design exercise with a clock · day 7 rest · day 8–10 your stories, recorded · day 11–12 mock interview with another person · day 13 company research · day 14 only sleep.

**Mock interview, 60 minutes:** 5 introduction, 15 technical (three cards), 15 incident, 15 design, 10 behaviour and your questions. Points 0–3 for: asked first, structure, technically correct, named trade-off, clear English. Ready from 11 of 15, twice, with two different listeners.

☐ I answered 20 cards aloud without reading

☐ I designed two systems in 45 minutes each

☐ My six stories are true, contain a number, and contain no secret of an employer

☐ I passed two mock interviews

# References

- Google SRE books (free): https://sre.google/books/
- The Twelve-Factor App: https://12factor.net/
- DORA research on delivery performance: https://dora.dev/
- PostgreSQL high availability: https://www.postgresql.org/docs/16/high-availability.html
