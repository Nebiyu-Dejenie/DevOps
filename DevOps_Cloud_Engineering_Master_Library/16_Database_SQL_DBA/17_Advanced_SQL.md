---
title: "SQL: Beginner to Advanced, with a Mobile Money Database"
subtitle: "Document 17"
---

# Start here

You learn SQL by writing it. Every query in this guide runs on the training database in `labs/training_db`. It holds a fictional mobile money business: 2,000 customers, 120 merchants, 43,240 transactions over 90 days, and **deliberate faults** for you to find.

**Build it once** (PostgreSQL 14 or newer; tested on 16.16):

```bash
cd labs/training_db
./load_postgresql.sh          # creates the database mm_training
psql -d mm_training           # \dt lists the tables, \d transactions describes one
```

> **The training clock.** "Today" is always 30 June 2026, so your results equal the ones printed here. The functions `training_today()` and `training_now()` return it. On a real system use `current_date` and `now()`.

> **Production rule.** Start every investigation with `BEGIN TRANSACTION READ ONLY;` or use a read-only account (Document 18). Then a wrong command cannot change money.

![Training database](../assets/mm_schema.svg)

# Level 1. Beginner

## 1. Tables, keys and relationships

**One sentence:** a relational database keeps facts in tables and connects them with keys.

**Analogy:** a table is a spreadsheet with strict rules. A **primary key** is the national ID of a row: unique and never empty. A **foreign key** is a reference to another row's ID, and the database refuses a reference to something that does not exist.

| Term | Meaning | Example |
|---|---|---|
| Row / column | One fact / one property | One payment / its amount |
| Primary key (PK) | Unique identifier | `transactions.txn_id` |
| Foreign key (FK) | Link to another table | `payments.merchant_id` |
| Constraint | A rule the database enforces | `CHECK (amount > 0)` |
| `NULL` | "Unknown", not zero and not empty text | `completed_at` of a pending payment |

## 2. SELECT, WHERE, ORDER BY, LIMIT

```sql
SELECT external_ref, amount, status, created_at      -- which columns
FROM   transactions                                  -- from where
WHERE  status = 'FAILED' AND amount >= 1000          -- which rows
ORDER  BY created_at DESC                            -- newest first
LIMIT  10;                                           -- only ten
```

**The database does not run it in the order you write it:**

![Order of execution](../assets/sql_order.svg)

This explains two common errors: you cannot use a column alias in `WHERE` (SELECT has not happened yet), and you cannot use `count(*)` in `WHERE` (grouping has not happened yet, so use `HAVING`).

**More filters:** `IN ('A','B')`, `BETWEEN 1 AND 5` (both ends included), `LIKE 'MM2606%'`, `IS NULL`, `DISTINCT` (removes duplicates from the result).

**Three beginner traps**

1. `WHERE failure_code = NULL` never finds anything. Write `IS NULL`.
2. `a OR b AND c` means `a OR (b AND c)`. Use brackets.
3. `BETWEEN '2026-06-01' AND '2026-06-30'` on a timestamp loses almost all of 30 June, because it stops at 00:00. Use the **half-open range**: `created_at >= '2026-06-01' AND created_at < '2026-07-01'`.

## 3. GROUP BY and HAVING

Grouping changes many rows into one row per group.

```sql
SELECT status, count(*) AS transactions, sum(amount) AS total
FROM   transactions
WHERE  created_at >= DATE '2026-06-24'
GROUP  BY status
HAVING count(*) > 50;          -- filter on GROUPS. WHERE filters ROWS
```

`count(*)` counts rows. `count(column)` skips NULL. `avg()` ignores NULL too.

# Level 2. Intermediate

## 4. Joins

A join combines rows of two tables that belong together.

| Join | Keeps | Typical question |
|---|---|---|
| `INNER JOIN` | Only pairs that match | Payments with their merchant |
| `LEFT JOIN` | All left rows, with NULL where nothing matches | Merchants **without** payments |
| `RIGHT JOIN` | The mirror of LEFT (rarely used: change the table order) | |
| `FULL JOIN` | Everything from both sides | Reconciliation: our list against the bank's list |

