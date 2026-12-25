---
title: "Integrated Huawei Mobile Money and DevOps Operations Handbook"
subtitle: "Document 26. Two professions, one working day"
---

# How to use this handbook

You learned Linux, SQL, networks, payments and DevOps in separate documents. At work they arrive **together**: a customer says "my money is gone", and the cause is a firewall rule. This handbook connects them. It does not repeat the details, it shows the way through them.

**Analogy.** A doctor learned heart, lung and blood in separate lectures. The patient has only one pain.

> **About Huawei.** You work in a Huawei environment. This handbook names Huawei products only when they are publicly documented, and it does **not** describe internal systems, because they are not known here. Everything marked **[CONFIRM]** needs an authorised source from your company. The lab platform is invented.

# 1. Which knowledge helps at which moment?

| You hear or see | First thought as mobile money engineer | First tool as DevOps engineer | Documents |
|---|---|---|---|
| "My transfer is pending" | State of the payment, partner, money in suspense? | Trace by reference, partner timeout in the log | 20, 23 |
| Success rate falls from 97 to 80 % | One product, one partner or all? | Dashboard by type, last change | 06, 25 |
| "The app does not open" | All users or one version? | Certificate, DNS, gateway from **outside** | 21, 43 |
| Settlement does not match | Cut-off, time zone, late payments | SQL check, job log of last night | 24, 17 |
| Database slow at 12:00 | Salary day? Campaign? | Waiting sessions, plan, connections | 18, 22 |
| Disk of the log server 90 % | Is the audit log in danger? | Rotation, growth, who writes so much? | 48, 16 |
| Amber light on a server | Which service runs on it, is there a second one? | iBMC event log, RAID state | 49, 32 |
| "Please open port 5432 for me" | Who needs customer data, and why? | Firewall request with an end date | 07, 45 |

**Rule:** begin with the *payment*, continue with the *system*, end with the *payment*. A server that is green again is not the end. All customers with correct money is the end.

# 2. Lab X1: one payment, nine views

This lab shows the same payment in each layer. You need a lab machine with the roles of Document 50.

```bash
sudo bash 12_Practical_Projects/labs/servers/trace_payment.sh
```

**Tested output** (Ubuntu 24.04 VM, shortened):

```text
== 1 customer: DNS name, TLS, time per step
{"ref": "TX26122579401E5C82", "kind": "P2P", "src": 100, "dst": 101, "amount": "25.00", "status": "SUCCESS" ...
   status 201, tcp 0.010998 s, tls 0.244674 s, complete 0.473624 s
== 2 edge: gateway log (who, status, time)
{"time":"2026-12-25T11:22:21+00:00","client":"partner-a","status":201,"seconds":0.227,"path":"/v1/transactions"}
== 3 application: the same request number
{"ts": "2026-12-25T11:22:20+0000", "rid": "trace-789016446", "path": "/v1/transactions", "status": 201, "ms": 181}
== 4 database: status
TX26122579401E5C82|SUCCESS|25.00|11:22:20.836|11:22:20.836
== 5 ledger: debit and credit
100|D|25.00
101|C|25.00
== 6 monitoring: counter before and after
0 -> 1
== 7 central log: findable without login on the application server
/var/log/central/srv-01/wallet-8085.log
== 8 operating system: who holds the connection to the database
127.0.0.1:5432 users:(("python3",pid=7257,fd=3))
== 9 the same key again: no second payment
rows with this key: 1
```

Compare the times: 0.47 s for the customer, 0.23 s in the gateway, 0.18 s in the program. So half of the time was the TLS connection, not the payment. (The VM is emulated and slow. The *relation* is the lesson.)

| View | Question that it answers | Who usually sees it |
|---|---|---|
| 1 | Was the customer slow, or was it us? | Mobile team |
| 2 | Did the call reach us? Which partner or client? | Network, platform |
| 3 | What did the program decide? | Developer, platform |
| 4, 5 | What is the truth about the money? | DBA, finance |
| 6 | Is it one case or many? | Operations |
| 7 | Can I still see it when the server is gone? | Operations, security |
| 8 | Which process uses the database? | Platform, DBA |
| 9 | What happens when the customer presses twice? | Everybody should know it |

**The request number is the thread.** Without it you guess by time, and at 300 payments per second guessing is not possible. If your real platform has no common number, propose it. It is the cheapest large improvement.

# 3. One incident, all professions

An invented Wednesday. Compare each step with your own answer first.

