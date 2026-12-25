---
title: "Mobile Money Production Troubleshooting and Maintenance"
subtitle: "Document 23. Twenty runbooks with fifteen parts each"
---

# How to use the runbooks

A **runbook** is a tested list of steps for a known problem. It protects you when you are tired. Read each one *before* you need it, and replace the example names (`wallet-api`, `api.example.com`, log paths) with your own, in a private copy.

**Everything in "Investigation" is read-only.** The resolution steps carry a letter that says who may do them:

| Mark | Who | Examples |
|---|---|---|
| **[M]** | Maintenance technician | Read logs, run read-only SQL, run a health check, inform people, follow an approved runbook |
| **[D]** | Database administrator (DBA) | End a session, add an index, fail over |
| **[V]** | Developer | Correct code or configuration, replay a queue |
| **[N]** | Network or system administrator | Firewall, routing, restart of a payment server |
| **[S]** | Security, risk or compliance | Unlock an account after fraud, change certificates and keys |
| **[P]** | Partner or vendor | Bank, SMS provider, hardware supplier |
| **[B]** | Business owner, Finance, management | Refund, reversal, adjustment, customer message |

*This table is a proposal. Your company's authority matrix is the rule.*

# Triage: find the layer in five minutes

![Triage](../assets/mm_triage.svg)

| Evidence | The problem is probably in |
|---|---|
| Only one phone model or app version | Mobile client |
| Only one mobile operator, or only Wi-Fi | Network outside your platform |
| All clients, gateway shows 5xx | Backend |
| 5xx together with waiting database sessions | Database |
| Only one product with one partner | Partner or connector |
| The customer says "failed", the database says SUCCESS | Notification, or an old balance |

**The first three questions of every incident:** *Since when? How many customers? What changed?*

**Severity (example).** S1: customers cannot pay, or money is wrong. S2: one product or partner is down. S3: slow, or a few customers. S4: no customer impact.

**Diagnostic SQL.** The queries R1–R10 are in `labs/runbook_queries.sql`, Q01–Q12 and C1–C6 in Document 17. All are read-only and tested on the training data. Two tested examples:

```
R1 Traffic and failures per hour, last 6 hours. Zero traffic is also an alarm.
 hour  | total | failed | pending 
-------+-------+--------+---------
 15:00 |    33 |      1 |       1
 16:00 |    40 |      4 |       0
 17:00 |     6 |      0 |       6

R3 How long do transactions take? p50 and p95 in seconds
     txn_type      | done | p50 | p95 
-------------------+------+-----+-----
 BANK_TRANSFER     |  354 |   5 |  30
 MERCHANT_PAYMENT  |  909 |   3 |   5
```

*Read R1:* the last hour has only 6 transactions against 30 to 40 before, and none is finished. In a real system this is an alarm. *Read R3:* p95 = 30 for bank transfers is exactly the timeout limit. So the slow 5% did not "take long", they were cut off.

# The runbooks

## 1. Mobile app unavailable

| Part | Mobile app unavailable |
|---|---|
| 1. Business impact | All app customers. USSD and agents may still work: check it, because it changes the message |
| 2. Symptoms | App shows 'service unavailable' or an empty screen; traffic falls to zero |
| 3. Investigation | 1. Android, iOS or both? 2. App version? 3. Test from the mobile network *and* the office. 4. DNS → TLS → gateway → backend |
| 4. Logs | Gateway access and error log; crash reporting tool |
| 5. Linux commands | `dig +short api.example.com`; `curl -v https://api.example.com/health`; `echo \| openssl s_client -connect api.example.com:443 -servername api.example.com 2>/dev/null \| openssl x509 -noout -dates` |
| 6. SQL | R1: did ANDROID and IOS stop while USSD continues? |
| 7. API checks | `curl -sS -m5 -o /dev/null -w '%{http_code} %{time_total}s\n' https://api.example.com/health` |
| 8. Monitoring | Requests per minute by channel; certificate days left; synthetic login |
| 9. Possible root causes | Expired certificate; DNS change; gateway down; DDoS protection blocks real users; a bad app release or remote configuration |
| 10. Safe resolution | [M] confirm the layer, publish USSD as the alternative; [N] restore gateway or DNS; [S] renew the certificate; [V] switch off a new feature by remote configuration |
| 11. Validation | A real phone on mobile data completes login and balance; traffic returns to the normal level |
| 12. Escalation | Immediately S1. Network and gateway owner, then mobile team |
| 13. Communication | "The app is unavailable since 09:10. *123# works. Your money is safe." |
| 14. Incident report must show | Start and end per channel, estimated number of customers |
| 15. RCA questions | Why did a customer notice it before our monitoring? |

