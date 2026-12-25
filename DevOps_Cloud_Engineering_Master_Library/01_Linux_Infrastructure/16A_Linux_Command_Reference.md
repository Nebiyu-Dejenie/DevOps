---
title: "Linux Command Reference and Advanced Topics"
subtitle: "Supplement to Document 16"
---

# How to use this reference

**Part A** is a table for daily work: what the command does, how to write it, what you normally see, and what people do wrong. **Part B** explains advanced topics with small experiments. The outputs come from an Ubuntu 24.04 VM (kernel 6.8). Commands that were not run there: `htop`, `locate`, `fdisk`, `fsck`, `mtr`, `wget`, and those for RPM and SUSE systems (Document 34 has tests for RPM).

**Learn five commands per day:** read the line, cover the right side, say the mistake aloud, run it in your lab.

# Part A. Commands

## System information

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **uname** | Shows kernel and architecture | `uname -srm` | `Linux 6.8.0-155-generic x86_64` | Kernel version is not the distribution version | Choose the right package: x86_64 or aarch64 |
| **hostnamectl** | Name, OS, kernel; can change the name | `hostnamectl` | Static hostname, OS, architecture | `set-hostname` changes the server: needs approval | First line of every ticket |
| **uptime** | Running time and load | `uptime` | `up 9 min, load average: 0.09, 0.41, 0.36` | Load is not CPU percent. Compare it with the number of cores | Did the server restart at night? |
| **lscpu** | Processor, cores, NUMA | `lscpu` | `CPU(s): 3` | vCPU are not real cores | Is load 8 high? With 16 cores, no |
| **lsblk** | Disks, partitions, volumes | `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS` | Tree of devices | Names (`sda`) can change after a restart. Use UUID | Before every disk task |
| **lsmem** | Memory blocks | `lsmem` | `Total online memory: 3G` | Less than installed? DIMM fault | Check after a memory exchange |
| **dmidecode** | Hardware data from the firmware | `sudo dmidecode -s system-serial-number` | Serial number; `QEMU` as manufacturer in a VM | In a VM it shows virtual values | Ticket for the vendor |

## Files

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **pwd, cd, ls** | Where am I, go, show | `ls -la DIR` | `drwxrwxr-x 3 lab lab 4096 ...` | `ls` without `-a` hides names with a dot | Sort by time: `ls -lt` |
| **mkdir** | Creates directories | `mkdir -p a/b/c` | No output | Without `-p` it fails if the parent is missing | Deployment directories |
| **cp** | Copies | `cp -av SRC DST` | `'data' -> '/tmp/copy1'` | Without `-a`, owner and time are lost | Copy of a configuration before a change: `cp -a x x.$(date +%F)` |
| **mv** | Moves or renames | `mv -n OLD NEW` | No output | Overwrites without a question. `-n` prevents it | Switch between two versions |
| **rm** | Deletes. No recycle bin | `rm -i FILE` | No output | **A space in `rm -rf /srv/ app` deletes the whole /srv.** Use `ls` with the same pattern first | Remove files by a retention rule only |
| **touch, stat** | Creates or changes time; shows details | `stat -c '%A %a %U:%G' FILE` | `-rw-rw-r-- 664 lab:lab` | `touch` changes the modification time: evidence | Who changed the file, and when? |
| **find** | Searches the disk now | `find /var -xdev -type f -size +500M` | List of files | `-delete` at the wrong position deletes everything. Always run without it first | Who fills the disk? |
| **locate** | Searches an index, quick | `locate nginx.conf` | Paths | The index is old: `sudo updatedb` | Find a configuration |
| **ln** | Creates links | `ln -s TARGET NAME` | `data/link -> a.txt` | A relative target counts from the place of the link | `current -> release-42` for deployments |
| **chmod** | Changes permissions | `chmod 640 FILE` | No output | `777` is never the solution | Private key: 600 |
| **chown, chgrp** | Changes owner, group | `chown app:app FILE` | No output | `-R` on the wrong directory. There is no undo | After a restore |
| **getfacl, setfacl** | More precise permissions (ACL) | `setfacl -m u:www-data:r FILE` | `ls` shows a `+`: `-rw-rw-r--+` | People forget to look for the `+` | One additional reader without a new group |

