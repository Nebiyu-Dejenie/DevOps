---
title: "Financial Data Analysis and Database Optimization"
subtitle: "Document 22. From raw rows to a decision, and from a slow table to a fast one"
---

# How to use this guide

**Part A** teaches data analysis with SQL and Python. **Part B** teaches the advanced database techniques that Documents 17 and 18 only name: partitioning, materialized views, triggers, procedures, migrations, isolation levels, replication, pooling and Redis. Every result marked **Tested output** was produced on PostgreSQL 16, Python 3.12 with pandas 3, PgBouncer and Redis, with the synthetic training data. Files: `labs/analysis/` and `labs/optimization/`.

# Part A. Data analysis

## 1. The way from question to decision

**One sentence:** data analysis turns records into an answer that somebody can act on.

| Step | Question | A mistake beginners make |
|---|---|---|
| 1 Ask | Which decision depends on this? | Starting with the data and not with the question |
| 2 Collect | Which table is the source of truth? | Heavy query on the payment primary. Use a replica |
| 3 Validate | Is it complete? Duplicates? Time zone? | Trusting the first number |
| 4 Clean | What do we do with missing or strange values? | Silently deleting rows |
| 5 Transform | Which grouping shows the effect? | Average of averages |
| 6 Explore | What is unusual? | Seeing a pattern in noise |
| 7 Show | Which *one* chart gives the message? | Ten charts without a message |
| 8 Recommend | Who should do what, until when? | "Interesting" without an action |

> **Analogy.** A doctor does not say "your temperature is 39.2". The doctor says: "You have an infection. Take this, and come back on Friday if it is not better." An analyst owes the reader the same second sentence.

**Vocabulary.** *Median:* the middle value; extreme values do not move it. *Percentile p95:* 95% of the values are below. *Seasonality:* a pattern that repeats, such as salary day. *Outlier:* an unusual value; it can be an error or the most important event. *Correlation:* two values move together. It does not prove that one causes the other.

## 2. SQL or Python?

| Use SQL when | Use Python when |
|---|---|
| The data is in the database and is large | You combine files, databases and Excel |
| You need filters, joins, sums | You need statistics, charts, repeated reports |
| Many people need the same number: create a view | You explore and change direction often |

**Best together:** SQL reduces 40 million rows to 4,000. Python explains the 4,000.

## 3. pandas in twenty minutes

- **NumPy:** fast calculations with columns of numbers. **pandas:** tables (*DataFrames*) on top of NumPy. **Matplotlib:** charts.

| SQL | pandas |
|---|---|
| `SELECT a, b` | `df[["a", "b"]]` |
| `WHERE status = 'FAILED'` | `df[df.status == "FAILED"]` |
| `GROUP BY day` + `count`, `sum` | `df.groupby("day").agg(n=("txn_id","size"), value=("amount","sum"))` |
| `LEFT JOIN` | `a.merge(b, on="merchant_id", how="left", validate="many_to_one")` |
| `ORDER BY value DESC LIMIT 5` | `df.nlargest(5, "value")` |
| `lag(x) OVER (...)` | `df.x.shift(1)` |
| `COALESCE(x, 0)` | `df.x.fillna(0)` |

`validate="many_to_one"` stops with an error if the join would multiply rows. This is the most common silent mistake in financial reports.

**Read data**

```python
import os, pandas as pd, psycopg2
df = pd.read_csv("transactions.csv", parse_dates=["created_at"])
bank = pd.read_excel("partner.xlsx", dtype={"external_ref": str, "amount": str})   # keep leading zeros and exact amounts
with psycopg2.connect(os.environ["DATABASE_URL"]) as c:                            # read-only user, never write a password here
    r = pd.read_sql_query("SELECT ... WHERE created_at >= %(d)s", c, params={"d": "2026-06-01"})  # parameters, never f-strings
```

pandas may show a warning that it prefers an SQLAlchemy connection. The result is still correct.

> **Money warning.** pandas reads amounts as floating-point numbers. For reports this is fine with rounding. For *reconciliation* use `Decimal`, as in `reconcile.py` (Document 24).

## 4. Lab A1: a complete analysis

**Objective:** find what happened on the platform between April and June without knowing the answer. **Needs:** training database, `pip install pandas matplotlib openpyxl`. **Changes nothing.** **Cleanup:** delete the output folder.

```bash
psql -X -d mm_training -f export_dataset.sql              # writes transactions.csv, without names or phone numbers
python3 analyse.py transactions.csv out
```

