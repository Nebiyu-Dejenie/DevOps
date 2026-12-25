---
title: "Linux System Administration: Professional Guide"
subtitle: "Document 16 (also covers the Linux part of Document 01)"
---

# How to use this guide

Read one chapter, close the document, and explain the idea aloud in your own words. Then do the lab. You have learned a topic when you can do the lab **without** the guide.

- `$` means a command for a normal user. `#` means root, or use `sudo`.
- Blocks marked **Tested** contain output copied from a real run. **Illustrative** blocks show the shape of the output, and your values will differ.
- Practise on a virtual machine (VM), never on a company server.

# Part A. Foundations

## 1. What Linux is

**One sentence:** Linux is the kernel, the program that controls the hardware and shares it safely between all other programs.

**Analogy:** think of a restaurant. The hardware is the kitchen. The *kernel* is the kitchen manager, and nobody uses the stove without asking. The *shell* is the waiter who takes your order in words and passes it on. *Applications* are the customers.

![Linux layers](../assets/linux_layers.svg)

| Term | Meaning |
|---|---|
| Kernel | Core program: memory, CPU time, disks, network, security |
| Shell | Program that reads your commands. **Bash** is the usual one |
| Distribution ("distro") | Kernel + tools + package manager + support, for example Ubuntu or openEuler |
| System call | A request from a program to the kernel, such as "open this file" |
| Daemon | A program that runs in the background, such as `sshd` |
| User space / kernel space | Where normal programs run / where only the kernel runs |

**How it works inside.** When you type `cat notes.txt`, Bash creates a new process (`fork`) and replaces it with the program `cat` (`execve`). `cat` asks the kernel to open the file (`openat`), reads it (`read`) and writes it to your screen (`write`). You can watch this with `strace cat notes.txt`. This matters in real work: when a program fails with an unclear message, `strace` shows which request the kernel refused.

### Distribution families

You will meet three families. The ideas are the same. The commands differ.

| | RHEL family | Debian family | SUSE family |
|---|---|---|---|
| Members | RHEL, Rocky, AlmaLinux, Oracle Linux. openEuler and EulerOS use the same tools (RPM, `dnf`/`yum`) | Debian, Ubuntu | SLES, openSUSE |
| Install a package | `dnf install nginx` | `apt install nginx` | `zypper install nginx` |
| Which package owns a file? | `rpm -qf /usr/sbin/sshd` | `dpkg -S /usr/sbin/sshd` | `rpm -qf /usr/sbin/sshd` |
| Network configuration | NetworkManager (`nmcli`) | Ubuntu Server: Netplan. Debian: `/etc/network/interfaces` or NetworkManager | wicked or NetworkManager, depending on version |
| Firewall front end | `firewalld` | `ufw` (Ubuntu) | `firewalld` |
| Extra access control | SELinux | AppArmor | AppArmor or SELinux, depending on version |
| Main system log file | `/var/log/messages` | `/var/log/syslog` | `/var/log/messages` |
| SSH service name | `sshd` | `ssh` | `sshd` |
| Admin group | `wheel` | `sudo` | configured by the administrator |

> **EulerOS and openEuler.** EulerOS is Huawei's commercial distribution. openEuler is the open-source community distribution that grew from it. Always run `cat /etc/os-release` to see what you really have.

**First commands on any unknown server** (all read-only):

```bash
cat /etc/os-release     # distribution and version
uname -m                # x86_64, or aarch64 for ARM64 (for example Kunpeng CPUs)
hostnamectl             # name, OS, kernel, virtual or physical
uptime                  # running since when, how loaded
ip -br addr             # network addresses
lsblk -f                # disks, partitions, filesystems
systemctl --failed      # broken services
```

`uname -m` matters for Huawei servers. FusionServer models normally use x86-64 CPUs, while TaiShan models use ARM64 Kunpeng CPUs. A program compiled for one architecture does not run on the other. The error is `Exec format error`.

## 2. Install Linux from zero (Lab L1)

**Objective:** install a server OS in a Proxmox VM, by hand, and understand each choice.
**You need:** Proxmox, an ISO file, 2 vCPU, 2 GB RAM, a 30 GB disk. **Time:** 60–90 minutes.

**Step 1. Verify the ISO.** A damaged or fake image is a security risk.

```bash
sha256sum -c SHA256SUMS --ignore-missing     # must print "OK"
```

The checksum proves the file is complete. The *signature* proves who made it, so also verify the GPG signature as the vendor describes.

**Step 2. Create the VM.** Choose UEFI (OVMF) firmware, a VirtIO SCSI disk and a VirtIO network card. Connect it to an isolated lab bridge.

**Step 3. Partition.** Choose manual partitioning. A sound layout for a 30 GB lab server:

