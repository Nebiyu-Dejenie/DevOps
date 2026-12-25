---
title: "Infrastructure Automation with Bash, Python and PowerShell"
subtitle: "Document 47. Do it once by hand, then never again"
---

# How to use this guide

`labs/ops_scripts/` contains working tools for daily operation. **Tested** on Ubuntu 24.04 with PostgreSQL 16. The PowerShell tool is in `01_Linux_Infrastructure/labs/windows/`. `labs/provisioning/` has files for unattended installation, checked with the official syntax tools, but not used for a real installation.

# 1. When to automate

**One sentence:** automation gives a repeated task to the machine, so that it is done in the same way every time.

| Frequency × duration × risk | Decision |
|---|---|
| Daily, 10 minutes | Automate now: 40 hours per year |
| Monthly, 1 hour, dangerous | Automate: safety is the reason |
| Yearly, 20 minutes | A good checklist |
| Never the same | Do not automate |

**The way:** by hand → written checklist → script that *only looks* → script that *proposes* → script that *does it* with limits → scheduled with an alarm. Do not jump over steps.

# 2. Which language?

| | Bash | Python | PowerShell |
|---|---|---|---|
| Best for | Connecting commands, up to about 100 lines | Data, APIs, parallel work, tests | Windows, AD, Azure |
| Weak at | Data structures, errors | Very short system commands | Old systems without version 7 |
| Test, check | `shellcheck`, bats | `pytest`, `ruff` | Pester, PSScriptAnalyzer |

**Safe start for Bash:** `set -euo pipefail`, quote every `"$variable"`, `mktemp -d` with `trap ... EXIT` for cleaning, `shellcheck` without warnings.

**Safe start for Python:** `argparse`, a time limit for each network call, `subprocess.run([...])` with a **list** and never `shell=True` with foreign text, a clear exit code.

**Exit codes are the language between script and scheduler.** In this library: **0** good, **1** warning, **2** critical. Cron, systemd, Nagios and pipelines understand them.

# 3. The toolbox

| Tool | Question | Changes something? |
|---|---|---|
| `server_healthcheck.sh` (folder 01) | Is this server healthy? | No |
| `disk_report.py` | How full, and **when** will it be full? | Only its history file |
| `cpu_mem_check.sh` | Is the server overloaded *now*? | No |
| `service_check.py` | Do 50 services answer? | No |
| `log_inspect.py` | Which *kinds* of errors, how many? | No |
| `net_test.sh` | At which layer does the connection end? | No |
| `db_check.sh` | Is the database healthy? | No, read-only session |
| `backup_verify.sh` | Can the backup really be restored? | A temporary database on a **test** server |
| `user_audit.sh` | Who has access? | No |
| `cert_check.py` | When does a certificate end? | No |
| `daily_report.py` | One report from everything | Writes the report |

## Tested outputs, and how to read them

**Forecast.** With a history of five days:

```
STATE      SPACE  INODES  FREE GB  FULL IN    MOUNT
OK         23.6%    2.1%     56.6  19 days    /
```

23.6% looks harmless, but at this speed the disk is full in 19 days. A limit value alone would be silent until the last two days.

**Log patterns.** 5,435 lines become two facts:

```
5435 lines read, 435 matched, 2 patterns
    400  partner timeout after <n> ms ref <hex>
         first 2026-06-24 14:00:01,123, last 2026-06-24 14:39:01,123
     35  sshd[<n>]: Failed password for root from <ip> port <n>
```

Numbers and addresses are replaced, so equal errors come together, and no customer number is in the report.

**Network path.** The number of the failed layer is the exit code:

```
PASS 1 name: localhost = 127.0.0.1
PASS 2 route: local 127.0.0.1 dev lo src 127.0.0.1
FAIL 3 port 81: refused. The server answers, but nothing listens (or a firewall rejects)
```

**Backup.** A good and a damaged one:

```
OK  mm_1.dump, 0 h old, 3.3M
OK  checksum
OK  archive lists 18 tables with data
OK  restored in 1 s, check query returns 43240
```

```
CRITICAL size fell from 3360554 to 100000 bytes
```

The damaged file had the right name and today's date. A check that only looks for "a file from today" would be green.

**Certificates:** `CRITICAL 4 days 2026-12-30 localhost:9443 NOT TRUSTED: self-signed certificate`.

**Users:** `CHECK sudo without password: lab ALL=(ALL) NOPASSWD:ALL;` and `== 1 points need an explanation`. The script does not say "wrong". It says "explain it".

# 4. Schedule it

A **systemd timer** is better than cron for new tasks: log in the journal, no double start, catch-up after a downtime.

