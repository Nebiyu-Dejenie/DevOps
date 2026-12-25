---
title: "Enterprise Infrastructure Monitoring and Maintenance"
subtitle: "Document 48. Keep servers, storage and network healthy, and plan the work"
---

# How to use this guide

Document 06 explains the monitoring system. This document explains **what to watch on the infrastructure and how to maintain it**. **Tested** on Linux x86-64: SNMP lab, capacity forecast, and the scripts of Document 47. **Illustrative:** hardware commands of real servers, because the lab has no physical server. Names, addresses and numbers are invented.

**Read-only first.** Every command in chapters 1 to 4 only reads. Everything that changes a system is in chapter 5 and needs an approved change.

# 1. The five layers

**One sentence:** a healthy application needs five healthy layers, and you check them from the ground up or from the top down, but never at random.

> **Analogy.** A doctor checks pulse, temperature and blood pressure before asking for special tests. The order is always the same, so nothing is forgotten.

| Layer | Watch | Source of the data | Usual reaction |
|---|---|---|---|
| Hardware | Fans, power supplies, temperature, disks, memory errors | Management controller (iBMC, iDRAC, iLO) by Redfish or SNMP version 3 | Ticket to the vendor |
| Storage | RAID state, multipath, latency, space | RAID tool, array, `multipath -ll` | Replace a disk, extend |
| Network | Interface state, errors, drops, use, routing neighbours | SNMP, switch logs | Cable, port, route |
| Operating system | CPU, memory, disks, time, services, updates | node_exporter, windows_exporter | See chapter 3 |
| Service | Port, HTTP answer, certificate, queue | Outside check | Runbook |

# 2. Hardware

A server with two power supplies works perfectly with one. **That is the danger:** nobody notices the first failure, and the second one is an outage. Redundancy without monitoring is only a delay.

| Part | Healthy | Warning | Meaning |
|---|---|---|---|
| Power supply | 2 of 2 OK | 1 of 2 | No reserve. Replace this week, by a change |
| Fan | all OK | 1 failed | Others run faster. Watch temperature |
| Inlet temperature | 18 to 27 °C (common recommendation) | rising in all servers of a rack | Room cooling, not the server |
| Disk | RAID *Optimal* | *Degraded* | Data still there, no protection. Replace **now** |
| Memory | No corrected errors | Corrected errors rise on one module | Plan replacement |
| Battery or capacitor of the RAID controller | OK | Failed | Write cache off, database suddenly slow |

Commands, illustrative: `ipmitool sel list` (event log), `ipmitool sdr type "Power Supply"`, `smartctl -a /dev/sda`. The tested Redfish script of Document 49 (`redfish_inventory.py`) reads all this by HTTPS.

**Who does what:** a maintenance technician may read the state, compare the serial number and replace a hot-plug disk by an approved work order. Firmware updates, RAID rebuild settings and replacing a disk in a *degraded* array with two suspicious disks need the platform engineer and a verified backup. **Pulling the wrong disk of a degraded array destroys the data.** Switch on the locate light, read the slot aloud, let a second person confirm.

# 3. Operating system

| Signal | Attention | Why this and not another number |
|---|---|---|
| Memory | *available* below 10 % **and** swapping | "free" is always small on Linux, the rest is cache |
| CPU | Run queue longer than the number of CPUs for 15 minutes | High use alone is no defect |
| Disk space | Full in less than 3 days, or below 10 % | The trend matters |
| **Inodes** | Below 10 % free | "No space left" with free gigabytes |
| Disk latency | Over 20 ms for databases on SSD | Users feel latency, not use |
| Time | Offset over 100 ms | Logs, login (Kerberos) and certificates depend on it |
| Failed services | More than 0 | `systemctl --failed` |
| Last boot | Unexpected | Somebody or something restarted it |
| File handles | Over 80 % of the limit | `Too many open files` |

These thresholds are starting values. Adapt them after a month with your own normal values.