```sql
-- Merchants with no successful payment in the last 7 days
SELECT m.merchant_id, m.name
FROM   merchants m
LEFT   JOIN (payments p JOIN transactions t
             ON t.txn_id = p.txn_id AND t.status = 'SUCCESS'
                AND t.created_at >= training_today() - 7)
       ON p.merchant_id = m.merchant_id
WHERE  p.payment_id IS NULL;
```

**Trap 1: a condition in the wrong place.** If you move `t.status = 'SUCCESS'` from `ON` to `WHERE`, the rows with NULL disappear and your LEFT JOIN becomes an INNER JOIN.

**Trap 2: fan-out.** If you join one transaction to its four ledger entries and then `sum(t.amount)`, each amount is counted four times. **Always check the row count before and after a join.** This is the most common reason for wrong financial reports.

## 5. Subqueries, EXISTS and CTEs

A **CTE** (Common Table Expression, `WITH`) gives a name to a step, so a long query reads like a recipe:

```sql
WITH customer_total AS (
  SELECT w.customer_id, sum(t.amount) AS spent
  FROM   transactions t JOIN wallets w ON w.wallet_id = t.src_wallet_id
  WHERE  t.status = 'SUCCESS' AND w.owner_type = 'CUSTOMER'
  GROUP  BY w.customer_id)
SELECT c.customer_id, c.full_name, ct.spent
FROM   customer_total ct JOIN customers c USING (customer_id)
WHERE  ct.spent > (SELECT avg(spent) FROM customer_total) * 3
ORDER  BY ct.spent DESC;
```

> **`NOT IN` and NULL:** if the subquery returns even one NULL, `NOT IN` returns *no rows at all*. Use `NOT EXISTS`.

## 6. CASE, dates and text

```sql
SELECT external_ref,
       CASE WHEN amount < 100 THEN 'small' WHEN amount < 1000 THEN 'medium' ELSE 'large' END AS size,
       date_trunc('hour', created_at)             AS hour,
       completed_at - created_at                  AS duration,
       upper(left(channel, 3))                    AS ch,
       coalesce(failure_code, '-')                AS failure   -- first value that is not NULL
FROM   transactions LIMIT 5;
```

**Time zones are a real source of errors.** "Daily total" depends on when the day starts. Agree with Finance and with each partner: which time zone, and which cut-off time? Store `timestamptz` in PostgreSQL.

**Money:** always `numeric`/`DECIMAL`, never `float`. With `float8`, `0.1 + 0.2` is `0.30000000000000004`, and your totals will not balance.

# Level 3. Advanced

## 7. Window functions

`GROUP BY` makes rows disappear. A **window function** calculates over a group but **keeps every row**.

```sql
function() OVER (PARTITION BY the_group ORDER BY the_order)
```

| Function | Answers |
|---|---|
| `row_number()` | First, second, third... in each group |
| `rank()` / `dense_rank()` | Position, with ties |
| `lag(x)` / `lead(x)` | Value of the previous / next row |
| `sum(x) OVER (... ORDER BY ...)` | Running total |
| `x / sum(x) OVER ()` | Share of the total |

```sql
-- A wallet statement with a running balance, directly from the ledger
SELECT e.created_at, t.txn_type, e.direction, e.amount,
       sum(CASE e.direction WHEN 'C' THEN e.amount ELSE -e.amount END)
         OVER (ORDER BY e.created_at, e.entry_id) AS running_balance
FROM   ledger_entries e JOIN transactions t USING (txn_id)
WHERE  e.wallet_id = 829
ORDER  BY e.created_at, e.entry_id;
```

**Top N per group:** calculate `row_number()` in a CTE and filter `WHERE rn <= 3` outside. You cannot use a window function in `WHERE`.

## 8. Transactions and ACID

```sql
BEGIN;
UPDATE wallets SET balance = balance - 100 WHERE wallet_id = 11 AND balance >= 100;
-- the application checks here: exactly 1 row changed? If not: ROLLBACK
UPDATE wallets SET balance = balance + 100 WHERE wallet_id = 12;
INSERT INTO ledger_entries ...;      -- one debit and one credit
COMMIT;                              -- all of it, or nothing
```

