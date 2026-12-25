---
title: "Enterprise Mobile Financial Services Architecture and Case Studies"
subtitle: "Document 28. How everything connects, and what happens when one part fails"
---

# How to use this guide

Read Documents 05, 06, 18 and 20 first. Document 20 explains one payment. This document explains **the whole house**: every connection, the decisions behind it, and eight cases where something goes wrong.

> **Fictional platform, invented numbers.** This is a general example. It does **not** describe the systems of Huawei or of any other company. Boxes with a dashed line are optional. When you know your real environment, fill in chapter 9 with authorised documents.

**One sentence:** an architecture is the set of decisions that are expensive to change later.

**Analogy.** In a house you can paint a wall tomorrow. You cannot easily move the water pipes. Architecture is the pipes.

# 1. The platform

![Picture 1. The way of a payment](../assets/ref_architecture.svg)

| No. | Part | Job | Typical technology (examples, not a statement about any company) |
|---|---|---|---|
| 1 | Firewall, web application firewall (WAF), load balancer | First filter, spreads the load | Nginx, HAProxy, hardware |
| 2 | API gateway | Token check, limits, version, one log line per call | Kong, APISIX, Nginx |
| 3 | Login service | Who are you? PIN, device, session | OAuth 2.0 / OpenID Connect server |
| 4 | Payment service | Leads each payment through its states | Java, Python, Go |
| 5 | Wallet and ledger | The **only** part that changes balances | Same, with strict SQL transactions |
| 6 | Loan service | Offer, payout, repayment plan | Same |
| 7 | Partner connector | One adapter per bank, with timeouts | Own service per partner |
| 8 | Cache (optional) | Fast answers for reading | Redis |
| 9 | Message queue | Work that may wait, survives a restart | Kafka, RabbitMQ |
| 10, 11 | Database and standby | The truth | PostgreSQL, Oracle, MySQL, GaussDB |
| 12 | Backup, second site | Return after a disaster | Document 08 |

![Picture 2. The platform is operated, not only built](../assets/ref_operations.svg)

# 2. Every connection explained

For each line in the picture ask five questions: **who starts, which protocol, how is it protected, how long do we wait, what if there is no answer?**

| From → to | Protocol, port (example) | Protection | Wait at most | No answer? |
|---|---|---|---|---|
| App → 1 | HTTPS 443 | TLS, optional certificate pinning | 15 s | App asks for the state with the same key. **Never** a new payment |
| 1 → 2 | HTTPS | Internal certificate | 10 s | Next gateway instance |
| 2 → 3 | HTTPS | Service account | 2 s | Existing valid tokens continue, new logins fail |
| 2 → 4, 6 | HTTPS or gRPC | mTLS or network rule | 8 s | 503 with a clear code |
| 4 → 5 | Internal call or same process | Network rule | 3 s | Payment is **not** booked, safe to repeat |
| 5 → 10 | PostgreSQL 5432 | Own account, TLS, firewall | 5 s | 503, no guess about the balance |
| 4 → 9 | Queue protocol | Own account | 2 s | Row stays in the outbox table, sent later |
| 7 → partner | HTTPS or ISO 8583 / ISO 20022 | Mutual TLS, VPN, fixed addresses | 30 s | **PENDING**. Ask for the state, reconcile |
| 10 → 11 | Replication | TLS, own account | Monitored lag | Alarm, decide by plan |
| All → metrics, logs | 9090 and others, 514/6514 | Management network, one direction | Short | The business continues. An alert says that we are blind |
| Engineer → servers | SSH 22 through the jump server | Key, MFA, time-limited | | Emergency account, sealed, checked |

**Two rules** carry most of this table:

1. **Each caller waits less than the one before it.** App 15 s > gateway 10 s > service 8 s > database 5 s. Otherwise the customer has left while the work still continues.
2. **After a timeout toward money: ask, do not repeat blindly.** The key makes the question safe (Document 20).

The partner (30 s) is longer than the app (15 s). So the partner call must not block the customer: answer "accepted, we inform you" and finish through the queue.