| Mount point | Size | Why it is separate |
|---|---|---|
| `/boot/efi` | 600 MB, FAT32 | UEFI firmware reads the boot loader here |
| `/boot` | 1 GB, ext4 or XFS | Kernels |
| `/` (LVM) | 12 GB | The operating system |
| `/var` (LVM) | 8 GB | Logs and data grow here. If `/var` fills, `/` survives |
| `/home` (LVM) | 3 GB | User files |
| swap (LVM) | 2 GB | Overflow for memory |
| *unallocated in LVM* | the rest | Room to grow the volume that needs it. This is the senior habit |

**Step 4. Users.** Create a named administrator. Do not use root for daily work, because then the audit log cannot show *who* did something.

**Step 5. First boot checklist.**

```bash
sudo dnf upgrade          # or: sudo apt update && sudo apt upgrade
hostnamectl set-hostname lab-app01
timedatectl set-timezone Africa/Addis_Ababa
timedatectl               # must say: System clock synchronized: yes
systemctl --failed        # must list 0 units
df -hT; free -h; ip -br a
```

Correct time is critical in financial systems. If two servers disagree by five minutes, you cannot put their logs in order, and tokens and certificates can be rejected.

**Verify:** reboot, then log in over SSH. **Roll back:** take a Proxmox snapshot called `clean-install`. **Cleanup:** delete the VM.

**In a real company:** nobody installs 200 servers by hand. They use PXE with Kickstart (RHEL family), Autoinstall (Ubuntu) or cloud-init. You learn the manual way first so that you can debug the automatic way.

## 3. Files, directories and finding things

**Idea:** in Linux almost everything appears as a file in one tree that starts at `/`. There are no drive letters. A new disk is *mounted* on a directory.

| Directory | Contents | Memory hook |
|---|---|---|
| `/etc` | Configuration | **E**ditable **T**ext **C**onfig |
| `/var` | Data that changes: logs, queues, databases | **Var**iable |
| `/usr` | Installed programs | |
| `/opt` | Third-party applications | **Opt**ional |
| `/proc`, `/sys` | Live kernel information, not real files | Look, do not store |
| `/tmp` | Temporary. Anybody can write here. May be cleaned | |
| `/dev` | Devices, such as `/dev/sda` | |

```bash
pwd; ls -lah /etc; cd /var/log
cp -a app.conf app.conf.$(date +%F)      # copy, keeping owner, mode and time. Do this before every edit
find /var/log -name '*.log' -size +100M -mtime -7     # large files changed in the last 7 days
grep -rn "timeout" /etc/nginx/           # search inside files, with line numbers
less +F /var/log/syslog                  # follow a log. Ctrl+C to scroll, q to quit
```

> **Danger.** `rm -rf` has no recycle bin. Never type `rm -rf "$DIR/"` in a script unless you checked that `DIR` is not empty: with an empty variable it becomes `rm -rf /`. Use `rm -rf "${DIR:?}/"`, which stops if the variable is empty.

**An inode** is the record that holds everything about a file except its name: owner, permissions, size and location. A directory is only a list of names and inode numbers. This explains two famous production problems:

1. "No space left on device" while `df -h` shows free space. The disk has run out of *inodes*. Check with `df -i`.
2. You deleted a large log but space did not return. A process still holds the file open, so only the *name* is gone. Find it with `lsof +L1`.

## 4. Permissions and ownership

Each file has an **owner**, a **group**, and permissions for three classes: user, group, others.

```
-rw-r-----  1  postgres  dba   4096  report.csv
 │  │  │       owner     group
 │  │  └ others: nothing
 │  └ group: read
 └ user: read + write
```

Numbers: read = 4, write = 2, execute = 1. Add them: `rw-` = 6, `r--` = 4, `---` = 0, so this file is `640`.

| Permission | On a file | On a directory |
|---|---|---|
| r | Read the content | List the names |
| w | Change the content | Create, rename and **delete** files inside |
| x | Run it | Enter it and reach files inside |

Two results surprise people:

- You can delete a file you cannot read, if you have `w` and `x` on its *directory*.
- A file with mode 644 is still unreachable if any *parent* directory lacks `x` for you. `namei -l /full/path/file` shows the permissions of every step. It is the fastest tool for "Permission denied".

```bash
chmod 640 report.csv;  chown postgres:dba report.csv
chmod u=rw,g=r,o= report.csv                 # the same, in letters
setfacl -m u:auditor:r report.csv; getfacl report.csv    # one extra user, without changing the group
umask                                        # permissions removed from new files. 027 is a good server value
```

Special bits: **setuid** (4xxx) runs a program as its owner (`passwd`), **setgid** (2xxx) on a directory makes new files inherit its group, and the **sticky bit** (1xxx, `/tmp`) lets only a file's owner delete it.

