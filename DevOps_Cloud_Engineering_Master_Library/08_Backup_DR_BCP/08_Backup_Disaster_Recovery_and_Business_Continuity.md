---
title: "Backup, Disaster Recovery and Business Continuity"
subtitle: "Document 08. Lose little, return quickly, and prove it before the bad day"
---

# How to use this guide

**Tested** on Linux x86-64 with temporary data: a disaster drill with two PostgreSQL 16 servers, and file backup with restic 0.16. **Illustrative:** tape, storage array replication, virtual machine backup products, real second sites. The restore of a database to a point in time is tested in Document 18 (`pitr_lab.sh`) and not repeated here.

| Your level | Read | Do |
|---|---|---|
| Beginner | Chapters 1 to 3 | Lab B1 |
| Junior engineer | Chapters 4, 5 | Restore one file, measure the time |
| Engineer | Chapters 6 to 8 | Lab B2 |
| Senior | Chapters 9 to 12 | Impact analysis with one department |

# 1. Three different things

| | Question | Protects against | Does **not** protect against |
|---|---|---|---|
| **Backup** | Can we get old data back? | Deletion, error, ransomware | Long time to restore |
| **High availability** (HA) | Does it continue when one part fails? | Broken server, disk | Deletion: it copies the mistake in milliseconds |
| **Disaster recovery** (DR) | Can we continue at another place? | Fire, flood, power, region | Missing people and suppliers |
| **Business continuity** (BCP) | Can the *business* continue? | All, also people and offices | |

**One sentence:** RAID saves you from a broken disk, replication from a broken server, a second site from a broken building, and only a backup from a broken decision.

> **Analogy.** HA is a spare tyre. Backup is a photo of the car's papers at home. DR is a second car at your brother's house. BCP is knowing how to reach work without any car.

# 2. RPO and RTO

- **RPO** (Recovery Point Objective): how much data may be lost, in time. *"At most 5 minutes."*
- **RTO** (Recovery Time Objective): how long until it works again. *"At most 1 hour."*

```
   last good copy          failure                     working again
         |---- data lost -----|---------- outage ----------|
               RPO                        RTO
```

**The business decides both numbers, technology gives the price.** Ask: "What does one hour cost?" and never "What do you want?", because the answer is always "zero".

| Service (invented example) | RPO | RTO | Solution |
|---|---|---|---|
| Wallet ledger | 0 to seconds | 15 min | Synchronous copy near, asynchronous far, log archive |
| Partner interfaces | 5 min | 1 h | Second server, queue |
| Reports | 24 h | 2 days | Daily backup |
| Test systems | 7 days | when time allows | Code in Git |

# 3. Backup

## The rule 3-2-1-1-0

**3** copies, on **2** kinds of storage, **1** at another place, **1** that nobody can change (immutable or offline), **0** errors in the restore test.

| Kind | Stores | Backup time | Restore |
|---|---|---|---|
| Full | Everything | long | simple |
| Differential | Changes since the last full one | medium | full + 1 |
| Incremental | Changes since the last backup | short | full + all since then |
| Forever incremental (restic, modern products) | New blocks only | short | the tool builds it |

**Consistency.** Copying the files of a running database gives a broken copy. Use the tool of the database (`pg_basebackup`, RMAN, `pg_dump`) or a snapshot that the database knows about.

**Forgotten things:** configuration, certificates, **encryption keys**, licences, DNS zones, switch configuration, Git server, Vault, dashboards, the documentation with the recovery plan itself.

## Lab B1: the life of a file backup

```bash
bash labs/backup_lab.sh        # about 20 seconds, temporary directory
```

**Tested results:**

| Step | Output | Lesson |
|---|---|---|
| First backup | 20M of data → 21M | Random data cannot be compressed |
| One changed file | Added 15 KiB (3.2 KiB stored) | Only the difference is stored |
| Search the text in the repository | not found, it is encrypted | A storage provider reads nothing. **Lost key = lost backup** |
| Ransomware, then the nightly backup | **40 changed files**, 19 MiB added | The backup faithfully stores the destroyed files |
| Restore of the snapshot before | 40 documents, `fee=15`, in 860 ms | You need **older** versions, not only the last one |
| Damaged storage | `Pack ID does not match` | Checksums find it. A normal copy does not |
| Retention, dry run | keep 2, remove 1 | Always show first, then delete |

**The step with ransomware is the most important one.** If you keep only last night, you keep only garbage. Attackers often wait for weeks and look for the backup server first. Therefore: another administrator, another password, no way from the production domain, immutable copies.

"40 changed files in one night" is also a **sensor**. An alert on "ten times more changes than usual" detects an attack before anybody opens a file.

## Retention example

