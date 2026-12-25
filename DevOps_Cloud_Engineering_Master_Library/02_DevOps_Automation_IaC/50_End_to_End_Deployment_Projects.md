---
title: "End-to-End Enterprise Infrastructure Deployment Projects"
subtitle: "Document 50. Twelve servers, from the requirement to the handover"
---

# How to use this guide

Earlier documents teach the parts. Here you **deliver servers**: requirement, design, installation, security, test, document. Twelve labs, one method.

**One sentence:** a server is delivered when another person can operate it, not when the program starts.

**Analogy.** A house is not finished when the walls stand. It needs water, light, a key list, insurance and a plan for the fire brigade.

> **Tested.** The roles of `server_role.sh` were installed on an **empty Ubuntu 24.04 VM** (4 CPUs, 3 GB, software emulation without hardware support, so your times will be much shorter). Some first attempts failed. Chapter 6 tells why. After the repairs all roles ran again in one go without an error. The outputs below are from the first successful installation of each role. Windows and the virtualisation host are **not** tested here. For another distribution, names of packages and paths differ (Document 34).

# 1. The method: fifteen steps for every server

| Step | Do | Result |
|---|---|---|
| 1. Requirement | Who uses it, how much, how long may it be down? | Five lines, signed by the owner |
| 2. Architecture | Draw: who starts which connection, on which port? | Picture |
| 3. Resources | VM or hardware, CPU, memory, disk, architecture x86-64 or ARM64 | Size with a reason. Hardware: check the compatibility list |
| 4. Operating system | Template or image with a checked checksum | Same start for all |
| 5. Network | Address from the plan, name, gateway, VLAN | Entry in templates 05 and 06 |
| 6. Users and access | Named accounts, keys, sudo per task | No shared login |
| 7. Security | Firewall closed by default, updates, hardening | Before and after audit |
| 8. Dependencies | Packages from the official source, fixed versions | List |
| 9. Services | Own user, automatic start, limits | Unit file in Git |
| 10. Application | Configuration outside the program, secrets apart | Version is known |
| 11. Monitoring | Function, not only process | Alert that was seen once |
| 12. Backup | What, where, how long, **restore test** | Time measured |
| 13. Availability test | Restart, kill the process, take away a dependency | Table expected / found |
| 14. Faults | Three typical faults and their first step | Runbook |
| 15. Document | Handover form, template 03 and 17 | A colleague does it alone |

Order matters in two places: **firewall before the service** (7 before 9), and **monitoring before the customers** (11 before the opening).

# 2. The lab tool

One Bash script contains the roles. Read it before you run it: it is a text book about 160 long lines, and each role has a part *configure* and a part *prove*.

```bash
sudo touch /etc/lab-machine            # your promise: this is a lab VM
sudo bash 12_Practical_Projects/labs/servers/server_role.sh base web
sudo bash 12_Practical_Projects/labs/servers/server_role.sh all
```

What makes it a good example:

- It **refuses** to run without the marker file and on an untested system.
- It can run twice: it sets states (`install`, `|| useradd`, whole files) and does not add lines again and again.
- Secrets are made on the machine, mode 600, and never printed.
- Every role ends with a test that can **fail**. A script that only prints "done" proves nothing.
- One machine carries all roles only for learning. In reality each role is its own server.

**For production use Ansible (Document 02),** not this script: many servers, a dry run, and a record. Your exercise: move one role to Ansible.

## The base of every server

Steps 5 to 8, the same for all: packages, time by `chrony`, UTC, SSH without root and without passwords, firewall with *drop* as the rule and only named ports open.

**Tested output**

```text
  PASS  root login by SSH is off
  PASS  firewall: closed by default
  PASS  time service runs
        85 s
```

> **Danger.** Firewall and SSH changes can lock you out. Keep a second session and the console open. In production use a timed return.

# 3. The twelve labs

![The twelve servers in four networks](../assets/twelve_servers.svg)

## 1. Linux web server

