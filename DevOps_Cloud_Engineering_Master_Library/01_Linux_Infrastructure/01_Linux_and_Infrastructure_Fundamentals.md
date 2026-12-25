---
title: "Linux and Infrastructure Fundamentals"
subtitle: "Document 01. The foundation in one weekend, and the map to the deep documents"
---

# How to use this guide

This is the **entrance** to the infrastructure part of the library. It explains the basic model in simple words and shows where each subject becomes deep. If you can answer the test in chapter 9 without notes, go directly to Documents 16, 39 and 40.

**Tested output** comes from a Linux x86-64 lab machine. Your numbers will be different.

| Subject | First understanding here | Deep document |
|---|---|---|
| Linux, permissions, services, Bash | Chapters 2, 3 | 16, 16A, 34 |
| CPU, memory, disk, performance | Chapter 4 | 16 (part B), 48 |
| Servers, virtualization | Chapter 5 | 31–33, 38, 49 |
| Networks, DNS, DHCP, firewall, VPN | Chapter 6 | 40–42, 43 |
| Storage | Chapter 4 | 44 |
| Troubleshooting | Chapter 7 | 11, 16, 23 |

# 1. The whole picture

**One sentence:** an application is a program that waits for requests, and everything below it exists to give this program CPU, memory, storage and a network address.

> **Analogy.** A restaurant. The application is the cook. CPU is the number of hands, memory is the work table, disk is the store room, and the network is the door. If guests wait, ask first *which one* is the problem. A larger store room does not help a cook without hands.

```
 customer -> DNS -> network -> firewall -> web server -> application -> database -> disk
                                             \________ Linux kernel ________/
                                              \_ virtual machine or container _/
                                               \________ hardware __________/
```

Almost every problem of your working life is on this line. Learn the line, and you always know the next question.

# 2. Linux in ten ideas

1. **The kernel** controls hardware and gives programs their share. Everything else is a program.
2. **Everything looks like a file:** disks (`/dev/sda`), kernel values (`/proc`), devices.
3. **One tree** starts at `/`. Other disks are *mounted* into it.
4. **A process** is a running program with a number (PID) and an owner.
5. **Users and groups** decide rights. `root` (number 0) may do everything, therefore work as a normal user with `sudo`.
6. **Rights** exist for owner, group and others: read 4, write 2, execute 1. `640` = owner reads and writes, group reads, others nothing.
7. **Services** run in the background, controlled by **systemd**.
8. **Text configuration** in `/etc`, **logs** in the journal and `/var/log`, **changing data** in `/var`.
9. **Small tools connected with pipes** solve large tasks.
10. **Packages** install software with signature and dependencies: `apt` (Debian, Ubuntu), `dnf` (Red Hat family, openEuler).

## Twenty commands for the first week

| To | Command |
|---|---|
| Where am I, what is here | `pwd`, `ls -la` |
| Read | `less FILE`, `tail -f FILE` |
| Search in files, find files | `grep -rn TEXT DIR`, `find DIR -name '*.log'` |
| Disk space, directory size | `df -h`, `du -sh DIR` |
| Processes | `ps aux`, `top` |
| Memory | `free -h` |
| Service | `systemctl status NAME`, `journalctl -u NAME -n 50` |
| Address, route, open ports | `ip -br a`, `ip route`, `ss -tlnp` |
| Name, connection | `getent hosts NAME`, `curl -v URL`, `nc -vz HOST PORT` |
| Who am I, who was here | `id`, `last` |
| Help | `man COMMAND`, `COMMAND --help` |

All of these only read. Commands that change (`rm`, `chmod`, `kill`, `systemctl restart`) need one more thought: *Which machine am I on? What if I am wrong?*

# 3. From start to service

Power → firmware (UEFI) → boot loader (GRUB) → kernel → **systemd** → services → login.

If the server "does not come back", find out **where in this chain** it stops. The remote console (iBMC, iDRAC, iLO) shows it, SSH does not, because SSH is almost at the end of the chain.

A minimal Bash script with the three habits that matter:

```bash
#!/usr/bin/env bash
set -euo pipefail                         # stop at the first error
limit=${1:-85}                            # a default that can be changed
df -P -x tmpfs | awk -v l="$limit" 'NR>1 && $5+0 > l {print $6, $5; bad=1} END {exit bad}'
```

It prints filesystems above the limit and returns 1 when there is one. A scheduler or a monitoring system can use that. More in Documents 16 and 47.

# 4. Performance: four resources

