---
title: "Database Administration: Practical Handbook"
subtitle: "Document 18 (PostgreSQL first, with MySQL and Oracle comparisons)"
---

# 1. What a DBA is responsible for

**One sentence:** a DBA (Database Administrator) keeps data **safe, correct, available and fast**, in that order.

**Analogy:** a DBA is the manager of a bank vault. First nobody may steal or lose anything. Only then do we talk about how fast the queue moves.

| Responsibility | The question you must be able to answer |
|---|---|
| Backup and recovery | "When did we last *restore* a backup, and how long did it take?" |
| Security | "Who can read customer data, and who can change it?" |
| Availability | "What happens if this server dies now?" |
| Performance | "What is normal, and what changed?" |
| Capacity | "On which date is the disk full?" |
| Change | "How do we undo this migration?" |

## First: identify what you really have

Do not assume the product. All commands here are read-only.

```bash
ss -ltnp | grep -E ':(5432|3306|1521|6379|27017|1433)\b'      # which database ports listen?
ps -eo user,pid,cmd | grep -iE 'postgres|mysqld|mariadbd|ora_pmon|redis-server|mongod' | grep -v grep
systemctl list-units --type=service | grep -iE 'postgres|mysql|maria|oracle|redis'
```

```sql
SELECT version();                      -- PostgreSQL, MySQL and MariaDB
SELECT banner FROM v$version;          -- Oracle
```

> Huawei also offers GaussDB products. Some of them use PostgreSQL-like tools and ports, but they are **not** the same as PostgreSQL. Never use a PostgreSQL maintenance procedure on GaussDB without the correct manual.

# 2. How PostgreSQL works inside

![PostgreSQL architecture](../assets/pg_arch.svg)

1. Each client connection gets its own **backend process**. So 2,000 connections mean 2,000 processes. That is why you need a **connection pooler** (PgBouncer).
2. Data pages are read into **shared buffers** (memory).
3. A change is written first to the **WAL** (Write-Ahead Log). At COMMIT the WAL is forced to disk. This gives durability.
4. Later the **checkpointer** writes changed pages to the data files.
5. An UPDATE does not overwrite the row. It creates a new version (**MVCC**, Multi-Version Concurrency Control), so readers do not block writers. Old versions become *dead rows*, and **autovacuum** removes them.

| Idea | PostgreSQL | MySQL InnoDB | Oracle |
|---|---|---|---|
| Log for crash recovery | WAL | Redo log | Online redo log |
| Log used for PITR | Archived WAL | Binary log (binlog) | Archived redo log |
| Old row versions | In the table (needs VACUUM) | Undo log | Undo tablespace |
| Memory cache | `shared_buffers` | `innodb_buffer_pool_size` | SGA buffer cache |
| Connections | Process each | Thread each | Process each (dedicated) |
| Main tool | `psql` | `mysql` | `sqlplus` / SQLcl |
| Physical backup | `pg_basebackup`, pgBackRest | Percona XtraBackup, MySQL Enterprise Backup | RMAN |
| Standard replication | Streaming WAL | Binlog replication | Data Guard |

# 3. Install and configure

```bash
sudo apt install postgresql          # Debian family: creates and starts a cluster
sudo dnf install postgresql-server && sudo postgresql-setup --initdb && sudo systemctl enable --now postgresql   # RHEL family
sudo -u postgres psql -c "SHOW config_file; "
```

**First settings to understand** (starting points for a *dedicated* server; measure afterwards):

| Setting | Start with | Why |
|---|---|---|
| `shared_buffers` | 25% of RAM | Page cache. Needs a restart |
| `effective_cache_size` | 50–75% of RAM | Only a hint for the planner |
| `work_mem` | 4–32 MB | **For each sort, in each connection.** 64 MB × 200 connections can end your memory |
| `maintenance_work_mem` | 256 MB – 1 GB | VACUUM, CREATE INDEX |
| `max_connections` | As low as possible, with a pooler | |
| `log_min_duration_statement` | `500ms` | Finds slow queries. The text can contain customer data |
| `log_lock_waits` | `on` | Shows lock problems |
| `fsync`, `synchronous_commit` | **on** | Never switch `fsync` off. In finance keep `synchronous_commit` on |