Role `web`.

| Point | Content |
|---|---|
| Requirement | Show a website by HTTPS only. 200 visitors at the same time |
| Place | Internet → load balancer → **web server** (edge network) |
| Resources (start value) | 1–2 CPUs, 2 GB, 20 GB. Many small beats one large |
| Monitoring | Check from **outside** with the real name, days until the certificate ends, number of 5xx |
| Backup | Content and configuration from Git. The private key is in the safe |
| Production is different | Two servers, WAF in front, content by pipeline |

**What the role configures, and why**

- Nginx serves `/srv/www`. The user `www-data` may only **read** it.
- Port 80 answers only with a redirect to 443.
- Certificate with the correct names. In the lab it is self-signed, in production from your CA with automatic renewal.
- Two headers: HSTS (browser uses only HTTPS) and `nosniff`.

**Tested output**

```text
  PASS  HTTPS page with the correct certificate name
  PASS  HTTP is sent to HTTPS
        62 s
```

| Fault | Look here |
|---|---|
| Browser: certificate warning | Name is missing in the certificate, or the chain is not complete: `openssl s_client` |
| 403 Forbidden | One directory above has no x right: `namei -l` |
| Change is not visible | `nginx -t` failed, so the old configuration still runs |

## 2. Windows Server

**Not tested here** (no Windows in the lab). Do it with the evaluation edition in your own VM. The complete course is Document 36.

| Point | Content |
|---|---|
| Requirement | File and web server for an internal office application |
| Place | Server network. Administration by PowerShell remoting or RDP through the jump way |
| Resources | 2–4 CPUs, 4–8 GB, 60 GB system, separate data disk |
| Monitoring | Services, event log errors, free space, updates, `Get-ServerHealth.ps1` |
| Backup | Windows Server Backup or a company product. System state for a domain controller |
| Production | Domain, group policy, LAPS for local administrators, WSUS or another patch tool |

```powershell
# Illustrative. Run line by line in a lab VM, as administrator
Rename-Computer -NewName WEB-02 -Restart
New-NetIPAddress -InterfaceAlias Ethernet -IPAddress 10.20.1.22 -PrefixLength 24 -DefaultGateway 10.20.1.1
Set-DnsClientServerAddress -InterfaceAlias Ethernet -ServerAddresses 10.20.0.53
Install-WindowsFeature Web-Server, FS-FileServer -IncludeManagementTools
New-Item D:\Reports -ItemType Directory
New-SmbShare -Name Reports -Path D:\Reports -FullAccess 'BANK\Report-Admins' -ReadAccess 'BANK\Report-Readers' -EncryptData $true
Get-NetFirewallRule -Enabled True -Direction Inbound | Measure-Object
Test-NetConnection localhost -Port 80; Get-Service W3SVC; Get-WinEvent -FilterHashtable @{LogName='System';Level=2} -MaxEvents 5
```

**Three faults:** access denied although the share allows it → the NTFS right counts too, the stricter one wins · RDP refused → firewall profile *public* · site does not start → port 80 is used: `Get-NetTCPConnection -LocalPort 80`.

## 3. Database server

Role `db`.

| Point | Content |
|---|---|
| Requirement | PostgreSQL for the wallet. Loss at most 5 minutes, back in 60 minutes |
| Place | Only the application network reaches port 5432. **Never** the internet |
| Resources (start value) | 4 CPUs, 16 GB, own fast disks for data and for WAL. Memory first |
| Monitoring | Connections, oldest transaction, replication lag, free space, age of the backup |
| Backup | Base backup + WAL for point-in-time recovery (Document 18). In this lab: daily dump |
| Production is different | Standby, failover plan, patches first on the standby |

**What the role configures, and why**

- Listens only where it must. In the lab: `localhost`.
- `scram-sha-256` passwords, one account per application, connection limit, no superuser.
- `CONNECT` is taken away from everybody else.
- Slow queries over 500 ms and lock waits go to the log. A transaction that sleeps for 60 seconds is ended.

