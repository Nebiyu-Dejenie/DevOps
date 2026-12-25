---
title: "Enterprise Storage: RAID, LVM, NAS and SAN"
subtitle: "Document 44 (foundation edition)"
---

# 1. Three ways to connect storage

**Analogy:** DAS is a cupboard in your room. NAS is a shared library where a librarian brings you *files*. SAN is an empty storage room that you rent: you get the raw space and organise it yourself.

| | DAS | NAS | SAN |
|---|---|---|---|
| Full name | Direct Attached Storage | Network Attached Storage | Storage Area Network |
| The server sees | A local disk | A shared folder | A local disk (a "LUN") |
| Protocol | SATA, SAS, NVMe | NFS (Linux), SMB (Windows) | Fibre Channel, iSCSI, NVMe-oF |
| Who manages the filesystem | The server | The NAS | The server |
| Good for | One database with top speed | Shared files, backups | Virtualisation clusters, large databases |

> **Danger:** one LUN with ext4 or XFS must never be mounted on two servers at once. It destroys the data. Shared access needs a cluster filesystem (GFS2, OCFS2, VMFS) or a cluster manager that allows one server at a time.

**Multipathing.** A SAN server has two cards and two cable paths to the same LUN. Without `multipath`, Linux shows it as several disks. With it you get one device that survives a cable failure. Check with `multipath -ll`: every path should be `active ready running`.

# 2. RAID

**One sentence:** RAID (Redundant Array of Independent Disks) lets a system continue when a disk fails.

![RAID levels](../assets/raid.svg)

For *n* disks of equal size *S*:

| Level | Idea | Usable | Survives | Small writes | Use |
|---|---|---|---|---|---|
| 0 | Stripe | n × S | **Nothing** | Fast | Temporary data only |
| 1 | Mirror | S (2 disks) | 1 disk | Normal | Operating system |
| 5 | Stripe + 1 parity | (n−1) × S | 1 disk | Slow: 4 disk operations per write | Small SSD sets, mostly reading |
| 6 | Stripe + 2 parity | (n−2) × S | 2 disks | Slower: 6 operations | Large disks, archive |
| 10 | Mirrors, then stripe | n/2 × S | 1 per mirror pair | Fast: 2 operations | **Databases** |

**Example:** 8 disks of 2 TB. RAID 5: 14 TB. RAID 6: 12 TB. RAID 10: 8 TB.

**Why not RAID 5 with large disks?** A rebuild reads *every* remaining disk completely, which can take a day or more. During this time a second failure, or an unreadable sector, destroys the array. RAID 6 or RAID 10 lowers this risk.

**Write cache.** A controller confirms a write when it reaches its cache, which is protected by a battery or capacitor. If that protection fails, the controller changes to *write-through*, and the database suddenly becomes slow. So "the database is slow since this morning" can be a battery alarm in the iBMC.

> **RAID is not a backup.** RAID protects against a *broken disk*. It does not protect against deletion, ransomware, a software error, fire or a failed controller. The lab below proves it.

## Lab S1: break and rebuild a RAID 1

**Script:** `labs/raid_lab.sh`. **Needs:** root in a lab VM, `mdadm`. It uses files as disks. **Cleanup:** automatic.

**Tested output** (Ubuntu 24.04 VM):

```
### 1. Create a mirror from two disks
mdadm: array /dev/md/lab3019 started.
             State : clean 
    Active Devices : 2
    Failed Devices : 0
       0       7        0        0      active sync   /dev/loop0
       1       7        1        1      active sync   /dev/loop1

### 2. Disk failure: the array is DEGRADED but the data is still readable
mdadm: set /dev/loop1 faulty in /dev/md/lab3019
             State : clean, degraded 
    Active Devices : 1
    Failed Devices : 1
       0       7        0        0      active sync   /dev/loop0
       1       7        1        -      faulty   /dev/loop1
checksum same: yes

### 3. Remove the failed disk, add the replacement, wait for the rebuild
mdadm: hot removed /dev/loop1 from /dev/md/lab3019
mdadm: added /dev/loop2
             State : clean 
    Active Devices : 2
    Failed Devices : 0
       0       7        0        0      active sync   /dev/loop0
       2       7        2        1      active sync   /dev/loop2

### 4. RAID is not a backup: a deletion is mirrored to both disks at once
file is gone from the array, and RAID cannot bring it back

PASS (cleanup runs automatically)
```

