---
title: "Observability and Monitoring Complete Guide"
subtitle: "Document 06. Metrics, logs, traces, SLOs and alerts that people trust"
---

# How to use this guide

**Tested** on Linux x86-64 with invented data: Prometheus 2.55.1, Alertmanager 0.27.0, node_exporter 1.8.2, Grafana 11.4.0, OpenSearch 2.18.0, rsyslog 8.2312. **Illustrative:** Splunk, the Elastic products, tracing with OpenTelemetry, and every paging service, because no such system was available.

| Your level | Read | Do |
|---|---|---|
| Beginner | Chapters 1 to 3 | Lab O1 |
| Junior engineer | Chapters 4 to 6 | Labs O2, O3 |
| Engineer | Chapters 7 to 9 | Lab O4, own alert rule with a test |
| Senior | Chapters 10 to 12 | Write an SLO with a business owner |

# 1. Monitoring and observability

**Monitoring** answers questions that you knew before: *Is the disk full? Is the service up?*
**Observability** is the ability to answer questions you did **not** know before, from the outside: *Why do only transfers to one bank from Android phones fail since 11:04?*

> **Analogy.** Monitoring is the warning lamp in a car. Observability is the diagnosis computer in the workshop.

| Signal | Is | Strong at | Weak at | Cost driver |
|---|---|---|---|---|
| **Metric** | A number over time | "Something is wrong, since when, how much" | "Which customer?" | Number of label combinations |
| **Log** | A text or JSON event | "What exactly happened to TX000123?" | Trends over months | Volume |
| **Trace** | The way of one request through all services, with times | "Where are the 3 seconds?" | Rare cases, if you store only a sample | Volume |

The three belong together by one value: the **trace or request ID**. The demo wallet writes it into every log line and returns it to the customer in the header `X-Request-ID`. With this number from a complaint you find the event in seconds.

![Flow of signals](../assets/observability.svg)

# 2. What to measure

You cannot watch 5,000 numbers. Two small lists are enough for the start:

- **RED** for every service: **R**ate (requests per second), **E**rrors, **D**uration.
- **USE** for every resource: **U**tilisation, **S**aturation (queue), **E**rrors.

And for a financial platform a third one that technicians forget, the **business signals**:

| Signal | Why it is worth more than CPU |
|---|---|
| Successful payments per minute | Zero payments with green servers is the worst hidden outage |
| Payments without a final status, age of the oldest | Customers' money is "nowhere" |
| Result of the daily reconciliation | Differences are money |
| Success rate per partner bank | Shows who must repair |
| Age of the last good backup | An old backup is a future disaster |

# 3. Prometheus

**One sentence:** Prometheus asks every target for its numbers at fixed times and stores them as time series.

A time series is a name plus labels:

```
http_requests_total{route="/v1/transactions", method="POST", code="201"}   1027
```

| Type | Behaviour | Use |
|---|---|---|
| Counter | Only rises, starts at 0 after a restart | With `rate()`: requests, errors, bytes |
| Gauge | Rises and falls | Memory, queue length, temperature |
| Histogram | Counts in buckets | Duration, percentiles over many servers |

> **The label trap.** Every new label *value* makes a new time series. A label with the phone number or the transaction reference creates millions and kills Prometheus. It would also store personal data in the monitoring. Such details belong into logs, and there masked.

## Five queries you use every week

| Question | PromQL |
|---|---|
| Requests per second | `sum(rate(http_requests_total[5m]))` |
| Share of errors | `sum(rate(http_requests_total{code=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))` |
| 95 % are faster than | `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))` |
| Disk full in 3 days? | `predict_linear(node_filesystem_avail_bytes[6h], 3*86400) < 0` |
| Which target is down? | `up == 0` |

**Why a percentile and not the average?** 95 payments with 0.1 s and 5 with 10 s have an average of 0.6 s. That looks fine. But 5 customers of 100 waited 10 seconds. The average hides them.

**Exporters** translate for things that do not speak Prometheus: `node_exporter` (Linux), `windows_exporter`, `postgres_exporter`, `mysqld_exporter`, `snmp_exporter` (switches, hardware), `blackbox_exporter` (test from outside: HTTP, TCP, DNS, certificate).