| Letter | Meaning | In a transfer |
|---|---|---|
| **A**tomicity | All or nothing | Money never leaves one wallet without arriving in the other |
| **C**onsistency | Rules are always true | A balance cannot be negative |
| **I**solation | Parallel work does not disturb | Two payments cannot spend the same money |
| **D**urability | After COMMIT it survives a crash | A confirmed payment is not lost |

**Isolation levels:** *Read Committed* (PostgreSQL default) sees new commits with each statement. *Repeatable Read* (MySQL InnoDB default) sees one stable picture. *Serializable* behaves as if transactions ran one after another, and the application must repeat a transaction that fails.

**The lost update.** An application reads balance 500, calculates 500 − 100, and writes 400. Two requests do it at the same time: both write 400, and 100 is lost. **Correct:** let the database calculate (`balance = balance - 100`) or lock first (`SELECT ... FOR UPDATE`).

# Level 4. Business questions

## 9. Twelve questions and their meaning

File: `labs/training_db/business_queries.sql`. **Write each query yourself first**, then compare. All output below is **tested**.

```
Q01 How many customers registered today?
 registered_today 
------------------
                9
(1 row)

Q02 How many active wallets exist? (open vs really used in the last 30 days)
 open_customer_wallets | used_last_30_days 
-----------------------+-------------------
                  1897 |              1864
(1 row)

Q03 What is the total transaction volume (count) and value (money), by type?
     txn_type      | volume | value_etb  
-------------------+--------+------------
 MERCHANT_PAYMENT  |   9585 | 5188985.00
 P2P               |   9194 | 5002936.00
 DEPOSIT           |   8380 | 4494795.00
 WITHDRAWAL        |   5413 | 2906181.00
 BILL_PAYMENT      |   3367 | 1848100.00
 LOAN_DISBURSEMENT |    297 | 1274000.00
 BANK_TRANSFER     |   2266 | 1202737.00
 LOAN_REPAYMENT    |    530 |  637200.00
(8 rows)

Q04 How many transactions failed in the last 7 days, and why?
    failure_code    | failed | pct_of_failures 
--------------------+--------+-----------------
 PARTNER_TIMEOUT    |    177 |            54.3
 INSUFFICIENT_FUNDS |     87 |            26.7
 WRONG_PIN          |     32 |             9.8
 LIMIT_EXCEEDED     |     20 |             6.1
 SYSTEM_ERROR       |     10 |             3.1
(5 rows)

Q05 Which 5 merchants have the highest transaction volume?
 merchant_id |         name         | payments | value_etb 
-------------+----------------------+----------+-----------
           1 | Pharmacy Shop 001    |     1416 | 745435.00
           2 | Grocery Shop 002     |      796 | 419512.00
           3 | Electronics Shop 003 |      612 | 313634.00
           4 | Grocery Shop 004     |      465 | 248538.00
           5 | Pharmacy Shop 005    |      368 | 202295.00
(5 rows)

Q06 What are the daily payment totals (last 7 days, days without payments included)?
    day     | payments | value_etb 
------------+----------+-----------
 2026-06-24 |      175 |  94705.00
 2026-06-25 |      165 |  93301.00
 2026-06-26 |      162 |  98521.00
 2026-06-27 |      164 |  98041.00
 2026-06-28 |      175 | 100026.00
 2026-06-29 |      183 | 111125.00
 2026-06-30 |      132 |  72618.00
(7 rows)

Q07 How many loan repayments are overdue, and by how much?
   age_bucket    | overdue_instalments | outstanding_etb 
-----------------+---------------------+-----------------
 1. 1-7 days     |                  14 |        13230.00
 2. 8-30 days    |                  40 |        47250.00
 3. over 30 days |                  48 |        56700.00
(3 rows)

Q08 What is the daily revenue from transaction fees (last 7 days, net of reversals)?
    day     | net_fee_etb 
------------+-------------
 2026-06-24 |      991.12
 2026-06-25 |      816.75
 2026-06-26 |     1048.93
 2026-06-27 |      742.86
 2026-06-28 |      807.60
 2026-06-29 |      949.88
 2026-06-30 |      524.79
(7 rows)

Q09 Which transactions look duplicated (same payer, payee and amount within 60 seconds)?
  previous_ref   |  external_ref   | src_wallet_id | dst_wallet_id | amount |   gap    
-----------------+-----------------+---------------+---------------+--------+----------
 MM2604050001375 | MM2604050001376 |           803 |          2055 | 204.00 | 00:00:42
 MM2604150005042 | MM2604150005043 |          1396 |          2005 | 112.00 | 00:00:13
 MM2604220008247 | MM2604220008248 |           439 |          2006 |  24.00 | 00:00:21
 MM2604270010107 | MM2604270010108 |           444 |          2016 | 141.00 | 00:00:03
 MM2605020012255 | MM2605020012256 |          1935 |          2030 | 330.00 | 00:00:05
 MM2605070014283 | MM2605070014284 |            58 |          2014 | 790.00 | 00:00:20
 MM2605070014426 | MM2605070014427 |           667 |          2043 | 186.00 | 00:00:28
 MM2605240021974 | MM2605240021976 |           932 |          2056 | 354.00 | 00:00:21
 MM2605250022468 | MM2605250022469 |          1508 |          2039 | 620.00 | 00:00:22
 MM2606060028248 | MM2606060028249 |           115 |          2011 | 412.00 | 00:00:23
 MM2606180034543 | MM2606180034544 |          1701 |          2033 | 270.00 | 00:00:11
 MM2606250038366 | MM2606250038367 |          1042 |          2039 | 219.00 | 00:00:29
(12 rows)

Q10 Which transactions are stuck in PENDING (older than 30 minutes)?
   txn_type    | stuck | value_etb |         oldest         
---------------+-------+-----------+------------------------
 BANK_TRANSFER |    18 |  17726.00 | 2026-06-25 22:23:38+03
(1 row)

Q11 Which bank transfers need reconciliation (last 7 completed days)?
                    result                     | items | value_etb 
-----------------------------------------------+-------+-----------
 amount differs                                |     4 |   1222.00
 at partner, missing in our system             |     3 |   1500.00
 ok (failed on our side only)                  |   160 |  77723.00
 ok (matched)                                  |   182 |  90084.00
 ours PENDING, not at partner                  |     6 |   3798.00
 ours SUCCESS, missing at partner              |     5 |   1850.00
 status differs: ours FAILED, partner SUCCESS  |     7 |   2993.00
 status differs: ours PENDING, partner SUCCESS |    10 |   6924.00
(8 rows)

Q12 How does activity compare: June against May?
  month  | volume | value_etb  | value_change_pct 
---------+--------+------------+------------------
 2026-05 |  13264 | 7718939.00 |                 
 2026-06 |  14661 | 8588135.00 |             11.3
(2 rows)
```

