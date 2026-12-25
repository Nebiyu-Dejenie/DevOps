---
title: "Enterprise Server Architecture and Lifecycle Handbook"
subtitle: "Documents 31, 32 and 33: hardware, Huawei iBMC, and physical deployment"
---

# Read this first: safety and accuracy

- This handbook does **not** assume your server model, CPU type or iBMC version. Wherever the answer depends on them, it says **[VERIFY]**. Look it up in the official manual of *your* model.
- No physical Huawei server was available while writing. **All iBMC, BIOS and RAID commands here are illustrative and were not tested.** Standard Redfish paths follow the public DMTF standard. Huawei's support site refused automated access (HTTP 403) while this edition was written, so open it in your browser and check every Huawei detail there.
- Never change RAID, boot, firmware or network settings on a live server without an approved change.

# Part A. Inside a server

## 1. What makes a server different from a PC?

**One sentence:** a server is a computer built to work for years without stopping, and to be repaired while it runs.

**Analogy:** a PC is a family car. A server is a city bus: two engines' worth of power supplies, parts that can be exchanged at the depot, and a dashboard the depot can read from far away.

![Server block diagram](../assets/server.svg)

| Component | What it does | Signs of failure | Hot-swap? |
|---|---|---|---|
| **CPU** | Runs instructions. x86-64 (Intel/AMD) or ARM64 (Kunpeng) | Machine-check errors, thermal alarms | No |
| **RAM (DIMM)** | Working memory. Servers use ECC memory, which corrects single-bit errors | "Correctable ECC" count grows; then uncorrectable errors and a crash | No |
| **HDD / SSD** | Permanent storage. Interfaces: SATA, SAS, NVMe | Amber light, SMART warnings, "predictive failure" | Usually yes |
| **RAID controller** | Joins disks into protected virtual disks. The cache is protected by a battery or supercapacitor | "Degraded", cache battery alarm (then writes become slow) | No |
| **NIC** | Network ports, 1 to 100+ Gbit/s | Link down, CRC errors | No |
| **HBA** | Fibre Channel card to a SAN | Path lost, although multipath keeps working | No |
| **PCIe riser and slots** | Connect expansion cards | Card not detected | No |
| **PSU** | Power supply. Two units = 1+1 redundancy | Amber light, "input lost" | Yes |
| **Fans** | Cooling | High speed noise, temperature alarm | Usually yes |
| **BIOS/UEFI** | First program: tests hardware, starts the boot loader | Does not start, wrong boot order | n/a |
| **BMC (iBMC)** | A small independent computer that watches and controls the server | Management page not reachable, although the OS works | n/a |

**Rack unit (U):** 1U = 44.45 mm of height. **NUMA:** on a server with two CPUs, each CPU has its own memory, and access to the other CPU's memory is slower. See it with `numactl --hardware`. **Memory channels:** fill the slots exactly in the order of the manual [VERIFY]. A wrong order can halve the memory speed or stop the server from starting.

**SATA, SAS or NVMe?** SATA: cheap and large, for backup. SAS: two paths and enterprise reliability, for mixed work. NVMe: directly on PCIe with very low latency, for databases.

## 2. x86-64 or ARM64: check before you do anything

| | FusionServer family | TaiShan family |
|---|---|---|
| CPU | x86-64 | ARM64 (Kunpeng) |
| `uname -m` | `x86_64` | `aarch64` |
| ISO, drivers, RPMs, container images | x86_64 / amd64 | aarch64 / arm64 |
| Typical trap | n/a | A vendor supplies only x86 binaries: `Exec format error` |

> **Vendor note [VERIFY].** Huawei's x86 server business was transferred to a separate company, xFusion, in 2021. Depending on the age and contract of an x86 server, documents, firmware and support can come from Huawei or from xFusion. Find out who supports each serial number *before* an incident.

**Collect facts from Linux (read-only):**

```bash
uname -m; lscpu | head -20
sudo dmidecode -t system -t bios -t memory      # model, serial, BIOS version, each DIMM
lsblk -d -o NAME,MODEL,SIZE,ROTA,TRAN            # ROTA 1 = spinning disk
lspci -nn | grep -iE 'raid|ethernet|fibre'
sudo ipmitool sel elist | tail                   # hardware event log through the BMC
```

# Part B. iBMC: the server's remote control

## 3. What it is

The **BMC** (Baseboard Management Controller) is a small computer on the motherboard with its own processor, memory, network port and IP address. **iBMC** is Huawei's version. (Dell calls it iDRAC, HPE calls it iLO.) It works when the operating system is dead and even when the server is switched off, as long as there is power.

![iBMC](../assets/ibmc.svg)

| Function | Use it for |
|---|---|
| Web page (HTTPS) | Health overview, configuration |
| Remote console (KVM) | See the screen: BIOS, boot errors, a server without network |
| Virtual media | Attach an ISO file from your computer and install an OS remotely |
| Power control | On, graceful shutdown, forced off, reset |
| Event log (SEL) | What the hardware reported, with times |
| SNMP, Redfish, syslog | Send health data to monitoring |

