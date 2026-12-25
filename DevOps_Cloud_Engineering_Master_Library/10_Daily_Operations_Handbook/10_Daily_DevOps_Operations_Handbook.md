---
title: "Daily DevOps Operations Handbook"
subtitle: "Document 10. Thirteen activities: what to check, how, and what to do then"
---

# How to use this handbook

Document 29 is your **checklist and report template** for one page beside the keyboard. This handbook explains each activity completely. The app *Daily engineer* leads you through both.

**Tested:** the scripts of this library named below were tested in the lab (see `PROGRESS.md`). Commands with example names (`wallet.example.com`, `/backup/daily`, `PROMETHEUS`) are **templates**: replace the names. Paths of scripts start at the root of the library.

**The short way.** `ops_tool/ops.py morning` does most of activities 1 to 5 with one command, compares with yesterday, and names the next step. `ops.py report` writes activity 13. Learn the long way here first, because you must be able to check the tool. Document 51 explains it.

**Rules for the whole day**

1. **Everything here only reads**, except activity 8 (deployment), which needs an approved change.
2. Look before the first coffee talk: `hostname; whoami; date -u` before every important command.
3. A number without yesterday's number says little. Write both.
4. *No data* is a finding, never "OK".
5. What you do twice, you write down. What you do ten times, you automate.

# The day in one picture

| Time | Activity | Minutes |
|---|---|---|
| 07:55 | Read the handover | 5 |
| 08:00 | Activities 1 to 6 | 40 |
| 08:40 | Short team talk: state, risks, today's changes | 10 |
| 09:00 | Planned work, tickets, activities 7 to 12 when needed | |
| 13:30 | Dashboards again | 5 |
| 16:30 | Activity 13, open points | 30 |
| Evening | 20 minutes of cards or the study plan | 20 |

If time is short: **payments, backup, disks**, in this order. Ten minutes for three things are better than nothing.

> **Memory sentence.** *Health, Graphs, Resources, Jobs, Backup, Security: "How Great Robots Judge Broken Servers".*

# Morning, incidents, evening: the activities

## 1. Infrastructure health check

**When:** 08:00, 10 minutes. **Purpose:** know the state before the customers tell you.

**What to check**

- Hardware: fans, power supplies, disks, RAID
- Servers reachable, services running, unexpected restarts
- Time correct on all servers

**Commands and tools**

```bash
bash 01_Linux_Infrastructure/labs/server_healthcheck.sh -s "nginx wallet-api"   # read-only, one line per check
systemctl --failed --no-pager
last -x reboot | head -3
chronyc tracking | grep -E 'System time|Leap'          # or: timedatectl
```

| Question | Answer |
|---|---|
| Healthy result | `RESULT: OK`, no failed units, last restart is the planned one, time difference below 100 ms |
| Failure looks like | A unit in `failed`, a restart nobody knows, *Leap status: Not synchronised* |
| Your action | Failed unit: read `journalctl -u NAME -n 50` first. Restart only what your runbook allows. Hardware: note part and slot |
| Escalate when | Payment service affected, second hardware part broken, or unexplained restart |
| Write down | "08:06 app-02 restarted at 03:12, not planned. Ticket 5512, logs saved" |

**Remember:** a restart in the night that *repaired itself* is still an open question. Find the reason today, while the logs exist.

## 2. Review the dashboards

**When:** 08:10, 5 minutes, and again after lunch. **Purpose:** see trends that are not an alarm yet.

**What to check**

- Top row first: payments per minute, success rate, age of the oldest open payment
- The same hour last week as comparison
- Vertical marks: which releases happened in the night?
- Alerts that fired and ended by themselves

**Commands and tools**

```bash
# without a screen, the same questions to Prometheus (read-only):
P=http://PROMETHEUS:9090/api/v1/query
curl -s --get $P --data-urlencode 'query=sum(rate(wallet_transactions_total[5m]))*60'
curl -s --get $P --data-urlencode 'query=wallet_oldest_pending_seconds'
curl -s --get $P --data-urlencode 'query=ALERTS{alertstate="firing"}'
```

| Question | Answer |
|---|---|
| Healthy result | Curve like last week, success rate in its normal range, only the *Watchdog* alert active |
| Failure looks like | A curve that is flat at zero, a step after a release, *No data* |
| Your action | *No data* is an alarm about the monitoring itself: runbook 11. A step after a release: talk to the release owner |
| Escalate when | Payments below half of the normal value for 10 minutes |
| Write down | Screenshot with time, one sentence |

**Trap:** the eye gets used to a slowly rising line. Once per week choose *30 days* as time range.