### What the business must understand, and how to validate it

| # | Definition to agree first | How to validate |
|---|---|---|
| Q01 | "Registered" or "completed identity check"? Which time zone? | Compare with the onboarding system |
| Q02 | *Open* (1,897) is not *used*. Managers often want the 30-day active number | Take 5 wallets and check their last transaction by hand |
| Q03 | Volume = count, value = money. Do not mix them. Reversals and opening balances are excluded | The sum of all types equals a query without GROUP BY |
| Q04 | Customer reasons (wrong PIN) and technical reasons (timeout) need different owners | Failed + successful + pending + reversed = all |
| Q05 | By count or by value? Refunded payments excluded? | Compare one merchant with its settlement report |
| Q06 | `generate_series` keeps days with zero. A missing day in a chart looks like "no problem" | 30 June is lower because the day ends at 18:00 in the data |
| Q07 | Days overdue and *outstanding* amount, not the loan total | Total overdue = 102 instalments. Count them without the CASE |
| Q08 | Net of reversed fees. From the **ledger**, not from `transactions.fee` | Compare with the finance system |
| Q09 | "Same amount within 60 seconds" is a **suspicion**, not proof. A customer can buy two equal coffees | Ask for the order numbers before a refund |
| Q10 | "Stuck" needs a limit. Here 30 minutes, agreed per partner | Ask the partner for the final status |
| Q11 | See Document 24. A status difference means a customer's money may be in the wrong place | Matched + exceptions = all items |
| Q12 | Compare equal periods. May has 31 days and June has 30, and the last day is not complete | Compare the daily average too |