> **Security: iBMC access equals physical access.** Whoever controls it can replace the operating system and read the disks. Put it on a **separate management VLAN**, reachable only through a bastion. Never on the internet.

## 4. First configuration

1. Connect the dedicated management port to the management VLAN.
2. Find the default address. Huawei documents for several FusionServer models give `192.168.2.100` for the management port. **[VERIFY]** the label on the server and the manual, because defaults differ between generations.
3. Give your laptop an address in the same subnet (for example `192.168.2.50/24`), and open `https://192.168.2.100`.
4. Log in with the default account from the manual, and **change the password immediately**. Default passwords are public knowledge.
5. Set a static address, mask and gateway from your IP plan, then a host name and NTP.
6. Create named users with roles (administrator, operator, read-only). Connect to LDAP if you have it.
7. Switch off what you do not use: Telnet, HTTP, IPMI over LAN if it is not needed, SNMP v1/v2c. Use SNMPv3.
8. Install a trusted TLS certificate, and send events to syslog.
9. Export the configuration and store it safely.

## 5. Redfish: hardware management with an API

**Redfish** is an open standard (DMTF): REST and JSON over HTTPS. The same method works for many vendors.

```bash
# Illustrative. Reads the password without showing it, and does not write it to the shell history.
BMC=192.0.2.10; read -rp 'User: ' U; read -rsp 'Password: ' P; echo
curl -sS --cacert mgmt-ca.pem -K <(printf 'user = "%s:%s"\n' "$U" "$P") "https://$BMC/redfish/v1/Systems" | jq
```

Follow the links in the answer (`@odata.id`) rather than guessing a path, because the ID of a system or chassis differs by vendor [VERIFY]. Fields to collect: `Model`, `SerialNumber`, `BiosVersion`, `PowerState`, `Status.Health` (`OK`, `Warning`, `Critical`).

**Reading is safe. Writing is not:** a POST to `Actions/ComputerSystem.Reset` restarts a production server. Give your monitoring account a read-only role.

## 6. iBMC questions from real life

| Problem | Steps |
|---|---|
| iBMC does not answer, the OS works | Check the VLAN and cable of the management port; look for a duplicate IP; from the OS: `ipmitool lan print 1`; as the last step restart *only the BMC* (`ipmitool mc reset cold`). This does not normally restart the OS, but [VERIFY], and use a change window |
| The OS is dead, the iBMC works | Open the console and take a **screenshot before the reset**. Save the event log. Then a graceful restart, and only then a forced reset |
| Red health light | Read the active alarms, find the part and the slot, collect the support log package, and open a supplier ticket |

# Part C. The lifecycle: from the box to retirement

![Lifecycle](../assets/lifecycle.svg)

## 7. Deployment procedure in 20 steps

**Phase 1: Plan and receive**

1. **Inspect** the delivery: damage, tilt indicators, box count. Compare model and serial number with the order. Take photographs *before* signing.
2. **Record** the specification: CPU, RAM, disks, NICs, warranty end, support contact.
3. **Check the architecture** and the **official compatibility list** for the operating system, hypervisor, drivers and firmware. If your OS version is not on the list, stop here.

**Phase 2: Install the hardware**

4. **Rack.** Check load and depth, and place heavy servers low. Two people or a lift: these servers can weigh more than 30 kg. Wear an antistatic strap when you open one.
5. **Power.** PSU 1 to feed A, PSU 2 to feed B. Two cables to the same power strip give **no** redundancy. Check the total load on each feed: *one feed alone must carry everything.*
6. **Network.** Two data links to two *different* switches, and one management link. Label both ends of each cable.
7. **Management.** Connect the iBMC port to the management VLAN.
8. **iBMC address.** Configure it as in chapter 4, and register it in the IP plan.

**Phase 3: Firmware and storage**

9. **Firmware and BIOS** to the *approved* combination, not simply the newest. Set UEFI boot, the virtualisation setting if needed, and the power profile.
10. **Hardware health:** no active alarms, all DIMMs and disks detected, all fans and PSUs normal.
11. **RAID** (see Document 44). Typical: RAID 1 for the OS, RAID 10 for databases, plus a hot spare. **Creating or initialising an array deletes the data on those disks.**

**Phase 4: Operating system**

12. **Prepare media** for the right architecture and verify its checksum.
13. **Install** through virtual media or PXE.
14. **Drivers** from the approved package for this model and kernel.
15. **Network:** bond the two data links (active-backup, or LACP if the switch is configured for it), set DNS, gateway and NTP.
16. **Secure:** named users, SSH keys, firewall, patches (Documents 16 and 39).

**Phase 5: Service**

17. **Monitoring:** OS agent **and** hardware alarms from the iBMC.
18. **Backup**, and one successful **test restore**.
19. **Deploy the application.**
20. **Operational acceptance test** (next chapter), then hand over.

## 8. Operational acceptance test

*Do not accept a server because "it is on".* Test each redundancy, **before** it carries production traffic.