**Who may connect:** `pg_hba.conf`. The **first** matching line decides.

```
# TYPE   DATABASE   USER        ADDRESS          METHOD
local    all        postgres                     peer
hostssl  wallet     wallet_app  10.10.10.0/24    scram-sha-256
hostssl  wallet     mm_reader   10.10.99.0/24    scram-sha-256
```

Never use `trust` on a network, and never `0.0.0.0/0`. After an edit: `SELECT * FROM pg_hba_file_rules WHERE error IS NOT NULL;` and then `SELECT pg_reload_conf();`.

# 4. Users, roles, permissions

**Principle:** one role for one job. The application role owns nothing and cannot drop tables.

| Role | Rights |
|---|---|
| `wallet_owner` | Owns the schema. Used only for migrations |
| `wallet_app` | SELECT, INSERT, UPDATE on the tables it needs. **No DELETE on the ledger** |
| `mm_reader` | SELECT only: investigations and reports |
| `backup` | Only what a backup needs |
| A person's own account | Member of one of these roles. No shared passwords |

**Lab D1:** `labs/dba/readonly_role.sql`. **Tested:** the role can count customers, and an UPDATE fails:

```
 can_read
----------
     2000

ERROR:  permission denied for table wallets
```

It also has a statement limit of 30 seconds and a limit of 5 connections, so a mistake in an investigation cannot overload production.

**Audit questions for each quarter:** Who is a superuser (`\du`)? Which accounts belong to people who left? Which roles have rights they never use? Is access to personal data logged (for example with the `pgaudit` extension)?

# 5. Backup and restore

![Backup and PITR](../assets/pitr.svg)

| | Logical (`pg_dump`) | Physical (`pg_basebackup` + WAL) |
|---|---|---|
| Content | SQL objects and rows | The whole cluster, file by file |
| Restore one table? | Yes | No |
| Restore to any second? | **No**, only to the time of the dump | **Yes** (PITR) |
| Another major version? | Yes | No |
| Speed for 1 TB | Slow, especially the restore | Fast |
| Use | Small databases, migrations | **Production** |

**RPO** (Recovery Point Objective): how much data may we lose, in time? With one dump each night, the answer is *up to 24 hours of payments*. That is not acceptable for a ledger. With continuous WAL archiving it is minutes or seconds.
**RTO** (Recovery Time Objective): how long may recovery take? Only a **timed test** gives a true answer.

`pg_dump` does not include roles. Also save `pg_dumpall --globals-only`, and protect that file, because it contains password hashes.

## Lab D2: a backup that proves itself

`labs/dba/backup_verify.sh DBNAME DIRECTORY` makes a dump, writes a checksum, restores it into a temporary database, and compares the row count of each table. **Tested output:**

```
OK backup=/var/tmp/mmlab/backups/mm_training_20261225_065533.dump size=3.3M tables=18 restore=verified
```

## Lab D3: point-in-time recovery

**The story:** at 10:00 a base backup runs. At 11:00 somebody runs `DELETE FROM payments` without WHERE. You must return to one second before.

**Script:** `labs/dba/pitr_lab.sh`. It creates its own two small clusters in a temporary folder, so it cannot touch an existing database. Run it as a normal user. It takes about 6 seconds. **Tested output:**

```
1. Create a primary with WAL archiving switched on
2. Take a base backup and verify it
backup successfully verified
3. More business happens after the backup
   last good moment: 2026-12-25 06:55:34.111116+00   rows: 1500
4. The accident: DELETE without WHERE
   rows now: 0
5. Restore the backup and replay WAL up to the good moment
recovery stopping before commit of transaction 732, time 2026-12-25 06:55:35.196783+00
6. Rows in the restored cluster: 1500 (expected 1500)
PASS: recovered to just before the accident
```

**Study these lines in the script:** `archive_command` (copies each WAL file), `recovery_target_time`, `recovery.signal` (tells PostgreSQL to start in recovery), and the log line *"recovery stopping before commit of transaction ..."*, which proves where it stopped.

