---
title: "Huawei Server Production Operations and Troubleshooting"
subtitle: "Document 49. From the alarm lamp to the closed ticket"
---

# How to use this guide

Read Documents 31–33 (hardware, iBMC, installation) first. This document is about **daily operation and faults**.

> **Honesty note.** No Huawei server, iBMC or SmartKit was available, and Huawei's support site refused automated access. Therefore: menus, command names and alarm names marked **[VERIFY]** must be checked in the *iBMC User Guide*, *Alarm Handling* and *Maintenance and Service Guide* of **your exact model and firmware version**. Redfish paths follow the public DMTF standard. Methods and decision rules are vendor-neutral.

# 1. Before anything else: five facts

| Fact | Where | Why |
|---|---|---|
| Model and serial number (SN) | Label, iBMC start page, `dmidecode -s system-serial-number` | The vendor will ask first |
| Architecture | `uname -m` | x86 or Kunpeng ARM64: other firmware, drivers, parts |
| Firmware: iBMC, BIOS, CPLD, RAID card | iBMC firmware page | Known faults |
| Owner, application, cluster partner | CMDB | What happens if I switch it off? |
| Warranty and service level | Contract | Time until a part arrives |

**Three access levels, never confuse them** (Document 32): *iBMC* manages the hardware, *SSH/RDP* manages the operating system, *application login* manages the business function. "The server is down" can be true on one level and false on the others.

# 2. Daily and periodic work

| When | What | Healthy | If not |
|---|---|---|---|
| Daily | Overall health of all servers (central tool or script) | OK | Chapter 4 |
| Daily | New hardware events since yesterday | None, or explained | Ticket for each one |
| Daily | RAID and disk status | Optimal, no rebuild | Chapter 5 |
| Weekly | Power redundancy, inlet temperature trend | Both supplies working, stable | Data centre team |
| Monthly | Firmware against the approved list | Agreed version | Plan a change |
| Monthly | iBMC users, certificates, time, alarm receiver test | A test alarm arrives | Correct it |
| Quarterly | Spare parts, contacts, contract dates | Complete | Order, renew |
| Yearly | Real test of a power feed failure in the maintenance window | Service continues | Risk register |

# 3. Many servers: the Redfish inventory

**Redfish** is a standard REST API for server management. A read-only account is enough for monitoring.

```bash
# illustrative; use a read-only account and the company CA
curl -s --cacert company-ca.pem -u "$RF_USER" https://IBMC/redfish/v1/Systems/                 # -u with only the user asks for the password
curl -s ... https://IBMC/redfish/v1/Systems/1 | jq '{Model, SerialNumber, PowerState, Health: .Status.HealthRollup, BiosVersion}'
curl -s ... https://IBMC/redfish/v1/Chassis/1/Thermal | jq '.Temperatures[] | {Name, ReadingCelsius, Health: .Status.Health}'
```

Do not write `/1` into a script as a fixed value. Read the collection first, because the identifier can differ. Newer Redfish versions replace `Thermal` by `ThermalSubsystem`. `18_Huawei_Servers_Storage/labs/redfish_inventory.py` follows the links as the standard intends, uses only GET, and has a simulator for practice:

```bash
python3 redfish_inventory.py --simulate          # no hardware necessary
```

**Tested output, simulated data:**

```
SIMULATED DATA
LAB-SIM 2U | SN SIM000123 | power On | BIOS 1.02 | 2 CPU | 256 GiB | overall Critical
management controller firmware 3.10
10 components read, 8 OK
  Critical  Disk slot 5  SN SIMDISK5
  Warning   DIMM 020
```

**SmartKit** is Huawei's collection of service tools for inspection, log collection and upgrades. Use the version that your service agreement and the model allow **[VERIFY]**.

# 4. Method for each hardware alarm

1. **Read exactly:** time, component, slot, event code, *active* or *cleared*.
2. **Impact:** is the service affected? Is the redundancy lost?
3. **Compare the three views:** iBMC, operating system (`journalctl -k`, `rasdaemon`, `mcelog`), application.
4. **Save the evidence:** event log and the vendor's diagnostic package *before* a restart. The iBMC function is usually called "one-click collection" **[VERIFY]**.
5. **Look up** the code in the *Alarm Handling* document of the model.
6. **Decide:** observe, plan, or act now.
7. **Change + replacement** with approval, ESD protection, the second person checks slot and SN.
8. **Verify** on all three levels, close the alarm, update the CMDB.

**Severity.** *Critical:* service down, or the next fault causes a failure. *Major:* redundancy lost. *Minor:* no immediate effect.

> **The most dangerous state is "still works".** One failed power supply is not visible to any customer. Two weeks later the second one fails, and the ticket of the first is still open.

# 5. Twelve fault cards