Windows: `Get-Counter`, *Reliability Monitor* (`perfmon /rel`), events 41 and 6008 (unexpected restart), 7031 and 7034 (service ended unexpectedly).

# 4. Network devices with SNMP

**SNMP** (Simple Network Management Protocol) reads numbers from switches, firewalls, printers, UPS devices. Every number has an address, the **OID** (object identifier).

- Versions 1 and 2c send the password ("community") as readable text. **Use version 3 with authentication and encryption.**
- Use only read rights. Allow only the monitoring server.

## Lab M1

```bash
bash labs/maintenance/snmp_lab.sh        # starts its own agent on 127.0.0.1
```

**Tested output:**

```
name and location:
.1.3.6.1.2.1.1.5.0 = STRING: "lab-switch-1"
.1.3.6.1.2.1.1.6.0 = STRING: "Rack 4 (invented)"
interfaces: name, state (1 = up), received bytes (64 bit)
"lo"    1   5307860793
"ifb0"  2   0
wrong password:
snmpget: Authentication failure (incorrect password, community or key)
old version 2c with the famous word public:
Timeout: No Response from 127.0.0.1:11161.
```

| What you want | OID |
|---|---|
| Interface name | `1.3.6.1.2.1.31.1.1.1.1` |
| State: 1 up, 2 down | `1.3.6.1.2.1.2.2.1.8` |
| Bytes in, out (64 bit) | `1.3.6.1.2.1.31.1.1.1.6`, `.10` |
| Errors in, out | `1.3.6.1.2.1.2.2.1.14`, `.20` |

**From bytes to use:** (difference of bytes × 8) ÷ seconds ÷ speed. Example: 45,000,000,000 bytes in 300 s on a 10 Gbit/s port → 1.2 Gbit/s → 12 %. Use the 64-bit counters. The old 32-bit counter starts again at zero after about 34 seconds on a full 1 Gbit/s line, and your diagram becomes nonsense.

**Errors rise on one port:** cable, optical module or different duplex settings. Change one thing at a time and watch for 10 minutes. In production this is a change.

# 5. Maintenance

## The calendar

| Rhythm | Work | Proof |
|---|---|---|
| Daily | Overnight alerts, backups, space, open tickets | Daily report (Document 10) |
| Weekly | Hardware state, capacity trend, failed logins, open vulnerabilities | Ticket per finding |
| Monthly | Operating system patches, alert review, certificate list, access list | Change record |
| Quarterly | **Restore test**, failover test, firmware check, documentation check | Report with measured times |
| Yearly | Disaster exercise, contract and support dates, replacement plan | Management report |

## A maintenance window, step by step

**Example:** Linux patches on two application servers and a database pair.

1. **Prepare (days before).** What will change (`apt list --upgradable`, `dnf updateinfo list security`)? Test on a test system. Approved change, window, contact list, rollback plan, message to users.
2. **Check before.** All healthy? **Never start maintenance on a sick system.** Backup of last night good and its restore tested? Save the state: services, routes, mounts, versions.
3. **Silence** alerts for these servers only, with an end time.
4. **One server at a time.** Take it out of the load balancer, wait until no connection is left, patch, restart, check, put it back, watch 10 minutes. Then the next.
5. **Database pair:** first the standby. Check replication. Planned switchover. Then the old primary. This part belongs to the DBA.
6. **Check after.** Compare with the saved state. Test one real function, for example a test payment.
7. **End.** Remove the silence, close the change, write down what was different from the plan.

**Stop rule, written before the start:** *"If server 1 is not healthy at 23:30, we go back and do not touch server 2."* At midnight nobody decides well.

**Rollback:** previous kernel in the boot menu, `dnf history undo ID`, package version by name, snapshot of the virtual machine. A snapshot of a running database server is **not** a replacement for a database backup. Delete snapshots after some days, because they grow and slow the storage.

## Patching: how fast?