## 2. Mobile app login failures

| Part | Mobile app login failures |
|---|---|
| 1. Business impact | Customers cannot reach their money. Support calls rise quickly |
| 2. Symptoms | 'Wrong PIN' for correct PINs, endless loading, one-time code does not arrive |
| 3. Investigation | 1. All users or one? 2. Which step: password, one-time code, token? 3. Error code distribution. 4. Recent release of app or authentication? |
| 4. Logs | Authentication service, SMS gateway. **Never log PINs or codes** |
| 5. Linux commands | `journalctl -u auth-service --since -30min \| grep -c '401'`; `timedatectl` |
| 6. SQL | R1; in the real system: failed logins by reason and app version |
| 7. API checks | Request a test token with a *test account* |
| 8. Monitoring | Login success rate; SMS delivery time; 401 against 5xx |
| 9. Possible root causes | SMS provider delay; clock difference makes tokens invalid; signing key was rotated; user locked after attempts; database slow |
| 10. Safe resolution | [M] identify the step, correct information to support; [N] correct time synchronisation; [V] restore the previous key or release; [P] SMS provider |
| 11. Validation | Test account logs in; login rate normal for 15 minutes |
| 12. Escalation | S1 if more than half fail; security if the failures come from a few IP addresses |
| 13. Communication | "SMS codes are delayed. Please request a code only once." |
| 14. Incident report must show | Failed logins against normal, by reason |
| 15. RCA questions | Can one SMS provider stop the whole business? |

## 3. Wallet balance discrepancy

| Part | Wallet balance discrepancy |
|---|---|
| 1. Business impact | Trust, and possibly real loss. Treat it as an integrity incident |
| 2. Symptoms | Customer: 'my balance is wrong'; C2 returns rows |
| 3. Investigation | 1. One wallet or many? 2. Rebuild the balance from the ledger. 3. Compare app, primary database and replica. 4. Read the audit log |
| 4. Logs | Audit log, ledger service |
| 5. Linux commands | `journalctl -u wallet-api --since today \| grep -F WALLET_ID` |
| 6. SQL | C2, C5, and R5 for the statement of the wallet |
| 7. API checks | GET balance, compare with SQL |
| 8. Monitoring | Number of rows of C2 (must be 0), replication lag |
| 9. Possible root causes | Old balance from a cache or replica; money in PENDING; manual update; software error in rounding or fee |
| 10. Safe resolution | [M] explain pending money, save evidence, stop nothing alone; [D] confirm replica state; [B]+[S] decide on manual changes; correction only by adjustment entry |
| 11. Validation | C2 = 0 rows; statement explains the balance |
| 12. Escalation | Manual change found: security and Finance immediately, not the person who did it |
| 13. Communication | "We are checking your account and will answer by 16:00. Reference ..." |
| 14. Incident report must show | Wallets, differences, total value, who found it |
| 15. RCA questions | Which control allowed a change outside the ledger? |

## 4. Payment failures

