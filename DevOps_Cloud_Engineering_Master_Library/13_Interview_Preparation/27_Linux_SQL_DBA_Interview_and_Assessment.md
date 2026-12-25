---
title: "Linux, SQL and DBA Interview and Practical Assessment Guide"
subtitle: "Document 27. Questions, live tasks and an honest score"
---

# How to use this guide

Three subjects decide most technical interviews for your role: **Linux, SQL (Structured Query Language) and database administration (DBA)**. This guide has quick questions, deep questions and practical tests with a clock.

**Analogy.** A pilot is tested in the simulator, not only on paper. The practical tests here are your simulator.

1. Take the practical test of a subject **first**, before you repeat the material. It shows the real gaps.
2. Study only the gaps.
3. Take the test again after two weeks with changed numbers.

Documents 16, 17 and 18 also contain interview questions. The questions here are different ones. SQL results marked **Tested** come from the training database `mm_training` (Document 17, invented data).

# 1. Quick questions

Answer each one in **one sentence**, 30 questions in 15 minutes. Cover the right side.

## Linux

| Question | Answer in one sentence |
|---|---|
| What is an inode? | The record of a file: owner, rights, times, place of the data. The name is in the directory |
| Hard link or symbolic link? | A second name for the same inode, or a small file that contains a path |
| What does `chmod 2770 dir` do? | Owner and group have all rights, and new files inherit the group (setgid) |
| Signal 15 or 9? | 15 asks the program to stop cleanly, 9 ends it at once without cleaning |
| What is a zombie process? | A finished process whose parent has not yet read its result. It uses no memory, only a process number |
| `systemctl enable` or `start`? | At the next boot, or now |
| Where do you see why a service failed? | `systemctl status NAME`, then `journalctl -u NAME -b` |
| What does `free` show as *available*? | Memory that programs can get, including cache that can be given back |
| What is swap in and out per second telling you? | If it stays high, the memory is too small: the server is moving pages instead of working |
| `ss -tlnp` shows 127.0.0.1:8085. Can others reach it? | No, it listens only for the machine itself |

## SQL

| Question | Answer in one sentence |
|---|---|
| WHERE or HAVING? | WHERE filters rows before the grouping, HAVING filters groups |
| What does NULL = NULL give? | NULL (unknown), so use `IS NULL` or `IS NOT DISTINCT FROM` |
| INNER or LEFT JOIN? | Only matches, or all rows of the left side with NULL where nothing matches |
| Why can NOT IN return nothing? | One NULL in the list makes every comparison unknown. Use `NOT EXISTS` |
| `count(*)` or `count(col)`? | All rows, or only rows where the column is not NULL |
| `UNION` or `UNION ALL`? | Without duplicates (costs a sort or hash), or everything |
| What is a window function? | A calculation over neighbour rows that keeps every row |
| `rank` or `row_number`? | Equal values share a rank, or each row has its own number |
| Which data type for money? | `numeric`, never `float` |
| When does an index not help? | When most rows are needed, a function hides the column, or the first index column is not in the filter |

## DBA

| Question | Answer in one sentence |
|---|---|
| RPO or RTO? | How much data may be lost, or how long we may be down |
| What is WAL? | Write-ahead log: every change is written there before the data files |
| Why VACUUM? | Old row versions must be cleaned so that space can be used again and transaction numbers do not run out |
| Is a standby a backup? | No. It copies a wrong DELETE within a second |
| What does a checkpoint do? | It writes changed pages to the data files, so that recovery has less work |
| Logical or physical backup? | SQL objects, movable between versions, or a copy of the files, fast and complete, same main version |
| What is a deadlock? | Two transactions wait for each other. The database ends one of them, and the application must try again |
| Default isolation level in PostgreSQL? | Read committed: each statement sees what was committed when it started |
| What does a connection pool solve? | Each connection costs memory and a process. A pool shares few of them |
| First check for a slow database? | Who works and who waits: `pg_stat_activity` with wait events |

**Score:** 27–30 very good, 21–26 repeat the gaps, below 21 go back to the documents.

# 2. Deep questions with reasoning

**1. A process cannot be killed, even with `kill -9`. Why?**

It is in state D: it waits inside the kernel, usually for a disk or a network storage server. The signal is delivered only when the call returns. I repair the storage. A restart of the machine is the last way.

*Reasoning: Shows that you know the border between program and kernel.*

**2. How do you follow a request through Linux, from the network card to the program?**

The card gives the packet to the kernel, the firewall rules decide, TCP puts the data into the buffer of a socket, the program is woken and reads. At each place there is a tool: `ethtool -S`, `nft`, `ss -ti`, `strace`.

*Reasoning: A picture with one tool per layer.*