### Step 1: quality first

**Tested output:**

```
== data quality
rows                        41021
duplicate txn_id                0
amount missing                  0
amount <= 0                     0
completed before created        0
failed without a code           0
days without data               0
```

Seven zeros are not boring. They are your permission to continue.

### Step 2: find unusual days

We compare each day with the **median of the same weekday**. A Sunday is compared with Sundays. The distance is measured with the MAD (*median absolute deviation*), which one extreme day cannot distort.

```
== unusual days by n
2026-06-24    709

== unusual days by fail_pct
2026-06-24    25.0
```

![Daily volume and failure rate](../assets/fin_daily.png)

### Step 3: drill down

```
== failure rate by type
                   before_%  suspicious_%  failed_suspicious
BANK_TRANSFER           4.0          74.6              159.0
MERCHANT_PAYMENT        3.8           5.7                8.0
DEPOSIT                 3.9           4.8                5.0
...
PARTNER_TIMEOUT: 90% of them between 24 Jun 14:04 and 14:57 | value not paid 76,865
```

**Read it aloud:** only bank transfers changed. All other products stayed normal, so app, network and database are probably healthy. The time window is about one hour. The volume rose because customers tried again.

### Step 4: customers and merchants

```
== customers
active wallets 1869; the top 20% bring 35% of the value
active, last 7 days        1517
slowing, 8-30 days          347
lost, more than 30 days       5

== merchants with the strongest decline (previous period at least 20,000)
             previous  current  change_%
40.0          23534.0  13216.0     -44.0
15.0          36762.0  25066.0     -32.0
```

**Be careful with −44%.** Merchant 40 has few payments, and random data also produces such changes. Before you call the merchant: how many transactions? Is there a pattern over several weeks?

![When customers use the platform](../assets/fin_hours.png)

The chart of the hours answers another question: *When may we do maintenance?* Choose the hours with the fewest payments, and check that no batch job runs at that time.

### Step 5: the recommendation

> **Finding.** On 24 June, between about 14:00 and 15:00, 159 of 213 bank transfers failed because the partner did not answer. Value not paid: ETB 76,865. Other products were normal.  
> **Meaning.** One partner outage changed the failure rate of the whole platform from about 4% to 25%.  
> **Recommendation.** (1) Partner manager: written cause and service-level discussion, by Friday. (2) Operations: alert when partner timeouts pass 20% for 10 minutes. (3) Mobile team: show "bank transfers are interrupted" automatically.  
> **Limits.** The data shows *that* the partner did not answer, not *why*.

Notice the last line. A professional says what the data does **not** show.

## 5. Five traps with numbers

1. **Incomplete day.** Today at 09:00 always looks like a decline. `analyse.py` removes the last day.
2. **Average hides people.** Average 3 s can mean "everybody 3 s" or "95% 1 s and 5% 41 s". Use p50 and p95.
3. **Average of averages.** Shop A: 10 payments, average 100. Shop B: 990 payments, average 10. The true average is 10.9, not 55.
4. **Percent without a number.** "+100%" can mean from 1 to 2.
5. **Simpson's paradox.** The total success rate can fall although it rises in every product, because the *mix* moved to a weaker product. Always look one level deeper.

## 6. Business intelligence and data platforms

- **OLTP** (online *transaction* processing): many small writes. The payment database.
- **OLAP** (online *analytical* processing): few large reads. The **data warehouse**.
- **ETL / ELT:** extract, transform, load. A nightly job moves the data.
- **Star schema:** one *fact* table (transactions) with *dimension* tables around it (date, customer, merchant, channel).
- **BI tools:** Power BI, Tableau, Metabase, Superset, Grafana. The tool is less important than one agreed definition for each number. Keep a **metric dictionary**: name, definition, SQL, owner.

# Part B. Database optimization

> All labs in this part create a separate schema `lab` in `mm_training`. Cleanup: `DROP SCHEMA lab CASCADE;` It removes only the lab. On a real system, each of these changes needs a DBA and a change approval.

## 7. Partitioning (lab O1)

**One sentence:** partitioning splits one logical table into physical pieces, usually by time.

> **Analogy.** A cabinet with one drawer per month. To find June, you open one drawer. To throw January away, you remove a drawer, and you do not pick 10 million papers one by one.

**Tested output:**