**Tested output**

```text
  PASS  application account can log in with its password
  PASS  wrong password is refused
  PASS  application account is not a superuser
        304 s
```

| Fault | Look here |
|---|---|
| `password authentication failed` | Wrong password **or** wrong line in `pg_hba.conf`. The server log says which line |
| `too many clients` | Pool too large or a connection leak. Count by state |
| Does not start after a change | `journalctl -u postgresql@16-main`, wrong parameter |

## 4. Application server

Role `app`.

| Point | Content |
|---|---|
| Requirement | Two instances of the wallet API. One may die without effect |
| Place | Behind the proxy. Listens on 127.0.0.1 or in the application network |
| Resources (start value) | 2 CPUs, 2–4 GB per server. Measure memory under load |
| Monitoring | Ready check, response time p95, error rate, restarts |
| Backup | Nothing on the server: program from the image store or Git, data in the database |
| Production is different | Several servers, release one after the other (Documents 03, 46) |

**What the role configures, and why**

- Own system user without a login.
- One unit file as a template (`wallet@.service`) for many instances: the port is the name.
- Secrets in `/etc/wallet.env`, mode 640. Not in the unit file, because everybody can read that.
- `ProtectSystem=strict`, `NoNewPrivileges`, memory limit, automatic restart.

**Tested output**

```text
  PASS  instance 8085 is ready (with database)
  PASS  instance 8086 is ready (with database)
  PASS  the secret file is not readable for other users
        14 s
```

| Fault | Look here |
|---|---|
| Restarts all the time | `journalctl -u wallet@8085 -n 50`: secret, port, database |
| Ready check says 503 | Program runs, database does not answer |
| Works by hand, not as a service | Other user, other environment, `ProtectSystem` |

## 5. API server

Role `api`.

| Point | Content |
|---|---|
| Requirement | Partners may call the wallet: with a key, limited speed, one log line per call |
| Place | Edge → **API server (gateway)** → application |
| Resources (start value) | 2 CPUs, 2 GB |
| Monitoring | Calls and errors **per client**, 429 per client, latency |
| Backup | Configuration from Git, keys from the safe |
| Production is different | API gateway product, OAuth 2.0 or mTLS instead of a fixed key, version in the path |

**What the role configures, and why**

- Own port 8443 with TLS. Only paths under `/v1/` go further.
- Key in the header → name of the client. The log contains the name, **never** the key.
- 20 calls per second for each address, short jump of 10 more. Then code 429.
- Errors are JSON with a code, not an HTML page.
- `/metrics` and everything unknown: 404.

**Tested output**

```text
  PASS  without a key: 401
  PASS  with the key: 200
  PASS  metrics are not public: 404
        60 fast calls: 23 200 37 429
        32 s
```

| Fault | Look here |
|---|---|
| 401 although the key is correct | A space or an old key. Compare lengths, never print the key |
| 429 for a good partner | Many users behind one address. Limit per client, not per address |
| Gateway 503, application healthy | Wrong upstream address, or the time limit is too short |

## 6. Reverse proxy server

Role `proxy`.

| Point | Content |
|---|---|
| Requirement | One address for all instances. A dead one gets no traffic |
| Place | Client → **HAProxy** → instances |
| Resources (start value) | 2 CPUs, 2 GB, two servers with a floating address (VRRP) |
| Monitoring | Instances up per group, queue, 5xx, sessions against the maximum |
| Backup | Configuration from Git |
| Production is different | Second proxy with VRRP, tested by switching off |

**What the role configures, and why**

- Health check each second on `/health/ready`, not only on the port.
- Two failures = out, two good answers = back in.
- `leastconn`: next call goes to the least busy one.
- `redispatch`: when the connection fails, try the next one. Safe because the connection was not made.

**Tested output**

```text
  PASS  proxy answers
  PASS  one of two instances stopped: 40 calls, 0 errors
        68 s
```