**Look at step 2:** one disk is dead, and the checksum of the data is still the same. **Look at step 4:** the same RAID could not save a deleted file.

# 3. LVM

The idea and the online-growth lab are in Document 16, chapter 10. Commands to remember:

| Layer | Create | Show | Grow |
|---|---|---|---|
| Physical volume | `pvcreate /dev/sdb` | `pvs` | `pvresize /dev/sdb` (after the virtual disk grew) |
| Volume group | `vgcreate vg0 /dev/sdb` | `vgs` | `vgextend vg0 /dev/sdc` |
| Logical volume | `lvcreate -L 10G -n data vg0` | `lvs` | `lvextend -r -L +5G /dev/vg0/data` |

**Check twice before `pvcreate`, `mkfs` or `parted`:** `lsblk -f` and `wipefs /dev/sdX` (without options it only shows signatures). These commands destroy existing data without a question.

# 4. Filesystems

| | ext4 | XFS | NTFS |
|---|---|---|---|
| Typical default | Debian family | RHEL family | Windows |
| Grow online | Yes | Yes | Yes |
| Shrink | Offline only | **No** | Yes |
| Repair tool | `e2fsck` | `xfs_repair` | `chkdsk` |
| Good at | General use | Large files, parallel writes | Windows permissions |

**NFS in practice:** a hard mount (the default) waits forever when the server is away. Processes go into state D and the load rises, while the CPU does nothing. `df` also hangs. Test with `timeout 5 stat -f /mnt/share` before you suspect the application.

# 5. Performance: four words

| Word | Meaning | Tool |
|---|---|---|
| IOPS | Operations per second | `iostat`: `r/s`, `w/s` |
| Throughput | MB per second | `rkB/s`, `wkB/s` |
| Latency | Time for one operation: **what the database feels** | `r_await`, `w_await` in ms |
| Queue | Requests that wait | `aqu-sz` |

As a rough orientation only: a spinning disk needs 5 to 15 ms per random read, a SATA SSD less than 1 ms, NVMe about 0.1 ms. Your own baseline is the real reference.

To test a **lab** disk, use `fio` on a file, never on a raw device that has data:

```bash
fio --name=randread --filename=/mnt/lab/test --size=1G --rw=randread --bs=8k --iodepth=16 --ioengine=libaio --direct=1 --runtime=30 --time_based
```

# 6. Capacity planning

*Days until full* = free space ÷ average growth per day. Example: 400 GB free, 5 GB growth per day = 80 days. If a purchase takes 90 days, **you are already late.** Warn on the *date*, not only on the percentage. Include the growth of logs, database WAL files and backups.

# 7. Snapshots, replication, backup

| | Protects against | Does not protect against |
|---|---|---|
| RAID | Disk failure | Deletion, site loss |
| Snapshot | A mistake a few minutes ago | Loss of the storage system itself |
| Replication | Loss of a server or site | Deletion: it is copied in seconds |
| **Backup** | All of these, if it is separate and tested | n/a |

**The 3-2-1 rule:** 3 copies, on 2 kinds of storage, 1 at another site. Today add: 1 copy that **cannot be changed** (immutable or offline), against ransomware.

# 7A. Lab ST2: NFS, SMB, iSCSI and two paths

`labs/network_storage_lab.sh` builds all three in one Ubuntu 24.04 lab VM and removes them at the end.

| | NFS | SMB | iSCSI |
|---|---|---|---|
| The server offers | Files | Files | A raw disk (LUN) |
| Best for | Linux and UNIX servers | Windows, people | Databases, virtual machines |
| Who has the filesystem? | The storage server | The storage server | **Your** server |
| Two servers write at the same time | Yes | Yes | **No**, except with a cluster filesystem |
| Rights | User numbers, `root_squash` | Users and passwords, Active Directory | Initiator name, CHAP password, LUN masking |

**Tested output** (Ubuntu 24.04 VM, shortened):