```
   partition    | count 
----------------+-------
 lab.txn_202603 |  1559
 lab.txn_202604 | 11832
 lab.txn_202605 | 14117
 lab.txn_202606 | 15732

 Aggregate (actual rows=1 loops=1)
   ->  Seq Scan on txn_202606 txn (actual rows=15732 loops=1)
         Filter: ((created_at >= '2026-06-01 ...') AND (created_at < '2026-07-01 ...'))
```

Only the June partition was opened. This is **partition pruning**. When the filter was `to_char(created_at,'YYYY-MM') = '2026-06'`, the plan scanned *all* partitions, because the function hides the date.

| Good reasons | Bad reasons |
|---|---|
| Fast removal of old months (`DETACH`, then archive) | "The table has 2 million rows." An index is enough |
| Most queries ask for a period | Queries search by customer over all time |
| Vacuum and index work in smaller pieces | You hope that everything becomes faster |

**Costs:** the partition key must be part of every primary and unique key. So `external_ref` alone is no longer unique over all partitions. For payments this is serious: keep the idempotency key in its own, unpartitioned table. **Create future partitions automatically**, and alarm if rows arrive in the DEFAULT partition.

## 8. Materialized views (lab O2)

A **view** is a stored question. A **materialized view** is a stored *answer*. It is quick but old.

```sql
CREATE MATERIALIZED VIEW lab.daily AS SELECT created_at::date AS day, txn_type, count(*) AS n, ... GROUP BY 1, 2;
CREATE UNIQUE INDEX ON lab.daily (day, txn_type);
REFRESH MATERIALIZED VIEW CONCURRENTLY lab.daily;      -- readers are not blocked, needs the unique index
```

Write the time of the last refresh on every dashboard. Never use a materialized view to decide if a customer has enough money.

## 9. Triggers and procedures (labs O3, O4)

A **trigger** runs automatically when data changes. In lab O3, one `UPDATE` of a balance wrote this row without help from the application:

```
   who    | wallet_id | old_balance | new_balance 
----------+-----------+-------------+-------------
 postgres |      1803 |     4752.77 |     4753.77
```

**Good use:** audit. **Bad use:** business logic that nobody finds later. A superuser can disable triggers, so important audit data must also leave the server.

A **procedure** can commit in the middle of its work, a function cannot. Lab O4 deletes old log rows in batches:

```
NOTICE:  deleted 39921 rows in 8 batches
```

**Why batches?** One `DELETE` of 40 million rows holds locks for a long time, produces a huge amount of WAL, delays the replica, and if it fails after two hours, it starts from zero. Never delete ledger data at all. Archive it by the legal retention period **[CONFIRM]**.

## 10. Migrations without downtime (lab O5)

A **migration** is a versioned change of the schema. Tools such as Flyway, Liquibase or Alembic run each numbered file once and remember it.

**The danger:** `ALTER TABLE` needs a strong lock. If a long report holds the table, the `ALTER` waits, and *all new payments wait behind the ALTER*. One harmless command stops the platform.

**Rules**

1. `SET lock_timeout = '2s';` It is better if the migration fails than if payments wait.
2. **Expand and contract:** add the new column → the application writes both → backfill in batches → read the new one → later remove the old one. Between the steps, the old and the new application version both work. This makes a rollback possible.
3. A mandatory column in seven small steps is in `01_optimization_lab.sql`. The key is `CHECK ... NOT VALID` (instant) and then `VALIDATE CONSTRAINT` (reads, but allows writes).
4. `CREATE INDEX CONCURRENTLY` for large tables. If it fails, it leaves an INVALID index that must be removed.
5. Test with a copy that has the *size* of production.

## 11. Isolation levels (lab O6)

**Isolation** says what a transaction can see of other transactions that run at the same time.

**The business rule in the lab:** a customer has two wallets with 100 each. Together they must not go below 0. Two sessions each check the total (200) and take 150 from *their own* wallet.

**Tested output:**

```
== READ COMMITTED
final total: -100
== REPEATABLE READ
final total: -100
== SERIALIZABLE
ERROR:  could not serialize access due to read/write dependencies among transactions
HINT:  The transaction might succeed if retried.
final total: 50
```

Both sessions did everything "right", and the rule was broken. This is called **write skew**. Only SERIALIZABLE noticed it, and one session had to repeat.

| Level | Protects against | Price |
|---|---|---|
| READ COMMITTED (default in PostgreSQL) | Reading uncommitted data | Two reads in one transaction can differ |
| REPEATABLE READ | A changing picture during a report | Update conflicts end with an error |
| SERIALIZABLE | Write skew too | The application must repeat failed transactions |

