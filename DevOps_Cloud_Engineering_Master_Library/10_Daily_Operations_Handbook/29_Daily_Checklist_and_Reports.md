---
title: "Daily Operations: Checklists and Report Templates"
subtitle: "Document 29, and the core of Document 10"
---

# How to use this

Everything in the checks is **read-only**. Limits marked *(agree)* are only starting values: your team must agree them. Replace the example names with your own. All SQL uses the training schema, because your real table names are different.

**The golden rule: compare with normal.** A value without a baseline has no meaning. Write down yesterday's value beside today's.

# Use the daily app

The folder `10_Daily_Operations_Handbook/daily_app` contains a small app, **Daily engineer**. Open `index.html` in a browser. It turns this handbook and the study plan into one daily routine:

| Part | What you do | What it does for you |
|---|---|---|
| Today | Choose 3 hours, 90, 40 or 10 minutes. Start the timer | Gives the topic, the lab and the question that proves it |
| Cards | Say the answer, then turn the card | Forgotten cards return the same day, known cards later |
| Incident | Collect evidence, name the cause, choose the safe step | Scores you, and warns you about harmful actions |
| Shift | Record the nine morning checks as numbers | Shows the last value beside today's, and writes the report |
| Proof | Set a skill level and add the evidence | Does not count level 2 or higher without evidence |

**The loop is the important part.** What you could not explain today is the first question tomorrow. An incident below 80 points becomes a card.

**A good working day:** *before work*, 10 cards. *First 30 minutes*, the Shift page. *During the day*, one line for each problem. *Before you leave*, the report. *In the evening*, the study steps. On a bad day, use the 10-minute mode.

**Privacy:** write only numbers and general words. No customer data, server names, addresses, passwords or company procedures. When the app is opened as a file, the record stays in that browser. Use *Proof, Copy backup* every week.

> **Faster:** `ops.py morning`, `note` and `report` (Document 51) fill most of this list. Use the paper list where you may not run your own tool.

# 1. Morning opening checks (about 30 minutes)

| # | Check | Why | Command or tool | Healthy | Abnormal → next step | Escalate to |
|---|---|---|---|---|---|---|
| 1 | Handover notes and night alerts | Somebody may already know | Ticket tool, alert history | Nothing open without an owner | Take or assign ownership | Shift lead |
| 2 | Hardware health | A failed disk or PSU gives no symptoms until the *second* fails | iBMC overview or monitoring | All OK | Note the part and slot, open a supplier ticket | Hardware supplier |
| 3 | Servers and services | Basic availability | `server_healthcheck.sh -s "nginx wallet-api"` | `RESULT: OK` | Document 16, chapter 13 | System owner |
| 4 | Disk space | Most preventable outage | `df -hT; df -i` | Below 80% *(agree)* | 80%: plan. 90%: act today | System owner |
| 5 | Backup result | You need it on the worst day | Backup tool, `ls -lh`, checksum | Finished, **size close to yesterday** | A backup of 20 KB is a failure, even if it says "success" | DBA |
| 6 | Database | The heart of the platform | `labs/dba/healthcheck.sql` | Document 18, chapter 8 | The same chapter | DBA |
| 7 | Certificates | An expired certificate stops every app at once | see 1.1 | More than 30 days *(agree)* | Start the renewal today | Security |
| 8 | Business check | "Server is up" is not "customers can pay" | see 1.2 | Near the usual rate | Runbook, incident | Incident manager |
| 9 | Partner files and settlement | Money of merchants | see 1.3 | Received, matched | Reconciliation team | Finance, partner |

## 1.1 Certificate expiry

```bash
echo | openssl s_client -connect api.example.com:443 -servername api.example.com 2>/dev/null \
  | openssl x509 -noout -enddate -checkend $((30*86400)) && echo "OK: more than 30 days" || echo "ACT: 30 days or less, or no connection"
```

## 1.2 Transaction health, one full hour