| Part | Payment failures |
|---|---|
| 1. Business impact | Direct loss of revenue, merchants lose sales |
| 2. Symptoms | Failure rate above normal, one or many failure codes |
| 3. Investigation | 1. Which code? Customer reasons are normal, technical reasons are not. 2. Which type, channel, partner? 3. Since when? 4. What changed? |
| 4. Logs | Payment service, connector, gateway |
| 5. Linux commands | `journalctl -u wallet-api -o cat --since -1h \| grep -oE '"status": [0-9]+' \| sort \| uniq -c` |
| 6. SQL | R1, R2, Q04, C6 |
| 7. API checks | Small test payment with a test wallet, if allowed |
| 8. Monitoring | Success rate by type; error rate 5xx; partner latency |
| 9. Possible root causes | Partner down; limit configuration; release; database connections exhausted; expired partner certificate |
| 10. Safe resolution | [M] name code and partner, inform; [V] roll back a release; [P] partner restores; switch off one product instead of all [B] |
| 11. Validation | Rate normal for 30 minutes, then reconcile the period |
| 12. Escalation | Partner contact with references and times after 10 minutes |
| 13. Communication | "Payments to Bank X fail since 14:00. Other payments work." |
| 14. Incident report must show | Failed count and value by code |
| 15. RCA questions | Would an alert at 20% in 10 minutes have warned us earlier? |

## 5. Delayed transactions

| Part | Delayed transactions |
|---|---|
| 1. Business impact | Customers repeat the payment: danger of double payment |
| 2. Symptoms | Many PENDING, SMS late |
| 3. Investigation | 1. Late *money* or only late *message*? 2. Age of pending items. 3. Queue length and consumers. 4. Partner status |
| 4. Logs | Queue consumer, connector, SMS |
| 5. Linux commands | `systemctl status queue-worker`; `ss -tn state established '( dport = :5672 )' \| wc -l` |
| 6. SQL | R4, Q10, R3 |
| 7. API checks | Partner status query for one reference |
| 8. Monitoring | Queue depth and *age of the oldest message*; p95 |
| 9. Possible root causes | Consumer stopped; one bad message blocks the queue; partner slow; not enough workers |
| 10. Safe resolution | [M] confirm that the money is safe, tell support; [V] move the bad message to a dead-letter queue, start workers; [P] status of the references |
| 11. Validation | Oldest pending item is younger than the limit; queue empties |
| 12. Escalation | Older than 30 minutes or more than 50 items: S2 |
| 13. Communication | "Transfers are delayed, not lost. Please do not repeat them." |
| 14. Incident report must show | Number, value, oldest age |
| 15. RCA questions | Do we monitor the age, or only the length, of the queue? |

## 6. Duplicate transactions

| Part | Duplicate transactions |
|---|---|
| 1. Business impact | A customer paid twice. Refund cost and loss of trust |
| 2. Symptoms | Two equal payments within seconds; complaints |
| 3. Investigation | 1. Same payer, payee and amount within 60 s? 2. Same idempotency key? (Must be impossible.) 3. App retry with a *new* key? 4. Did the customer pay twice on purpose? |
| 4. Logs | Gateway log with request IDs, app log |
| 5. Linux commands | `grep -hF MERCHANT_REF /var/log/nginx/access.log` |
| 6. SQL | Q09 |
| 7. API checks | Check that a repeated key returns the first result (lab only) |
| 8. Monitoring | Duplicate candidates per hour |
| 9. Possible root causes | App creates a new key for each retry; UNIQUE rule missing; job started twice; user pressed twice |
| 10. Safe resolution | [M] list candidates, do not call them 'duplicates' before proof; [B] approved refunds; [V] correct the key logic |
| 11. Validation | Q09 shows no new pairs after the correction |
| 12. Escalation | More than 5 pairs in an hour: stop the source job or feature with [V] and [B] |
| 13. Communication | "We found two equal payments. If the second was not intended, we return it within ..." |
| 14. Incident report must show | Pairs, value, common app version |
| 15. RCA questions | Where was the key created, and when is it renewed? |

## 7. Failed deposits