**In production** you restore to a **new** server, check the data, and then decide with the business: switch to it, or copy only the lost rows back. Never write over the damaged database, because it is evidence and it contains the payments that came *after* the accident.

## MySQL

```bash
mysqldump --single-transaction --routines --triggers --source-data=2 wallet | gzip > wallet.sql.gz
mysqlbinlog --stop-datetime="2026-06-24 10:59:59" binlog.000123 | mysql wallet      # replay up to a moment
```

`--single-transaction` gives a consistent copy of InnoDB tables without blocking the application. (Illustrative: these two commands were not run in this edition.)

## Lab D5: MySQL, one mistake taken out of history

`labs/mysql/replication_backup_lab.sh` starts three MySQL 8.4 servers with Docker: source **a**, replica **b** and an empty third server **r**. Each transaction has a worldwide number, the **GTID** (*Global Transaction Identifier*). So we can say later: "apply everything, except number 240".

```bash
bash 16_Database_SQL_DBA/labs/mysql/replication_backup_lab.sh
```

**Tested output** (MySQL 8.4, shortened):

```text
=== 1. replication from a to b
   rows on a and b: 200 200
   Replica_IO_Running: Yes      Replica_SQL_Running: Yes      Seconds_Behind_Source: 0
=== 2. not even the administrator can write on the replica
   ERROR 1290 (HY000) at line 1: The MySQL server is running with the --super-read-only option ...
=== 3. backup from the replica, without locking the source
=== 4. the mistake: DELETE without WHERE
   rows on a and b: 5 5   <- the replica copied the mistake
=== 5. find the mistake in the binary log
   transaction number of the DELETE: ...240
=== 6. restore into a THIRD server: backup, then the log without this one transaction
   after the backup: 200 rows
   after the log:    235  27730.00 (rows, sum). Expected 235 and 27730.00
```

Read it like this: 200 rows were in the backup, 30 came later, then the mistake, then 5 more. The third server has all 235, **without** the mistake and **without** losing the five payments after it.

| Command | Use |
|---|---|
| `SHOW REPLICA STATUS\G` | Both threads *Yes*, seconds behind, last error |
| `mysqldump --single-transaction` | Consistent copy of InnoDB tables without locking |
| `SHOW BINLOG EVENTS IN 'FILE'` | Look into the binary log (read only) |
| `mysqlbinlog --exclude-gtids=...` | The usual tool for step 6. The small Docker image does not contain it, so the lab uses replication |

**Danger.** `RESET BINARY LOGS AND GTIDS` deletes the history. It is used only on the new empty servers. In a real case the restored server is a **source of rows** for the repair. The DBA and the business decide which rows return.

# 6. Replication and high availability

![Replication](../assets/ha.svg)

| | Asynchronous | Synchronous |
|---|---|---|
| COMMIT waits for the replica? | No | Yes |
| If the primary dies | The last moments can be lost | No confirmed data is lost |
| Price | None | Each commit is slower, and commits **stop** if no synchronous replica answers. So use at least two replicas |

**Replication is not a backup.** A wrong DELETE reaches the replica in milliseconds.

**Failover** needs three things: *detect* the failure, make sure that the old primary is **really stopped** (fencing), and *move* the clients. If two servers both accept writes (**split brain**), you have two different ledgers. Tools such as Patroni (PostgreSQL), MySQL InnoDB Cluster and Oracle Data Guard with Fast-Start Failover solve this with a majority vote, so use an odd number of voters: at least three.

**Lag:** if a customer pays and then reads the balance from a delayed replica, the balance looks wrong. Read balances from the primary.

# 7. Locks and deadlocks

- A normal `SELECT` does not block an `UPDATE`. Two updates of the **same row** wait for each other.
- `ALTER TABLE` needs the strongest lock. While it *waits*, **all** later queries queue behind it, even reads. Always use `SET lock_timeout = '3s';` before a schema change on a busy table.
- **Idle in transaction** is the most common cause: an application opened a transaction, updated a row, and now waits for a partner API. *Never call an external API inside a database transaction.*