# 3. Three management ways, never mixed

| Way | Reaches | Network | Used for |
|---|---|---|---|
| iBMC (or another management controller) | The hardware, also when it is off | Management network | Power, console, sensors |
| SSH / RDP | The operating system | By the jump server | Administration |
| Application login | One function of the software | Business network | Support, finance |

A person with a support login must never reach the iBMC. A person with iBMC access can switch off the platform, so this right is rarer than SSH.

# 4. Network zones

| Zone | Contains | May open connections to |
|---|---|---|
| Internet edge | WAF, load balancer | API zone, 443 only |
| API and application | Gateway, services | Data zone (named ports), partner zone |
| Partner | Connectors, VPN | Named partner addresses |
| Data | Database, queue, cache | Standby and backup only. **No** internet |
| Management | Monitoring, logs, jump, iBMC | All, but only monitoring and administration ports |
| Backup | Backup store | Nobody. It is written with a "may add, may not delete" account |

Write it as a table of allowed ways (template 06), test it, and also test what must be **refused**. In the Kubernetes lab we saw rules that looked correct and blocked nothing (Document 05).

# 5. Size it: a calculation that you can defend

Invented request: 2 million customers, 25 % active per day, 6 actions each, 30 % of them payments.

| Step | Calculation | Result |
|---|---|---|
| Actions per day | 2,000,000 × 0.25 × 6 | 3,000,000 |
| Average per second | 3,000,000 / 86,400 | about 35 |
| Busy hour, factor 5 | 35 × 5 | about 175 per second |
| Salary day, factor 2 more | 175 × 2 | about 350 per second |
| Payments among them | 350 × 0.3 | about 105 per second |
| Application instances | One handles 100 per second in **your** load test | 4, plus 1 for a failure = 5 |
| Database growth | 900,000 payments × about 3 KB (payment, two ledger lines, indexes) | about 2.7 GB a day, 1 TB a year |

Then test it, do not believe it. In the library lab one small instance did several hundred reads per second, but one **hot wallet** (all payments to one merchant) allows only one booking at a time. If one booking holds the lock for 4 ms, the limit for this merchant is 1 / 0.004 = 250 per second, on any hardware. Solution: collect the credits of big merchants in several rows, or book them in groups.

# 6. What if this part dies?

| Part dies | Customer sees | Protection | Remaining risk |
|---|---|---|---|
| One application instance | Nothing | Health check, second instance | Payments in work at this moment: state check |
| Gateway | Everything stops | Two or more, floating address | Wrong configuration is copied to all |
| Login service | No new logins | Two instances, tokens stay valid | Long token life against stolen tokens |
| Cache | Slower | Service reads from the database | **Load jump** on the database: test it |
| Queue | Bank transfers wait | Three nodes, outbox table | Long queue after the repair |
| Database primary | Payments stop for minutes | Standby, tested failover | Asynchronous: last seconds are missing |
| One partner | Only its transfers fail | Timeout, circuit breaker | PENDING payments must be cleared |
| Monitoring | Nothing, but we are blind | Dead man's switch from outside | Second fault at the same time |
| Whole site | Everything stops | Second site, plan, exercise | Time of the human decision |
| **Wrong data or deletion** | Wrong balances | Backup with point-in-time recovery | Replication copies the mistake at once |

The last line is why a standby is **not** a backup.

# 7. Six decisions, with the price

| Decision | For | Against | Our choice, and when we would change it |
|---|---|---|---|
| One application or many services | Many: teams work alone | Many: network faults, harder tests | Start with few parts. Split when teams block each other |
| SQL or NoSQL for the ledger | SQL: transactions, constraints | NoSQL: easier to spread | SQL. No exception for money |
| Kubernetes or virtual machines | Kubernetes: self-healing, same method everywhere | Needs people who know it | VMs with Ansible below about ten services |
| Synchronous or asynchronous standby | Synchronous: no loss | Slower, depends on the standby | Synchronous in the same city, asynchronous to the far site |
| Own data centre or cloud | Own: control, constant cost | Cloud: speed, managed services | Hybrid. The law about data location decides first |
| Build or buy the wallet core | Buy: proven, supported | Buy: dependent on the supplier | Mostly buy. Then the interfaces, operation and data checks are **your** work |