```sql
SELECT txn_type, count(*) AS total,
       round(100.0 * count(*) FILTER (WHERE status = 'SUCCESS') / count(*), 1) AS success_pct,
       count(*) FILTER (WHERE status = 'PENDING') AS pending
FROM   mm.transactions
WHERE  created_at >= mm.training_now() - interval '2 hours'     -- real system: use now()
  AND  created_at <  mm.training_now() - interval '1 hour'
GROUP  BY txn_type ORDER BY total DESC;
```

**Tested output on the training data:**

```
     txn_type     | total | success_pct | pending 
------------------+-------+-------------+---------
 MERCHANT_PAYMENT |    10 |        90.0 |       0
 DEPOSIT          |     9 |       100.0 |       0
 P2P              |     9 |        88.9 |       0
 BILL_PAYMENT     |     7 |        85.7 |       0
 WITHDRAWAL       |     5 |        80.0 |       0
```

**Read it like this.** Small groups move a lot: one failure in ten is 10%. So look at the *number* too. **Zero transactions is also an alarm.** If nobody can reach the platform, the failure rate is perfect and the business is dead. Always monitor "too few" as well as "too many errors".

## 1.3 Money checks

Run queries Q10 (stuck) and Q11 (reconciliation) and the integrity checks C1–C4 from Document 17. **C1, C2 or C3 with any row is an incident**, not a note for later.

# 2. During the day

**Every request follows the same path:** record → understand → investigate read-only → act within your authority → verify → document.

## What may I do?

| Action | You | Needs approval from |
|---|---|---|
| Read logs, dashboards, run read-only SQL | Yes | n/a |
| Restart a non-critical service with a runbook | Yes, and record it | Team rule |
| Restart a payment service | No | Incident manager or change |
| Change firewall, routes, VLAN | No | Network team + change |
| `UPDATE`/`DELETE` on production data | **Never alone** | DBA + business owner + two people |
| Reverse or repeat a payment | No | Finance operations, through the application |
| Change a wallet balance | **Never directly** | Approved adjustment transaction |
| Power action in the iBMC | No | System owner + change, or a major incident |