> **Never fix a problem with `chmod 777`.** It lets every account, including a hacked web service, change the file. Find *which* user needs *which* access and grant only that.

**When permissions look right but access is still denied:** the RHEL family adds SELinux and Ubuntu adds AppArmor. They check a second rule set after the normal permissions.

```bash
getenforce                          # Enforcing / Permissive / Disabled
ausearch -m AVC -ts recent          # SELinux denials
restorecon -Rv /var/www/html        # reset labels to the policy default: the most common fix
journalctl -k | grep -i apparmor    # AppArmor denials
```

Do not disable SELinux to "solve" a problem. Correct the label or the policy.

## 5. Users, groups and sudo

```bash
id abebe                                # user ID, groups
useradd -m -s /bin/bash abebe; passwd abebe
usermod -aG wheel abebe                 # -a is essential. Without it, the user LOSES all other groups
passwd -l abebe; chage -E 0 abebe       # lock the password AND expire the account (blocks SSH keys too)
visudo -f /etc/sudoers.d/app-team       # always use visudo: it checks the syntax before saving
```

A good sudo rule gives one job, not everything:

```
%app-team ALL=(root) /usr/bin/systemctl restart wallet-api, /usr/bin/systemctl status wallet-api
```

> **Trap:** never grant sudo on an editor, `less`, `find` or a script the user can edit. Each one can open a root shell. Use `sudoedit` for files.

**Leaving employee check:** the account is locked, SSH keys are removed, cron jobs are reviewed (`crontab -l -u abebe`), running processes are stopped, and files still owned by the user are found with `find / -xdev -user abebe`.

## 6. Processes, signals and services

A **process** is a running program with a number (PID). Useful states in `ps`: `R` running, `S` sleeping (normal), `D` waiting for disk or network storage and **cannot be killed**, `Z` zombie (finished, but the parent has not read its result), `T` stopped.

```bash
ps -eo pid,ppid,user,stat,%cpu,%mem,etime,cmd --sort=-%cpu | head
kill 1234          # SIGTERM (15): "please finish and exit"
kill -9 1234       # SIGKILL: the kernel removes it now. No cleanup. Last choice
kill -HUP 1234     # many daemons reload their configuration
```

For a database, `kill -9` forces crash recovery at the next start. Always try the normal stop first.

**systemd** is process number 1. It starts services in the right order, restarts them and collects their logs.

```bash
systemctl status nginx              # state, PID, last log lines
systemctl enable --now nginx        # start now AND at boot. These are two different things
systemctl cat nginx                 # the real unit file, including overrides
systemctl edit nginx                # make a safe override. Never edit /usr/lib/systemd/system
journalctl -u nginx --since "1 hour ago" -p warning
journalctl -b -1 -e                 # the END of the previous boot: the key to "why did it reboot?"
```

**Common mistake:** a service was started by hand but not enabled. Everything works for months. After a power failure, the application does not come back. Check with `systemctl is-enabled NAME`.

### Lab L2: deploy an API as a hardened service, then break it

Script: `labs/service_lab.sh` (root, lab VM). Read the unit file in the script first: it runs as its own user, limits memory, and cannot write to the system.

```bash
sudo ./service_lab.sh install
sudo ./service_lab.sh break
systemctl status lab-wallet-api; journalctl -u lab-wallet-api -n 20    # find the cause yourself
sudo ./service_lab.sh fix
sudo ./service_lab.sh remove
```

**Tested output after `break`** (Ubuntu 24.04 VM, shortened):

```
$ systemctl status lab-wallet-api
     Active: active (running) since Fri 2026-12-25 07:10:49 UTC; 4s ago

$ journalctl -u lab-wallet-api
python3[3616]:   File "/opt/lab-wallet-api/app.py", line 13, in <module>
python3[3616]:     port = int(os.environ["PORT"])
python3[3616]: ValueError: invalid literal for int() with base 10: 'eighty'
systemd[1]: lab-wallet-api.service: Main process exited, code=exited, status=1/FAILURE
systemd[1]: lab-wallet-api.service: Scheduled restart job, restart counter is at 2.
```

**What to learn from it**

- **"active (running)" was not the truth.** The service was in a *crash loop*: it started, failed after some seconds, and systemd started it again. The status command happened to look at a moment between two crashes. The clues are the very short "4s ago" and the *restart counter*. Check with `systemctl show -p NRestarts NAME`.
- The journal names the cause: the value of `PORT` is not a number. Always read the journal, not only the status.
- `StartLimitBurst=5` in 60 seconds stops the loop: after the fifth start in that time the unit becomes *failed*, and monitoring can see it. On a slow machine the restarts can be too far apart to reach this limit. So also monitor `NRestarts` and a real health check.
- After the correction, `systemctl reset-failed` clears a failed state.