Exporters and Prometheus have **no login by default**. Open their ports only for the monitoring server.

# 4. Lab O1: a complete monitoring chain

**Objective:** see how a failure becomes a message to a person. **Prerequisites:** the programs named above in the `PATH`, an empty training database of the wallet.

```bash
export DATABASE_URL=postgresql:///wallet_training
bash labs/monitoring/monitoring_lab.sh       # about 60 seconds, 127.0.0.1 only
KEEP=1 bash labs/monitoring/monitoring_lab.sh   # stays open for your own queries
```

The script starts the wallet, a simulated partner bank, a load of about 25 payments per second and the whole monitoring. Then it breaks two things. **Tested output:**

```
=== 10:22:40  1. normal operation
payments per second: 22.9
technical errors: 0
95 % of the requests are faster than 0.009715 s

=== 10:22:40  2. FAILURE: the API process dies
  10:22:48  ON-CALL  FIRING    WalletDown: 127.0.0.1:9385 does not answer

=== 10:22:53     repair
  10:22:58  ON-CALL  RESOLVED  WalletDown: 127.0.0.1:9385 does not answer

=== 10:23:03  3. FAILURE: the partner bank does not answer
  10:23:22  ticket   FIRING    WalletPendingTooOld: 15 s old payment without a final status: partner problem or missing callback
pending payments: 17, oldest: 21 s, technical errors: 0
```

**Read the last line again.** The partner bank is dead, customers wait, and the technical error rate is **0**. The service answers correctly "accepted, result later". Only the business signal *age of the oldest open payment* sees the problem. This is why chapter 2 has a third list.

The time from failure to message was 8 seconds here, because the lab uses intervals of 2 seconds. In production calculate: interval + `for` + `group_wait`, together usually 2 to 3 minutes.

**Troubleshooting the lab**

| Symptom | Cause |
|---|---|
| `no data` for payments per second | No load, or the time window contains fewer than two measurements |
| Target `down` in *Status → Targets* | Address, port or firewall |
| Rule fires, no message | Look at Alertmanager: silenced, inhibited, wrong route? |

> A real error during the making of this lab: the "killed" API continued to answer. The stop signal was *polite*, and the open connection of Prometheus kept the old process alive. The program was corrected to close idle connections. Such faults you find only when you really stop things.

# 5. Dashboards with Grafana

![The dashboard of the lab during failure 3](../assets/grafana_wallet.png)

This picture comes from the lab. Read it from top to bottom: *Technical errors 0 %* is green, but the response time (95 %) jumped from milliseconds to more than a second, the open payments climb steadily, and successful payments fell. One look tells the story: **the partner side, not our servers** (the panel at the bottom right shows an idle machine). The oldest open payment, 3 minutes, still comes from an earlier run of the lab.

**Rules for a good dashboard**

1. One dashboard, one question. Top row: *Do customers have a problem now?*
2. Business first, machines last.
3. Not more than about ten panels. The time axis is the same for all.
4. A unit at every number. Red only for "act now".
5. Show releases and alerts as vertical marks. Most problems begin at a change.
6. **Dashboards are code.** The lab loads the data source and the dashboard from files (`grafana/provisioning/`). A dashboard made only by mouse is lost with the server.

| Dashboard | For whom | Content |
|---|---|---|
| Service overview | On-call | The picture above |
| Infrastructure | Platform team | USE per server, disks, hardware |
| Database | DBA | Connections, locks, replication delay, slow queries |
| Business | Management | Payments, volume, success rate, per day |

# 6. Logs

## Good logs

The wallet writes one JSON object per line. Compare:

```
BAD   Error in payment!!!
GOOD  {"ts":"2026-06-24T11:04:11+0000","event":"partner_unknown","ref":"TX…","error":"TimeoutError"}
```

- **UTC** or with time zone, and all servers with correct time (NTP). Without that you cannot order events.
- Levels with a meaning: `ERROR` = somebody must look. Expected things such as "customer has no money" are `INFO`.
- **Never** in a log: PIN, password, token, full card number, full identity number. Mask phone numbers. A log is read by many people and copied to many places.