| # | Test | Pass when | Result | Evidence |
|---|---|---|---|---|
| 1 | Remove power feed A | The OS stays up and an alarm arrives in monitoring | | |
| 2 | Restore A, then remove B | The same | | |
| 3 | Unplug data link 1 | Ping loses at most a few packets | | |
| 4 | Pull one disk of a RAID set | Array "degraded", data available, alarm sent, rebuild starts | | |
| 5 | Reboot | All services start without help | | |
| 6 | Restore one file and one database from backup | Content is identical | | |
| 7 | Stop the application | The right person is alerted | | |
| 8 | Log in to the iBMC through the bastion | Works; direct access from the office network is refused | | |
| 9 | Memory and disk test for 24 hours | No errors in the event log | | |
| 10 | Clock | Synchronised | | |

Most teams test 1 and 5. Test 7 is the one that saves you at night.

## 9. Operate, maintain, replace

**Failed disk, step by step**

1. Read the alarm: which server, which **slot**?
2. Check that the array is *degraded*, not *failed*, and that the last backup is good.
3. Order the same or a compatible part [VERIFY]. Get approval.
4. Switch on the **locate light** for the slot. A second person confirms it. *Pulling the wrong disk from a degraded RAID 5 destroys all data.*
5. Remove the disk, wait until it stops spinning, insert the new one.
6. Watch the rebuild to 100%. Performance is lower and risk is higher during this time.
7. Close the ticket with both serial numbers. Return or destroy the old disk under the data-protection policy.

**Maintenance rhythm**

| When | What |
|---|---|
| Daily | iBMC health, new hardware events |
| Monthly | Correctable-ECC trend, SSD wear level, RAID battery, free disk slots |
| Quarterly | Firmware review against security notices, spare parts |
| Yearly | Power and network failover test, warranty dates |

**Retirement:** move the service → keep it switched off but installed for an agreed time → securely erase the disks and record it → remove DNS, IP, monitoring, backup and iBMC entries → update the inventory. A forgotten monitoring entry creates false alarms. A forgotten firewall rule creates a hole.

## 10. Inventory template

| Field | Example (fictional) |
|---|---|
| Asset ID / host name | DC1-R07-U21 / lab-db01 |
| Model, serial, architecture | *(from the label and `dmidecode`)*, x86_64 |
| CPU, RAM, disks, RAID | 2 × 24 cores, 256 GB, 2 × 480 GB RAID 1 + 6 × 1.92 TB RAID 10 |
| Data IP / VLAN, iBMC IP / VLAN | 10.10.30.5 / 30, 10.10.99.5 / 99 |
| Firmware: BIOS / iBMC / RAID | *(versions and date)* |
| Service and owner | Training database, DBA team |
| Warranty end, support contact | 2029-05-31, *(supplier, contract number)* |
| Last restore test | 2026-06-12, passed |

# Part D. Revise and prove it

**Remember:** *iBMC = the server's own remote control. SSH = the operating system. They have different addresses.*

**Interview questions**

1. *A server stopped, and nobody can ping it.* I open the iBMC first: is there power, are there alarms, what does the console show? I take a screenshot and the event log. Then I decide on a restart. This separates hardware, OS and network problems within two minutes.
2. *Why not always install the newest firmware?* BIOS, RAID firmware, driver and OS are supported as a **combination**. The newest one alone can break it. I use the vendor's matrix, test on one server, and keep the previous version for rollback. I move faster only for a serious security fix.
3. *Two PSUs are installed. Is the power redundant?* Only if they are connected to different feeds, and if one feed can carry the full load. I prove it by removing each cable in the acceptance test.

**Practice:** (1) Which command shows each DIMM? (2) What is the difference between correctable and uncorrectable ECC errors? (3) Why must the iBMC be on a separate VLAN? (4) Which three things do you check before pulling a disk? **Answers:** `dmidecode -t memory`; corrected without loss but a warning sign / data lost, usually a crash; full control over the hardware; array state, backup, correct slot.

**Assessment.** *Without a physical server:* use the DMTF Redfish Mockup Server or any vendor's public Redfish mockup, write a script that prints model, serial, power state and health, and explain each field. *With an authorised lab server:* carry out steps 8 to 18 and the acceptance test, with evidence, while a senior engineer observes.

# To confirm in your real environment

| Question | Who knows | Answer |
|---|---|---|
| Which models and generations do we have? | Asset register | |
| x86-64 or ARM64? | `uname -m` | |
| Who supports each serial number, and with which response time? | Contract owner | |
| Approved firmware and OS versions? | Platform team | |
| iBMC network, accounts, and who may use power control? | Security team | |

# References

- Huawei enterprise support (search your exact model): <https://support.huawei.com/enterprise/en/index.html>
- Source for the default address on one model: [FusionServer Pro 2488H V6, Logging In to the iBMC WebUI](https://support.huawei.com/enterprise/en/doc/EDOC1100208018/e05a804e/logging-in-to-the-ibmc-webui) (seen as a search result, page not opened)
- DMTF Redfish standard, schemas and mockups: <https://www.dmtf.org/standards/redfish>
- `man ipmitool`, `man dmidecode`