| Time | Fact | Payment view | System view | Decision |
|---|---|---|---|---|
| 14:02 | Alert: transfers to bank B 61 % | Only bank B. Others normal | Gateway and servers normal | Incident, priority 2 |
| 14:06 | 90 PENDING, the oldest 4 minutes | Do not repeat, do not refund | Timeouts to one address | Ask partner B |
| 14:10 | First message | "Transfers to bank B are delayed. Money is safe. Please do not repeat." | | Support and management informed |
| 14:15 | Partner: "We see nothing" | | `nc` works, `openssl` shows a **new certificate chain** at the partner | Border found |
| 14:22 | Cause | | Our list of trusted CAs is too old for the new chain | Technical repair is known |
| 14:25 | Repair needs a change | | Emergency change, second person, way back = old file | Approved by the manager on duty |
| 14:36 | Test with one transfer | 1 SUCCESS, compared with the partner | Error rate falls | Open the partner again |
| 15:10 | 214 PENDING | 187 executed at the partner, 27 not | State question by job, not by hand | Each one closed with proof |
| 16:00 | Close | Finance confirms the sums | Evidence saved | RCA on Friday |

**What a pure system view would have missed:** at 14:36 "it works again". 214 customers were still waiting.

**What a pure payment view would have missed:** the CA list. It would have returned with the next partner.

**Prevention:** daily check of the partner connection from the application server with the *real* trust list; agreement that partners announce new certificates 30 days before; update of the CA list as part of the monthly patches.

# 4. One change, all professions

Request: "Merchants want to see their daily total in the app."

| Step | Who | Mobile money question | DevOps question |
|---|---|---|---|
| 1. Understand | Business, you | Which day? Business time zone. With fees and reversals? | How many calls a day? |
| 2. Design | Developer, DBA, you | Must it equal the settlement? | Query on the standby or a prepared table? Index? |
| 3. Build | Developer | Test with reversal and midnight case | Unit test, invented data |
| 4. Pipeline | All | | Scan, image, test system |
| 5. Database change | DBA | No lock on the payment table | `CONCURRENTLY`, measured on a copy |
| 6. Release | You | Not on the 25th to the 3rd | Canary 5 %, stop rule |
| 7. Check | You, business | Compare 20 merchants with SQL | Error rate, slow queries |
| 8. Operate | You | Question of a merchant: which document helps support? | Dashboard, alert, runbook |

# 5. Who may do what?

This table is a **proposal**. Your company decides. **[CONFIRM]**

| Action | Maintenance technician | Needs approval of |
|---|---|---|
| Read dashboards, logs, state of a payment | Yes | |
| Read-only SQL with a named account | Yes, on the standby if possible | Data owner once |
| Restart one stateless service with a runbook | Yes, when the runbook allows it | Incident lead during an incident |
| Block a partner connection | No | Incident lead **and** business |
| End a database session, create an index | No | DBA |
| Change status or balance of a payment | **Never directly** | Approved correction process, two persons |
| Change firewall, routing, DNS | No | Network or security, change |
| Firmware, RAID, power of a server | No | Hardware team or supplier, change |
| Failover to the second site | Prepares it | Management on duty |
| Give access, change passwords of services | No | Security, system owner |
| Tell customers or authorities | No | Communication, compliance |

**English for a clear limit:** "I can prepare this and check it, but the DBA must approve it. I am calling them now."

# 6. Your day with both professions

The details, commands and healthy values are in Document 10 (13 activities) and Document 29 (forms).

| Time | Payment part | System part | Connection |
|---|---|---|---|
| 08:00 | Success rate of the night, PENDING older than 1 hour | Alerts, backups, disks, hardware | A failed backup before a risky change stops the change |
| 09:00 | Partner files arrived? Exceptions of yesterday | Jobs of the night, runtimes | A slow job makes a late file |
| 11:00 | Peak begins | Connections, waiting sessions, latency | Peak shows weak capacity first |
| 14:00 | Investigate open cases | Tickets, prepared changes | Ten similar cases = one problem ticket |
| 16:30 | Settlement ready? | Evening jobs, free space, on-call person | |
| 17:00 | Daily report: one sentence of state | Handover: open points | The same page for both |

# 7. Automate at the border

The best automation lies where the two professions meet:

| Idea | Saves | Danger and limit |
|---|---|---|
| Trace script: reference in, all views out | 10 minutes for each case | Only read. Mask the phone number |
| PENDING older than the limit → question to the partner | Hours of handwork | Asks only. Booking follows the normal rules |
| Partner check each minute with a real certificate test | Early warning | Do not create real payments without agreement |
| Daily report from database and monitoring | 20 minutes a day | A person writes the first sentence |
| Business check after each release | Wrong totals | Needs a definition of "correct" |
| Automatic reversal | Little | **Do not start here.** Money and unclear state need rules and two persons |

# 8. Public Huawei technology on your map

Only as orientation. Whether your company uses it: **[CONFIRM]**.