| Fault | Typical evidence | First safe action | Do **not** |
|---|---|---|---|
| **Power supply failed** | Lamp, iBMC event, redundancy lost | Check cable and feed A/B, then replace the unit, if hot-swap | Touch the second supply |
| **Fan failed** | Other fans louder, temperature rises | Replace within the short time allowed in the manual | Leave the cover open: the air flow is lost |
| **High inlet temperature** | Several servers in one rack | Room cooling, blind panels, cable bundles | Look for a fault in one server |
| **Disk failed** | Lamp amber, array *degraded* | **Slot + SN from two sources**, locate lamp on, check backup, replace, watch the rebuild | Pull a disk by feeling |
| **Predictive failure** (SMART) | Array still optimal | Plan the replacement in the next days | Wait for the failure |
| **Array offline** | Two disks missing | **Stop. No initialisation, no "foreign clear".** Call vendor and storage team | Try to import several times |
| **Memory: corrected errors (CE)** | Counter rises on one DIMM | Note slot, plan replacement | Ignore, when the number rises |
| **Memory: uncorrected (UE)** | Crash, `Machine check` | Traffic to the partner node, diagnostic data, replace the DIMM | Only restart and hope |
| **Network port down** | `ip link` *NO-CARRIER* | Compare with the switch port, exchange cable *or* module, one at a time | Change cable, port and module together |
| **Does not start (POST)** | Lamp, code, remote console | Last change? Remove the new part. Read the POST code | Load BIOS defaults without a record of the settings |
| **System does not boot** | Hardware good, GRUB or initramfs message | Document 16, chapter 11 (rescue) | Rebuild the RAID |
| **iBMC not reachable** | System works | Cable, VLAN, address conflict. Then restart *only* the iBMC (normally the system continues **[VERIFY]**) | Switch the server off |

## RAID replacement in detail

1. Alarm: slot 5, array 1 degraded, level 5. **Risk now: one more failure = data loss.**
2. Backup successful last night? If not, do it now, before the heavy load of the rebuild.
3. Identify: iBMC says slot 5, SN ends with 7K2. The tool of the RAID card says the same. Turn on the locate lamp. A second person confirms.
4. New disk: same or larger size, same interface (SAS/SATA/NVMe) and sector format, on the approved list.
5. Replace. Rebuild starts automatically, if hot spare or auto-rebuild is configured.
6. Watch progress and performance. With large disks, it can take many hours.
7. Array *optimal*, event cleared, old disk registered. **It contains customer data:** certified destruction, not the office bin.

# 6. Which layer is the performance problem?

| Evidence | Layer |
|---|---|
| CPU frequency below normal, power cap or temperature event | Hardware: throttling |
| `await` high on one array only, rebuild active | Storage |
| `await` high on all servers of a SAN | Storage network |
| `ethtool -S` CRC errors rise | Cable, optic module |
| `numastat` with much *other_node* | NUMA placement |
| Everything normal, still slow | Application, database |

```bash
turbostat --quiet --interval 5 --num_iterations 2      # x86
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq
ethtool -S eth0 | grep -iE 'err|drop|crc' | grep -v ': 0'
ethtool -m eth0 | grep -iE 'temp|power'                # light level of the optic module
journalctl -k --since -1h | grep -iE 'mce|edac|error|reset|link'
```

# 7. Firmware changes

Firmware is a **risky, slow and useful** change. Reasons to do it: a known fault that affects you, a security problem, a requirement of the compatibility list. "There is a new version" is not a reason.

| Step | Detail |
|---|---|
| 1 Read | Release notes, order of the components, dependency on driver and OS |
| 2 Test | One server of the *same model*, one week |
| 3 Prepare | Checksum or signature, stable power, cluster partner healthy, backup, vendor contact, way back (many firmware versions cannot be downgraded) |
| 4 Execute | One node at a time. Never interrupt a running update |
| 5 Verify | Version, health, driver, performance, event log, 24 hours of observation |

# 8. Production scenario

**02:40.** Alarm: `db2`, memory uncorrected error, system restarted.

| Time | Action | Reason |
|---|---|---|
| 02:43 | Database cluster: `db1` is primary, replication broken, payments work | Impact first |
| 02:46 | Message: "Redundancy of the database is lost. Payments work." | Management knows the risk |
| 02:50 | iBMC event: DIMM in slot X, time equal to the kernel log | Two sources |
| 02:55 | Diagnostic data collected, `db2` stays out of the cluster | It may corrupt data again |
| 03:05 | Vendor ticket with SN, event, log | |
| 03:10 | **No changes on `db1` tonight**: batch jobs reduced, extra backup | Protect the last leg |
| 10:30 | DIMM replaced with approval, memory test | |
| 14:00 | Replica rebuilt from the backup, lag 0, 24 hours of observation | |