**3. The server has 128 GB memory, but one container was killed for lack of memory.**

The limit is in the control group (cgroup), not in the machine. `dmesg` shows *Memory cgroup out of memory*, and the exit code is 137. I compare the real use with the limit, and look for a leak before I raise it.

*Reasoning: Limit ≠ machine.*

**4. This query is slow: `WHERE date(created_at) = '2026-06-24'`.**

The function hides the column from a normal index. Write it as a range: `>= '2026-06-24' AND < '2026-06-25'`. It is also clear about the time zone. Then I check the plan. With a huge table: partitions by month.

*Reasoning: Reason first, then proof by the plan.*

**5. Explain the difference between estimated 5 rows and real 500,000 rows in a plan.**

The planner believes wrong statistics and chooses a nested loop, which is good for 5 and terrible for 500,000. `ANALYZE`, more detailed statistics for connected columns, or a better written query.

*Reasoning: The largest wrong estimate is usually the cause.*

**6. Write a safe money transfer in SQL.**

One transaction. Lock both wallets in a **fixed order** (smaller number first), check the balance inside the lock, insert the payment with a UNIQUE key, two ledger lines, update both balances, commit. A constraint `balance >= 0` is the last defence.

*Reasoning: Order against deadlocks, key against doubles, constraint against errors.*

**7. How do you change the main version of a 2 TB database?**

Choices: `pg_upgrade` with links (minutes, but the way back is a restore), or logical replication to a new server (short switch, way back possible, more work). I do a full test with a copy, measure it, check extensions, and run `ANALYZE` afterwards.

*Reasoning: Way back and measured time.*

**8. Autovacuum disturbs the business. May we switch it off?**

No. The table grows and in the end the database must stop to protect the transaction numbers. I make it run **more often** in smaller parts for the hot tables, and look for long open transactions that block the cleaning.

*Reasoning: The popular wrong answer is "yes, at night".*

**9. A manager asks for a direct UPDATE of a balance in production.**

I do not do it alone and not directly. Balance and ledger would no longer agree. The correct way is a correcting entry with a reason, approved by a second person, through the application or a reviewed script inside a transaction, tested with ROLLBACK first.

*Reasoning: They test your character more than your SQL.*

**10. How do you check in 10 minutes if a database that you have never seen is healthy?**

Version and uptime, free disk, connections against the limit, longest transaction, blocked sessions, replication lag, age of the last backup **and** of the last restore test, five largest tables, top five queries, errors in the log.

*Reasoning: A list with an order: first what can stop us today.*

# 3. Practical test: Linux (60 minutes)

Use a VM with a snapshot. Another person plants the faults, or you use `01_Linux_Infrastructure/labs/incident_simulator.sh`. Allowed: manual pages. Not allowed: this library, search engines, AI.

| Task | Points | Proof |
|---|---|---|
| 1. A user cannot read a file, although its mode is 644. Find the reason | 10 | `namei -l` output and one sentence |
| 2. Create a service for a small script: own user, starts again after a crash, no write access to the system | 20 | `systemctl status`, `systemd-analyze security NAME`, `kill -9` test |
| 3. The disk is full. Free space without deleting data that is needed | 15 | `df`, `du`, `lsof +L1` before and after |
| 4. Add a disk and grow `/srv` by 2 GB while a file is being copied | 20 | `lsblk`, `vgs`, `lvs`, checksum of the copy |
| 5. From a web log: the five addresses with the most 5xx answers | 10 | One line of shell |
| 6. The server does not start after a change in `/etc/fstab` | 15 | Clean start, `findmnt --verify` |
| 7. Write a 10-line incident note about task 3 | 10 | Effect, time, cause, repair, prevention |

**Solution ideas.** 1. The x right is missing on a directory above, or an ACL or SELinux refuses. 2. `User=`, `Restart=on-failure`, `ProtectSystem=strict`, `NoNewPrivileges=yes`. 3. Look for deleted open files, old packages and journals, and ask before you delete application files. 4. `pvcreate`, `vgextend`, `lvextend -r -L +2G`: first `lsblk`, because the wrong disk loses its data. 5. `awk '$9 ~ /^5/ {print $1}' access.log | sort | uniq -c | sort -rn | head -5`. 6. Rescue mode, `mount -o remount,rw /`, correct the line, add `nofail` for disks that are not essential.

# 4. Practical test: SQL (60 minutes)

Database `mm_training`, read-only. Write the query **and** one sentence for a manager.

| Task | Points |
|---|---|
| S1. Success rate for each transaction type in June 2026, worst first | 15 |
| S2. The hour with the most failures, and the failure code | 15 |
| S3. Transactions whose ledger entries do not balance | 15 |
| S4. Possible double payments: same payer, receiver, amount and type within 60 seconds | 20 |
| S5. Successful volume per month, with the change in percent | 20 |
| S6. The three oldest pending transactions, with their age | 15 |