| Kind | Example goal |
|---|---|
| Known to be attacked now, system reachable from the internet | 48 hours |
| Critical | 14 days |
| Important | 30 days |
| Others | Next quarter |

These are examples. **[CONFIRM]** the goals in your security policy.

## Firmware

Take firmware and the driver from the server vendor's list for **exactly your model and operating system**. Read the release notes, update test hardware first, one server at a time, never two members of a cluster together. For Huawei servers see Document 49. Do not assume a model.

# 6. Capacity planning

**One sentence:** find out when something will be full, subtract the delivery time, and you know when you must order.

## Lab M2

```bash
python3 labs/maintenance/capacity_forecast.py --demo
```

**Tested output** (invented data):

```
used now 359 GB of 500 GB (72%), growth 1.33 GB per day (range 1.30 to 1.36)
85 % reached about 2026-08-17 (between 2026-08-16 and 2026-08-18)
order before 2026-06-17, because delivery and installation need 60 days
```

The data end on 29 June. So the disk is "only 72 % full", looks harmless, and the date for the order **has already passed**. The script ends with code 1, and a scheduled job can turn that into a ticket.

**What the straight line does not know:** a new partner, a campaign, the salary day, a new law about longer storage. Ask the business every quarter: *what is planned?* Add it by hand and write it down.

| Resource | Plan with | Limit |
|---|---|---|
| Storage | Trend of 90 days | 80 to 85 % |
| Memory, CPU of virtualisation hosts | **N+1:** one host may fail | With 4 hosts not over 75 % |
| Database connections | Peak of the salary day | 70 % |
| Internet line | 95th percentile | 70 % |
| Support contracts | Dates | 6 months before the end |

# 7. Inventory

You cannot maintain what you do not know. Minimum per server: name, purpose, owner, model, serial number, place (rack, unit), operating system, addresses, support end, criticality, backup plan, last restore test. Template: folder 12 (*Server inventory*).

**The truth test:** compare the list with the network once per quarter. Each difference is either a missing entry or an unknown device, and both are findings.

# 8. Scenario

*Thursday, 08:15. The weekly check shows on db-02: RAID "Degraded", disk in slot 5 failed since Sunday. No alert arrived.*

1. **Risk:** data is complete, but one more disk could mean loss. db-02 is the standby. The primary is healthy.
2. **Protect first:** check last night's backup and the replication. Inform the DBA.
3. **Replace:** vendor ticket with serial number and event log. Work order, second person, locate light on, slot 5.
4. **Watch the rebuild:** hours to days, the storage is slower. No other maintenance in this time.
5. **The real finding:** why did nobody know since Sunday? The hardware monitoring sent mails to a person who left the company. Repair: address of a team, alert test for every server once per quarter.
6. **Document** both: the disk **and** the hole in the monitoring. The second is more important.

# 9. Interpretation exercise

| Observation | First idea | Wrong reaction |
|---|---|---|
| All servers of a rack get warmer | Cooling, blocked air | Replace a fan in one server |
| Database slow after a controller battery alarm | Write cache off | Add indexes |
| Disk full, `du` finds nothing | Deleted file still open: `lsof +L1` | Delete more files |
| One server has 3 minutes wrong time | NTP blocked or wrong | Set the time by hand and go |
| Link with 0.5 % errors | Cable or optic | Buy more bandwidth |

# 10. Senior view

- Report **risk**, not lamps: "The payment database has had no hardware reserve since Sunday" moves people. "Slot 5 amber" does not.
- Count planned against unplanned work. More than half unplanned means that maintenance is missing.
- A system without a maintenance window has one anyway. The hardware chooses the date.
- Test alerts by causing them. Agree on it before.

> **Memory sentence.** *Know it, watch it, patch it, test the restore, and write it down.*

# 10A. Inside: from a number to a telephone call

![How a measurement becomes an alarm](../assets/in_alarm.svg)

**1. Counters only go up.** The server says "1,000,000 bytes since the start", not "50 per second". The monitoring calculates the difference. After a restart the counter begins at 0. `rate()` knows this, a simple subtraction gives a large negative number.