| Part | Failed deposits |
|---|---|
| 1. Business impact | Agent gave e-money or took cash without result; quarrel at the counter |
| 2. Symptoms | Agent app shows an error; float differs |
| 3. Investigation | 1. One agent or all? 2. Agent float enough? 3. Failure code. 4. Status by reference |
| 4. Logs | Agent API, wallet service |
| 5. Linux commands | `grep -F AGENT_REF /var/log/wallet-api/app.log` |
| 6. SQL | R6, R2 (DEPOSIT) |
| 7. API checks | Agent app endpoint health |
| 8. Monitoring | Deposits per 10 minutes, by region |
| 9. Possible root causes | Float empty; agent suspended; limit of the customer; network of the agent |
| 10. Safe resolution | [M] read the status and tell the agent clearly: booked or not booked; [B] float supplier; [S] suspended agent |
| 11. Validation | Deposit appears in both statements |
| 12. Escalation | Agent network team; security for repeated small deposits |
| 13. Communication | "Agent: do not repeat the deposit before you see its status." |
| 14. Incident report must show | Agents and value affected |
| 15. RCA questions | Why was a low float not visible before it was empty? |

## 8. Failed withdrawals

| Part | Failed withdrawals |
|---|---|
| 1. Business impact | Customer debited without cash, or agent paid cash without credit |
| 2. Symptoms | SMS shows a debit, agent says 'not received' |
| 3. Investigation | 1. Ledger entries? 2. Agent screen and time. 3. One-time code used? 4. Agent has a history? |
| 4. Logs | Wallet service, SMS |
| 5. Linux commands | `grep -F TXN_REF /var/log/wallet-api/app.log` |
| 6. SQL | Transaction and ledger by reference (Document 29, 10-minute trace); R6 |
| 7. API checks | GET transaction by reference |
| 8. Monitoring | Withdrawal success; reversals per agent |
| 9. Possible root causes | Answer lost on the way to the agent; agent phone offline; agent dishonest; limit |
| 10. Safe resolution | [M] prove who has the e-money; [B] reversal with two approvals if no cash was paid; [S] fraud suspicion |
| 11. Validation | Customer and agent balances are explained |
| 12. Escalation | Security if one agent has several cases |
| 13. Communication | "Do not leave the agent before both SMS have arrived." |
| 14. Incident report must show | Reference, agent, statements of both sides |
| 15. RCA questions | Can the agent app show the final status by itself? |

## 9. Failed transfers

| Part | Failed transfers |
|---|---|
| 1. Business impact | Money seems to disappear between two people |
| 2. Symptoms | Sender debited, receiver has nothing |
| 3. Investigation | 1. Status? 2. Receiver number correct? 3. Internal or bank transfer? 4. Receiver looked at an old balance? |
| 4. Logs | Payment service, connector |
| 5. Linux commands | `curl -s -m5 http://127.0.0.1:8085/v1/transactions/REF` (demo API) |
| 6. SQL | Q10, Q11, R4 |
| 7. API checks | Partner status query |
| 8. Monitoring | Failure and pending rate of BANK_TRANSFER |
| 9. Possible root causes | Wrong number typed; partner timeout; receiver wallet frozen; notification lost |
| 10. Safe resolution | [M] explain the status; wrong receiver → dispute process, never take money back yourself; [P] bank status; [B] reversal |
| 11. Validation | Both statements correct, item reconciled |
| 12. Escalation | Bank operations desk with a list of references |
| 13. Communication | "The transfer is waiting for the bank. You do not need to repeat it." |
| 14. Incident report must show | References with status on both sides |
| 15. RCA questions | Did the app show the receiver's name before the PIN? |

## 10. Merchant payment issues

| Part | Merchant payment issues |
|---|---|
| 1. Business impact | Queue in the shop. Merchants stop using the service |
| 2. Symptoms | Customer paid, cashier sees nothing |
| 3. Investigation | 1. Payment SUCCESS? 2. Correct merchant? 3. Webhook or SMS delivered? 4. One merchant or all? |
| 4. Logs | Webhook sender, notification service |
| 5. Linux commands | `journalctl -u webhook-sender --since -1h \| grep MERCHANT_ID` |
| 6. SQL | Q05, R8, payment by reference |
| 7. API checks | Merchant endpoint: code and time; signature correct? |
| 8. Monitoring | Webhook success and delay |
| 9. Possible root causes | Merchant endpoint down or certificate expired; wrong till number; notification queue; merchant suspended |
| 10. Safe resolution | [M] confirm the payment by reference to merchant support; repeat the *notification*, not the payment [V]; merchant corrects endpoint [P] |
| 11. Validation | Cashier sees a test payment; backlog of notifications is empty |
| 12. Escalation | Merchant support; large merchant: account manager |
| 13. Communication | "The payment of 219.00 at 18:49 was successful, reference ..." |
| 14. Incident report must show | Merchants, number of missing notifications |
| 15. RCA questions | Can a merchant check the status without calling us? |