## 7. Packages and updates

```bash
dnf check-update;  dnf updateinfo list security      # RHEL family
apt list --upgradable;  apt-cache policy openssl     # Debian family
rpm -V nginx          # RHEL: has any installed file been changed?
dpkg -V nginx         # Debian: the same
dnf history; dnf history undo 42                     # roll back a transaction (RHEL family)
```

**Safe patching procedure:** read the release notes → test in the lab → confirm a backup and, for a VM, a snapshot → approved change window → take the node out of the load balancer → patch → reboot if the kernel or glibc changed → verify → return it → continue with the next node. Never patch every node at the same time.

## 8. Text tools: reading logs like an engineer

Commands connect with a pipe `|`: the output of one becomes the input of the next.

| Tool | Job | Example |
|---|---|---|
| `grep` | Keep matching lines | `grep -i error app.log` |
| `awk` | Work with columns, count, sum | `awk '{print $9}' access.log` |
| `sort \| uniq -c` | Count equal lines | `... \| sort \| uniq -c \| sort -rn \| head` |
| `sed` | Replace text | `sed -n '100,120p' app.log` (print lines 100 to 120) |
| `jq` | Read JSON | `jq -r 'select(.level=="ERROR") \| .msg'` |

**Real question: "Are we returning errors, and since when?"** In the common Nginx log format, field 9 is the HTTP status and field 4 is the time.

```bash
awk '{print $9}' access.log | sort | uniq -c | sort -rn           # how many of each status
awk '$9 ~ /^5/ {print substr($4,2,17)}' access.log | uniq -c      # 5xx errors per minute
```

`2>&1` sends errors (file descriptor 2) to the same place as normal output (1). The order matters: `cmd > file 2>&1` captures both, while `cmd 2>&1 > file` does not capture the errors.

## 9. Bash scripting and scheduling

Start each script with a safe header:

```bash
#!/usr/bin/env bash
set -euo pipefail
# -e stop when a command fails | -u stop on an undefined variable | pipefail: a pipe fails if any part fails
```

Rules that prevent most accidents: quote variables (`"$file"`), check inputs, write to a temporary file and then `mv` it into place, clean up with `trap ... EXIT`, and check the script with `shellcheck`.

`labs/server_healthcheck.sh` in this library is a full example. It is read-only and returns 0, 1 or 2, so cron or a monitoring tool can use it.

**Cron or systemd timer?**

| | Cron | systemd timer |
|---|---|---|
| Setup | One line | Two small files |
| Logs | You must redirect them | Automatic, in the journal |
| Missed run (server was off) | Lost | `Persistent=true` runs it at the next boot |
| Two runs at once | Possible: protect with `flock` | Not possible for one unit |

```
30 1 * * *  /usr/bin/flock -n /run/lock/report.lock /opt/scripts/report.sh >>/var/log/report.log 2>&1
```

**The classic cron bug:** "it works by hand but not in cron." Cron has a very short `PATH`, no login profile and another working directory. Use full paths.

## 10. Storage and LVM

![LVM layers](../assets/lvm.svg)

**Analogy:** physical volumes (PV) are bags of flour. You pour them into one bowl, the volume group (VG). From the bowl you make loaves, the logical volumes (LV). If one loaf is too small, take more from the bowl. If the bowl is empty, add another bag.

### Lab L3: grow a filesystem while it is in use

Script: `labs/lvm_lab.sh`. It uses small files as disks, so it cannot damage a real one.

**Tested output** (Ubuntu 24.04 VM):

```
### 1. Physical volume -> volume group -> logical volume -> filesystem -> mount
  Physical volume "/dev/loop0" successfully created.
  Volume group "labvg2751" successfully created
  Logical volume "data" created.
Filesystem                  Size  Used Avail Use% Mounted on
/dev/mapper/labvg2751-data  172M   28K  158M   1% /var/tmp/lvmlab.Arkpr3/data

### 2. The filesystem is getting full. Add a second disk and grow ONLINE
  Physical volume "/dev/loop1" successfully created.
  Volume group "labvg2751" successfully extended

Filesystem                  Size  Used Avail Use% Mounted on
/dev/mapper/labvg2751-data  411M   28K  391M   1% /var/tmp/lvmlab.Arkpr3/data
data still here: ledger file

### 3. Final layout
  PV         VG        Fmt  Attr PSize   PFree  
  /dev/loop0 labvg2751 lvm2 a--  296.00m      0 
  /dev/loop1 labvg2751 lvm2 a--  296.00m 140.00m
  VG        #PV #LV #SN Attr   VSize   VFree  
  labvg2751   2   1   0 wz--n- 592.00m 140.00m
  LV   VG        Attr       LSize   Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  data labvg2751 -wi-ao---- 452.00m                                                    

PASS (cleanup runs automatically)
```