MySQL InnoDB uses REPEATABLE READ by default, and its behaviour with locks is different. **Practical answer for wallets:** lock the rows on which the decision depends (`SELECT ... FOR NO KEY UPDATE`), or keep the rule in *one* row. Then READ COMMITTED is sufficient.

## 12. Replication and failover (lab O7)

`03_replication_lab.sh` builds a primary and a standby in a private directory. **Tested output (shortened):**

```
primary sees: streaming|async|0
standby is in recovery: t, rows: 1000
ERROR:  cannot execute INSERT in a read-only transaction
4. a mistake is replicated too ... standby rows: 900
5. pause the replay, write, look at the lag ... lag in bytes: 1797296
after resume: 28900 rows
6. the primary dies, the standby is promoted ... writable after 160 ms, rows: 28901
```

**Four lessons**

1. The DELETE of 100 rows arrived at the standby at once. **A replica is not a backup.**
2. Lag means: a customer who reads from the replica sees an old balance.
3. 160 ms is only the technical promotion on an idle lab. In reality, detection, decision and reconnecting the applications take most of the time. Measure the complete time in a test.
4. After a failover, the old primary may **never** start again as it was. Two primaries that both accept payments are called *split brain*. Cluster managers such as Patroni prevent it with a lock that only one node can hold.

**Asynchronous** replication can lose the last transactions when the primary dies. **Synchronous** replication does not lose confirmed transactions, but every payment waits for the standby, and with only one standby, its failure stops all writes. Two standbys and `ANY 1` is a common compromise.

## 13. Connection pooling (lab O8)

Each PostgreSQL connection is a process with its own memory. A **pool** keeps a few connections open and lends them.

> **Analogy.** A bank has 5 counters and 200 customers. They wait in one line. Building 200 counters would not make the bank faster.

**Tested output,** 40 clients, a new connection for every query, 6 seconds:

```
port 5432 (direct):    tps = 184   latency average = 217 ms
port 6432 (PgBouncer): tps = 258   latency average = 155 ms
```

The gain is only 40%, because the password check of each new client connection still costs time. The more important effect is not visible in the speed: PostgreSQL had **at most 5** connections instead of 40. Applications should also keep their connections open.

**Pool size:** begin with about 2 × processor cores for the *whole* database, then measure. Ten application servers with 50 connections each are 500, and this is usually far too many.

**Limits of transaction mode:** session settings, session advisory locks and `LISTEN` do not work as expected. Prepared statements need support in the PgBouncer version and configuration. Read the release notes.

## 14. Redis (lab O9)

**Redis** keeps data in memory, as key and value. It is very quick, and it is **not** the place for the ledger.

**Tested output:**

```
1. cache-aside for a price table
   ('0.5%', 'from database, stored for 2 s')
   ('0.5%', 'from cache')
   ('0.5%', 'from database, stored for 2 s') (expired)
2. rate limit: at most 5 login attempts per minute
   [True, True, True, True, True, False, False]
3. one-time code: valid once, for a short time
   first use: 481516 | second use: None
4. memory limit: what happens when Redis is full?
   noeviction, after 3586 keys: OOM command not allowed when used memory > 'maxmemory'.
   allkeys-lru: writes work, evicted keys: evicted_keys:5001
```

**The lesson of number 4:** with `noeviction`, a full Redis stops logins. With `allkeys-lru`, it silently throws away *sessions*. So use separate instances: one for the cache (eviction allowed) and one for sessions and codes (alarm at 75% memory).

**Dangerous commands on a real system:** `KEYS *` (blocks everything, use `SCAN`), `FLUSHALL` (deletes everything), `MONITOR` (slow, and shows secrets).

**Other data stores you may meet:** MongoDB (documents), Cassandra (very many writes, many nodes), Elasticsearch or OpenSearch (search, logs), Kafka (a log of events, not a database), Huawei GaussDB (a public product family; check which edition and mode you have **[CONFIRM]**).

## 15. The order of optimization

1. **Measure.** Which query costs the most *in total* (calls × time)? `pg_stat_statements` shows it.
2. **Do less.** Does the report really need five years every minute?
3. **Rewrite** the query. **4. Index.** **5. Statistics and configuration.** **6. Cache or materialized view.** **7. Replica for reports.** **8. Partitioning.** **9. Bigger server.** **10. Several databases (sharding).**