**A deadlock** is two people in a narrow corridor. Each waits for the other to move. The database notices this and cancels one of them.

## Lab D4: create and prevent a deadlock

`labs/dba/deadlock_lab.sh`. Transfer A locks wallet 100 and then 101. Transfer B locks 101 and then 100. **Tested output** (shortened):

```
--- Bad: A locks 100 then 101, B locks 101 then 100
[B] ERROR:  deadlock detected
[B] DETAIL:  Process 16149 waits for ShareLock on transaction 880; blocked by process 16150.
[B] Process 16150 waits for ShareLock on transaction 879; blocked by process 16149.
--- Good: both lock the lower wallet_id first, so one simply waits
```

**The rule for payment systems:** always lock wallets in the same order, for example the lowest ID first. The application must also be able to repeat a cancelled transaction safely, and for that it needs an idempotency key.

**In production, find who blocks whom:** `labs/dba/who_blocks_whom.sql` (read-only). To solve it, first try to end the session in the application. `pg_cancel_backend(pid)` stops the *query*. `pg_terminate_backend(pid)` ends the *session*, and its transaction is rolled back. Get approval first: it can be the end-of-day settlement job.

# 8. Daily health check

`labs/dba/healthcheck.sql`, read-only. Run it with `psql -X -d DBNAME -f healthcheck.sql`.

| # | Check | Healthy | Not healthy → next step |
|---|---|---|---|
| 1 | Uptime, role | As expected | Short uptime → *who restarted it, or did it crash?* Read the log |
| 2 | Connections | Below 80% | Pool leak? Which application has the most? |
| 3 | Transactions older than 5 minutes | 0 rows | Find the owner, chapter 7 |
| 4 | Cache hit ratio, deadlocks | Near your baseline | A sudden drop → a new query or a missing index |
| 5 | Dead rows | 0 rows | Autovacuum is blocked, or too slow for this table |
| 6 | Replication lag | Near 0, all replicas listed | Network, disk or a long query on the replica |
| 7 | `failed_count` of the archiver | Does not grow | **Urgent:** WAL collects on disk until it is full, and PITR has a gap |
| 8 | Transaction ID age | Far below 1 billion | Plan a VACUUM (FREEZE) |

Also check outside the database: free disk space, last backup result, and errors in the log since yesterday.

**Never delete files in `pg_wal` by hand.** If the disk is full, find the *reason*: a failing `archive_command`, or an unused replication slot (`SELECT slot_name, active, restart_lsn FROM pg_replication_slots`).

# 9. Slow database: the method

1. **Is it waiting or working?** `SELECT wait_event_type, wait_event, state, count(*) FROM pg_stat_activity GROUP BY 1,2,3 ORDER BY 4 DESC;` Many rows with `Lock` → chapter 7. `IO` → disk. An active session without a wait event → it uses the CPU.
2. **Which query costs most in total?** With the `pg_stat_statements` extension: order by `total_exec_time`. A query of 20 ms that runs a million times is more important than one report of 30 seconds.
3. **Why is it slow?** `EXPLAIN` (Document 17, chapter 12).
4. **What changed?** A deployment, data volume, statistics, a new index.
5. **Correct one thing. Measure again.**

**MySQL:** `SHOW FULL PROCESSLIST`, `SHOW ENGINE INNODB STATUS\G` (contains the last deadlock), the slow query log, `sys.statement_analysis`, and `EXPLAIN ANALYZE` (from 8.0.18).

# 10. Changes, upgrades, partitions

**Migration rules for a system that cannot stop:** (1) add a new column as nullable, or with a constant default; (2) fill old rows in small batches; (3) add the constraint as `NOT VALID` and validate it later; (4) build indexes with `CONCURRENTLY`; (5) deploy code that works with **both** the old and the new schema; (6) remove the old column in a later release. Each step has its own rollback.