## The way of a log line

Application → collector (Fluent Bit, Vector, Filebeat, rsyslog, Splunk Universal Forwarder) → optional queue (Kafka) → store → search.

The collector must **keep messages on disk** when the store is away. We tested it.

## Lab O2: central log server

```bash
bash labs/logging/central_log_lab.sh        # rsyslog, about 15 seconds
```

**Tested output:**

```
1. server is up:               sent 100, received 100
2. server is down:             sent 200, received 0
3. server is back:             received 200 of 200
4. one directory per computer: app1
```

Without the queue lines in the client configuration, step 3 could lose messages. The lab sends without encryption on one machine. **Between servers use TLS** (port 6514), and give the log server other administrators than the application servers. An attacker deletes the local logs first.

## Lab O3: an investigation with OpenSearch

`make_logs.py` invents 20,900 events of one day, with a partner outage and an attack hidden inside. `opensearch_lab.py` loads them and asks five questions. The commands are in the head of the file.

**Tested output (shortened):**

```
20900 documents in 3.4 s, raw 5.0 MB, index 2.7 MB
1. Which errors exist?          timeout 255 - {'BANK_TRANSFER': 255}
2. When did it begin and end?   2026-06-24T11:04:11Z to 2026-06-24T11:56:43Z
3. Only one server?             {'app1': 88, 'app2': 86, 'app3': 81}
4. Response time                11:04-11:57  50 %: 3061 ms, 95 %: 3179 ms
                                before 11:04 50 %:   75 ms, 95 %:  167 ms
5. Who attacks the jump server? 3 addresses, 300 attempts each, users oracle, root, admin, postgres
```

**The method behind the five questions** works with every tool: *what* → *when* → *where* → *how much worse than normal* → *who*. Question 3 is the important one: all three servers have the same share, so the cause is **not** a server. That finding saves you an hour.

## The same question in three languages

Errors per kind of payment in the last hour. The first was tested, the others are illustrative:

| Product | Query |
|---|---|
| OpenSearch, Elasticsearch (query DSL) | `{"query":{"term":{"level":"ERROR"}},"aggs":{"k":{"terms":{"field":"kind"}}}}` |
| Splunk (SPL) | `index=wallet level=ERROR earliest=-1h | stats count by kind` |
| Loki (LogQL) | `sum by (kind) (count_over_time({service="wallet-api"} | json | level="ERROR" [1h]))` |

| | OpenSearch / ELK | Splunk | Loki |
|---|---|---|---|
| Strength | Fast full text, open source (OpenSearch: Apache licence) | Very strong search and security products | Cheap, stores only labels as index |
| Price | Own servers and work | Licence, often by volume or computing power | Own servers, small |
| Remember | Needs planning of shards, memory, deletion | Volume control from day one | Not for full-text search over everything |

**ELK** = Elasticsearch (store), Logstash (processing), Kibana (screen). OpenSearch began in 2021 as a copy (fork) of Elasticsearch.

**Retention.** Example: 7 days fast storage, 90 days cheap storage, then delete. Audit logs often have legal periods of years. **[CONFIRM]** the period with compliance, do not choose it yourself.

# 7. Traces

A trace consists of **spans**. Illustrative example of a slow payment:

```
POST /v1/transactions                    3,120 ms
 ├─ check PIN                               18 ms
 ├─ SELECT … FOR UPDATE                      6 ms
 ├─ call partner bank                    3,050 ms   <- here
 └─ write ledger                             9 ms
```

**OpenTelemetry** is the open standard to create traces, metrics and logs. The ID travels between services in the header `traceparent`. Store all slow and failed traces, and only a few per cent of the normal ones.

# 8. SLI, SLO, SLA and the error budget

| Term | Is | Example |
|---|---|---|
| **SLI** (Service Level Indicator) | The measurement | Share of payment requests without technical error |
| **SLO** (Service Level Objective) | Your internal goal | 99.5 % in 30 days |
| **SLA** (Service Level Agreement) | The contract, with a penalty | 99.0 % per month |