## 3. Server resources

**When:** 08:15, 5 minutes for the exceptions only. **Purpose:** find the next bottleneck days before it hurts.

**What to check**

- CPU queue, *available* memory, swapping
- Disk space **and** inodes, growth per day
- Waiting time of the disk

**Commands and tools**

```bash
uptime; nproc
free -h; vmstat 1 5
df -hT -x tmpfs -x overlay; df -i -x tmpfs | awk '$5+0>80'
iostat -xz 1 3
python3 02_DevOps_Automation_IaC/labs/ops_scripts/disk_report.py
```

| Question | Answer |
|---|---|
| Healthy result | Load below the number of CPUs, `si`/`so` zero, disks below 80 % and not full in the next 3 days |
| Failure looks like | `r` in vmstat higher than the CPUs for minutes, memory *available* below 10 %, *await* over 20 ms on SSD |
| Your action | Find **which process** (`ps -eo pid,user,%cpu,%mem,etime,args --sort=-%cpu | head`). Then runbook 2 or 3. Do not end a process that you do not know |
| Escalate when | Database server, or full within 4 hours |
| Write down | Number yesterday, number today, growth |

**Example for the report:** "/var on log-01: 71 % → 78 % since yesterday, full on Saturday. Old logs move today (standard change)."

## 4. Failed jobs and pipelines

**When:** 08:20, 5 minutes. **Purpose:** a job that silently failed at night is a problem at noon.

**What to check**

- Scheduled jobs: last **success**, not only last start
- Failed pipelines on the main branch
- Jobs that take much longer than usual

**Commands and tools**

```bash
systemctl list-timers --all --no-pager
journalctl --since "yesterday 20:00" -p err --no-pager | tail -50
kubectl get jobs -A --field-selector status.successful=0
gh run list --branch main --status failure --limit 10       # GitHub, or the page of GitLab/Jenkins
```

| Question | Answer |
|---|---|
| Healthy result | Each timer has a *LAST* in the last night, all important jobs reported success |
| Failure looks like | Job missing in the list, *exit code* not 0, runtime 4 h instead of 20 min |
| Your action | Read the log from the **first** error, not from the last. Repeat only jobs that may run twice (idempotent) |
| Escalate when | Settlement, reconciliation, interest or reports for the regulator |
| Write down | Job, error, repeated at, result |

**The dangerous question:** *May I simply start it again?* A settlement job that runs twice can pay twice. If the runbook does not say yes, the answer is no.

## 5. Backup status

**When:** 08:25, 5 minutes. **Purpose:** the last line of defence must exist before you need it.

**What to check**

- Age of the last good backup
- Size against yesterday
- Last automatic restore test

**Commands and tools**

```bash
find /backup/daily -type f -mtime -1 -size +1M -ls         # example path
sha256sum -c /backup/daily/SHA256SUMS
bash 16_Database_SQL_DBA/labs/dba/backup_verify.sh          # restores into a temporary database
```

| Question | Answer |
|---|---|
| Healthy result | Younger than 26 h, size within about 20 % of yesterday, restore test passed this week |
| Failure looks like | Missing, very small, checksum wrong, job "successful" with 0 bytes |
| Your action | Start the job again if the runbook allows it, or by the DBA. Runbook 12 |
| Escalate when | Two failures in a row, or a change is planned today and there is no good backup |
| Write down | Time, size, test result |

**Stop rule:** no good backup, no risky change. This rule needs no meeting.

## 6. Security alerts

**When:** 08:30, 10 minutes, and at once for high alerts. **Purpose:** separate noise from an attack.

**What to check**

- Failed logins, and a **success after many failures**
- New users, new administrators, changed `sudo` rules
- New critical vulnerabilities on systems with internet access
- Certificates close to their end

**Commands and tools**

```bash
journalctl -u ssh -u sshd --since yesterday --no-pager | grep -c 'Failed password'
journalctl -u ssh -u sshd --since yesterday --no-pager | grep 'Accepted' | awk '{print $9,$11}' | sort | uniq -c
bash 02_DevOps_Automation_IaC/labs/ops_scripts/user_audit.sh
python3 02_DevOps_Automation_IaC/labs/ops_scripts/cert_check.py wallet.example.com
```

| Question | Answer |
|---|---|
| Healthy result | Only known names and known addresses, certificates over 30 days |
| Failure looks like | Login at 03:00 from an unknown address, new user without a ticket, log gap |
| Your action | **Preserve**: do not delete, do not switch off. Copy the log lines into the ticket. Runbook 13 |
| Escalate when | Always, at once, if somebody unknown was logged in |
| Write down | Facts with time and address, no suspicion against persons |