Write each one as a decision record: context, options, decision, consequences, date. Half a page.

# 8. Eight case studies

All cases are invented. Cover the *solution*, take a paper, and work 10 minutes on each one.

## Case 1. The partner that answered after 40 seconds

**Situation.** A partner bank becomes slow: 40 seconds instead of 1. After six minutes **all** functions of the platform are down, also those without a bank. CPU is low everywhere.

**Your task.** Why does a slow partner stop the balance screen? What do you do now, and what later?

**Solution.** Each waiting call holds a worker and a database connection. When all are used, nothing else gets one. **Now:** switch off this partner in the connector (approved switch), and the rest recovers. **Later:** timeout, own worker pool per partner (bulkhead), circuit breaker, call through the queue and never inside a database transaction. **Proof:** the test of Document 20 with a slow partner under load.

**Lesson:** *Slow is more dangerous than dead.*

## Case 2. Balanced ledger, angry merchant

**Situation.** The sum of the ledger is 0.00. A merchant says that 214 payments of yesterday are missing in the settlement.

**Your task.** Which checks do you do, in which order?

**Solution.** A balanced ledger proves that debit equals credit, not that the *right* account got it. 1. Same day in both time zones? 2. Payments per status for this merchant. 3. Settlement query: does it filter on the start time or the completion time? Here payments from 23:50 completed after midnight, so each side counted them on another day. **Repair:** one written rule (completion time, business time zone), the next settlement contains them. No manual change of the ledger.

**Lesson:** *Agree on the day before you compare amounts.*

## Case 3. The standby that was not one

**Situation.** The primary fails. The team starts the standby. It is 9 hours old.

**Your task.** How is that possible, and how would you have seen it?

**Solution.** Replication stopped 9 hours ago (full disk on the standby). The monitoring checked only *is the process running?*. **Choice now:** old data at once, or repair the primary first? If the disk of the primary is readable, copy its WAL and replay it. The business decides with both times on the table. **Later:** alert on lag in seconds **and** bytes, and a monthly planned switch.

**Lesson:** *Measure the function, not the process.*

## Case 4. The certificate on Sunday

**Situation.** On Sunday at 00:00 UTC the app stops working for everybody. The servers are green.

**Your task.** Which command proves the cause in one minute? How does it never happen again?

**Solution.** `openssl s_client -connect host:443 -servername host | openssl x509 -noout -dates`. The certificate has expired. The internal checks used HTTP, so they were green. **Repair:** renew, load, test from outside. **Later:** automatic renewal, alert 30 and 7 days before, a check from outside with the real name. Do not forget certificates of partners and those inside the app (pinning): there you need an app update weeks before.

**Lesson:** *A certificate is a scheduled outage with a known date.*

## Case 5. Fast release, slow table

**Situation.** A release adds a column with an index to the table `transactions` (400 million rows). During the migration all payments stop for 17 minutes.

**Your task.** What happened inside the database? Write the better plan.

**Solution.** `CREATE INDEX` without `CONCURRENTLY` blocks all writes. Even a very fast `ALTER TABLE` waits for the oldest open transaction, and everybody behind it waits too. **Better:** `lock_timeout` of a few seconds, column without a rewrite, index `CONCURRENTLY`, data filled in small groups, measured before on a copy of realistic size. First expand, then use, then remove.

**Lesson:** *The migration is the release.*

## Case 6. The helpful script

**Situation.** A script deletes old files with `rm -rf $DIR/*`. In one environment `DIR` was empty.

**Your task.** Name five independent barriers that would have stopped it.

**Solution.** 1. `set -u` stops on an undefined variable. 2. `${DIR:?}` and a check of the path. 3. A service account without rights outside its folder. 4. Show first, delete with a second switch. 5. Test on an empty machine in the pipeline. 6. Backup, tested. No barrier is perfect. Five weak ones together are strong.