```ini
# /etc/systemd/system/daily-report.service
[Unit]
Description=Daily operations report
OnFailure=notify-team@%n.service
[Service]
Type=oneshot
User=monitor
WorkingDirectory=/opt/ops_scripts
ExecStart=/usr/bin/python3 daily_report.py /etc/ops/checks.json --out /var/lib/ops/report.md
TimeoutStartSec=10min
SuccessExitStatus=1
```

```ini
# /etc/systemd/system/daily-report.timer
[Timer]
OnCalendar=*-*-* 06:45
RandomizedDelaySec=60
Persistent=true
[Install]
WantedBy=timers.target
```

`systemctl enable --now daily-report.timer`, `systemctl list-timers`, `systemd-analyze calendar "Mon..Fri 06:45"`. (Illustrative: adapt user, path and `notify-team@`, which you must create.)

**Silence is not success.** If the job does not run at all, no error comes. Let the *last successful run* be a metric, and alarm when it is older than 26 hours.

**Cron traps:** short `PATH`, `%` has a special meaning, time zone, two runs at the same time (use `flock -n /run/lock/job.lock COMMAND`).

# 5. Many servers by SSH

```bash
ansible all -m ansible.builtin.command -a 'uptime -p' -f 20                       # best: inventory, result per server
ansible all -m ansible.builtin.script -a 'user_audit.sh' --become -o              # runs a local script everywhere
while read -r h; do timeout 20 ssh -n -o BatchMode=yes "$h" 'df -P /' || echo "$h failed"; done < hosts.txt
```

`ssh -n` is necessary in the loop, because otherwise `ssh` eats the rest of the list. **One wrong command on 200 servers is 200 incidents:** first one server, then five, then the rest.

# 6. The first start: cloud-init

A cloud image has no password and no user. **cloud-init** reads a file at the first start and prepares the server. Complete file: `labs/provisioning/user-data.yaml`. Tested: `Valid schema user-data.yaml`. The lab VM of this library was itself created in this way.

- Works in public clouds, Proxmox, OpenStack, VMware.
- Log: `/var/log/cloud-init-output.log`, status: `cloud-init status --long`.
- Runs *once* per instance. To repeat it in the lab: `cloud-init clean --reboot`.
- **Every program on the server may be able to read user-data. No secrets in it.**

**Division of work:** cloud-init makes the server reachable. Ansible does the rest.

# 7. Installing physical servers: PXE and Kickstart

**PXE** (*Preboot Execution Environment*): the server starts from the network.

1. Network card asks by DHCP.
2. Answer: address + name of the boot file.
3. Loads the boot program by TFTP or HTTP (UEFI HTTP boot).
4. Boot program loads kernel and installer.
5. Installer reads the **Kickstart** file.
6. After the installation, the server starts from its disk, and Ansible continues.

`labs/provisioning/server.ks` is an example with LVM, SELinux, key login and a minimal package set. Tested with `ksvalidator` for RHEL 9: no error. A typing mistake gives `Unknown command: clearprt`. For openEuler, check the options in its official installation guide. Debian and Ubuntu use *preseed* and *autoinstall*, SUSE uses *AutoYaST/Agama*.

> **Danger.** `clearpart --all` deletes disks. A production server that starts from the network by mistake can install itself again and lose everything. **Protection:** separate installation VLAN, permission for each MAC address and only for one hour, `ignoredisk --only-use` with an exact device, normal boot order "disk first", and one-time network boot through iBMC. For FC or SAN: disconnect the external disks during the installation.

**ARM64 and x86_64** need different boot files (`grubaa64.efi` and `grubx64.efi`). The DHCP server decides by the *client architecture* option.

# 8. Windows automatically

- **Answer file** `autounattend.xml` (example in `labs/provisioning/`, only checked as XML) replaces the questions of the installer.
- **Sysprep** (`sysprep /generalize /oobe /shutdown`) prepares an image for copying. Without it, copies have the same identity.
- **Windows Deployment Services** is an old way, and Microsoft has limited some of its functions in new versions **[CONFIRM for yours]**. Alternatives: Configuration Manager, Packer templates, cloud images.
- After it: Ansible by WinRM or SSH, or Desired State Configuration, and policies from Active Directory.

# 9. Test a script before production

| Step | Question |
|---|---|
| 1. Read it aloud | What happens with an empty variable? `rm -rf "$DIR/"*` |
| 2. Lint | `shellcheck`, `ruff` |
| 3. Dry run | `--check`, `-WhatIf`, `echo` before the command |
| 4. Lab VM with a snapshot | Normal case |
| 5. **Bad cases** | File missing, disk full, server down, strange names with a space, second start at the same time |
| 6. Second run | Does it change something again? |
| 7. One production server, with approval | Compare before and after |
| 8. Small group, then all | Stop at the first error |