## 11. Loan repayment failures

| Part | Loan repayment failures |
|---|---|
| 1. Business impact | Good customers become 'late'; wrong penalties; lender reports |
| 2. Symptoms | Overdue amount jumps after the nightly job |
| 3. Investigation | 1. Did the job run and finish? 2. How many of the due items were processed? 3. Balance too low, or technical error? |
| 4. Logs | Batch job log |
| 5. Linux commands | `systemctl list-timers`; `journalctl -u loan-collect --since yesterday` |
| 6. SQL | R7, Q07 |
| 7. API checks | Lender API health |
| 8. Monitoring | Job duration, processed against due |
| 9. Possible root causes | Job did not start (timer, lock, date); stopped in the middle; low balances; lender API |
| 10. Safe resolution | [M] prove the state of the job; [V] restart only if the job is idempotent; [B] stop penalties and reminder SMS until it is corrected |
| 11. Validation | Processed + low balance + excluded = due |
| 12. Escalation | Lender and product owner before customers receive reminders |
| 13. Communication | "Reminder messages are paused until the check is complete." |
| 14. Incident report must show | Instalments affected, wrong penalties |
| 15. RCA questions | Does the job write its position, and can it continue safely? |

## 12. Database connection failures

| Part | Database connection failures |
|---|---|
| 1. Business impact | Everything can stop within a minute |
| 2. Symptoms | `too many clients`, `connection refused`, `timeout`, 503 |
| 3. Investigation | 1. Which message exactly? 2. Database running? 3. Number of sessions against the limit. 4. Which application holds them, in which state? |
| 4. Logs | PostgreSQL log, application pool log |
| 5. Linux commands | `systemctl status postgresql`; `ss -tn state established '( sport = :5432 )' \| wc -l`; `df -h` |
| 6. SQL | R9; `SHOW max_connections;` |
| 7. API checks | Readiness endpoint `/health/ready` |
| 8. Monitoring | Connections in % of maximum; pool waiting time |
| 9. Possible root causes | Pool leak; new servers multiplied the pools; database restarted; disk full; firewall idle timeout |
| 10. Safe resolution | [M] save R9, inform; [D] end only idle sessions of the faulty application; [V] correct pool size; never raise the limit first |
| 11. Validation | Connections below 70% and stable; ready = 200 |
| 12. Escalation | DBA on call immediately (S1) |
| 13. Communication | "Payments are interrupted. The database team is working on it." |
| 14. Incident report must show | Sessions by application at the peak |
| 15. RCA questions | Sum of all pool maximums against max_connections? |

## 13. Slow SQL queries

| Part | Slow SQL queries |
|---|---|
| 1. Business impact | One screen or report is slow, later everything |
| 2. Symptoms | A page takes seconds; one query dominates |
| 3. Investigation | 1. Which query? 2. Since when: data growth, new release, statistics? 3. EXPLAIN on a copy or without ANALYZE. 4. Waiting or working? |
| 4. Logs | Slow query log (`log_min_duration_statement`) |
| 5. Linux commands | `iostat -xz 1 5`; `top` |
| 6. SQL | `SELECT pid, now()-query_start AS age, state, wait_event_type, left(query,80) FROM pg_stat_activity WHERE state <> 'idle' ORDER BY age DESC;` |
| 7. API checks | Time of the endpoint with the request ID |
| 8. Monitoring | p95 by endpoint; top queries of pg_stat_statements |
| 9. Possible root causes | Missing index; function on a column; old statistics; too many rows returned; lock |
| 10. Safe resolution | [M] deliver query, plan, time; [D] ANALYZE, `CREATE INDEX CONCURRENTLY` by change; [V] rewrite |
| 11. Validation | Same query, same parameters: time before and after |
| 12. Escalation | DBA; developer if the query must change |
| 13. Communication | "The report is slow. Payments are not affected." |
| 14. Incident report must show | Query, plan and time before/after |
| 15. RCA questions | Why did the test system not show it? (Too little data?) |