The filesystem grew from 172 MB to 411 MB while it was mounted, and the file is still there. The key option is `-r` in `lvextend -r`: it also grows the filesystem. Without it, the volume is larger but `df` shows no change.

**Production notes**

- XFS can grow but **cannot shrink**. ext4 can shrink, but only offline.
- Put mounts in `/etc/fstab` by UUID, because `/dev/sdb` can change its name after a reboot. After each edit run `findmnt --verify` and `mount -a`. A mistake in `fstab` can stop the server from booting. Add `nofail` for disks that are not essential.
- An LVM snapshot is not a backup: it lives on the same disks.

## 11. How Linux boots, and how to rescue it

![Boot process](../assets/boot.svg)

| Where it stops | What you see | First action |
|---|---|---|
| Firmware | No boot device | Check the boot order, the disk and the RAID state in the iBMC |
| GRUB | `grub>` prompt | Boot rescue media, reinstall GRUB |
| Kernel or initramfs | Kernel panic, "unable to mount root fs" | Choose the **previous kernel** in the GRUB menu |
| systemd | "Emergency mode" | Usually a bad `/etc/fstab`. Log in as root, run `mount -o remount,rw /`, correct the line, reboot |

A normal SSH session is useless here. You need the console: Proxmox for a VM, the iBMC remote console for a Huawei server. **Practise this:** snapshot a VM, add a false line to `/etc/fstab`, reboot, and repair it.

# Part B. Production troubleshooting

## 12. The method

![Troubleshooting loop](../assets/method.svg)

1. **What exactly fails?** Who, where, since when? Get one real example with a time.
2. **What changed?** Most incidents follow a change: a deployment, a patch, a certificate date, more traffic.
3. **Protect first.** If customers are affected, restore the service before searching for the perfect cause. But **save the evidence first** (logs, `ps`, `ss`), because a restart destroys it.
4. **One hypothesis, one test, one change.** Write down each step with the time.
5. **Verify from the customer's side**, not only from the server.
6. **Prevent it.** Add monitoring, automation or documentation.

**USE method** for each resource (CPU, memory, disk, network): check **U**tilisation, **S**aturation (a queue is waiting) and **E**rrors.

**The first 60 seconds on a slow server:**

```bash
uptime                      # load over 1, 5 and 15 minutes: rising or falling?
dmesg -T | tail -20         # OOM kills, disk errors, network link changes
vmstat 1 5                  # r = waiting for CPU, b = waiting for disk, si/so = swapping, wa = I/O wait
iostat -xz 1 3              # per disk: await (ms), aqu-sz (queue), %util
free -h                     # look at "available", not "free"
ss -s                       # socket summary
top -b -n1 | head -20
```

**Load average** counts processes that are running, waiting for CPU, **or** in uninterruptible sleep (state D, usually disk). So high load with an idle CPU means a storage problem, not a CPU problem. Compare the load with `nproc`: a load of 8 is full on 8 CPUs and serious on 2.

### Lab L4: the incident simulator

`labs/incident_simulator.sh random` creates one hidden fault in a lab VM. Set a 15-minute timer, diagnose it, write three lines (symptom, evidence, cause), and then run `clean`. The outputs in the next chapter come from this simulator.

## 13. Eleven investigations

### 13.1 High CPU

```bash
top -b -n1 -o %CPU | head -15
pidstat -u 1 5                            # per process, over time
ps -o pid,ppid,user,lstart,cmd -p PID     # who started it, and when?
systemctl status PID                      # which service owns this PID?
```

**Tested output** (simulator fault `cpu`, shortened):

```
%Cpu(s): 64.4 us, 12.6 sy,  0.0 ni, 22.7 id,  0.0 wa,  0.0 hi,  0.3 si,  0.0 st
    PID USER      PR  NI    VIRT    RES    SHR S  %CPU  %MEM     TIME+ COMMAND
   3424 root      20   0    4752   3468   3208 R  98.1   0.1   0:08.35 bash

$ ps -o pid,ppid,user,etime,cmd -p 3424
   3424       1 root           00:14 /usr/bin/bash -c while :; do :; done

$ systemctl status 3424
● inc-worker1.service - /usr/bin/bash -c "while :; do :; done"
```

`systemctl status PID` is the useful trick: it names the *service* behind an anonymous process called `bash`.

Read the CPU line: **us** application code, **sy** kernel, **wa** waiting for disk, **st** stolen by the hypervisor. High `st` means the *physical host* is overloaded, so changes inside the VM will not help.