**Example from this library.** `backup_verify.sh` was tested with a good file, a cut file and a missing database. The bad cases found more mistakes than the good one.

# 10. Scenario: the cleaning script

A cron job deletes files older than 30 days in `/data/exports`. One night the mount of `/data` is missing. `cd /data/exports` fails, the script continues in `/`, and `find . -mtime +30 -delete` begins to delete the system.

**Five protections, each one would be enough:** `set -e`; `cd ... || exit 1`; an absolute path in `find /data/exports`; `mountpoint -q /data || exit 1`; a user without rights outside its directory. Add a limit: "if more than 1,000 files would be deleted, stop and ask".

# 11. Senior view

- A script on somebody's laptop is not automation. Git, review, owner, documentation, alarm.
- Count the *toil*: work that is manual, repeated and without lasting value. Google's SRE teams limit it to at most half of the time.
- Automate the **diagnosis** first, the **repair** later. Automatic repair needs a limit: at most one restart per hour, then a human.
- Delete old automation. Nobody dares to touch a script without an owner, and it holds rights for ever.

# 11A. Inside: what all good automation has in common

![The loop of automation](../assets/in_loop.svg)

Terraform, Ansible, Kubernetes and a good Bash script do the same thing: **read, compare, change the difference, prove**. When you know this loop, each new tool is only new words.

| Tool | Wish | Real state | When does it look? |
|---|---|---|---|
| Terraform | `.tf` files | API + state file | When you start it |
| Ansible | Playbook | Asked by each module | When you start it |
| Kubernetes | Object in etcd | Reported by the nodes | Always |
| Flux, Argo CD | Git | Cluster | Every few minutes |

**Six hard problems, and the usual answer**

1. **It stops in the middle.** Write to a new file, then `mv` (rename in the same filesystem is one step). A reader sees the old or the new file, never a half one.
2. **It runs twice at the same time.** `flock -n /run/lock/job.lock command`.
3. **It must be repeated.** Wait longer each time, with a random part: 1, 2, 4, 8 seconds ± chance. Without chance, 500 servers come back in the same second and break the service again.
4. **It fails silently.** Alarm on *missing success*: the job writes the time of its last success, the monitoring checks the age.
5. **`set -e` does not see everything.** It is ignored in `if`, `&&`, `||`, and in `local x=$(command)`. Write `local x; x=$(command)`.
6. **It is right for one and wrong for a thousand.** First one server, then 5 %, then all. Stop automatically when more than a few fail.

> **Memory sentence.** *Read, compare, change, prove, write.*

**Expert questions**

1. *When is a script worse than doing it by hand?* When nobody else understands it, when it has all rights and no limit, or when it takes longer to maintain than the work itself.
2. *Terraform wants to change something that nobody touched in Git. What happened?* Drift (somebody changed it by hand), a new default of the provider, or a value that the cloud itself changes (then `ignore_changes`). Look first, then decide who is right.
3. *How do you test automation that you cannot try in production?* The same code in a throw-away copy, a dry run in production with a second reader, then one canary.

# 12. Revise and prove it

**Memory: L-P-D** (*look, propose, do*). "**Silence is not success.**"

**Interview questions with reasoning**

1. *Tell me about something you automated.* Use: before (time, errors) → solution → safety → result in numbers → what you would do better. Only with your real example.
2. *A cron job works by hand but not in cron.* Environment: `PATH`, directory, user, rights, time zone. I start it with `env -i` or as the same user, and I look at the log.
3. *How do you stop a script from running twice?* `flock`, a systemd timer, or a lock in the database for several servers.
4. *Is automatic restart a good repair?* As a short help, yes, with counting and an alarm. Without them it hides a problem until it becomes large.

**Practice.** (1) Write the exit codes of this library. (2) Why `ssh -n` in a loop? (3) What is missing: `cd $DIR; rm -rf *`? (4) Which tool answers "since when, and how often"?

*Answers:* (1) 0, 1, 2. (2) SSH reads the list from standard input. (3) Quotes, a check of `cd`, an absolute path. (4) `log_inspect.py`.

**Assessment.** Choose one task that you did three times by hand this month. Write it as L-P-D, test it with four bad cases, put it into Git with a README, schedule it, and prove that you receive an alarm when it does not run.

# References

- `man bash`, `man systemd.timer` · Python: <https://docs.python.org/3/> · cloud-init: <https://cloudinit.readthedocs.io> · Kickstart: <https://pykickstart.readthedocs.io>
- openEuler automatic installation (opened): <https://docs.openeuler.org/en/docs/24.03_LTS_SP3/server/installation_upgrade/installation/using_kickstart_for_automatic_installation.html>
- Google SRE book, "Eliminating Toil": <https://sre.google/sre-book/eliminating-toil/>