**From number to recommendation.** *Q04: 54.3% of the week's failures are `PARTNER_TIMEOUT`.* Query C6 (next chapter) shows that they fall in one hour. A weak report says "177 timeouts". A strong report says: *"On 24 June between 14:00 and 15:00, the partner bank did not answer. 159 of 205 transactions failed (77.6%). Outside this hour the failure rate was normal. We ask the bank for a root cause and propose an automatic alert when more than 20% fail within 10 minutes."*

## 10. Financial integrity checks

File: `labs/training_db/integrity_checks.sql`. **Tested output:**

```
C1 Transactions whose debits and credits do not balance (must be 0 rows)
 txn_id | imbalance 
--------+-----------
(0 rows)

C2 Wallets whose stored balance differs from their ledger
 wallet_id | stored  | from_ledger | difference 
-----------+---------+-------------+------------
       829 | 3866.10 |     3916.10 |     -50.00
      1336 | 2585.00 |     2435.00 |     150.00
      1803 | 4752.77 |     2252.77 |    2500.00
(3 rows)

C3 Successful transactions with no ledger entries, or failed ones that moved money
 txn_id | status | entries 
--------+--------+---------
(0 rows)

C4 Settlement rows that do not equal the successful payments of that day
 settlement_id | merchant_id | business_date | settled | should_be 
---------------+-------------+---------------+---------+-----------
           611 |          45 | 2026-04-12    | 1803.00 |   1903.00
          4209 |          58 | 2026-06-07    |  318.00 |    418.00
(2 rows)

C5 Who touched the wallets found in C2?
   actor    |        action         | wallet_id |       created_at       
------------+-----------------------+-----------+------------------------
 ops_user_7 | MANUAL_BALANCE_UPDATE |       829 | 2026-06-21 13:00:00+03
 ops_user_7 | MANUAL_BALANCE_UPDATE |      1336 | 2026-06-26 13:00:00+03
 ops_user_7 | MANUAL_BALANCE_UPDATE |      1803 | 2026-06-26 13:00:00+03
(3 rows)

C6 Hours with an unusual failure rate (more than 20%, at least 20 transactions)
          hour          | total | failed | failed_pct |   main_reason   
------------------------+-------+--------+------------+-----------------
 2026-06-24 14:00:00+03 |   205 |    159 |       77.6 | PARTNER_TIMEOUT
(1 row)
```

**Reading the result**

- **C1 and C3 return no rows.** The double-entry ledger is complete: each debit has a credit.
- **C2:** three wallets have a stored balance that the ledger cannot explain. The *ledger* is the truth, because each entry has a transaction behind it.
- **C5** shows a cause: a person changed the balances by hand, outside the ledger. This is a **control failure**, not only a data error. **Do not correct the balance yourself.** Report it to your manager and to security or audit, and preserve the evidence. An approved correction is a new *adjustment transaction*, never an `UPDATE`.
- **C4:** two merchants received 100 too little.
- **C6:** the partner outage is visible in a single query. This is a good candidate for an automatic alert.

## 11. Danger zone: commands that change data

| Command | Risk |
|---|---|
| `UPDATE` / `DELETE` without `WHERE` | Every row changes |
| `DROP`, `TRUNCATE` | The table or its content is gone |
| `ALTER TABLE` | Can lock a busy table and stop all payments |
| `CREATE INDEX` | Blocks writes. In production PostgreSQL use `CREATE INDEX CONCURRENTLY` |

**Procedure for an approved data correction:** (1) ticket and approval, (2) `SELECT` with the same `WHERE` and note the row count, (3) save those rows, (4) `BEGIN;`, (5) run the change, (6) the row count must be the **same as in step 2**, (7) check the result, (8) `COMMIT` or `ROLLBACK`, (9) a second person watches all of it.

# Level 5. Speed

## 12. Read an execution plan

`EXPLAIN` shows the plan. `EXPLAIN (ANALYZE, BUFFERS)` **really runs the query**, so never use it with `UPDATE` or `DELETE` unless you are inside a transaction that you roll back.

File: `labs/dba/tuning_lab.sql`. Question: the last ten payments of one wallet. **Tested output** (shortened):