**2. Counters can overflow.** A 32-bit counter ends at 4,294,967,295 bytes = 34.4 gigabit. On a line with 1 Gbit/s that is full after **34 seconds**. If you ask every 60 seconds, the graph is nonsense. Use the 64-bit counters: `ifHCInOctets`, not `ifInOctets`.

**3. The delay of an alarm is a sum.** Measuring interval (up to 15 s) + rule interval (15 s) + `for: 5m` + group wait (30 s) = about 6 minutes. If the business says "10 minutes maximum", four are left for you. Calculate this **before** the promise.

**4. Averages hide pain.** 99 answers of 50 ms and one of 10 s give an average of 150 ms, which looks fine. Use percentiles: p95 = "95 of 100 are faster than". But percentiles **cannot be averaged** over servers. Add the histogram buckets first, then calculate.

**5. No data is not zero.** When the target is gone, `x > 5` is not false, it is *empty*, and there is no alarm. Use `absent()` or `up == 0`, and an alarm that always comes (Watchdog).

**6. Symptom before cause.** Call a person for "payments fail". Write a ticket for "CPU 90 %". A full CPU with happy customers is good use of money.

> **Memory sentence.** *Difference, delay, distribution, missing.*

**Expert questions**

1. *Too many alarms each night. What do you do?* List the last 30 days: for each alarm, "did somebody do something?". If not, delete it or make it a report. Then repair the top three causes.
2. *Disk alarm at 80 %: good?* For a 10 TB disk 80 % means 2 TB free, for 10 GB it means 2 GB. Better: "full in less than 4 days" (`predict_linear`), plus one hard limit.
3. *How do you monitor a job that runs once per night?* Age of the last success, its duration, and its amount (rows, bytes). A backup of 0 bytes is "successful".

# 11. Revise and prove it

## Interview questions

**1. How do you patch 100 servers without an outage?** Groups, test first, load balancer, one by one, check before and after, stop rule. *Mention the stop rule. Few candidates do.*

**2. A RAID is degraded. What is your first action?** Check the backup and the state of the other disks, **then** replace. *"Replace the disk" as first answer is the trap.*

**3. How do you plan capacity?** Trend, business plans, delivery time, N+1.

**4. Why SNMP version 3?** Login and encryption. Version 2c sends the community as readable text.

**5. Monitoring says OK, but the disk was dead for 4 days. What do you change?** The way of the alert, a team address, regular alert tests, a list "no data" (silence is not health).

## Practice

1. 6,000,000,000 bytes in 60 s on a 1 Gbit/s port: use?
2. A virtualisation cluster has 5 equal hosts. Maximum average use with N+1?
3. 400 GB free above the limit, growth 2 to 2.5 GB per day, 90 days lead time. Order now?
4. Write a stop rule for a switch firmware update.

**Answers.** (1) 0.8 Gbit/s = 80 %. (2) 4 of 5 = 80 %. (3) Worst case 160 days − 90 = 70 days left. Not today, but this month, because approval also needs time. (4) For example: "If the switch does not answer 20 minutes after the restart, or more than 2 of 40 servers have no link, we load the old version. No second switch tonight."

## Assessment

- [ ] SNMP lab run, and one use value calculated by hand.
- [ ] Forecast for one real disk made (with permission, read-only).
- [ ] A complete maintenance plan for two servers written, with a stop rule.
- [ ] Alert test done: you caused a harmless failure and the message arrived at the right person.

# 12. References

- `net-snmp.org`, `dmtf.org/standards/redfish`, `support.huawei.com` (documentation for your exact model), Red Hat and Ubuntu administration guides
- ASHRAE recommendations for data centre temperature **[VERIFY]** the class of your equipment
- Related: Documents 44 (storage), 45 (hardening), 47 (automation), 49 (Huawei operations), 08 (restore tests), 10 (daily handbook)