## 14. Database performance degradation

| Part | Database performance degradation |
|---|---|
| 1. Business impact | All products slower, timeouts begin |
| 2. Symptoms | High p95 everywhere; many active sessions |
| 3. Investigation | 1. CPU, memory, disk or locks? 2. New load or a batch job? 3. Compare with the same hour last week. 4. Who blocks whom? |
| 4. Logs | PostgreSQL log: checkpoints, autovacuum, temp files |
| 5. Linux commands | `vmstat 1 5`; `iostat -xz 1 5`; `free -h` |
| 6. SQL | R9; `who_blocks_whom.sql`, `healthcheck.sql` (Document 18) |
| 7. API checks | Compare /health/live (no database) with /health/ready |
| 8. Monitoring | Active sessions, cache hit ratio, disk await, lag |
| 9. Possible root causes | Batch in the peak; lock chain; bloat; storage degraded or RAID rebuild; bad plan after statistics change |
| 10. Safe resolution | [M] identify the resource; [D] pause the batch, end the blocker with approval; [N] check storage |
| 11. Validation | Sessions and p95 at the baseline for 30 minutes |
| 12. Escalation | DBA + storage team; S1 if payments fail |
| 13. Communication | "The platform is slow since 10:20. Payments may take up to ... seconds." |
| 14. Incident report must show | Graphs of the resource and of customer time |
| 15. RCA questions | Which capacity limit do we reach next? |

## 15. API failures

| Part | API failures |
|---|---|
| 1. Business impact | Apps, merchants or partners receive errors |
| 2. Symptoms | 5xx or 4xx above normal |
| 3. Investigation | 1. Which code? 4xx: caller. 5xx: us. 2. Which route and version? 3. One server or all behind the load balancer? 4. Follow one request ID |
| 4. Logs | Gateway and backend with the same request ID |
| 5. Linux commands | `awk '{print $9}' /var/log/nginx/access.log \| sort \| uniq -c`; `ss -ltnp` |
| 6. SQL | R1 to measure the effect |
| 7. API checks | `curl -sS -m5 -o /dev/null -w '%{http_code} %{time_total}s\n' https://api.example.com/health`; the same directly on each backend |
| 8. Monitoring | Error rate by route; saturation; restarts |
| 9. Possible root causes | Release; one bad server; certificate; contract change; rate limit too low |
| 10. Safe resolution | [M] take the request ID, remove a bad server from the pool *if the runbook allows it*; [V] roll back |
| 11. Validation | Error rate normal, all servers healthy |
| 12. Escalation | Backend on-call; partner if only their calls fail |
| 13. Communication | "Partner API: errors since 11:05. Please use retries with the same key." |
| 14. Incident report must show | Error count by route, request ID examples |
| 15. RCA questions | Did the contract tests cover this change? |

## 16. Authentication failures between systems

| Part | Authentication failures between systems |
|---|---|
| 1. Business impact | Partner or internal calls are refused |
| 2. Symptoms | 401 or 403 from one minute to the next |
| 3. Investigation | 1. Exactly since when? An exact time suggests expiry or rotation. 2. All clients or one? 3. Clock. 4. Which credential? |
| 4. Logs | Gateway, identity service |
| 5. Linux commands | `timedatectl`; `chronyc tracking`; `openssl x509 -noout -dates -in client.crt` |
| 6. SQL | R2: only one partner affected? |
| 7. API checks | Token endpoint with a test client. Never paste tokens into tickets or web tools |
| 8. Monitoring | 401 rate by client; days until expiry |
| 9. Possible root causes | Secret rotated on one side only; certificate expired; clock difference; permission removed; attack |
| 10. Safe resolution | [M] prove the time and the client; [S] rotate again on both sides; [N] correct time |
| 11. Validation | Successful call from the affected client |
| 12. Escalation | Security, because it can also be an attack |
| 13. Communication | "The connection to Partner X is interrupted. Others work." |
| 14. Incident report must show | Credential *name*, never its value |
| 15. RCA questions | Who owns the expiry calendar? |

