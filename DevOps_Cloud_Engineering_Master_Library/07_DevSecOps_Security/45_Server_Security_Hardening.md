---
title: "Linux and Windows Server Security Hardening"
subtitle: "Document 45. Make the server a difficult target, and prove it"
---

# How to use this guide

Hardening means: remove what you do not need, limit what remains, record what happens. The Linux scripts in `labs/hardening/` were **tested** on an Ubuntu 24.04 VM. Windows commands are **illustrative**. A hardening change can lock you out: always keep a second session and console access, and have approval on real systems.

# 1. The idea

**One sentence:** hardening reduces the number of ways into a system and the damage behind each way.

> **Analogy.** A house. Close the windows that nobody uses (services). Change the lock (keys instead of passwords). Give the cleaner only the kitchen key (least privilege). Install a camera (audit log). A strong door is useless if the window is open.

| Principle | Example |
|---|---|
| Smallest attack surface | Not installed is better than disabled |
| Least privilege | A service has its own user, without a shell |
| Defence in depth | Firewall **and** SELinux **and** TLS |
| Secure by default | New servers come from a hardened image |
| Evidence | Logs leave the server immediately |

# 2. The method: B-A-P-V-W

**B**aseline (which standard?) → **A**udit (where are we?) → **P**lan (what does each change break?) → **V**erify (test first, then waves) → **W**atch (drift: does somebody change it back?).

**Standards:** *CIS Benchmarks* give detailed values per system. *DISA STIG* is very strict. openEuler has its own hardening guide and a security tool (Document 35). Do not apply 300 rules blindly: each exception needs a written reason and an owner.

# 3. Lab H1: audit, harden, audit again

**Objective:** measure the improvement. **Needs:** a lab VM with an SSH *key* for your user. **Rollback:** `harden_linux.sh undo`.

```bash
sudo bash audit_linux.sh           # read-only; the exit code is the number of FAIL lines
sudo bash harden_linux.sh apply
# open a SECOND session now and test the login
sudo bash audit_linux.sh
```

**Tested output, before** (shortened, a normal cloud image):

```
FAIL  sshd should have: permitrootlogin no (now: permitrootlogin without-password)
FAIL  sshd should have: x11forwarding no (now: x11forwarding yes)
FAIL  no active host firewall found
FAIL  net.ipv4.conf.all.accept_redirects=0 (now: 1)
FAIL  net.ipv4.conf.all.send_redirects=0 (now: 1)
FAIL  audit daemon is running
FAIL  time is synchronised
FAIL  23 open security updates
== 8 fail, 1 warn
```

**After:** the first five are PASS. Three remain: audit daemon, time and updates, because the lab VM had no package repository and no time server. **This is honest hardening: a script did not solve everything, and the report says so.**

**The safety test.** Without a key, the script refuses:

```
STOP: lab has no SSH key in /home/lab/.ssh/authorized_keys. Without it you would lose access.
```

**Explain the important lines**

| Line | Why |
|---|---|
| File `00-...` in `sshd_config.d` | OpenSSH uses the **first** value that it finds. A file with a higher number can lose against `50-cloud-init.conf` |
| `sshd -t` | Checks the syntax before the reload |
| `policy drop` + `established,related accept` | Everything is forbidden except answers and what we allow |
| `limit rate 30/minute` | Slows down password guessing and floods |
| `iif "lo" accept` | Many programs talk to themselves over loopback |
| ICMP is allowed | Without ICMP, path MTU problems become invisible, and IPv6 does not work |

# 4. Linux checklist

| Area | Action | Check |
|---|---|---|
| Installation | Minimal, separate `/var`, `/var/log`, `/tmp` with `nodev,nosuid` | `findmnt` |
| Boot | GRUB password, BIOS/iBMC password, only the intended boot device | Console |
| Packages | Remove compilers, telnet, ftp, unused services | `ss -tulpn`, `systemctl list-unit-files --state=enabled` |
| Updates | Critical within the agreed days | Document 34 |
| Accounts | Personal, no shared ones, end date for external people | `chage -l`, monthly review |
| Password rules | Length before complexity, lock after failures | `pam_pwquality`, `pam_faillock` |
| sudo | Single commands, not `ALL`. No editors: `sudo vi` gives a root shell | `sudo -l -U user` |
| SSH | Keys, no root, restricted groups, bastion host | Document 39 |
| Access control | SELinux enforcing or AppArmor | `getenforce`, `aa-status` |
| Services | systemd sandbox (chapter 5) | `systemd-analyze security` |
| Files | SUID list, no world-writable files | `audit_linux.sh` |
| Logs | Central, protected, time synchronised | Delete a local log: is the central copy still there? |
| Integrity | AIDE or `rpm -V` / `dpkg -V` | Weekly comparison |