## Processes

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **ps** | Picture of the processes | `ps -eo pid,ppid,stat,etime,rss,cmd --sort=-rss` | Table | `ps` CPU is an average since the start | Which process uses the memory? |
| **top, htop** | Live view | `top -o %MEM` | Refresh every 3 s | Many D-state processes = waiting for disk | First look at a slow server. Key `1` shows all cores |
| **pgrep, pkill** | Find or signal by name | `pgrep -a sleep` | `1379 sleep 300` | `pkill java` ends **all** Java processes | Always `pgrep` before `pkill` |
| **kill** | Sends a signal | `kill PID` | Exit code 143 = 128 + 15 | `-9` gives no time to save. Last choice | TERM, wait 30 s, then decide |
| **nice, renice** | Priority: 19 low, -20 high | `renice -n 10 -p PID` | `old priority 0, new priority 10` | Affects CPU, not disk. Disk: `ionice` | Backup during working hours |

## Storage

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **df** | Free space of filesystems | `df -hT; df -i` | `/dev/root ext4 11G 703M 9.9G 7% /` | Forgetting inodes: `df -i` 100% also means "no space" | Daily check |
| **du** | Size of directories | `sudo du -xh --max-depth=1 /var \| sort -rh` | `113M /var/cache` | Without `-x` it enters other filesystems | Find the cause of a full disk |
| **fdisk, parted** | Shows and changes partitions | `sudo fdisk -l` | Partition table | **Writing destroys data.** Only `-l` for investigation | New disk with approval |
| **blkid** | UUID and type | `sudo blkid` | `UUID="..." TYPE="ext4"` | – | Lines for `/etc/fstab` |
| **mount, umount** | Attaches, detaches | `findmnt; mount -a` | `findmnt`: source, type, options | "target is busy": `fuser -vm DIR`. After changing fstab always test `mount -a` | A wrong fstab stops the next boot |
| **fsck, xfs_repair** | Repairs a filesystem | `fsck -n DEV` | clean | **Never on a mounted filesystem.** `-n` only reads | After a storage fault, with backup |
| **pvs, vgs, lvs, lvextend** | LVM volumes | `lvextend -r -L +5G /dev/vg/lv` | Free space in `VFree` | Without `-r` the filesystem does not grow | Document 16, chapter 10 |
| **mkswap, swapon** | Swap memory | `swapon --show` | `/swap.lab file 256M 0B` | Swap in use is not a fault. Constant `si/so` in vmstat is | Reserve against sudden peaks |

## Network

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **ip** | Addresses, links, routes | `ip -br a; ip r; ip route get ADDR` | `ens3 UP 10.0.2.15/24` | Changes with `ip` disappear at restart | Which way does the packet take? |
| **ss** | Sockets and ports | `ss -tulpn` | `LISTEN 0.0.0.0:22` | `127.0.0.1:5432` is not reachable from outside | Does the service listen? |
| **ping** | Reachability | `ping -c 4 HOST` | `0% packet loss` | No answer can also be a firewall | First test, not the only one |
| **traceroute, tracepath, mtr** | Path to the destination | `mtr -rwc 50 HOST` | Loss 0% at the *last* hop | Loss only in the middle is often normal: routers answer ICMP slowly | Evidence for the provider |
| **dig, nslookup** | Asks DNS | `dig +short NAME @SERVER` | An address | `nslookup` does not read `/etc/hosts`. `getent hosts` does | Document 43 |
| **curl** | HTTP and more | `curl -sS -m 5 -o /dev/null -w '%{http_code} %{time_total}\n' URL` | `200 0.120` | `-k` hides certificate faults | Is the API alive? |
| **wget** | Downloads | `wget -c URL` | Saved | Check the checksum afterwards | Installation files |
| **tcpdump** | Shows packets | `sudo tcpdump -ni eth0 -c 20 port 443` | SYN, SYN-ACK, ACK | Customer data can be inside. Limit with `-c` | Does the packet arrive? |