Each step costs more and is harder to undo than the one before. Many teams start with step 9, because it needs no thinking.

# B9. Inside: how the database chooses

![From the SQL text to the pages](../assets/in_planner.svg)

**The planner is a calculator.** It does not try the ways. It **estimates** rows with statistics (`ANALYZE`), multiplies with costs, and takes the cheapest number. So a bad plan is mostly a bad *estimate*.

**Look for the first wrong estimate.** In `EXPLAIN (ANALYZE, BUFFERS)` compare *estimated rows* with *actual rows*, from the inside to the outside. A factor above 10 is your suspect. Everything above it is only a consequence.

| Why is the estimate wrong? | Repair |
|---|---|
| Statistics are old after a big import | `ANALYZE table` |
| Two columns depend on each other (city and region) | `CREATE STATISTICS ... (dependencies)` |
| A function around the column | Expression index, or change the condition |
| A very uneven value (`status = 'PENDING'` is 0.1 %) | Partial index |

**Why is the index not used?** Because reading 30 % of a table by index means jumping. Reading everything in order is cheaper. For a small table it is the same. That is correct, not a fault.

**Why does the table grow without new rows?** Each `UPDATE` writes a new row version and leaves the old one (MVCC, multi-version concurrency control). `VACUUM` makes the place usable again. One transaction that is open for hours stops this cleaning **in the whole database**.

> **Memory sentence.** *Wrong estimate, wrong plan. Find the first lie.*

**Expert questions**

1. *The same query is fast in `psql` and slow in the application. Why?* Other parameters, a generic plan of a prepared statement, another `search_path` or settings, or it waits for a lock. Use `auto_explain` or `pg_stat_statements`, do not guess.
2. *Is a new index free?* No. It slows down each insert, needs space and memory, and can prevent HOT updates (updates without index work). Delete unused indexes (`idx_scan = 0` over a full month).
3. *Is a report correct because the query has no error?* No. Compare with a second way: ledger against transactions, and yesterday's closed total against today's calculation of yesterday.

# Revise and prove it

**Memory: V-C-T-S-R for analysis** *(Validate, Clean, Transform, Show, Recommend)*, and "**Replica ≠ backup, cache ≠ truth, average ≠ customer**".

**Interview questions with reasoning**

1. *Revenue fell by 12% yesterday. What do you do?* First I check the data: is the day complete, and did all jobs run? Then I compare with the same weekday. Then I split by product, channel, region and hour until the change is in one place. Only then do I search for a reason, and I ask what changed at that hour.
2. *A report blocks payments. Three solutions?* Now: pause the report. This week: run it on a replica. Long term: a materialized view or warehouse, and `statement_timeout` for the report user.
3. *When would you choose SERIALIZABLE?* When a rule covers several rows and cannot be moved into one row, the load is moderate, and the application can repeat. I prefer explicit locks for hot wallets, because repeated conflicts reduce the throughput.
4. *Your replica is 20 minutes behind. Reasons?* A long query on the standby that conflicts with the replay, a slow disk or network, a very large transaction on the primary, or a stopped receiver. I look at `pg_stat_replication`, and I send the readers to the primary only if it has enough reserve.

**Practice.** (1) Add a check to `analyse.py`: "more than 1% of the rows have the same second". Which problem would it find? (2) Which index supports "last 10 transactions of a wallet"? (3) Why did `COUNT(*)` on the materialized view give a different result than on the table?

*Answers:* (1) A batch job or a time-stamp error. (2) `(src_wallet_id, created_at DESC)`. (3) New rows after the last refresh.

**Assessment (3 hours).** Choose a new question from Document 25. Deliver: the quality check, one SQL query, one chart, and a recommendation of at most 120 words with its limits. A colleague must be able to repeat it. *Pass:* the numbers agree with an independent SQL query.

# References

- PostgreSQL 16: [table partitioning](https://www.postgresql.org/docs/16/ddl-partitioning.html), [transaction isolation](https://www.postgresql.org/docs/16/transaction-iso.html), [materialized views](https://www.postgresql.org/docs/16/rules-materializedviews.html), [ALTER TABLE](https://www.postgresql.org/docs/16/sql-altertable.html)
- pandas user guide: <https://pandas.pydata.org/docs/user_guide/>
- PgBouncer, features and pool modes: <https://www.pgbouncer.org/features.html>
- Redis, key eviction: <https://redis.io/docs/latest/develop/reference/eviction/>