| Area | Publicly documented product | General idea in this library |
|---|---|---|
| Servers | FusionServer (x86-64), TaiShan (ARM64, Kunpeng) | 31, 33, 49 |
| Server management | iBMC, Redfish interface, SmartKit | 32 |
| Operating system | EulerOS, openEuler | 35 |
| Network | CloudEngine switches, USG firewalls, VRP commands, eNSP | 40–42 |
| Storage | OceanStor | 44 |
| Virtualisation | FusionCompute | 38 |
| Database | GaussDB, openGauss | 18 for the ideas. Check each command: it is **not** simply PostgreSQL |
| Cloud | Huawei Cloud (ECS, VPC, OBS, CCE) | 04, 05 |

Model, version and compatibility always come from the official support page for exactly your product.

# 9. Senior view

1. **Measure in payments, not in servers.** "99.9 % uptime" says little. "4,100 payments failed, 3,980 later succeeded" says something.
2. **Find the border.** Most long incidents live between two teams. Bring evidence from both sides of the line.
3. **Reduce unknowns.** Each question in chapter 5 or 8 that you confirm makes the next night shorter.
4. **Write for the person at 03:00.** That is often you.

# 9A. Inside: where is the truth when something breaks?

![The same crash at different moments](../assets/in_crash.svg)

A server can stop at **any** line of the program. The moment decides what is true. This table is the bridge between both professions: the system person sees "restart at 14:02", the payment person must know what that means for the money.

| The break is | What is true | What saves you |
|---|---|---|
| Before the first `COMMIT` | Nothing happened. The database takes all back | Transaction (all or nothing) |
| After `COMMIT`, before the answer | **Paid**, the customer thinks "failed" and tries again | Idempotency key: the second call returns the first result |
| After the call to the partner, before its answer | **Unknown.** Neither success nor failure | Status PENDING, status query, never a blind repetition |
| Partner has answered, our end is not saved | The partner has the money moved, we still say PENDING | Callback again, job that asks, daily reconciliation |
| The callback comes twice | One payment | Unique reference: the second one is ignored |

**So after each restart of a payment server** you do not only look at green lights. You count: PENDING rows of the minutes around the restart, and compare them with the partner.

```sql
-- read-only: the minutes around a restart
select status, count(*), sum(amount) from transactions
where created_at between timestamptz '2026-12-25 14:00+00' and timestamptz '2026-12-25 14:05+00' group by status;
```

**Why not one transaction over both companies?** Because then our database would hold locks until the partner answers. If the partner is slow, all our customers wait. So the world uses *local transaction + reliable message + reconciliation*.

> **Memory sentence.** *Green servers do not prove correct money. Count after each restart.*

**Expert questions**

1. *Can we have "exactly once"?* Not over a network. We have "at least once" plus "the second time does nothing". The effect is the same.
2. *May I restart the worker while 300 payments are PENDING?* Yes, if it can stop cleanly (it finishes the current one), the queue is on disk, and it uses the same reference again. Test this in the lab, do not believe it.
3. *Which one number shows both worlds?* The age of the oldest PENDING payment. It rises for a broken partner, a full queue, a dead worker and a lock.

# 10. Revise and prove it

**Memory sentence:** *Payment – system – payment.*

**Interview questions**

**"Why does a mobile money engineer need DevOps?"** Reasoning: give one case. "A new CA file fixed the technique at 14:36, but 214 payments were open. I needed both to close it."

**"How do you investigate a payment without access to production servers?"** Reasoning: by the central log, read-only database account, dashboards and the request number. It is even better: no risk, and everything is recorded.

**"Support asks you to change one payment to SUCCESS, because the customer is angry."** Reasoning: the status follows the money, not the anger. I prove the state at the partner, then use the approved correction. I give support a sentence for the customer.

**Practice**

1. Run the lab and explain each view to a person who is not technical.
2. Stop the service `wallet@8085` and send the payment again. Which views are missing, and what does the customer see?
3. Take an old ticket of your lab and fill in both columns of chapter 3.
4. Write the message of 14:10 in three versions: for customers, for support, for the director.

**Answers.** 2. The gateway answers 503 `NOT_AVAILABLE`. View 2 exists, views 3 to 5 do not: the payment was never booked, so repeating it is safe. 4. Customers: effect, safety, what to do. Support: also how to recognise a case. Director: numbers, risk, next message at 14:40.

**Assessment**

☐ I found a payment in all layers in less than five minutes

☐ I led one incident with both views and closed every open payment

☐ I know for each action in chapter 5 who decides in **my** company

☐ I confirmed at least five **[CONFIRM]** points with an authorised source, outside this repository

# References

- Huawei Enterprise support and documentation: https://support.huawei.com/enterprise/
- openEuler documentation: https://docs.openeuler.org/
- GSMA Mobile Money programme: https://www.gsma.com/mobilemoney
- Documents 10, 11, 20, 23, 24, 28 and 29 of this library