## Services and logs

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **systemctl** | Controls services | `systemctl status NAME` | `active (running)` | `enable` = at boot, `start` = now. You need both: `enable --now` | `systemctl --failed` every morning |
| **service** | Old form | `service NAME status` | – | Works, but shows less | Old scripts |
| **journalctl** | Reads the journal | `journalctl -u NAME --since -1h -p warning` | Lines with time | Without rights you see only your own messages | Cause of a restart: `journalctl -b -1` |
| **less, cat, head, tail** | Shows files | `less +F FILE; tail -n 50 FILE` | – | `cat` on a 5 GB log. `less` does not load everything | In `less`: `/word`, `n`, `G`, `q` |
| **grep** | Finds lines | `grep -c ERROR app.log` | `3` | `.` is any character. `-F` = exact text | `grep -C 3` shows the environment |
| **awk** | Works with columns | `awk '{print $4}' app.log` | `TX1` | Quote with `'...'` | Count error reasons |
| **sed** | Replaces, cuts lines | `sed -n '2,3p' FILE` | Lines 2 and 3 | `-i` changes the file. First without it, or `-i.bak` | Mask data: `s/TX[0-9]*/TX***/` |
| **logrotate** | Rotates logs | `logrotate -d /etc/logrotate.conf` | Plan only: `-d` changes nothing | Missing `copytruncate` or reload: the service writes into the old file | Disk stays free |

## Packages

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **apt, dpkg** | Debian family | `apt list --upgradable; dpkg -S FILE` | – | Interrupted? `dpkg --configure -a` | Document 34 |
| **dnf, rpm** | RHEL family, openEuler | `dnf history; rpm -V PACKAGE` | No output from `rpm -V` = unchanged | `rpm -i` ignores the repositories | Document 34 |
| **zypper** | SUSE | `zypper patches` | – | `up` and `patch` are different | Document 34 |

## Security

| Command | What and why | Syntax | Healthy or typical output | Common mistake | Maintenance use |
|---|---|---|---|---|---|
| **sudo** | One command as another user | `sudo -l` | List of allowed commands | `sudo su -` hides who did what | Personal responsibility |
| **passwd, chage** | Password, expiry | `sudo chage -l USER` | `Password expires: never` | – | Monthly account review |
| **ssh, ssh-keygen** | Remote login, keys | `ssh-keygen -t ed25519` | – | Private key without a passphrase on a laptop | Document 39 |
| **nft, ufw, firewall-cmd** | Firewall | `sudo nft list ruleset` | Rules with `policy drop` | First allow SSH | Document 45 |
| **getenforce, restorecon, ausearch** | SELinux | `ausearch -m AVC -ts recent` | `<no matches>` | `setenforce 0` as a solution | Document 34, chapter 6 |

# Part B. Advanced topics with experiments

## Streams, pipes and exit codes

Each process has three open files: **0** input, **1** normal output, **2** errors.

| You write | Meaning |
|---|---|
| `cmd > f` | Output into a file (overwrites) |
| `cmd >> f` | Adds |
| `cmd 2> err` | Only errors |
| `cmd > all 2>&1` | Both. **The order matters:** `2>&1 > all` sends errors to the screen |
| `cmd \| tee f` | Screen and file |
| `cmd < f`, `<<<"text"` | Input |

```
$ false | true; echo ${PIPESTATUS[@]}
1 0
```

A pipe normally reports only the *last* command. So a failed backup in `pg_dump | gzip` looks successful. Use `set -o pipefail` in scripts.