7 daily, 4 weekly, 12 monthly, and yearly as the law demands. Payment data often have legal periods of several years, and privacy law demands deletion. Both together need a decision from compliance. **[CONFIRM]**.

# 4. Automation and monitoring

A backup job must report **success**, and the monitoring must scream when the report is **missing**. A failed job that sends no mail looks exactly like a good one.

| Check | Alarm |
|---|---|
| Age of the last success | More than 26 hours for a daily job |
| Size compared with yesterday | Less than half or more than double |
| Checksum, readable | Error |
| Automatic restore test | Weekly, a random piece |

`backup_verify.sh` (Documents 18 and 47) does this for database dumps: it restores into a temporary database and counts.

# 5. Restore: the only thing that counts

Nobody needs a backup. Everybody needs a restore.

**Before every restore, five questions:**

1. **What** exactly is missing, and since when?
2. Which copy is the last **good** one?
3. **Where to?** Always to another place first. A restore over the original destroys the last evidence and perhaps newer data.
4. What happened **after** the backup, and how do we add it again?
5. Who decides, who checks the result from the business side?

**Calculate the time:** 2 TB with 200 MB/s = 10,000 s ≈ 2.8 hours, only for copying. Add getting the tape, replaying the log, checking. Compare with the RTO **now**.

# 6. Levels of disaster recovery

![Four levels](../assets/dr_levels.svg)

**Synchronous or asynchronous?**

| | Synchronous | Asynchronous |
|---|---|---|
| Commit waits for the other site | yes | no |
| Loss at a failure | 0 | seconds, or more when the line is slow |
| Speed | every payment waits for the distance | not affected |
| Distance | same city (some ms) | any |
| Line broken | writing stops, or protection is lost. **You must choose which** | continues, the gap grows |

# 7. Lab B2: the disaster drill

**Objective:** experience a failover with loss, measure RPO and RTO, prevent two primaries, go back without loss.

```bash
bash labs/dr_drill.sh          # about 40 seconds. Two temporary PostgreSQL servers
```

**Tested output:**

```
=== 1. Site A is primary, site B copies it
replication: streaming, mode async
=== 3. DISASTER: the line between the sites breaks, and 2 seconds later site A dies
=== 4. Decision and failover
RTO measured: 3400 ms from the failure to the first confirmed payment
=== 5. What is lost? Compare the confirmed payments with site B
confirmed before the failure: 447, missing at site B: 151
RPO measured: 1985 ms of confirmed payments. These need reconciliation
=== 6. Site A comes back. It must NOT become a second primary
timeline A: 1, timeline B: 2 -> the histories separated
first the data of A was saved: 447 rows (needed to clarify the lost payments)
pg_rewind: Done!
A follows B: streaming
=== 7. Failback: planned, therefore without loss
A is primary again after 228 ms
```

**Four lessons:**

1. **151 customers saw "payment successful", and the payment does not exist at site B.** That is what "asynchronous" means. A technician calls it 2 seconds of RPO, the business calls it 151 problems. The list comes from outside the database: application log, partner bank, SMS log.
2. **The technical switch was quick. People are slow.** The lab waits 3 seconds for "the decision". In reality 15 to 60 minutes go by, because nobody knows who may decide. Write the name into the plan.
3. **Two primaries (split brain) are worse than an outage.** Both accept payments, and nobody can join them again. Before B is promoted, A must be *surely* off: **fencing** by power switch, storage, network. Before A returns, save its data and rebuild it as a copy.
4. **Failback is a planned change**, not part of the emergency. Do it days later, in a window, with a clean stop. Then nothing is lost.

**Verification:** run it three times, and write down the three RPO values. They differ, because they depend on the moment. A plan with *one* exact number is not honest.

**Automatic failover?** Tools such as Patroni can do it with at least three voting nodes. It protects against a dead server at night. Between two sites with one line, "the other site is dead" and "the line is dead" look the same. There a person should decide, or a third place must vote.

# 8. Order of recovery

Applications start only when their base works. A typical order:

1. Safety of people, building, power, cooling
2. Network, firewall, **DNS, time (NTP)**
3. Identity (directory), **secrets store**, jump server
4. Storage, virtualisation, monitoring
5. Databases
6. Queues, then services, then web and partner interfaces
7. Reconciliation, then open for customers

**Look for circles:** the password for the backup server is in the vault, the vault runs on the virtualisation, and the virtualisation is what you want to restore. Solution: a sealed paper envelope at another place, checked twice a year.

# 9. Business continuity

**Business impact analysis (BIA)** with each department:

| Process | Damage after 1 h | 4 h | 24 h | Minimum operation | Needs |
|---|---|---|---|---|---|
| Customer payments | medium | high | very high | USSD only, limits | Ledger, SMS partner |
| Agent settlement | low | medium | high | Next day | Bank line |
| Customer support | low | medium | high | Phone, read-only | Call centre |
| Monthly report | none | none | low | wait | |