**Minor upgrades** (16.15 → 16.16) only replace the programs and need a restart. Do them regularly. **Major upgrades** (16 → 17) need `pg_upgrade` or logical replication, and a rehearsal with a full copy. MySQL major upgrades cannot be reversed in place, so the backup is the only way back.

**Partitioning** divides a large table, for example `transactions` by month. The advantage: removing an old month takes milliseconds (`DROP` or `DETACH PARTITION`) instead of a DELETE of millions of rows. The condition: queries must filter by the partition column.

**Materialized view:** a stored query result, good for a daily report. Refresh it with `REFRESH MATERIALIZED VIEW CONCURRENTLY` (needs a unique index). **Triggers and stored procedures** are powerful but hidden from application developers. In finance they are useful for audit tables; document each one.

# 11. Oracle and Redis: what you need to recognise

**Oracle.** An *instance* is memory and processes; the *database* is the files. Order of start: `NOMOUNT` → `MOUNT` → `OPEN`. The listener uses port 1521 (`lsnrctl status`). `ORA-01555` = undo too old, `ORA-00060` = deadlock, `ORA-12541` = no listener, `ORA-00257` = the archive area is full and **the database stops accepting changes**. Backups use RMAN: `LIST BACKUP SUMMARY;`, `RESTORE DATABASE VALIDATE;`. The AWR report needs the Diagnostics Pack **licence**. Ask before you use it. (Illustrative, not tested here.)

**Redis** keeps data in memory. In mobile money it holds sessions, one-time passwords, limits and queues. **It must never be the only place for a balance.** Useful: `INFO memory`, `INFO replication`, `SLOWLOG GET 10`. **Danger:** `KEYS *` blocks the whole server: use `SCAN`. `FLUSHALL` deletes everything. An unprotected Redis on a network is a well-known way to be hacked.

# 12. Revise and prove it

**Remember**

- *Backup exists* is a hope. *Restore tested* is a fact.
- RPO = data you may lose. RTO = time you may need.
- Replication copies mistakes.
- Lock in the same order. Keep transactions short.
- First "who waits for whom?", then "which query?".

**Interview questions**

1. *Someone deleted 50,000 rows ten minutes ago. Your steps?* Stop the cause and write down the exact time. Do not restart anything. Restore the last base backup to a **separate** server with PITR to one minute before. Compare, then bring back only the missing rows, with approval. Then ask why this account had DELETE rights.
2. *"max connections reached" in the morning peak. Increase the limit?* Not first. I count connections by application and state. Hundreds of `idle` sessions mean the pools are too big or leaking. A pooler is the long-term solution. A higher limit costs memory and can make the peak worse.
3. *How do you promise RPO 0?* Synchronous replication to at least one more server, with at least two candidates so commits do not stop. The price is commit latency. I would ask the business if RPO 0 is needed for all data or only for the ledger.

**Practice:** (1) Why is `pg_dump` not enough for a payment ledger? (2) Which file proves that a base backup is complete? (3) What does `recovery.signal` do? (4) Why is an unused replication slot dangerous? **Answers:** no point-in-time recovery between dumps; `backup_manifest`, checked by `pg_verifybackup`; it starts recovery mode; it keeps WAL until the disk is full.

**Assessment (one day, in the lab, no notes):** install a server; create the four roles; set up WAL archiving; lose data on purpose and recover to the exact second, with the measured RTO; build a streaming replica and promote it; solve one deadlock and one slow query; write a one-page report.

**More labs:** streaming replication, PgBouncer, partitions, isolation and Redis are in Document 22 (`labs/optimization`). A complete failover drill with measured RPO and RTO is in Document 08.

# References

- PostgreSQL 16, Part III Server Administration: <https://www.postgresql.org/docs/16/admin.html>
- PostgreSQL, Continuous Archiving and PITR: <https://www.postgresql.org/docs/16/continuous-archiving.html>
- MySQL 8.0, Backup and Recovery: <https://dev.mysql.com/doc/refman/8.0/en/backup-and-recovery.html>
- Oracle Database Backup and Recovery User's Guide: <https://docs.oracle.com/en/database/>
- Redis documentation: <https://redis.io/docs/>