**The opposite trap, found in this library:** `nft list ruleset | grep -q "hook input"` with `pipefail` reported "no firewall", although one was active. `grep -q` stops after the first match, `nft` then receives a broken pipe and returns an error. Read the output into a variable first.

## File descriptors

`ls -l /proc/PID/fd` shows every open file of a process. "Too many open files" means that the limit is reached: `ulimit -n` (1024 in our test), and for a service `LimitNOFILE=` in its unit. A deleted file that is still open keeps its space: `lsof +L1`.

## Signals

| Signal | Number | Meaning |
|---|---|---|
| HUP | 1 | Often "read your configuration again" |
| INT | 2 | Ctrl+C |
| KILL | 9 | End at once, cannot be caught |
| TERM | 15 | Please end. Default of `kill` |
| STOP / CONT | 19 / 18 | Pause / continue. `ps` shows state `T` |

**Tested:** a process ended by TERM returned the exit code **143 = 128 + 15**. In the same way, 137 = 128 + 9: killed, very often by the memory limit (OOM).

## Regular expressions

| Pattern | Matches |
|---|---|
| `^` `$` | Start, end of the line |
| `.` `*` `+` `?` | Any character; 0 or more; 1 or more; 0 or 1 |
| `[0-9]{3}` | Three digits |
| `(a\|b)` | a or b |
| `\b` | Word border |

```
$ grep -oP '(?<=ERROR )TX\d+' app.log          # number after ERROR, without the word itself
TX1
TX3
TX4
$ awk '$3=="ERROR"{$1=$2=$3=$4=""; n[$0]++} END{for(k in n) print n[k], k}' app.log | sort -rn
2     partner timeout
1     wrong pin
```

## Memory and swap

`available` in `free` is the number that counts: memory for new programs without swapping. `buff/cache` is not lost, Linux gives it back. The kernel starts the **OOM killer** when nothing is left: `journalctl -k | grep -i "out of memory"`. **PSI** (*Pressure Stall Information*, `/proc/pressure/memory`) says how much time was lost by waiting. In our quiet VM: `some avg10=0.00`.

`vm.swappiness` (60 in the test) says how early the kernel prefers swapping. Database servers often use a low value such as 1–10. Follow the recommendation of the database vendor.

## CPU scheduling

The scheduler divides time by weight. `nice` changes the weight, cgroups (`CPUWeight=`, `CPUQuota=` in systemd) limit a whole service. `cpu.stat` in the cgroup shows `nr_throttled`: the service wanted more than its quota.

## Kernel modules

`lsmod` lists, `modinfo` explains, `modprobe NAME` loads with dependencies, `/etc/modules-load.d/*.conf` loads at boot, `blacklist NAME` in `/etc/modprobe.d/` prevents automatic loading. After changes for disks needed at boot, rebuild the initramfs.

## Start time

`systemd-analyze` in the test: `7.3 s (kernel) + 58.6 s (userspace)`. `systemd-analyze blame` and `critical-chain` show who waits for whom. Our VM is emulated without hardware support, therefore it is slow.

# Self-test

1. Which command shows inodes?
2. Exit code 137: what happened?
3. Difference between `enable` and `start`?
4. Write a command that shows the 10 largest files under `/var`, only on this filesystem.
5. Why can `rpm -V` print nothing?

*Answers:* 1. `df -i`. 2. Ended by KILL, often memory. 3. At boot / now. 4. `sudo find /var -xdev -type f -printf '%s %p\n' | sort -rn | head`. 5. Everything is unchanged.

**Assessment:** a colleague reads 20 "maintenance uses" from the tables. You write the command without help. *Pass:* 18 correct, and no dangerous command without its warning.

# References

- Manual pages: `man COMMAND`, `man 7 signal`, `man 7 regex` · GNU coreutils: <https://www.gnu.org/software/coreutils/manual/>