| Fault | Look here |
|---|---|
| 503 `NOSRV` | No healthy instance. Check the health path by hand |
| One instance gets everything | Sticky sessions, or it is the only healthy one |
| Client address is lost | `X-Forwarded-For`, and the application must trust only the proxy |

## 7. DNS and DHCP services

Role `dns`.

| Point | Content |
|---|---|
| Requirement | Names for the zone `bank.lab`, addresses for new machines |
| Place | Server network, answers only inside |
| Resources (start value) | 1 CPU, 1 GB, **two** servers |
| Monitoring | Answer time and correct answer for one known name, free addresses in the range |
| Backup | Zone files in Git, list of leases daily |
| Production is different | BIND or Windows DNS with two servers. DHCP with failover, relay per VLAN |

**What the role configures, and why**

- Address, alias and reverse name.
- The zone is local: questions for `bank.lab` never leave the house.
- Range .100 to .150 for guests, fixed address for known devices by MAC address.
- The test uses a real DHCP client in its own network namespace.

**Tested output**

```text
  PASS  name to address
  PASS  alias
  PASS  address to name
  PASS  a new machine gets its reserved address by DHCP
        57 s
```

| Fault | Look here |
|---|---|
| New device has 169.254.x.x | No DHCP answer: VLAN, relay, empty range |
| Old address after a change | TTL of the old answer has not ended |
| Two DHCP servers answer | Somebody connected a private router. DHCP snooping on the switch |

## 8. Monitoring server

Role `monitor`.