**Safe resolution:** a runaway job → stop it through its service. Real extra traffic → scale out. A Java process → take thread dumps (`jstack PID`, three times) *before* the restart. **Escalate** to the developers with the PID, start time, thread dump and graph.

### 13.2 High memory and the OOM killer

Linux uses spare memory as disk cache, so low "free" is normal. **"available"** is the number that matters. When memory really ends, the kernel's **OOM (out-of-memory) killer** ends one process.

```bash
free -h
ps -eo pid,user,rss,cmd --sort=-rss | head
journalctl -k | grep -iE 'out of memory|oom-kill|killed process'
```

**Tested output** (simulator fault `memory`, shortened):

```
kernel: oom-kill:constraint=CONSTRAINT_MEMCG,...,oom_memcg=/system.slice/inc-worker2.service,task=python3,pid=3530,uid=0
kernel: Memory cgroup out of memory: Killed process 3530 (python3) total-vm:95308kB, anon-rss:81536kB, ...
systemd[1]: inc-worker2.service: Main process exited, code=killed, status=9/KILL
systemd[1]: inc-worker2.service: Failed with result 'oom-kill'.
```

`constraint=CONSTRAINT_MEMCG` means that a *service limit* (cgroup) was reached, not that the whole server was full. `CONSTRAINT_NONE` means the server itself ran out. The solution differs: raise that service's limit or correct its leak, against adding RAM or moving a workload.

### 13.3 Disk full

```bash
df -hT; df -i                             # space AND inodes
du -xh / --max-depth=2 2>/dev/null | sort -h | tail -15      # -x: stay on this filesystem
lsof +L1                                  # deleted files that are still open
journalctl --disk-usage
```

**Tested output.** Three different faults all say "No space left on device":

```
A) REALLY FULL (fault: diskfull)
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0       60M   59M     0 100% /var/tmp/incident/payments
16K	/var/tmp/incident/payments/lost+found
59M	/var/tmp/incident/payments
59M	/var/tmp/incident/payments/log

B) DELETED BUT STILL OPEN (fault: deleted): df says 51M, du finds only 20K
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0       60M   51M  5.0M  91% /var/tmp/incident/payments
20K	/var/tmp/incident/payments
COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF NLINK NODE NAME
sleep   3608 root    9w   REG    7,0 52428800     0   12 /var/tmp/incident/payments/app.log (deleted)

C) NO INODES LEFT (fault: inodes): 1% of the space is used, 100% of the inodes
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0       60M   60K   55M   1% /var/tmp/incident/payments
Filesystem     Inodes IUsed IFree IUse% Mounted on
/dev/loop0       2000  2000     0  100% /var/tmp/incident/payments
touch: cannot touch '/var/tmp/incident/payments/x': No space left on device
```

**Safe resolution**

- **Never delete files you cannot identify**, and never touch database files such as `pg_wal` or `ibdata1`. Deleting them destroys the database.
- An open log: `truncate -s 0 app.log` frees the space without a restart. Copy it first if somebody needs it.
- A deleted but open file: restart or reload the process that holds it.
- Journals: `journalctl --vacuum-size=500M`. Then grow the volume with LVM (chapter 10).
- **Prevent:** set up `logrotate`, warn at 80%, act at 90%.

### 13.4 A service does not start

`systemctl status X` → `journalctl -u X -n 50` → `systemctl cat X` → test the configuration (`nginx -t`, `sshd -t`).

| Message | Meaning |
|---|---|
| `Address already in use` | Another process has the port: `ss -ltnp 'sport = :8080'` |
| `status=203/EXEC` | The program path is wrong, or the file is not executable |
| `status=217/USER` | The user in `User=` does not exist |
| `status=200/CHDIR` | `WorkingDirectory=` does not exist |
| `start request repeated too quickly` | Too many failures. Correct the cause, then `systemctl reset-failed X` |
| `code=killed, signal=KILL` | Often the OOM killer. See 13.2 |

### 13.5 The application is down

Test from the inside to the outside, and stop at the first failure:

```bash
systemctl is-active wallet-api                       # 1. does the process run?
ss -ltnp | grep 8085                                 # 2. does it listen? On 127.0.0.1 only, or on all addresses?
curl -sS -m5 -w '\n%{http_code} %{time_total}s\n' http://127.0.0.1:8085/health    # 3. does it answer locally?
curl -sS -m5 http://SERVER-IP:8085/health            # 4. from another host: firewall? routing?
curl -sSv https://api.example.com/health             # 5. DNS, TLS, load balancer
```

If step 3 works and step 4 fails, the application is healthy and the problem is the listen address, the firewall or the network. **502** from a proxy means the backend refused or broke the connection. **504** means the backend was too slow.