| Resource | Busy | Overloaded (this is the problem) | Look with |
|---|---|---|---|
| CPU | High use | More runnable tasks than CPUs for a long time | `uptime`, `vmstat 1 5` (column `r`) |
| Memory | Little "free" (normal!) | Little *available* and swapping | `free -h`, `vmstat` (`si`, `so`) |
| Disk | High `%util` | High waiting time per request | `iostat -x 1 3` (`await`) |
| Network | High throughput | Drops, retransmissions | `ip -s link`, `nstat -az TcpRetransSegs` |

**Load average** counts tasks that run *or wait* (also for the disk). Load 8 on 16 CPUs is relaxed. Load 8 on 2 CPUs means a queue. So always divide by `nproc`.

**Orders of size to remember:** memory about 100 nanoseconds, SSD about 0.1 milliseconds, hard disk about 10 milliseconds, another city 5 to 30 milliseconds, another continent 100 to 200 milliseconds. A program that asks the database 200 times across 1 millisecond of network waits 0.2 seconds without any slow part. **Many small waits** are the hidden reason for "everything is green but slow".

**Disks:** two numbers. *Throughput* (MB/s) matters for backups, *IOPS* (operations per second) for databases.

# 5. Servers, virtual machines, containers

| | Physical server | Virtual machine | Container |
|---|---|---|---|
| Is | Real hardware | Software computer with own kernel | Isolated process |
| Ready in | Days to weeks | Minutes | Seconds |
| If it breaks | Technician, spare part | Restart on another host | The platform starts a new one |

A server differs from a PC by: error-correcting memory (ECC), two power supplies, disks that you can change while running, and a **management controller** that works even when the operating system is dead.

> **Never confuse these three ways of access:**
> **1. Management controller** (iBMC and others): hardware, power, console. Own network, own password.
> **2. SSH or RDP:** the operating system.
> **3. Application login:** the web page or app of the business.
> "The server is not reachable" always needs the question: *by which of the three?*

**CPU architecture:** x86-64 (Intel, AMD) and ARM64 (Kunpeng, Graviton, Ampere) need different programs. `uname -m` shows `x86_64` or `aarch64`. Check it before every download.

# 6. Networks

## Address, mask, gateway

`10.20.5.17/24` means: the first 24 bits (`10.20.5`) are the network, the rest is the host. 256 addresses, 254 usable. Another network is reached through the **gateway**.

| Size | Addresses | Use |
|---|---|---|
| /30 | 4 | Line between two routers |
| /24 | 256 | One department or server network |
| /16 | 65,536 | A complete site |

## What happens when you open `https://wallet.bank.lab`

1. **DNS:** name → address. (Asks the resolver, UDP and TCP port 53.)
2. **Route:** own network or gateway? **ARP** finds the hardware address of the next device.
3. **TCP:** SYN → SYN-ACK → ACK on port 443. *Now* the connection exists.
4. **TLS:** certificate checked, key agreed.
5. **HTTP:** request and answer with a status code.

See all five in one command:

```bash
curl -so /dev/null -w 'DNS %{time_namelookup}  TCP %{time_connect}  TLS %{time_appconnect}  first byte %{time_starttransfer}  total %{time_total}  HTTP %{http_code}\n' https://example.com/
```

**Tested output** (to `pypi.org`, a large public server):

```
DNS 0.002500  TCP 0.002760  TLS 0.010475  first byte 0.062045  total 0.065635  HTTP 200
```

The numbers add up from left to right. Here the program on the other side needed about 0.05 of the 0.066 seconds. A large jump shows the slow step. Jump at "first byte" = the application is thinking.

| Error | Meaning | Look at |
|---|---|---|
| `Could not resolve host` | Step 1 | DNS |
| `No route to host` | Step 2 | Route, cable, sometimes a firewall |
| `Connection timed out` | Step 3, **silence** | Firewall drops, wrong address |
| `Connection refused` | Step 3, **"no"** | Host works, nothing listens on the port |
| `certificate has expired` | Step 4 | Certificate, clock |
| `502`, `503`, `504` | Step 5 | Web server fine, application behind it not |

**Refused is good news:** the network works. **Timeout is silence:** somebody throws packets away.

## Three helpers

- **DHCP** gives address, mask, gateway and DNS to a computer. Servers usually have fixed addresses or a reservation. Sign of a failure: address `169.254.x.x`.
- **Firewall:** a list of allowed connections, the rest is forbidden. *Stateful* means that answers are allowed automatically.
- **VPN** (virtual private network): an encrypted tunnel through a foreign network. Site to site (IPsec) or person to site. "Tunnel is up" does not mean "route is correct".

# 7. The method of troubleshooting

1. **Define:** what exactly, since when, who is affected, what still works?
2. **What changed?** Most problems follow a change.
3. **Divide the line** of chapter 1 in the middle. Test there. Now half of the causes are gone.
4. **One theory, one test.** Read before you change.
5. **One change at a time,** with a way back. Note the time.
6. **Verify from the view of the customer**, not only `systemctl status`.
7. **Write it down.**