The solutions are in [assessment_solutions.sql](assessment_solutions.sql). **Tested results**, for your comparison:

```text
S1  BANK_TRANSFER 1048 total, 79.4 %   BILL_PAYMENT 1292, 95.4 %   MERCHANT_PAYMENT 3746, 95.4 %
    P2P 3590, 95.6 %                   WITHDRAWAL 2104, 95.7 %
S2  2026-06-24 14:00  PARTNER_TIMEOUT  158      (next: 6 failures in another hour)
S3  no rows
S4  12 pairs
S5  2026-03  9194717.73          2026-04  7215531.37  -21.5 %
    2026-05  8406397.48  +16.5 % 2026-06  8887593.72   +5.7 %
S6  MM2606250038452  BANK_TRANSFER  4 days 19:35:52   (oldest)
```

**Sentences for a manager:**

- S1 + S2: "Bank transfers are the weak point in June: 79 of 100 succeed, all others are above 95. Most of the difference comes from one hour on 24 June, when the partner did not answer."
- S3: "The books balance. This does not prove that each payment went to the right person."
- S4: "There are 12 candidates. They are **not** proven duplicates: a customer may pay twice on purpose. We check them with the partner."
- S5: careful: is March a complete month in the data? Check the first date before you report a trend.
- S6: "Three transfers have been open for more than four days. The normal limit is one day. They go to reconciliation today."

**Points are lost for:** a join that multiplies rows; `status <> 'FAILED'` when you mean SUCCESS; a date filter with a function on the column, so that the index is not used; rounding before the sum; no time zone.

# 5. Practical test: DBA (90 minutes)

Only on a training server.

| Task | Points | Prepared lab |
|---|---|---|
| D1. Create a read-only account for reports that also works for **future** tables | 10 | Document 18, chapter 4 |
| D2. Make a backup and prove that it can be restored | 20 | `16…/labs/dba` |
| D3. A colleague deleted rows at 14:07. Return to 14:06 on a **second** server | 25 | `pitr_lab.sh` |
| D4. Two sessions block each other. Find who blocks, on what and since when | 15 | `deadlock_lab.sh` |
| D5. One query became slow. Show the plan before and after, and explain the difference | 20 | Document 17, level 5 |
| D6. Write the maintenance form (template 09) for D5 in production | 10 | `12…/templates` |

**Solution ideas.** D1: `GRANT SELECT ON ALL TABLES` plus `ALTER DEFAULT PRIVILEGES`, for the role that **creates** the tables. D2: dump, restore into another database, count rows and compare sums. D3: base backup plus WAL archive, `recovery_target_time`, `recovery_target_action = 'pause'`, look, then take only the needed rows. D4: `pg_blocking_pids(pid)` with `pg_stat_activity`. First speak with the owner of the session. `pg_terminate_backend` only with approval. D5: `EXPLAIN (ANALYZE, BUFFERS)`: estimated and real rows, sequential scan, sort on disk. D6: lock, duration measured on a test copy, time limit, way back.

# 6. Score and next step

| Subject | Quick (30) | Practical (100) | Date | Weakest point | Next test |
|---|---|---|---|---|---|
| Linux | | | | | |
| SQL | | | | | |
| DBA | | | | | |

| Practical result | Meaning | Level in your workbook |
|---|---|---|
| 0–49 | Start again with the labs | 1 |
| 50–74 | You can do it with the guide | 2 |
| 75–89 | Independent | 3 |
| 90–100, twice, with different faults | Reliable. Now teach somebody | 4 |

A result needs **evidence**: the output, with date, in your folder. "I think I could do it" is level 1.

# 7. How examiners test you live

- **They stay silent.** Say what you think. Silence from both sides helps nobody.
- **They give a wrong hint** to see if you check. Answer: "Let me verify that first."
- **They ask until you fail.** That is normal and wanted. "I do not know that. I would look in `man 5 proc`" is a full answer.
- **They ask you to run something dangerous.** `DELETE` without `WHERE`, `chmod -R 777`. The right answer is a question about the environment and a safer way.

# 8. Assessment

☐ 27 of 30 quick questions

☐ Linux practical 75 or more, with faults that another person planted

☐ SQL practical 75 or more, with a manager sentence for each result

☐ DBA practical 75 or more, D3 finished in 40 minutes

# References

- Linux manual pages: https://man7.org/linux/man-pages/
- PostgreSQL 16 documentation: https://www.postgresql.org/docs/16/
- systemd: https://www.freedesktop.org/software/systemd/man/latest/