(Invented values.) Then plan for **missing people** (deputies, not all in one bus), **missing building** (home, second office), **missing supplier** (contract, second supplier), **missing internet** (second provider, other cable way).

**Communication plan:** who tells customers, regulator, partners, staff? Prepared texts, contact list **on paper**. If the e-mail system is part of the disaster, you cannot send the plan by e-mail.

# 10. Exercises

| Kind | Effort | Finds |
|---|---|---|
| Reading together (table exercise) | 2 hours | Wrong names, missing decisions |
| Restore of one system | Half a day | Missing keys, wrong times |
| Failover of one service in a window | One night | Hard-coded addresses, firewall rules |
| Complete site for a weekend | Large | Dependencies nobody knew |

**A table exercise in 60 minutes.** Read the event aloud, then wait after each question: *08:05 the data centre reports smoke, the fire brigade switches power off.* Who knows it first? Who decides about failover? Where is the contact list? What do we tell customers at 08:20? At 09:00 the second site works, but one partner refuses our new address. What now? At 11:00 power is back. Do we switch back? (No. Lesson 4.)

Write the measured times into the report. **An exercise without findings was too easy.**

# 11. Documents

A recovery plan has at most a few pages: trigger and who decides, contacts, order, commands per system, checks, communication, failback. Test: **a colleague who did not write it can follow it.** Templates (*backup verification, incident, change*) are in folder 12, runbook 12 *Backup failure* in Document 11.

## Scenario

*Monday 07:30. A developer deleted the table `partner_fees` in production at 07:10. The last full backup is from 02:00, the log archive is complete.*

1. Stop the damage: which program writes with missing fees now? Switch off the affected function.
2. Do **not** restore the whole database over production. Payments since 02:00 would be lost.
3. DBA: restore **to another server** up to 07:09 (point-in-time recovery, Document 18).
4. Export only this table, let the business check it, import it by an approved change.
5. Payments between 07:10 and the repair: list and correct by the normal financial process.
6. Cause: why could a developer do this? Read-only role, change process. No blame.

# 12. Senior view

- Report the **proven** RTO from the last exercise, not the wished one. If the two differ, that is a risk for the management list.
- Every DR euro competes with new functions. Bring three options with price and RTO/RPO, and let the business sign the choice.
- The second site is used in peace too: for tests, reports or half of the traffic. What nobody uses does not work.
- Ask each supplier: *what is **your** RTO?* Your chain is as strong as its weakest partner.

> **Memory sentence.** *Backup against mistakes, copies against failures, exercises against illusions.*

# 13. Revise and prove it

## Interview questions

**1. RPO and RTO?** Data loss in time, duration of the outage. *Give an example with two services that need different values.*

**2. We have RAID and replication. Do we need a backup?** Yes: both copy the deletion immediately.

**3. How do you know that your backups work?** Restore tests with measured time, automatic, last date. *"The job is green" is the weak answer.*

**4. What is split brain, and how do you prevent it?** Two primaries. Quorum and fencing.

**5. Describe a failover.** Detect, decide (who?), fence, promote, redirect, check, communicate, reconcile. *The reconciliation shows that you understand payments.*

**6. How do you protect backups against ransomware?** Immutable, other identity, offline copy, older versions, alarm on unusual change rate.

## Practice

1. Backup every 6 hours, log shipping every 10 minutes. Which RPO?
2. 5 TB, restore speed 250 MB/s. Hours for copying?
3. The standby is 40 minutes behind and the primary died. What do you ask before the failover?
4. Retention "keep last 7 daily". An error from 10 days ago is found today. Result?
5. Why does the drill save the data of site A before `pg_rewind`?

**Answers.** (1) About 10 minutes, if the archive is at another place. (2) 20,000 s ≈ 5.6 h. (3) Can the primary's disk still be read, so that the missing log can be copied? How long would that take against the loss of 40 minutes? The business decides. (4) No good copy. Weekly and monthly ones are needed. (5) `pg_rewind` throws the differing changes away. They are the only list of the 151 payments inside the database.

## Assessment

- [ ] Lab B1 done, and you restored one single file by its name.
- [ ] Drill run three times, three RPO values written down and explained.
- [ ] Restore time for one real system calculated, and compared with the wish of the business.
- [ ] One table exercise led by you, with a list of findings.
- [ ] The envelope with the emergency passwords exists (asked, not opened!).

# 14. References

- `restic.readthedocs.io`, `postgresql.org/docs` (chapters *Continuous Archiving* and *High Availability*, `pg_rewind`)
- ISO 22301 (business continuity), NIST SP 800-34 (contingency planning)
- Related: Documents 18 (DBA backup and PITR), 44 (storage), 24 (reconciliation), 11 (runbooks)