```
=== 1. Customer statement query, no index
                          QUERY PLAN                           
---------------------------------------------------------------
 Limit (actual rows=10 loops=1)
   Buffers: shared hit=843
   ->  Sort (actual rows=10 loops=1)
         Sort Key: created_at DESC
         Sort Method: quicksort  Memory: 26kB
         Buffers: shared hit=843
         ->  Seq Scan on transactions (actual rows=15 loops=1)
               Filter: (src_wallet_id = 829)
               Rows Removed by Filter: 43225
               Buffers: shared hit=840
 Execution Time: 3.687 ms

=== 2. Same query, with the composite index
                                     QUERY PLAN                                     
------------------------------------------------------------------------------------
 Limit (actual rows=10 loops=1)
   Buffers: shared hit=13 read=2
   ->  Index Scan using ix_txn_src_created on transactions (actual rows=10 loops=1)
         Index Cond: (src_wallet_id = 829)
         Buffers: shared hit=13 read=2
 Execution Time: 0.056 ms
```

**Without the index** PostgreSQL read all 43,240 rows (`Rows Removed by Filter: 43225`) and 840 pages. **With it** it read 10 rows and 15 pages. The time fell from 3.7 ms to 0.06 ms. With 40 million rows, this is the difference between milliseconds and many seconds.

**Read a plan from the inside to the outside, and ask:**

1. Is there a `Seq Scan` on a big table that removes most rows? → an index can help.
2. Are the *estimated* and *actual* rows very different? → old statistics: run `ANALYZE`.
3. Does a `Sort` say `Disk`? → `work_mem` is too small, or an index can give the order.
4. Is `loops=` very high? → a nested loop runs too often.

## 13. Index rules

- **Composite index:** first the columns with `=`, then the range or sort column. `(src_wallet_id, created_at)` serves "this wallet, newest first". It does not help a search by `created_at` alone.
- **Do not hide the column in a function.** `created_at::date = '2026-06-24'` must read the whole index. The half-open range jumps directly to the day. The lab shows both plans.
- **Partial index** for a small group: `... WHERE status = 'PENDING'` used 16 kB instead of 1312 kB.
- **Each index has a price:** every insert must update it. Find unused ones in `pg_stat_user_indexes` (`idx_scan = 0`), but check replicas and month-end reports before you remove anything.
- PostgreSQL does **not** create an index for a foreign key automatically. MySQL InnoDB does.

## 14. PostgreSQL and MySQL: the differences you will feel

`labs/mysql` loads the same data into MySQL 8 (tested on 8.0.46). The results for Q01, Q09 and C2 were the same.

| Topic | PostgreSQL | MySQL 8 |
|---|---|---|
| Conditional count | `count(*) FILTER (WHERE x)` | `SUM(x)` or `SUM(CASE ...)` |
| `FULL JOIN` | Yes | No: `LEFT JOIN ... UNION ALL` of the right-only rows |
| Seconds between times | `b - a` gives an interval | `TIMESTAMPDIFF(SECOND, a, b)` |
| Cut to the hour | `date_trunc('hour', t)` | `DATE_FORMAT(t, '%Y-%m-%d %H:00')` |
| Text comparison | Case-sensitive | Normally **not** case-sensitive (depends on the collation) |
| DDL inside a transaction | Can be rolled back | Commits automatically |
| Default isolation | Read Committed | Repeatable Read |
| Reserved words differ | `AS stored` works | `AS stored` is a **syntax error** (found in this lab) |

**Oracle in short:** `FETCH FIRST 10 ROWS ONLY`, `NVL()`, `SYSDATE`, and an empty string **is** `NULL`. See Document 18.

## 14A. Design tables: normal forms, and when not to use SQL

**One sentence:** normalisation means that each fact is stored in exactly **one** place.

**Analogy.** If ten people keep their own copy of a phone list, a new number must be corrected ten times, and one person forgets it. One shared list has one correction.

| Form | Rule in simple words | Broken when |
|---|---|---|
| First (1NF) | One value in each field | A column contains `coffee, sugar` |
| Second (2NF) | Each column depends on the **whole** key | In (payment, product) you also store the payment date |
| Third (3NF) | Each column depends on **nothing but** the key | The payment row contains the city of the shop |

**Relationships:** one to many → the "many" side carries the foreign key. Many to many → a table between them (`pay_item`). One to one → usually the same table, or a separate one for optional or secret data.