## 17. Network interruptions

| Part | Network interruptions |
|---|---|
| 1. Business impact | From one region to the whole platform |
| 2. Symptoms | Timeouts, packet loss, one site unreachable |
| 3. Investigation | 1. Which source and destination? 2. Path method, Document 42. 3. Both directions? 4. Changes or provider work? |
| 4. Logs | Firewall, router, VPN log |
| 5. Linux commands | `mtr -rwc 50 HOST`; `ip route get HOST`; `nc -vz HOST 443`; `tcpdump -ni any host HOST` |
| 6. SQL | R1 by hour, look for gaps |
| 7. API checks | Health from inside and outside |
| 8. Monitoring | Interface errors, loss, VPN state, bandwidth |
| 9. Possible root causes | Provider fault; firewall rule; routing change; full line; cable |
| 10. Safe resolution | [M] prove *where* it stops; [N] switch to the second line, undo the change; [P] provider ticket with mtr |
| 11. Validation | Loss 0% over 10 minutes, real payment works |
| 12. Escalation | Network on-call; provider with time and mtr |
| 13. Communication | "Region X has no connection since 08:20. The provider is informed." |
| 14. Incident report must show | Path before and after, provider ticket number |
| 15. RCA questions | Was the second line really tested? |

## 18. Backend service failures

| Part | Backend service failures |
|---|---|
| 1. Business impact | One or more products stop |
| 2. Symptoms | Service inactive or restarting, 502/503 |
| 3. Investigation | 1. Status *and* restart counter. 2. Journal: first error, not the last. 3. Resource: memory, disk, port. 4. Change? |
| 4. Logs | `journalctl -u SERVICE` |
| 5. Linux commands | `systemctl status wallet-api`; `systemctl show -p NRestarts wallet-api`; `journalctl -u wallet-api -n 100`; `journalctl -k \| grep -i oom` |
| 6. SQL | R9: do its connections still exist? |
| 7. API checks | `/health/live` and `/health/ready` on each server |
| 8. Monitoring | Restarts, memory, ready servers |
| 9. Possible root causes | Wrong configuration; memory limit; dependency down; disk full; expired secret |
| 10. Safe resolution | [M] save evidence, restart by runbook if you are allowed; [V] roll back; [N] memory or disk |
| 11. Validation | Ready on all servers, NRestarts stable, one real transaction |
| 12. Escalation | After one failed restart: developer. Do not restart ten times |
| 13. Communication | "Bill payments are unavailable since 13:02. Other services work." |
| 14. Incident report must show | First error line, number of restarts |
| 15. RCA questions | Why did the health check not remove the server? |

## 19. Reconciliation mismatches

| Part | Reconciliation mismatches |
|---|---|
| 1. Business impact | Money may be in the wrong place |
| 2. Symptoms | Exceptions above normal, totals differ |
| 3. Investigation | 1. File complete and correct day? 2. Build the bridge (Document 24). 3. Pattern: one hour, one amount, one status? 4. Age |
| 4. Logs | Import job, connector |
| 5. Linux commands | `ls -l`, `wc -l`, `sha256sum partner_file.csv` |
| 6. SQL | Q11, C1–C4; `reconcile.py` |
| 7. API checks | Partner status query for samples |
| 8. Monitoring | Exceptions by value and age; file arrival time |
| 9. Possible root causes | Partner outage; cut-off; duplicate file; lost callbacks; wrong fee table |
| 10. Safe resolution | [M] classify, attach evidence; [B] approve adjustments; [P] corrected file; never edit the file |
| 11. Validation | Bridge closes to zero, second run shows only explained items |
| 12. Escalation | Finance the same day; 'missing here' and 'paid but failed here' immediately |
| 13. Communication | "35 of 380 items need checking, ETB 18,287. Details for Finance attached." |
| 14. Incident report must show | Bridge, exceptions with owners |
| 15. RCA questions | Which exceptions could be completed automatically and safely? |