```text
=== NFS: a directory for Linux servers
   127.0.0.1:/srv/storage-lab/nfs nfs4   rw,nosuid,nodev,relatime,vers=4.2,rsize=524288,wsize=524288,namlen=25
   root on the client is refused (root_squash): touch: cannot touch '/mnt/storage-lab/nfs/x': Permission denie
   written over the network, owner on the server: nobody:nogroup
=== SMB: a share for Windows and people
     report.txt                          A        7  Fri Dec 25 11:25:17 2026
   without a password: tree connect failed: NT_STATUS_ACCESS_DENIED
=== iSCSI: a raw disk over the network, by TWO ways
   sda  iscsi   500M
   sdb  iscsi   500M
   mpatha (360000000000000000e00000000070001) dm-0 IET,VIRTUAL-DISK
   size=500M features='0' hwhandler='0' wp=rw
   |-+- policy='service-time 0' prio=1 status=active
   | `- 2:0:0:1 sda 8:0  active ready running
   `-+- policy='service-time 0' prio=1 status=enabled
     `- 3:0:0:1 sdb 8:16 active ready running
=== one way is cut while we write
   way 1 is gone, the write is still running
   the write finished without an error
   ways left: 1
   checksum of the first file is still correct
   after the repair, ways: 2
```

**Read it like this**

- **`root_squash`:** the administrator of a client is *nobody* on the server. Good. With `no_root_squash` each client administrator would own all files.
- **`hard`** mount: when the server is away, programs wait (state D) and continue later. `soft` gives an error, and a program that ignores it loses data.
- **sda and sdb are the same disk,** seen by two ways. `multipath` makes one device from them. Always use `/dev/mapper/...`. If you mount `sda` directly, you lose the protection.
- The way was cut **during** the write, and the write finished. The switch takes some seconds (here 5, `replacement_timeout`).

| Fault | First look |
|---|---|
| `mount.nfs: access denied by server` | `exportfs -v` on the server: network, name, version |
| `Stale file handle` | The directory was exported again or replaced: unmount and mount |
| `df` hangs | A dead NFS server. `df -l` shows only local disks |
| Windows: *access denied*, share is visible | Share right **and** file right, the stricter one wins |
| iSCSI login fails | CHAP name or password, firewall port 3260 |
| `multipath -ll` shows *failed faulty* | One cable, port or switch. The service still runs, repair it **today** |

**Fibre Channel zoning** (illustrative, no hardware here). A Fibre Channel network has its own switches. A **zone** says which card (*initiator*) may see which storage port (*target*). Each port has a worldwide name, the **WWPN**. Good practice: one initiator per zone, two separate networks A and B, names that a person can read. Then the storage system decides with *LUN masking* which disk the server gets. Order of a new connection: cable → WWPN visible on the switch → zone → masking → rescan → `multipath -ll`. A wrong zone can show a disk to the wrong server, so it is always a change with a second person.

# 8. Revision

**Remember:** *RAID is for uptime. Backup is for yesterday.*

**Questions:** (1) 6 disks of 4 TB in RAID 6: usable space? (2) Which RAID level for a busy PostgreSQL database, and why? (3) Load 50, CPU idle, `df` hangs. What do you suspect? (4) Can you shrink XFS? (5) One LUN, two servers, ext4: what happens?
**Answers:** 1) 16 TB. 2) RAID 10: fast small writes and a quick rebuild. 3) A dead NFS server. 4) No: create a new one and copy. 5) Corruption.

**Interview:** *"We have RAID 6 and replication to a second site. Why do we need backups?"* Because both copy a mistake perfectly. If someone deletes the ledger table, both sites lose it within a second. Only a backup, or point-in-time recovery, can return to the moment before. I would show it with the PITR lab in Document 18.

**Assessment:** in a VM with four extra virtual disks, build RAID 10 and LVM on top, grow it online, fail one disk, rebuild it, and write a one-page report with the state before and after each step.

# References

- `man mdadm`, `man lvm`, `man multipath`, `man xfs_growfs`
- Red Hat, Configuring and managing logical volumes: <https://docs.redhat.com/>
- fio documentation: <https://fio.readthedocs.io/>
