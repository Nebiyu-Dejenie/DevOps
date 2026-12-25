---
title: "Enterprise UNIX Fundamentals"
subtitle: "Document 37. Recognise, monitor and support AIX, Solaris and other UNIX systems"
---

# How to use this guide

The goal is to **identify, watch and support**, and to know when to call a specialist. AIX and Solaris were not available: all commands for them are **illustrative**, taken from general product knowledge, and must be checked in the documentation of your version. Practise the principle with FreeBSD or an illumos system (for example OmniOS), which are free and run in a VM.

# 1. UNIX and Linux

**One sentence:** UNIX is the family of operating systems whose ideas Linux copied: files, small tools, pipes, users and processes.

> **Analogy.** British and American English. You understand the other one, but some important words are different, and exactly those cause mistakes.

| System | Owner | Hardware | You meet it in |
|---|---|---|---|
| **AIX** | IBM | IBM Power | Core banking, large databases |
| **Solaris** | Oracle | SPARC and x86 | Telecommunications, old Oracle databases |
| **HP-UX** | HPE | Itanium | Old systems. Mainstream support ended on 31 December 2025 |
| **FreeBSD** | Community | x86, ARM | Firewalls, storage |
| **macOS** | Apple | Apple | Clients |

**Why do banks still have them?** They are stable, the hardware was designed for them, and moving a core system is expensive and risky. **Why do they move away?** Price, few specialists, slow hardware cycles.

# 2. The dictionary

| Task | Linux | AIX | Solaris 11 |
|---|---|---|---|
| Which system? | `uname -a`, `/etc/os-release` | `oslevel -s` | `cat /etc/release` |
| Hardware | `lscpu`, `lsblk` | `prtconf`, `lsdev -C` | `prtdiag -v`, `prtconf` |
| Processes | `ps -ef`, `top` | `ps -ef`, `topas`, `nmon` | `ps -ef`, `prstat` |
| Services | `systemctl` | `lssrc -a`, `startsrc -s` (SRC) | `svcs -xv`, `svcadm` (SMF) |
| Logs | `journalctl` | `errpt -a` | `fmadm faulty`, `/var/adm/messages` |
| Disk space | `df -h` | `df -g` | `df -h` |
| Volumes | LVM: `pvs vgs lvs` | LVM: `lspv lsvg lslv` | ZFS: `zpool status`, `zfs list` |
| Larger filesystem | `lvextend -r` | `chfs -a size=+2G /fs` | `zfs set quota=...` |
| Network | `ip a`, `ip r` | `ifconfig -a`, `netstat -rn` | `ipadm`, `netstat -rn` |
| Packages | `rpm`, `dpkg` | `lslpp -L`, `installp`, also `rpm`/`dnf` | `pkg info`, `pkg update` |
| Menu tool | none | **`smit`** (`smitty`) | none |
| Open files | `lsof` | `procfiles`, `lsof` | `pfiles` |
| System calls | `strace` | `truss` | `truss`, DTrace |
| Virtualization | KVM | LPAR, PowerVM, WPAR | Zones, LDoms |

**Differences that cause accidents**

- `killall` on Solaris traditionally means "kill **all** processes" during shutdown, and not "kill by name". **Never type it there.** `pkill` is the safe habit.
- `ps aux` can behave differently. `ps -ef` works everywhere.
- GNU options are often missing: `sed -i`, `grep -r`, `df -h`, `tar xzf`. Write scripts with POSIX options.
- The default shell can be `ksh` and not `bash`.
- `hostname NEWNAME` *changes* the name on many systems. `hostname -s` can also be an accident on Solaris, because it may set the name to "-s". Use `uname -n` to read it.

# 3. AIX in one chapter

- **LPAR:** *logical partition*, a VM on IBM Power, managed by the HMC (Hardware Management Console). The HMC has a similar role to iBMC and vCenter together.
- **ODM:** *Object Data Manager*, a database for configuration. Changes go through commands or `smit`, not with a text editor.
- **SMIT:** a menu that shows the command behind it (key F6). It is an excellent teacher.
- **`mksysb`:** a bootable backup of the system (rootvg). It does **not** contain other volume groups with the database.
- **`errpt`:** the first command in each investigation. Class `H` = hardware, `S` = software, type `PERM` = permanent.
- **Memory:** AIX uses free memory for file cache. Look at `svmon -G` and at paging activity in `vmstat`, not only at "free".

# 4. Solaris in one chapter

- **SMF:** *Service Management Facility*. `svcs -xv` explains which service is broken, why, and shows the log file. After the repair: `svcadm clear SERVICE`.
- **FMA:** *Fault Management Architecture* finds hardware faults: `fmadm faulty`.
- **ZFS:** filesystem and volume manager in one, with checksums, snapshots and replication. `zpool status -x` should print "all pools are healthy". Above about 80% full, ZFS becomes slow.
- **Zones:** the ancestor of containers. `zoneadm list -cv`.
- **Boot environments:** `beadm list`. An update creates a new environment, and the way back is a restart into the old one.

# 5. Health check for an unknown UNIX server

All read-only, in this order:

1. `uname -a` and `uname -n`: which system, which server? Write it down.
2. `uptime`: unexpected restart?
3. The error tool: `errpt | head` (AIX), `fmadm faulty` and `svcs -xv` (Solaris).
4. `df -g` or `df -h`: a full filesystem?
5. `ps -ef | grep -i <application>`, `netstat -an | grep LISTEN`.
6. `vmstat 5 3`: columns for run queue, waiting for disk (`wa`), paging.
7. Cluster? PowerHA (`clstat`, `lssrc -ls clstrmgrES`) or Solaris Cluster (`clrg status`). **Never stop a service on a cluster node by hand, because the cluster will react.**

**When to stop and call:** anything in ODM, HMC, cluster, multipathing, firmware or boot. The technician may read, compare, document and inform.

# 6. Labs you can do for free

**Lab U1: portable scripts.** Run your health script with a strict POSIX shell: `dash script.sh`, and check it with `shellcheck -s sh`. Remove every Bash-only expression.

**Lab U2: FreeBSD VM.** Install FreeBSD, create a ZFS pool with a mirror of two virtual disks, make a snapshot, delete a file, bring it back with `zfs rollback`. Then remove one virtual disk and observe `zpool status`. The commands `zpool` and `zfs` are nearly the same on Solaris.

**Cleanup:** delete the VM. **Enterprise use:** the same steps in a ZFS storage system.

# 7. Migration from UNIX to Linux

| Question | Why |
|---|---|
| Byte order | AIX on Power and SPARC are *big-endian*, x86 and normally ARM Linux are *little-endian*. Database files cannot simply be copied. Use export/import or a conversion tool |
| Compiled programs | Must be compiled again |
| Scripts | `ksh`, tool options, paths |
| Performance | One Power core is not one x86 core. Measure |
| Operation | Backup, cluster, monitoring, licences |

**Senior advice:** do not migrate system *and* application version *and* database version in one night. One variable at a time, or a parallel run with comparison of the results.

# 7A. Inside: two ideas that are different

![AIX with ODM, Solaris with zones and ZFS](../assets/in_unix.svg)

**AIX: the configuration is in a database, not in files.** It is called ODM (Object Data Manager). A Linux person edits a file, sees no effect, and does not understand why. In AIX you change the **object**:

```bash
# illustrative, AIX
lsattr -El en0                    # attributes of the network interface
chdev -l en0 -a mtu=9000 -P       # -P = only in the ODM, active after the next start
```

So there are **two** states: active now, and stored for the next start. The classic fault: somebody changed only one of them, and months later a restart brings the surprise. Compare both after each change.

**Solaris: a file system that never overwrites.** ZFS writes new data to a free place and then changes the pointer (*copy on write*). Three results:

1. After a power cut the old or the new state is there, never a half one.
2. A snapshot costs nothing at first: it only keeps the old pointers. But deleted files **stay** in it. *"I deleted 200 GB and nothing became free"* means: look at `zfs list -t snapshot`.
3. Each block has a checksum. ZFS notices silent damage and repairs it from the mirror (`zpool scrub`, `zpool status -v`).

ZFS becomes slow when the pool is more than about 80–90 % full, because it finds no large free places.

**Solaris services are a graph (SMF).** A service in *maintenance* waits for you: `svcs -xv` shows the reason and the log, `svcadm clear NAME` starts it again after the repair.

> **Memory sentence.** *AIX: ask the database. Solaris: ask the snapshot.*

**Expert questions**

1. *A UNIX server ran for 1,100 days. Is that good?* It is a risk. Nobody knows if it starts again. Plan a restart with a backup, a list of services and the vendor's telephone number ready.
2. *What is the most frequent mistake in a move to Linux?* The byte order. POWER with AIX and SPARC are big-endian, x86-64 is little-endian. Binary data files cannot be copied. Export and import, then compare sums.
3. *You have no experience with this system and it is broken. First step?* Only read: `errpt | head` (AIX) or `svcs -xv; fmadm faulty` (Solaris). Save the output, call the vendor, change nothing.

# 8. Revise and prove it

**Memory: "Name, Errors, Disk, Processes, Cluster"** for the first five minutes. **"errpt, svcs, journalctl"** = AIX, Solaris, Linux.

**Interview questions with reasoning**

1. *You know Linux, and tomorrow you must support AIX. What do you do?* I begin with read-only commands and the dictionary, find the runbooks and the specialist, and I change nothing that I cannot undo. I use SMIT to see the real command.
2. *Database down on an AIX cluster node. Do you start it?* First the cluster status. Perhaps it already runs on the other node. Starting it twice on shared disks can destroy data.
3. *Why not simply copy the Oracle files from Solaris SPARC to Linux?* Different byte order. A supported conversion or Data Pump is necessary.

**Practice.** (1) First command for errors on AIX? (2) Why is `killall` dangerous? (3) What is missing in `mksysb`?

*Answers:* (1) `errpt`. (2) On Solaris it ends all processes. (3) Data outside rootvg.

**Assessment.** A colleague gives you printed outputs of an AIX or Solaris server (IBM and Oracle documentation contain examples). Within 15 minutes, name the system, version, load, one risk, and the person you would call.

# References

- IBM AIX documentation: <https://www.ibm.com/docs/en/aix> · Oracle Solaris documentation: <https://docs.oracle.com/en/operating-systems/solaris/> · FreeBSD Handbook: <https://docs.freebsd.org/en/books/handbook/>

These pages were not opened while writing.