## 20. Settlement delays

| Part | Settlement delays |
|---|---|
| 1. Business impact | Merchants do not receive their money: contract and cash-flow problem |
| 2. Symptoms | Settlements PENDING after the cut-off, merchant calls |
| 3. Investigation | 1. Did the job finish? 2. Totals checked? 3. File sent and accepted by the bank? 4. One merchant or all? |
| 4. Logs | Settlement job, bank connector |
| 5. Linux commands | `journalctl -u settlement-job --since yesterday`; `systemctl list-timers` |
| 6. SQL | R8, R10, C4 |
| 7. API checks | Bank file status or acknowledgement |
| 8. Monitoring | Job finished before the cut-off; value against yesterday |
| 9. Possible root causes | Reconciliation not closed; bank holiday; rejected account number; missing approval; file sent late |
| 10. Safe resolution | [M] find the exact step that waits; [B] approval or special payment; [P] bank; **never send the file a second time without the bank's written confirmation** |
| 11. Validation | Bank statement shows the total; status SETTLED |
| 12. Escalation | Finance before the bank's cut-off, then merchant support |
| 13. Communication | "Settlement for 29 June is delayed to 1 July, 12:00. No action is needed." |
| 14. Incident report must show | Merchants, value, new date |
| 15. RCA questions | Is the bank calendar part of our schedule? |


# Common templates

## Communication (part 13)

> **[Severity] [Service] [symptom], [time].** Since [time], [what fails]. [What still works.] Please [what people should do, for example: do not repeat payments]. We are working with [team]. **Next update: [time].**

## Incident report (part 14)

> **Title / severity / start / detected / restored / end:**  
> **Impact:** number of customers, transactions, value (attach the query)  
> **Timeline:** time – fact – person  
> **Actions and approvals:**  
> **Money check after recovery:** C1, C2, C3 = 0 rows? Pending items = normal? Reconciliation date:  
> **Open points with owner and date:**

## Root cause analysis (part 15)

> **What happened / why did it happen / why did we not prevent it / why did we not see it earlier / why did recovery take this long?**  
> **Corrective, preventive and detective actions:** *(action – owner – date – how do we verify it?)*

# Practise

1. **Table exercise, 15 minutes.** A colleague reads only the *symptoms* of a runbook. You ask for evidence, and they answer from the "root causes" line of their choice.
2. **Planted faults.** The training database contains faults for runbooks 3, 5, 6, 9, 16 and 19. Find them without the answer key.
3. **Live exercise.** Start the demo wallet API (Document 20). A colleague stops the database, starts the partner with `MODE=error`, or sets a wrong port. Write the first message within 5 minutes and the report within 30.
4. **The app *Daily engineer*** (folder 10) contains 14 interactive drills.

**Interview questions with reasoning**

1. *You can restore the service by a restart, but the evidence will be lost. What do you do?* I take two minutes to save `journalctl`, `ss`, `ps`, thread dumps and the list of database sessions, and then we restart. If money is at risk every second, I restart first and accept that the analysis is harder. I say this decision aloud and write it down.
2. *The error rate is back to normal. Is the incident over?* Not yet. Unknown payments from the incident may still be pending. The incident ends after reconciliation of the affected period.
3. *Your manager asks for the cause after 10 minutes.* I separate facts, hypotheses and next steps: "Fact: 159 of 205 failed with PARTNER_TIMEOUT. Hypothesis: the partner is down. We will know after their answer at 14:45."

**Assessment.** Three random runbooks in 45 minutes, on a lab platform, without notes. *Pass:* correct layer, no unsafe action, a clear message, and the money check at the end.

# References

- Google, Site Reliability Engineering, chapters on incident response and postmortem culture: <https://sre.google/books/>
- Documents 16 (Linux), 17 and 18 (database), 20 (transactions), 24 (reconciliation), 39–42 (SSH, network)