**Good decision:** nobody restarted `db2` "to try". **Improvement for the RCA:** corrected errors were visible for nine days, but nobody received this alarm.

# 9. Work with the vendor

**A ticket that gets a quick answer:** SN and model, firmware versions, exact event with time and time zone, impact, what you have already done, diagnostic package, contact, access rules. **Remove secrets and customer data** from logs. Ask for: ticket number, name, next update time, and later the *cause* and not only "part replaced".

**Escalate** if the response time in the contract is broken, the same part fails twice, or data is at risk.

# 10. Senior view

- **Fleet view:** 3 of 40 servers with the same DIMM type and errors is a *series fault*. Talk to the vendor about a preventive exchange.
- **Numbers:** hardware faults per 100 servers per year, time to replace, share of faults found by monitoring before the user.
- **Lifetime:** after the warranty, risk and price of spare parts rise. Plan the replacement in year 4, not after the failure in year 6.
- **Power and cooling** are part of the service: Kunpeng and x86 have different performance per watt for different loads. Measure with *your* application.

# 10A. Inside: how a server reports its own faults

![The way of a hardware message](../assets/in_bmc.svg)

This is general server knowledge, valid for all large vendors. Names and limits of your model: **[VERIFY]** in the official manual, **[CONFIRM]** in your company.

**1. A small computer in the computer.** The management controller (Huawei: iBMC) has its own processor, memory and network port. It lives as long as power is connected, also when the server is off. So "iBMC answers" does not mean "the system runs", and the other way round.

**2. Memory repairs itself, until it does not.** ECC memory corrects one wrong bit (*correctable error*). One per month is normal. **Many in one day at the same module** is the announcement of an *uncorrectable* error, and that one stops the server. So plan the exchange when the rate rises.

**3. Why the server is suddenly slow after a battery message.** The RAID controller answers "written" as soon as the data is in its memory, protected by a battery or capacitor (*write-back*). When the protection fails, it waits for the disks (*write-through*). Nothing is lost, but a database can become many times slower. The customer says "the application is slow", the cause is a part for the price of a dinner.

**4. Disks die in groups.** They are from the same production, the same age, and a rebuild reads **all** other disks completely. So the time of a rebuild is the most dangerous time. RAID 6 or RAID 10 for large disks, a hot spare, and a backup before you start.

**5. Two power supplies are not automatically two power lines.** Follow the cables to two different distribution units. Test it with the data centre, not with hope.

> **Memory sentence.** *The controller lives alone. Rising correctable errors talk about tomorrow.*

**Expert questions**

1. *All lights are green, but the database is slow since 03:00. What do you ask the hardware?* Cache mode of the RAID controller, state of its battery, a rebuild or patrol read, CPU speed (power limit after a power supply fault), temperature.
2. *The server does not start after the exchange of a module. First thought?* The new part: correct position, correct type, correctly seated. Go back to the last known state, do not exchange a second part at the same time.
3. *Which data do you collect before you call the vendor?* Serial number, model, firmware versions, exact time, event log and diagnostic package, the light codes as a photo, and what was changed in the last days. Remove customer data first.

# 11. Revise and prove it

**Memory: "Read, Impact, Compare, Save, Look up, Decide, Do, Verify"**, and "**two sources before one screw**".

**Interview questions with reasoning**

1. *Disk lamp is amber. Tell me your steps.* I start with the array state and the backup, not with the screwdriver. Slot and SN from two sources, locate lamp, second person, replacement, rebuild, disposal.
2. *iBMC says healthy, and the application is slow.* The hardware is then less probable, but not excluded. I check throttling, link errors, disk latency, and then I go up to the system and the database.
3. *The vendor says: update all firmware first.* I ask which known fault in *our* version explains the symptom. If they show it, I plan one node. Without a reason, an update only destroys evidence.
4. *A colleague wants to use SSH to reset the iBMC password.* This is another access level. Tools such as `ipmitool` can do it from the operating system on some systems, and exactly for this reason, root on the OS is also a risk for the iBMC. The change needs approval and a record in the vault.

**Practice.** (1) Array *degraded* or *offline*: difference? (2) Which two facts identify a disk? (3) Why save the log before the restart?

*Answers:* (1) Degraded works without reserve. Offline has lost access to the data. (2) Slot and serial number. (3) Some evidence exists only until the restart.

**Assessment.** With the simulator: start `--simulate`, find the two faulty components, decide the priority of each, and write the vendor ticket and the change request in 30 minutes. On authorised hardware: identify a server completely, read-only, in 10 minutes.

# References

- Huawei Enterprise support: iBMC User Guide, Alarm Handling, Maintenance and Service Guide for your model: <https://support.huawei.com/enterprise/> (open in your browser)
- DMTF Redfish standard and schemas: <https://redfish.dmtf.org>
- Documents 16, 31–33, 44