The SLO is stricter than the SLA, so that you notice early.

**Error budget** = what the SLO allows to fail. With 99.5 % and 2 million payments per month: 10,000 may fail. Budget left → you may release. Budget used up → stability work before new functions. This turns an old fight between developers and operations into a calculation.

| Goal | Allowed outage in 30 days |
|---|---|
| 99 % | 7 h 12 min |
| 99.5 % | 3 h 36 min |
| 99.9 % | 43 min |
| 99.99 % | 4 min 19 s |

**99.99 % is less than the time a person needs to wake up and log in.** Whoever demands it, demands automatic failover and two sites, and must pay for them.

**Is a declined payment an error?** *No money* and *wrong PIN* are correct answers. They do not count. A timeout of a partner counts for the customer, even if it is not your fault. Write these decisions into the SLO.

# 9. Alerts

> **The only rule you must remember.** An alert that wakes a person needs all three: **a customer has or will soon have a problem, a person must act now, and the person can do something.** Everything else is a ticket or a panel.

| Bad alert | Why | Better |
|---|---|---|
| CPU > 80 % | Perhaps it simply works hard | Response time over the goal for 5 min |
| One pod restarted | The platform repaired it | More than 5 restarts per hour → ticket |
| Disk > 80 % | 80 % of 10 TB can last a year | Full in less than 3 days |
| 40 mails for one failure | Nobody reads them | Grouping and inhibition |

## Burn rate

The lab rule `WalletErrorBudgetBurnsFast` asks: *Is the budget used 14.4 times faster than allowed, in the last hour **and** in the last 5 minutes?* At this speed 2 % of the monthly budget is gone in one hour. The long window prevents alarms for a blink, the short one ends the alarm quickly after the repair.

## Alerts need tests

An alert rule is code, and an untested rule is a hope. `rules_test.yml` contains invented numbers and the expected result:

```bash
promtool check config prometheus.yml
promtool test rules rules_test.yml
```

Tested: **3 tests pass**: 0.3 % errors stay silent, 20 % errors wake the team, a filling disk makes a ticket. The first version of the disk test **failed**, because its measuring points were ten minutes apart and Prometheus treats a series as gone after five minutes without a value. Remember this number also for slow exporters: measure at least every two minutes.

## Alertmanager

- **Grouping:** 40 broken servers behind one switch make one message.
- **Inhibition:** *service down* hides its consequences.
- **Silence:** for planned maintenance, with an end time and a reason. Never without an end.
- **Routing:** page → on-call, ticket → queue.
- **Watchdog:** an alert that is always active. An **external** service calls you when it stops. That is the only way to notice that the monitoring itself is dead.

## Each alert has a runbook

The link stands in the annotation. If you cannot write what the person must do, delete the alert.

# 10. Monitoring a business-critical service

Check a payment platform from four sides:

1. **Outside:** a synthetic payment of the smallest amount between two test wallets every minute, through the public address. It sees DNS, certificate, firewall and program together. Agree with finance how to book it.
2. **Service:** RED, open payments, partner success rate.
3. **Platform:** database, queue, disks, certificates (alarm 21 days before the end).
4. **Business:** payments compared with the same hour last week.

**Comparing with last week** in PromQL: `sum(rate(wallet_transactions_total[15m])) / sum(rate(wallet_transactions_total[15m] offset 1w)) < 0.5`. Consider holidays and salary days, else you teach people to ignore the alert.

## Scenario

*14:20. The ticket "15 s old payment" arrives. All servers are green. The support reports calls about missing bank transfers.*

1. **Effect:** dashboard → bank transfers only, wallet to wallet works. So say this first, not "all is down".
2. **Since when:** 14:05. **Changes?** No release. Ask the network team for firewall changes.
3. **Where:** logs → `partner_unknown`, all three servers → not a server.
4. **Test:** from an application server: `curl -m 5 -sv https://partner…/health` → timeout. Name resolution correct, no TCP connection.
5. **Act:** call the partner's support with exact times and references. By runbook: switch off *new* bank transfers with a message to customers, so that no more payments hang.
6. **Never** set open payments to *failed* by hand. The partner may have booked them. They are clarified by reconciliation (Document 20).
7. **After:** all open payments have a final status, reconciliation has no difference, write the report.