## Audit rules (illustrative)

```
# /etc/audit/rules.d/50-bank.rules
-w /etc/passwd -p wa -k identity
-w /etc/sudoers -p wa -k privilege
-w /etc/sudoers.d/ -p wa -k privilege
-a always,exit -F arch=b64 -S execve -F euid=0 -F auid>=1000 -F auid!=unset -k rootcmd
-e 2
```

`-e 2` makes the rules unchangeable until the next restart. Search: `ausearch -k privilege -ts today -i`. **`auid`** is the *login* identity: it stays the same after `sudo` or `su`, so you see who it really was. The rule `rootcmd` can create very many records. Measure first.

# 5. A service in a cage

systemd can limit a service without changing the program:

```ini
[Service]
User=wallet
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ReadWritePaths=/var/lib/wallet
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
SystemCallFilter=@system-service
MemoryMax=512M
```

If an attacker takes over the program, they see a read-only system without home directories and devices. Document 46 uses these settings for the wallet API and shows the measured value of `systemd-analyze security`. Add one line at a time and test, because a missing permission often looks like a program error.

# 6. Windows checklist

| Area | Action (illustrative) |
|---|---|
| Baseline | *Microsoft Security Compliance Toolkit*, compare with *Policy Analyzer* |
| Type | Server Core for DC, DNS, DHCP |
| SMB | `Set-SmbServerConfiguration -EnableSMB1Protocol $false`, require signing |
| Remote | RDP only through a gateway with MFA and NLA. WinRM only from the management network |
| Local administrator | Windows LAPS: a different password per server |
| Services | Managed service accounts (gMSA). Print Spooler off on domain controllers |
| Defender | Active with tamper protection, *Attack Surface Reduction* rules first in audit mode |
| Credentials | Credential Guard, *Protected Users* group for administrators |
| Old protocols | NTLM: record, then reduce. TLS 1.0/1.1 off |
| Audit | Advanced audit policy, PowerShell *Script Block Logging*, forward events centrally |
| Firewall | All three profiles on, inbound blocked by default |
| Encryption | BitLocker, recovery keys in AD |

# 7. Network, TLS and database

- **Segmentation:** user network → application → database, each with its own rule. Management network separate: iBMC, hypervisor, switches.
- **TLS** 1.2 and 1.3 only. Check: `openssl s_client -connect HOST:443 -tls1_1` must fail. On RHEL-family systems, `update-crypto-policies --show` controls all programs.
- **Database:** listens only on the application network, one user per application with minimum rights (Document 18), encrypted backup.
- **Secrets:** not in Git, not in images, not in process arguments. Vault: Document 07.

# 8. Patch management

| Risk | Example target **[your policy decides]** |
|---|---|
| Actively exploited, reachable from outside | 24–72 hours, or block it immediately |
| Critical | 7–14 days |
| Normal | Monthly window |

**Priority is not only the CVSS number.** Ask: is it reachable, is it already attacked (*CISA KEV* list), what does it protect? A 7.5 on the internet gateway goes before a 9.8 on an isolated test server.

If you cannot patch: isolate, virtual patch in the WAF, limit access, increase monitoring, and write an exception **with an end date**.

# 9. Incident: "Somebody was on the server"

1. **Do not switch it off, do not log in as root with your normal password, do not clean up.** Call security.
2. Isolate it: network rule or VLAN, not the power button. Memory contains evidence.
3. Record time, screen, connections: `ss -tupn`, `ps auxf`, `last -i`, `journalctl --since`, to an *external* place.
4. Security takes disk and memory images. Chain of custody: who had what, when?
5. Rotate the secrets that this server knew. **Rebuild** it from the clean image. Never "repair" a compromised server.
6. How did they get in? Close *this* way on all servers.

**Scenario, mobile money:** at 02:10, alarm "new sudo rule on `app1`". `ausearch -k privilege` shows `auid=deploy`. The deployment account has no job at this time. Its key was in an old pipeline variable. Action: isolate `app1`, traffic to `app2`, block the key everywhere, compare the payments since 02:00 with the partner, inform security and compliance.

# 10. Senior view