**Do not** warn the person whose account looks strange by a public chat. Call them.

## 7. Resolve an incident

**When:** When it comes. **Purpose:** restore the service safely.

**What to check**

- Effect, start time, what still works
- What changed?
- Is there a runbook?

**Commands and tools**

```bash
date -u; hostname
kubectl -n wallet get events --sort-by=.lastTimestamp | tail -20
journalctl -u wallet-api --since "-30min" --no-pager | tail -100 > /tmp/incident_$(date +%H%M).log   # save evidence first
```

| Question | Answer |
|---|---|
| Healthy result | A customer transaction works again, error rate normal for 15 minutes |
| Failure looks like | "The service is green", but customers still complain |
| Your action | Record → effect → safe quick repair (rollback, switch) → verify → message → cause later |
| Escalate when | 15 minutes without progress at high priority, money may be wrong, sign of an attack |
| Write down | Timeline: time, fact, action, result |

See Document 09 for roles and messages, Document 11 for runbooks, and train with *Incident* in the Daily engineer app.

## 8. Manage a deployment

**When:** In the agreed window. **Purpose:** bring a change to customers without surprise.

**What to check**

- Approved ticket, tested version, rollback tried
- Monitoring normal **before** the start
- Backup, if data change

**Commands and tools**

```bash
helm -n wallet diff upgrade wallet helm/wallet --set image.tag=1.1.0    # plugin helm-diff
helm -n wallet upgrade wallet helm/wallet --set image.tag=1.1.0 --atomic --timeout 5m
kubectl -n wallet rollout status deploy/wallet-api
helm -n wallet history wallet
# rollback:  helm -n wallet rollback wallet REVISION
```

| Question | Answer |
|---|---|
| Healthy result | New version ready, error rate and response time unchanged for 15 to 30 minutes, one test payment successful |
| Failure looks like | Pods not ready, errors rise, response time doubles |
| Your action | Roll back at the agreed limit **without discussion**. Search the cause afterwards in the test system |
| Escalate when | Rollback does not help, or the database was changed |
| Write down | Version before and after, start, end, tests |

**The commands change a system.** They belong into an approved change. The lab in Document 05 shows them safely.

## 9. Investigate a network problem

**When:** On request. **Purpose:** find the section of the way that is broken.

**What to check**

- From where to where, which port, since when?
- Is another service on the same way affected?
- Changes at firewall, DNS, certificate?

**Commands and tools**

```bash
getent hosts partner.example.com
ip route get 203.0.113.10
nc -vz -w 3 partner.example.com 443
curl -so /dev/null -m 10 -w '%{http_code} connect %{time_connect} total %{time_total}\n' https://partner.example.com/health
mtr -rwc 20 partner.example.com
bash 02_DevOps_Automation_IaC/labs/ops_scripts/net_test.sh partner.example.com 443
```

| Question | Answer |
|---|---|
| Healthy result | Name, connection and answer in normal time |
| Failure looks like | *Timeout* (something drops), *refused* (nothing listens), wrong address in DNS |
| Your action | Collect source, destination, port, time, and give it to the network team. That is exactly what they need. Runbook 4 to 6 |
| Escalate when | Firewall or route must change: network team and change |
| Write down | Test from **two** places with result |

**A request that gets a quick answer:** "From 10.20.1.15 to 203.0.113.10 port 443: timeout since 09:40. From 10.20.1.16 it works. DNS is correct. Please check the rule for .15."

## 10. Document changes

**When:** During the work, not on Friday. **Purpose:** the next person must understand what is different.

**What to check**

- Ticket has: who, when, what, why, test, rollback
- Configuration in Git equals reality
- Inventory, diagram, runbook corrected

**Commands and tools**

```bash
git log --oneline -5
git diff HEAD~1 -- ansible/
ansible-playbook site.yml --check --diff            # shows differences, changes nothing
terraform plan -detailed-exitcode                   # 0 = same, 2 = different
```

| Question | Answer |
|---|---|
| Healthy result | `changed=0`, *No changes*, runbook with the date of today |
| Failure looks like | Differences between Git and server: somebody worked by hand |
| Your action | Ask who and why. Then write it into Git **or** set the server back, by a change |
| Escalate when | Manual change on a payment system without a ticket |
| Write down | The commit, the ticket number |

**Three lines are enough:** *What changed. Why. How to go back.*

## 11. Communicate with application teams

**When:** Daily short contact, weekly 30 minutes. **Purpose:** problems are cheaper before the release.

**What to check**