# 11. Building it in a company

| Step | Result | Time (typical, not a promise) |
|---|---|---|
| 1 | Outside check of the 5 most important services, one on-call list | 1 week |
| 2 | node_exporter everywhere, disk and backup alerts | 2 weeks |
| 3 | RED for the payment service, one dashboard | 2 to 4 weeks |
| 4 | Central logs with request ID | 1 to 2 months |
| 5 | First SLO with the business owner | after 1 month of data |
| 6 | Traces | when services become many |

**High availability of the monitoring:** two identical Prometheus servers, Alertmanager as a cluster (it removes duplicates), long-term storage with Thanos or Mimir if you need more than some weeks.

**Existing tools:** many companies use Zabbix, PRTG, SolarWinds or a cloud service. The ideas of this document stay the same. Replace a working tool only for a reason you can write in one sentence.

# 12. Senior view

- Measure the on-call load. **More than two pages per shift** is a defect to repair, not a badge of honour.
- Review all alerts monthly: which one led to no action? Delete or improve it.
- Monitoring cost is real. Ask per data source: *who looked at it in the last 90 days?*
- Give access to dashboards to support and management. It halves the calls during an incident.
- Monitoring data shows customers and weaknesses. Protect it like production.

> **Memory sentence.** *Metrics tell me THAT, traces tell me WHERE, logs tell me WHY.*

# 13. Revise and prove it

## Interview questions

**1. What is the difference between SLI, SLO and SLA?** Measurement, goal, contract. *Add an example and the error budget, then you are above average.*

**2. How do you design an alert?** Symptom, urgency, action, runbook, test. *Weak answer: "threshold 80 %".*

**3. All servers are green, customers complain. What now?** Believe the customers. Check from outside, business signals, partners, DNS, certificate. Afterwards: add the missing signal.

**4. Why does Prometheus pull?** It sees immediately that a target is missing (`up == 0`), and targets need no knowledge of the monitoring. For short jobs there is the Pushgateway, or better a file read by node_exporter.

**5. What is high cardinality?** Too many label values. Effect: memory. Example: transaction ID as a label.

**6. How do you reduce alert noise?** Count per rule, delete, group, inhibit, change to tickets. *Show a number: from 60 to 12 per week.* Use only a number that is really yours.

## Practice

1. SLO 99.9 %, 3 million requests per month. How many may fail?
2. Write a query: successful payments per minute.
3. A counter falls from 9,000 to 0. What happened, and what does `rate()` do?
4. Is "backup older than 26 hours" a page or a ticket?
5. Which label is wrong: `route`, `code`, `phone`, `version`?

**Answers.** (1) 3,000. (2) `sum(rate(wallet_transactions_total{status="SUCCESS"}[5m])) * 60`. (3) Restart of the program. `rate()` recognises the reset and calculates correctly. (4) Usually a ticket for the morning. A page, when it is the last night before a planned migration. (5) `phone`: millions of series and personal data.

## Assessment

- [ ] Lab O1 ran, and you explained why the error rate stayed 0 in failure 3.
- [ ] You wrote one own alert rule **with** a test that fails when you break the rule.
- [ ] You found the partner outage in lab O3 with your own queries.
- [ ] You wrote an SLO for one real service on one page, with a decision about declined payments.
- [ ] You explained the difference between a page and a ticket to a colleague.

# 14. References

- `prometheus.io/docs`, `grafana.com/docs`, `opensearch.org/docs`, `opentelemetry.io/docs`, `docs.splunk.com`, `rsyslog.com/doc`
- *Site Reliability Engineering* and *The Site Reliability Workbook*, Google, free at `sre.google/books` (burn rate: chapter "Alerting on SLOs")
- Related: Document 48 (infrastructure monitoring and maintenance), 20 (reconciliation), 11 (runbooks)