### 13.6 Network problems

See the *Networking Guide* (Documents 40–42). Quick order: `ip -br a` → `ip route` → ping the gateway → `dig` the name → `nc -vz HOST PORT` → `tcpdump`.

### 13.7 SSH fails

See the *SSH Guide* (Document 39), chapter "Seven failures". Quick meaning: **refused** = the host answers but nothing listens. **Timed out** = a firewall, a route, or the host is down. **Permission denied** = the network is fine, and the problem is the user, key or permissions.

### 13.8 Permission denied

**Tested output** (simulator fault `perms`). The user `daemon` cannot read the report, although the *file* itself is readable for everybody:

```
cat: /var/tmp/incident/payments/reports/today.csv: Permission denied
f: /var/tmp/incident/payments/reports/today.csv
drwxr-xr-x root   root /
drwxr-xr-x root   root var
drwxrwxrwt root   root tmp
drwxr-xr-x root   root incident
drwxr-xr-x root   root payments
drwx------ nobody root reports
-rw-r--r-- nobody root today.csv
```

The directory `reports` is `drwx------` and belongs to `nobody`. That is the cause.

Read `namei` from top to bottom. The first directory without `x` for your user is the cause. If everything allows access, check ACLs (`getfacl`), SELinux or AppArmor, and a read-only mount (`findmnt -T /path`).

### 13.9 Unexpected reboot

```bash
last -x reboot shutdown | head        # a reboot with no "shutdown" line before it = not a clean shutdown
journalctl --list-boots
journalctl -b -1 -e                   # the last lines before the restart
journalctl -b -1 -k | grep -iE 'panic|oom|mce|hardware error|thermal'
ls /var/crash
```

If the old journal simply stops in the middle, with no shutdown messages, think of power loss, a hardware reset or a hang. The answer is then *outside* the operating system: the iBMC event log, or the hypervisor's log. If `--list-boots` shows only one boot, the journal is not kept on disk: create `/var/log/journal` and restart `systemd-journald`.

### 13.10 Slow performance

Ask "slow since when, compared with what?" You need a **baseline**. `sar` (package `sysstat`) records history: `sar -u -f /var/log/sa/sa24` shows CPU on the 24th (the Debian family stores it in `/var/log/sysstat`).

| `vmstat`/`iostat` shows | Bottleneck | Next step |
|---|---|---|
| `r` well above the CPU count, `id` near 0 | CPU | 13.1 |
| `si`/`so` not zero, all the time | Memory | 13.2 |
| `b` high, `wa` high, `await` high | Disk | `iotop`, the storage team, database queries |
| All low, but the application is slow | Something *outside*: locks, a remote API, DNS | Application logs, database locks, `strace -c -p PID` |

The last row is very common in mobile money. The server looks healthy, but every request waits for a partner bank.

> `%util` near 100 does not prove that an SSD or a RAID volume is full, because they serve many requests in parallel. Trust `await` and the queue length.

### 13.11 Storage errors

Signs: `I/O error`, `Remounting filesystem read-only`, `Buffer I/O error` in `dmesg -T`.

1. The filesystem went read-only to **protect** your data. Do not simply remount it as writable.
2. Check the hardware: `smartctl -a /dev/sda` and, for a hardware RAID controller, the iBMC storage page or the controller tool. The OS often sees only the virtual disk.
3. Confirm a good backup **before** any repair.
4. Run `fsck` (ext4) or `xfs_repair` (XFS) **only on an unmounted** filesystem. On a mounted one it can destroy data. This needs change approval.
5. **Escalate** to the hardware vendor with the serial number and logs.

# Part C. Senior level

## 14. Hardening checklist

| Control | How to check |
|---|---|
| Only needed ports are open | `ss -ltnup`, and from outside `nmap` (with authorisation) |
| SSH: keys only, no direct root | `sshd -T \| grep -E 'passwordauth\|permitrootlogin'` |
| Accounts with an empty password: none | `awk -F: '($2==""){print $1}' /etc/shadow` |
| Only root has UID 0 | `awk -F: '($3==0){print $1}' /etc/passwd` |
| SELinux/AppArmor is on | `getenforce` / `aa-status` |
| Security patches are current | `dnf updateinfo list security` / `apt list --upgradable` |
| Audit rules watch key files | `auditctl -l`, for example `-w /etc/passwd -p wa -k identity` |
| Logs leave the server | A central log platform, so an attacker cannot erase them |
| Time is synchronised | `chronyc tracking` |

Follow a public baseline such as the CIS Benchmarks, and record each exception with a reason and an owner. Hardening without testing causes outages: test, then roll out in stages.

## 15. Resource limits and tuning