Lab: `psql -d mm_training -f labs/training_db/normalization_lab.sql`. **Tested output** (PostgreSQL 16, shortened):

```text
=== 2. Problem: one shop, two spellings, two totals
 Jima   |  60.00
 Jimma  | 200.00
=== 3. Problem: delete one payment, lose the shop
 shops_named_abay: 0
=== 4. Three normal forms: each fact in one place
 Abay Books | Bahir Dar | 300.00
 Kaffa Shop | Jimma     | 260.00
=== 5. Proof that nothing was lost
 flat_sum 560.00 | new_sum 560.00 | payments_with_coffee 2
=== 6. The database now refuses nonsense
ERROR:  insert or update on table "pay" violates foreign key constraint "pay_shop_id_fkey"
```

**When to store a fact twice on purpose** (denormalisation): (1) history, for example the fee **at the time** of the payment; (2) reports, as a prepared table that can be built again; (3) a very hot total, with a check against the ledger. Write down which copy is the truth.

**Relational or not?**

| Kind | Examples | Strong at | Weak at | In mobile money |
|---|---|---|---|---|
| Relational | PostgreSQL, Oracle, MySQL, GaussDB | Rules, transactions, any question | Spreading writes over many servers | Ledger, wallets, customers |
| Key-value | Redis | Very fast by key | Questions without the key | Sessions, limits, one-time codes |
| Document | MongoDB | Changing structure | Relations between documents | Forms, product descriptions |
| Search | OpenSearch, Elasticsearch | Text search | Exact truth, transactions | Logs |
| Wide column | Cassandra, HBase | Huge numbers of writes | Joins, free questions | Event history |
| Time series | Prometheus | Numbers over time | Single business records | Monitoring |

**Rule:** money lives in the relational database. The others hold copies that you may lose and build again.

# Revise and prove it

## 15. Memory notes

- Order of execution: **F**rom, **W**here, **G**roup, **H**aving, **S**elect, **O**rder, **L**imit: *"**F**riendly **W**hales **G**ladly **H**elp **S**mall **O**ctopuses **L**augh."*
- WHERE filters rows, HAVING filters groups.
- `ON` decides what matches, `WHERE` decides what stays.
- Half-open ranges for time. `numeric` for money. The ledger is the truth.

## 16. Exercises (write first, then look)

**Beginner.** E1: How many customers per region? E2: The five largest successful P2P transfers. E3: Which failure codes exist?

**Intermediate.** E4: Average payment value per merchant category. E5: Customers who never made a transaction as payer. E6: Failure rate per channel.

**Advanced.** E7: The top 2 merchants by value in each category. E8: For each day in June, the value and the change compared with the day before. E9: Customers whose *first* transaction failed. E10: The hour of the day with the highest average volume.

Solutions: `labs/training_db/exercise_solutions.sql`.

## 17. Interview questions with reasoning

1. *A report shows more revenue than Finance has. Where do you start?* Fan-out in a join, reversed transactions included, a different time zone or cut-off, or duplicate transactions. I compare one day and one merchant until the first difference appears.
2. *A query was fast yesterday and is slow today, with the same code.* Data volume or statistics changed the plan, or it waits for a lock. I check `pg_stat_activity` for waits first, then compare the plans.
3. *How do you stop a double payment?* An idempotency key with a UNIQUE constraint: the second request finds the first result and does not create a new payment. Checking "does it exist?" in the application alone is not enough, because two requests can check at the same moment.
4. *Is it acceptable to correct a wrong balance with UPDATE?* No. It breaks the link between ledger and balance and leaves no business record. I would create an approved adjustment transaction with a debit and a credit.

## 18. Assessment

With only the schema diagram, in 90 minutes, read-only: solve six new questions from a colleague or from Document 27 (when published); explain each definition; validate each result a second way; and make one slow query at least ten times faster, with the plans before and after as evidence.

# References

- PostgreSQL manual: Queries, Window Functions, Using EXPLAIN, Indexes: <https://www.postgresql.org/docs/16/>
- MySQL 8.0 Reference Manual: <https://dev.mysql.com/doc/refman/8.0/en/>
- Oracle Database SQL Language Reference: <https://docs.oracle.com/en/database/>