| Point | Content |
|---|---|
| Requirement | See a dead instance within 30 seconds |
| Place | Management network → all servers (it starts the connection) |
| Resources (start value) | 2 CPUs, 4 GB, 50 GB. Rule: 1–2 bytes per value |
| Monitoring | Who watches it? Another system, outside (dead man's switch) |
| Backup | Rules and dashboards in Git. Old values are often not needed |
| Production is different | Alertmanager with on-call plan, Grafana with company login |

**What the role configures, and why**

- Targets: the server itself and both instances.
- Rules: *does not answer* for 10 seconds, *disk below 15 %* for 5 minutes.
- Pages only on 127.0.0.1: reach them by an SSH tunnel.
- The test **stops an instance** and waits for the alert.

**Tested output**

```text
  PASS  three targets are up
  PASS  a stopped instance raises the alert
        141 s
```

| Fault | Look here |
|---|---|
| Target *down*, but the service runs | Firewall, address, or listens only on 127.0.0.1 |
| Alert does not come | Expression empty. Test with `promtool test rules` |
| Disk full | Label with too many values, for example the phone number |

## 9. Log management server

Role `logs`.

| Point | Content |
|---|---|
| Requirement | All logs in one place, also when the source is destroyed |
| Place | All servers → **log server** (they start the connection) |
| Resources (start value) | 2–4 CPUs, 4 GB (much more with OpenSearch), disk by calculation |
| Monitoring | Free space, **last message per host** (silence is a fault) |
| Backup | Copy with write protection for audit logs |
| Production is different | TLS, search system, rights: administrators may not delete |

**What the role configures, and why**

- TCP 514 only from inside. In production port 6514 with TLS.
- One file per host and program.
- The sender has a disk queue: when the server is away, nothing is lost.
- Rotation after one day, 30 days compressed.

**Tested output**

```text
  PASS  a message arrives in the file of its host and program
        13 s
```

| Fault | Look here |
|---|---|
| One server is silent | Queue full or rsyslog stopped: `logger test`, capture on 514 |
| Wrong times | NTP or time zone. Use UTC everywhere |
| Disk fills in one hour | One program in a loop. Find the largest file, talk to the owner |

## 10. Backup server

Role `backup`.

| Point | Content |
|---|---|
| Requirement | Daily, encrypted, tested. 7 days and 4 weeks |
| Place | Backup server **fetches** or receives with "may add, may not delete" |
| Resources (start value) | 2 CPUs, 4 GB, disk = 3 × data, another building |
| Monitoring | Age of the last good backup (`/var/lib/lab-backup.last`), size compared with yesterday, last restore test |
| Backup | It **is** the backup. Its key belongs into the safe and into an envelope |
| Production is different | Second place, object lock, separate accounts (Document 08) |

**What the role configures, and why**

- Timer at 01:30 with a random delay. `Persistent=true` repeats a missed run.
- Database dump is checked before it is stored.
- Encrypted with a key that also exists **outside** the server.
- After it: remove old ones by rule, check the store.
- The test restores into **another** database and compares number and sum of the ledger.

**Tested output**

```text
  PASS  backup ran and was checked
  PASS  restored into another database, ledger is equal (8|3100.00)
        28 s
```

| Fault | Look here |
|---|---|
| `repository is already locked` | An old run was interrupted. First check that none is active |
| Backup is half as large | A source is missing. Not a reason for joy |
| Restore: role does not exist | `--no-owner`, or restore the roles first |

## 11. Virtualisation host

The role `virt` only **checks** whether the machine can host virtual machines. In this lab the emulator offers the support, so the check passes. No virtual machine was started inside. Your real exercise is your Proxmox server (Document 38, Lab V2).

| Point | Content |
|---|---|
| Requirement | 10 VMs, one disk may die, VMs survive the loss of a host only with a second host |
| Place | Management network for the web page (8006), separate networks for VMs, storage and migration |
| Resources | CPU with VT-x or AMD-V switched on, much memory, mirrored disks. Check the compatibility list |
| Configuration | Bridge with VLANs, templates, storage with free reserve, no other services on the host |
| Monitoring | Memory really used, disk wear, RAID or ZFS state, backup jobs |
| Backup | VMs to **another** machine, host configuration as notes and copy of `/etc/pve` |
| Test | Restore a VM under a new number. Restart the host: do the VMs start in the correct order? |
| Production | Three hosts, shared or replicated storage, tested HA |

**Three faults:** VM is slow → memory of the host is overbooked · no network → wrong VLAN tag or bridge · disk 100 % → forgotten snapshots.

**Tested output**

```text
  PASS  this machine can host virtual machines (hardware support is on)
        0 s
```


## 12. Secure jump server

Role `jump`.

| Point | Content |
|---|---|
| Requirement | Administrators reach inside servers only by this way, and each access is visible |
| Place | VPN → **jump server** → SSH of the inside servers |
| Resources (start value) | 1 CPU, 1 GB, nothing else on it |
| Monitoring | Logins at unusual times, failed logins, new keys |
| Backup | Configuration in Git, logs go to the log server at once |
| Production is different | MFA, short-lived certificates, recording, two servers |

**What the role configures, and why**

- Group `jump`: **no** shell, no agent forwarding, only a passage.
- `PermitOpen` names the allowed targets. In the lab: one.
- Log level VERBOSE writes the fingerprint of the key.
- The test tries three ways: the allowed one, a shell on the jump server, and the database port.

**Tested output**

```text
  PASS  through the jump server to the inside server
  PASS  no shell on the jump server itself
  PASS  another destination (5432) is refused
  PASS  the log shows who came, with the key
        25 s
```

| Fault | Look here |
|---|---|
| `administratively prohibited` | Target is not in `PermitOpen`. That is correct behaviour, ask for the right |
| `Permission denied (publickey)` | Jump or target? `ssh -v` shows two logins |
| Everybody locked out | Second session open, console, tested reload |

# 4. The order when you build all of them

base → jump → DNS → log → monitoring → backup → database → application → API → proxy → web. First the things that **help** all others. Many projects do it the other way round and are blind on the day of the opening.

The script uses another order (monitoring after the application), because its test needs something to watch.

# 5. Acceptance form

| Check | Expected | Found | OK |
|---|---|---|---|
| Restart of the server | All services return alone, no failed unit | | |
| Kill the main process | Returns within 10 seconds | | |
| Dependency away | Clear error, no endless waiting | | |
| Ports from outside | Only the planned ones (`nmap` from another **lab** machine) | | |
| Normal user | Cannot read secrets | | |
| Alert | Arrived with a name and a next step | | |
| Restore | Done, time written down | | |
| Handover | A colleague restarted, updated and restored alone | | |

# 6. What went wrong while building this lab

Honest list, because these are typical:

- **Wrong health path.** The proxy asked `/readyz`, the application offers `/health/ready`. The test stopped the installation. Without a test the proxy would have started with zero healthy instances.
- **Slow does not mean dead.** The database installation needed five minutes on emulated hardware. A look at the process list showed progress. A restart in the middle would have damaged the package state.
- **AppArmor refused the log server.** rsyslog could not create `/srv/logs`, although owner and mode were correct. The kernel log said `apparmor="DENIED" ... profile="rsyslogd"`. The allowed place is below `/var/log`. Lesson: when the rights look correct, ask the second guard (AppArmor on Ubuntu, SELinux on RHEL).
- **The backup was good, my restore command was wrong.** It looked for the wrong path in the store. Without the restore test I would have noticed that in a disaster.
- **The search found itself.** A waiting loop with `pgrep -f NAME` never ended, because its own command line contains NAME. Use a PID file or `flock`.

- **The first restart broke a finished server.** All tests of the DNS role were good. After a restart `dnsmasq` was dead, because the network bridge was made with `ip link add` and lived only in memory. Now it is a file for `systemd-networkd`, and the service waits for the interface. Lesson: **restart each new server once before the handover.** The morning check of Document 51 found it, not I.

# 7. Scenario

*Friday, 11:00.* The business needs an additional server for a partner API on Monday. **Your answer:** "Possible, with three conditions: the size and the owner today, the firewall request approved today, and the test with the partner on Monday morning before customers use it." On Friday you build from the template, connect monitoring and backup, and run the acceptance form. What you do not do: copy an old server together with its old passwords and open rules.

# 8. Revise and prove it

**Memory sentence:** *Ask, draw, size – install, close, open – watch, save, break – write, hand over.*

**Interview questions**

**"You get an empty server. What do you do first?"** Reasoning: a question before a command: what is it for, who owns it? Then the fifteen steps in your words.

**"How do you know that a server is ready for production?"** Reasoning: acceptance form: restart, kill, dependency, alert, restore, handover. Name one thing that failed in your lab.

**"Script or Ansible?"** Reasoning: a script is good for one machine and for learning. For many machines you need a dry run, a state, roles and a record.

**Practice**

1. Add a role `cache` (Redis) with password, no access from outside, memory limit and two tests.
2. Let a role fail on purpose: break the `pg_hba.conf` file. Which test finds it?
3. Move the role `web` to Ansible. The second run must show `changed=0`.
4. Fill in templates 03 and 17 for one server.

**Answers.** 1. `requirepass` from the secret file, `bind 127.0.0.1`, `maxmemory` with a policy, tests: access without a password is refused, value survives or does not survive a restart as you decided. 2. "Application account can log in with its password".

**Assessment**

☐ I built four different servers from an empty VM with all fifteen steps

☐ Another person accepted one of them with the form in chapter 5

☐ I can explain each line of two roles

☐ My restore of the database was measured and compared

# References

- Ubuntu Server documentation: https://documentation.ubuntu.com/server/
- Nginx: https://nginx.org/en/docs/ · HAProxy: https://docs.haproxy.org/
- PostgreSQL 16: https://www.postgresql.org/docs/16/ · Prometheus: https://prometheus.io/docs/
- rsyslog: https://www.rsyslog.com/doc/ · restic: https://restic.readthedocs.io/
- OpenSSH manual: https://man.openbsd.org/sshd_config
- Microsoft Learn, Windows Server: https://learn.microsoft.com/windows-server/