> **Example.** Website does not open. In the middle of the line: `curl http://127.0.0.1` *on* the server. Works → problem is before it (network, firewall, DNS). Does not work → problem is on the server or behind. One command, half of the world removed.

# 8. Lab I1: meet your own machine

**Objective:** describe any Linux server in ten minutes. **Prerequisites:** any Linux, no root. Everything is read-only.

```bash
uname -m; . /etc/os-release; echo "$PRETTY_NAME"      # architecture and system
nproc; free -h | sed -n 2p; df -hT / | tail -1         # CPUs, memory, main disk
systemd-detect-virt || true                            # virtual? which kind?
ip -br address; ip route | head -3                     # addresses and gateway
ss -tlnp | head                                        # who listens?
uptime; systemctl --failed --no-pager 2>/dev/null | head -5
```

**Example of the first lines, tested:**

```
x86_64
Ubuntu 24.04.5 LTS
```

Write the result as five sentences: *This is a … with … CPUs and … memory. It runs … . Its main disk is … % full. It listens on … . Unusual is … .* Then run `labs/server_healthcheck.sh` (Document 16) and compare it with your own judgement.

**Continue** with `labs/incident_simulator.sh`: it breaks a small lab service, and you find the cause.

# 8A. Inside: what the kernel does for one request

![One request inside a Linux server](../assets/in_request.svg)

**One sentence:** a program can calculate alone, but for everything else (network, disk, time, other programs) it must ask the kernel with a **system call**.

**1. The connection.** The kernel does the TCP handshake **alone**, before your program knows anything. The finished connection waits in the **accept queue**. If the program is too slow, this queue becomes full. Then the port is "open", but new customers wait.

```bash
ss -ltn        # for LISTEN: Recv-Q = waiting now, Send-Q = size of the queue
nstat -az TcpExtListenOverflows    # rises? connections were thrown away
```

**2. The write.** `write()` only copies into memory (**page cache**). The program continues, the disk gets the data some seconds later. Only `fsync()` waits for the disk. A database calls it at each `COMMIT`. That is why slow disks make payments slow, but not web pages.

**3. The waiting.** A process that waits for a disk is in **state D**. It uses no CPU, but it counts for the *load*. So a load of 40 with an idle CPU means: storage or NFS.

**4. The free memory.** The kernel uses all free memory as page cache and gives it back in a moment. So read *available*, never *free*.

> **Memory sentence.** *Queue, cache, wait: most "strange" slowness is one of these three.*

**Expert questions**

1. *The port check is green, but customers get timeouts. How?* The kernel answers the handshake although the program hangs. A port check proves only the kernel. Check a real page.
2. *The program said "saved", then the power failed, and the file is empty. Why?* It was only in the page cache. The program needs `fsync()` on the file, and on the directory if the file is new.
3. *Why does a server feel slow after a restart?* The page cache is empty, so everything comes from the disk. Warm it up before you give it customers.

# 9. Test: may you go on?

Answer aloud, then open the answers.

1. Load is 12 on a server with 4 CPUs, CPU use is 8 %. What is the resource?
2. `free` shows 300 MB free of 32 GB, available 20 GB. Problem?
3. Which rights does `750` give?
4. "Connection refused" or "timeout": which one speaks for a firewall?
5. The server answers to ping, but SSH does not work. Name three possible causes.
6. How many usable addresses has a /26?
7. The operating system does not start. Which access do you use?
8. Why does deleting a large log file sometimes not free space?

**Answers.** (1) Disk, or network storage: tasks wait. (2) No, the rest is cache. (3) Owner everything, group read and execute, others nothing. (4) Timeout. (5) Service stopped, firewall rule, wrong port, disk full, too many failed logins blocked. (6) 62. (7) The management controller or the console of the virtual machine. (8) A program still has it open. `lsof +L1` shows it. Restart or reload that service in an approved way.

**7 or 8 correct:** go to the deep documents. **4 to 6:** repeat the chapters you missed. **Fewer:** read this document again tomorrow. That is normal, not a failure.

## Interview questions

**"What happens when you type a web address?"** Give the five steps of chapter 6. *They look for structure, and for how deep you can go in one step of your choice.*

**"A server is slow. How do you begin?"** Slow for whom, since when? Then the four resources, with the difference between busy and overloaded.

**"Difference between a process and a service?"** A service is a process (or several) with a manager that starts it, watches it and restarts it.

> **Memory sentence.** *Name, route, port, program, data, disk: walk the line and never jump.*

# 10. References

- `man` pages, `kernel.org/doc`, `systemd.io`, `iana.org` (ports)
- Study plan: Document 30. Command reference: 16A.