- **Hardening belongs in the image and in code.** If it is done by hand, it disappears with the next server.
- **Usability is security.** If the safe way takes 20 minutes, people build an unsafe way. Make the bastion login quick.
- **Measure:** percentage of servers with a passing baseline, average age of critical findings, number of exceptions past their date.
- **Compliance is the minimum.** Passing an audit does not mean secure. But without it you often may not work with banks.

# 10A. Inside: every access passes several guards

![The guards on the way to one file](../assets/in_access.svg)

**One sentence:** an access is allowed only when **every** guard says yes. So when something is refused, ask the guards in order, and do not open all doors.

| Guard | Asks | Where it writes |
|---|---|---|
| Firewall | Address and port | `nft list ruleset`, log rule |
| SSH | Key, user, method | `journalctl -u ssh` (Ubuntu) or `-u sshd` |
| PAM | Is the account open, is the time allowed? | Same log, `/var/log/secure` |
| Owner and mode | User, group, others, ACL | No log. `namei -l PATH` |
| SELinux, AppArmor | May **this program** touch **this kind** of file? | `ausearch -m avc -ts recent`, `journalctl -k -g DENIED` |

**Why the last guard is worth the trouble.** An attacker who takes over the web server is the user `www-data`. Owner and mode allow this user much: `/etc/passwd`, `/tmp`, connections to everywhere. SELinux says: *a web server reads web files and nothing else*. The break-in stays in one room.

**Root is not one right.** The kernel divides it into about 40 **capabilities**. A web server needs only `CAP_NET_BIND_SERVICE` for port 443. Give this one, not root: `AmbientCapabilities=CAP_NET_BIND_SERVICE` in the systemd unit.

**The way of a real attack** is mostly simple: a stolen password or an old fault → a normal user → a careless `sudo` rule or a writable script of root → everything → delete the logs. So your four strongest measures are: keys with a second factor, patches, a short `sudo` list, and logs **on another machine**.

> **Memory sentence.** *Address, key, account, owner, kind.*

**Expert questions**

1. *`setenforce 0` solves the problem. What do you do now?* I switch it on again. Now I know which guard it was. Then I repair the label (`restorecon`) or a boolean, and test.
2. *Why is `sudo vim /etc/hosts` as an allowed command the same as full root?* From the editor you can open a shell (`:!bash`). Allow `sudoedit` instead.
3. *How do you find out what changed on a machine?* `rpm -Va` or `debsums -c` for packages, `find / -xdev -newermt '2 days ago' -type f` for the rest. But a machine with a real root break-in is not trusted any more: save the evidence, build it new.

# 11. Revise and prove it

**Memory: B-A-P-V-W**, and the four questions: *Who gets in? What can they do? What do they see? How do we notice it?*

**Interview questions with reasoning**

1. *You changed sshd and lost access. How do you prevent this?* `sshd -t`, keep the old session open, test in a second one, console ready. For firewalls also a timer that restores the old rules, for example `systemd-run --on-active=300 nft -f old.nft`.
2. *An application only works with SELinux off.* It does not "need" SELinux off, it lacks one permission. I read the AVC message and write the smallest rule.
3. *The scanner reports 400 findings on 30 servers. Where do you begin?* Group by cause: perhaps 300 come from one missing patch level. Then reachable systems, actively exploited, data value. I give the owner a list of 5 actions, not 400 lines.
4. *Does a changed SSH port increase security?* It reduces noise in the log. It is not protection. Keys, firewall and bastion are protection.

**Practice.** (1) Why the file name `00-`? (2) What is the danger of `user ALL=(root) /usr/bin/vim`? (3) Why is `auid` better than `uid` in an investigation?

*Answers:* (1) The first value wins. (2) `:!bash` opens a root shell. (3) It keeps the original login identity.

**Assessment.** A fresh VM of the RHEL or openEuler family: audit, harden, document three exceptions, prove access and service after a restart. *Pass:* no unexplained FAIL, and rollback demonstrated.

# References

- CIS Benchmarks: <https://www.cisecurity.org/cis-benchmarks> · openEuler hardening overview (opened): <https://docs.openeuler.org/en/docs/24.03_LTS_SP3/server/security/secharden/os_hardening_overview.html>
- Microsoft security baselines: <https://learn.microsoft.com/windows/security/> · CISA KEV: <https://www.cisa.gov/known-exploited-vulnerabilities-catalog>
- Manual pages `sshd_config(5)`, `systemd.exec(5)`, `audit.rules(7)`