- **Per service:** `MemoryMax=`, `CPUQuota=`, `LimitNOFILE=` in the unit file. `/etc/security/limits.conf` applies to **login sessions, not systemd services**. This is a frequent misunderstanding.
- **"Too many open files":** check `cat /proc/PID/limits` and `ls /proc/PID/fd | wc -l`. If the number only grows, the application leaks connections, and raising the limit only delays the failure.
- **Kernel parameters:** `sysctl -a`; store changes in `/etc/sysctl.d/99-app.conf` and load them with `sysctl --system`.
- **Change one thing, measure, keep or undo.** Never copy a "performance sysctl list" from the internet.

## 16. Design thinking

A senior engineer asks *what happens when this fails?* For each server write down: what it does, what depends on it, how to rebuild it, how long that takes, and when you last tested it. Two rules follow:

- **Cattle, not pets.** If only one person knows how the server was built, that is a risk. Put its configuration in Ansible and Git.
- **Availability arithmetic.** 99.9% allows 43 minutes of downtime in 30 days. 99.99% allows about 4 minutes, which is less than one manual reaction. So "four nines" requires automatic failover, and that costs money. Give the business the choice in those words.

# Part D. Revise and prove it

## 17. Quick revision

- Space **and** inodes. Space **and** deleted open files.
- Load includes disk waiters. Compare it with `nproc`.
- "available", not "free".
- `start` is now, `enable` is at boot.
- `usermod -aG`: never forget `-a`.
- Refused = nothing listens. Timeout = blocked or down. Denied = identity.
- Evidence first, restart second.

## 18. Interview questions with reasoning

**Q1. The disk is 100% full, but `du` finds only 60%. Why?**
Probably deleted files that are still open: `du` counts names, `df` counts blocks. I would confirm with `lsof +L1`, then restart or reload the holding process. A second possibility is data hidden *under* a mount point, which a bind mount of `/` reveals.

**Q2. Load is 40 on an 8-CPU server, but the CPU is 90% idle.**
Load includes processes in state D. I would list them (`ps -eo stat,pid,wchan:30,cmd | grep '^D'`) and check `iostat` and NFS mounts. A dead NFS server is a classic cause. More CPU would not help.

**Q3. Would you restart a hung payment service immediately?**
I would first spend about one minute collecting evidence: thread dump, sockets, last logs. Then I would restart it, because customers matter more than a perfect diagnosis. In parallel I would check for payments left in *pending*, because a restart can interrupt them.

**Q4. A cron job runs twice at the same time and creates duplicate reports. How do you prevent it?**
A lock (`flock -n`) or a systemd timer. I would also make the job safe to repeat (idempotent), because a lock protects only one server.

## 19. Practice questions

1. What is the numeric mode of `rwxr-x---`?
2. Which command shows the log of the *previous* boot?
3. Why can you not kill a process in state D?
4. `df -h` shows 40% used, but new files fail. What do you check?
5. A unit shows `status=203/EXEC`. What are two possible causes?
6. Write a command that shows the ten IP addresses with the most requests in `access.log`.
7. Why is `kill -9` on a database bad practice?
8. A user can read `/data/a.txt` as root only. Which command shows every permission on the path?

**Answers:** 1) 750. 2) `journalctl -b -1`. 3) It waits inside a kernel call that cannot be interrupted, normally I/O. 4) Inodes: `df -i`. 5) A wrong path or no execute permission; also a missing interpreter in the `#!` line or the wrong CPU architecture. 6) `awk '{print $1}' access.log | sort | uniq -c | sort -rn | head`. 7) No clean shutdown, so crash recovery and a longer start. 8) `namei -l /data/a.txt`.

## 20. Practical assessment

You pass when you do this in a fresh VM **without notes** and keep the evidence (commands and output) in your study log:

1. Install Linux with LVM and a separate `/var` (60 min).
2. Create two users with different sudo rights and prove the limits (15 min).
3. Deploy a service that restarts after a failure and survives a reboot (30 min).
4. Grow `/var` online by 2 GB (10 min).
5. Solve three faults from `incident_simulator.sh random`, 15 minutes each, with a written cause.
6. Repair a VM that does not boot because of `/etc/fstab` (20 min).

# References

- Linux manual pages: `man 7 signal`, `man systemd.exec`, `man 5 proc`, and <https://man7.org/linux/man-pages/>
- Red Hat Enterprise Linux documentation: <https://docs.redhat.com/>
- Ubuntu Server documentation: <https://documentation.ubuntu.com/server/>
- openEuler documentation: <https://docs.openeuler.org/>
- Linux kernel administrator's guide: <https://docs.kernel.org/admin-guide/>
- CIS Benchmarks: <https://www.cisecurity.org/cis-benchmarks>