- Which releases come this week?
- What does the application need (ports, disk, rights)?
- Which alerts concern their program?

**Commands and tools**

```bash
# facts for the talk (read-only)
kubectl -n wallet top pods
kubectl -n wallet get deploy -o custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image
journalctl -u wallet-api --since "-7days" -o cat | grep -o '"error":"[^"]*"' | sort | uniq -c | sort -rn | head
```

| Question | Answer |
|---|---|
| Healthy result | The team knows its three most frequent errors and has a plan |
| Failure looks like | "It works on my computer", late surprise releases |
| Your action | Bring numbers and one example request with its ID, no opinion about the code quality |
| Escalate when | Release tonight without test or rollback |
| Write down | Agreement, name, date |

**Good sentence:** "412 times *TimeoutError* since Monday, always to partner X, example ID …. What should the program do in this case?"

## 12. Escalate a supplier problem

**When:** When their time is over, not when your patience is over. **Purpose:** get a person with a name and a time.

**What to check**

- Contract: response and solution time
- Ticket number, evidence, effect
- Next level and phone number

**Commands and tools**

```bash
# evidence for the supplier: times and result, no customer data
for i in $(seq 5); do date -u +%T; curl -so /dev/null -m 10 -w '%{http_code} %{time_total}\n' https://partner.example.com/health; sleep 5; done
```

| Question | Answer |
|---|---|
| Healthy result | Named engineer, next time agreed |
| Failure looks like | "We are looking into it" for hours |
| Your action | Facts, contract, demand, time (Document 09, chapter 8). Prepare plan B in parallel |
| Escalate when | Level 2 after the agreed time, management when customers are affected |
| Write down | Each contact: time, name, promise |

**Send references and times. Never send names, phone numbers, balances or passwords** by e-mail.

## 13. Daily report and handover

**When:** 30 minutes before the end. **Purpose:** the night team starts where you stop.

**What to check**

- Open incidents with owner
- Tonight's changes and jobs
- What to watch, and what to do then

**Commands and tools**

```bash
python3 02_DevOps_Automation_IaC/labs/ops_scripts/daily_report.py --help
# or: page "Shift" in the Daily engineer app, button "Write report"
```

| Question | Answer |
|---|---|
| Healthy result | One page, first sentence contains the state, the next person has confirmed |
| Failure looks like | "All OK" without numbers, an open problem only in your head |
| Your action | Use the template of Document 29, chapter 4 |
| Escalate when | Open high-priority incident: hand over by voice, not only in writing |
| Write down | The report itself |

**Example (invented numbers):**

> *State: normal with one open point.* Payments 41,200 (last Tuesday 40,800), success 97.1 %. **Open:** partner bank B slow since 15:20, ticket 48213, next contact 19:00, owner: night shift. If open payments exceed 200: runbook, step 4. **Tonight:** patch of log-01 at 23:00 (change 881). Backup of last night good, restore test Sunday.

# Weekly, monthly

| Rhythm | Add | Document |
|---|---|---|
| Weekly | Capacity trend, open vulnerabilities, alert review, one restored file | 48, 07, 06, 08 |
| Monthly | Patches, access list, certificate list, supplier review | 45, 09 |
| Quarterly | Restore test with time, failover exercise, inventory check | 08, 48 |

# How to become faster

**Week 1:** do it with this handbook open and note your time. **Week 3:** only the checklist. **Week 6:** a script does activities 1, 3, 5, and you read only the exceptions. The saved time belongs to the improvement of one thing per week. That is how operations becomes engineering.

# Exercises

1. The backup file of tonight has 12 MB, yesterday 4.1 GB, status "success". What do you do before 09:00?
2. The dashboard shows *No data* for all servers since 06:30. The phones are silent. Which activity, which runbook?
3. You find a user `test2` with administrator rights, created yesterday 22:40, no ticket. First three actions?
4. Write the handover for this day in five lines.

**Answers.** (1) Treat it as failed: tell the DBA, start again by the runbook, stop today's risky changes, find the cause (disk full, database empty, login wrong). (2) Dashboards: the monitoring is ill. Runbook 11, and until then check the payment service by hand from outside. (3) Save the evidence (log of creation, last logins), call security, ask the likely creator **by phone**. Do not delete the user. (4) Compare with the example in activity 13: state first, then open points with owner and time.

# Assessment

- [ ] Five working days in a row with written numbers (or in the lab with the scripts).
- [ ] One finding discovered by *comparison*, not by an alarm.
- [ ] One handover that needed no question.
- [ ] One check automated, with a message on failure.

# References

Documents 06, 07, 08, 09, 11, 23, 29, 47, 48.