**Lesson:** *Ask why the system allowed it, not who did it.*

## Case 7. A quiet thief

**Situation.** Finance finds 63 small reversals in three weeks. All were made by one support account, between 02:00 and 03:00. The employee was on holiday.

**Your task.** First hour? What do you not do?

**Solution.** It is a security incident (Runbook 13). Inform security and management, few people know. **Lock** the account and its sessions, do not delete it. Save the audit log and the login data to another place. Do not confront the person, because the account may be stolen. **Later:** second person for reversals, MFA, alert on work at unusual hours, limits per day.

**Lesson:** *An account is not a person.*

## Case 8. Moving to a second site

**Situation.** The board wants *no data loss and no downtime* with a site 600 km away, for a small budget.

**Your task.** What do you answer?

**Solution.** Physics first: 600 km of fibre are about 6 ms for the way there and back, in practice often 10 ms and more. Synchronous means that every booking waits for it. Possible for normal wallets, a limit for hot wallets (100 bookings per second at 10 ms). *No downtime* also needs an automatic decision with a third place as a witness. **Offer three packages** with price, RTO and RPO: tested backup outside (hours / one day or less), warm standby (30 minutes / seconds), synchronous with witness (minutes / near zero).

**Lesson:** *Turn a wish into prices.*

# 9. Your real environment

Fill this in only from authorised documents, and keep it **outside** this public repository.

| Question | Answer | Source, date |
|---|---|---|
| Which part of picture 1 exists, with which product and version? | | |
| Who owns each part (team, supplier)? | | |
| Which timeouts are set on each connection? | | |
| Where is the log of each part? | | |
| What are the official RTO and RPO, and when were they tested? | | |
| Which single point of failure is known and accepted? By whom? | | |

# 10. Revise and prove it

**Memory sentence:** *Edge filters, services decide, the ledger records, the queue waits, the backup forgives.*

**Interview questions**

**"Draw a mobile money platform and follow one payment."** Reasoning: start with customer and ledger, add only parts that have a reason. Say the idempotency key, one database transaction, PENDING after a timeout, and reconciliation. Finish with the weakest point of your own drawing.

**"What is the first thing you would improve in this design?"** Reasoning: there is no perfect answer. Good: "The human decision during a site failure. It took longer than the technique in the exercise. So: clear authority, one page, two exercises a year."

**"Why not Kafka for everything?"** Reasoning: a balance decision needs one truth now. A queue is for work that may finish later.

**Practice**

1. The gateway waits 10 s and the service 30 s. What happens under load?
2. Name three ways in which a payment can be lost between payment service and partner, and what finds each one.
3. The cache is empty after a restart at the busiest hour. What do you expect, and how do you prepare?
4. Calculate the size again for 5 million customers with 40 % active per day.

**Answers.** 1. The gateway gives up and the customer tries again, while the first work still uses a database connection. The connections run out. Set the inner timeout shorter. 2. Service dies before sending → outbox row still open. Partner booked but the answer was lost → status question. Partner never got it → reconciliation: we have it, they do not. 3. All reads go to the database. Limit the parallel reads, fill the cache slowly, test it in the lab. 4. 5,000,000 × 0.4 × 6 = 12 million a day → 139 per second average → about 1,400 on the salary day → 420 payments per second. Here partitions and the hot wallet question are no longer optional.

**Assessment**

☐ I draw picture 1 from memory in 5 minutes and explain each line

☐ I know the timeout chain and can say why its order matters

☐ I solved six of eight cases before I read the solution

☐ I wrote two decision records for my own lab platform

☐ I defended a design for 45 minutes against another person

# References

- PostgreSQL 16, high availability: https://www.postgresql.org/docs/16/high-availability.html
- Google SRE book, handling overload and cascading failures: https://sre.google/sre-book/table-of-contents/
- ISO 20022 (financial messages): https://www.iso20022.org/
- PCI Security Standards (only when cards are used): https://www.pcisecuritystandards.org/
- Transactional outbox pattern: https://microservices.io/patterns/data/transactional-outbox.html