*(This table is a proposal. Replace it with your company's authority matrix.)*

## One failed transaction: the 10-minute trace

You receive: *"Customer paid a merchant, money left, merchant did not receive it."* Ask for the transaction reference, time and amount. **Never ask for the PIN.**

1. **Database, status.**

```sql
SELECT external_ref, txn_type, status, failure_code, amount, fee, created_at, completed_at
FROM   mm.transactions WHERE external_ref = 'MM2606250038366';
```

2. **Database, money.** Which entries exist in the ledger?

```sql
SELECT e.wallet_id, w.owner_type, e.direction, e.amount, e.created_at
FROM   mm.ledger_entries e JOIN mm.wallets w USING (wallet_id) JOIN mm.transactions t USING (txn_id)
WHERE  t.external_ref = 'MM2606250038366' ORDER BY e.entry_id;
```

**Tested output of both queries:**

```
  external_ref   |     txn_type     | status  | failure_code | amount | fee  |       created_at       |      completed_at      
-----------------+------------------+---------+--------------+--------+------+------------------------+------------------------
 MM2606250038366 | MERCHANT_PAYMENT | SUCCESS |              | 219.00 | 0.00 | 2026-06-25 18:49:16+03 | 2026-06-25 18:49:17+03

 wallet_id | owner_type | direction | amount |       created_at       
-----------+------------+-----------+--------+------------------------
      1042 | CUSTOMER   | D         | 219.00 | 2026-06-25 18:49:17+03
      2039 | MERCHANT   | C         | 219.00 | 2026-06-25 18:49:17+03
```

3. **Logs.** Search the reference on the servers: `grep -F 'MM2606250038366' /var/log/wallet-api/*.log`
4. **Decide.**

| Status | Ledger | Meaning | Next |
|---|---|---|---|
| SUCCESS | Debit + credit | Money arrived. Is the merchant looking at another account? Is it waiting for *settlement*? | Explain, with the reference |
| PENDING | No entries | Not finished | Ask the partner for the final status. **Do not repeat the payment** |
| FAILED | No entries | No money moved on our side | Check the partner file: did they take it? |
| SUCCESS twice | Two sets | Possible double charge | Refund process |
| Any | Debit without credit | **Serious integrity fault** | Incident, DBA, Finance, immediately |

In this example there is a surprise: query Q09 shows a second, equal payment (`MM2606250038367`) 29 seconds later. **Always look at the neighbours of a transaction.**

# 3. End of day

- [ ] Every open incident has an owner and a next step with a time
- [ ] Today's changes are documented and verified
- [ ] The backup schedule for tonight is active
- [ ] Critical services and alerts are normal
- [ ] The daily report is sent
- [ ] The handover is written, and the next person has confirmed it

# 4. Templates

## 4.1 Daily operational report (example with training data)

> **Daily operations report, 30 June 2026** | Prepared by: *(name)* | Period: 08:00–18:00
>
> **Overall: AMBER.** Customers can pay normally. 18 bank transfers are still not finished.
>
> | Item | Today | Normal | Status |
> |---|---|---|---|
> | Payments (merchant + bill) | 132, ETB 72,618 | about 170 on a full day | Green (day not complete) |
> | Stuck transfers (> 30 min) | 18, ETB 17,726 | 0 | **Amber** |
> | Reconciliation exceptions, 7 days | 35 items | 0 | **Amber** |
> | Backup and restore test | Passed | Passed | Green |
>
> **Customer impact:** the final result of 18 transfers is unknown to the customers.  
> **Actions:** Partner asked for the status of 18 references (ticket *(no.)*). Owner: *(name)*. Next update: 1 July, 10:00.  
> **Decision needed:** none.

## 4.2 Incident report

> **Title:** Bank transfers failed because of a partner timeout  
> **Severity / start / end / duration:** S2 / 24 June 14:00 / 15:00 / 60 min  
> **Impact:** 159 of 205 transactions failed in that hour (77.6%). *Number and value come from query C6.*  
> **Timeline:** *(time – fact – who)*. Facts only, no opinions.  
> **Cause (known / suspected):**  
> **How service was restored:**  
> **How we verified it:**  
> **Follow-up actions:** *(action – owner – date)*

## 4.3 Root Cause Analysis (RCA)

> **Problem in one sentence:**  
> **Why 1:** Transfers failed. → The partner did not answer within 30 s.  
> **Why 2:** *(ask the partner, with evidence)*  
> **Why 3:** Why did we notice it late? → There was no alert on the failure rate.  
> **Why 4:** Why no alert? → Only servers were monitored, not transactions.  
> **Root cause / contributing factors:**  
> **Corrective action** (repair this case) **/ preventive action** (stop it from returning) **/ detective action** (see it sooner):  
> **How and when do we check that the action works?**

A person is never the root cause. "Abebe forgot" leads to the question: *why did the process allow one forgotten step to stop payments?*

## 4.4 Change request

> **What and why:** | **Systems:** | **Risk (low/medium/high) and impact:**  
> **Window:** | **Tested where, with which result:**  
> **Steps:** *(numbered, with exact commands)*  
> **How do we know it worked?**  
> **Rollback steps, and the time limit for the decision to roll back:**  
> **People informed:** | **Approved by:**

## 4.5 Shift handover

> **Open incidents:** | **Watch this:** | **Changes tonight:** | **Waiting for (who, since when):** | **Confirmed by:**

## 4.6 Message during an incident

> **[S2] Bank transfers are failing, 14:12.** Since 14:00 most transfers to Demo Bank have failed. Wallet and merchant payments work. We have contacted the bank. Please tell customers not to repeat transfers. **Next update: 14:45.**

Say *what works*, *what does not*, *what people should do*, and *when you will write again*. Keep that time, even if there is no news.

# 5. Exercises

1. Write the daily report for 24 June from the training data.
2. Trace `MM2606250038367` and write the answer to the customer in three sentences, without technical words.
3. A colleague says, "The backup is green." Which two questions do you ask?

*(3: What size is it compared with yesterday? When was the last test restore?)*
