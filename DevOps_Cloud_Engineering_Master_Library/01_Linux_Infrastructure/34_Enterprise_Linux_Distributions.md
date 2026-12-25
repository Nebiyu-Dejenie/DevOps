---
title: "Enterprise Linux Distributions: Complete Administration"
subtitle: "Document 34. One skill, nine systems: RHEL, Rocky, Alma, Oracle, Ubuntu, Debian, SLES, openEuler, EulerOS"
---

# How to use this guide

Document 16 teaches Linux itself. This document teaches what **changes** when you move from one distribution to another. Learn one family well, and use the comparison tables for the others.

**What was tested:** `identify.sh` ran in the official container images of Rocky Linux 9.9, Oracle Linux 9.9, Debian 12, Ubuntu 24.04, openSUSE Leap 15.6 and openEuler 24.03 LTS (x86_64). The RHEL-family package and SELinux commands ran in Oracle Linux 9.9. A container has no own kernel, boot loader or systemd, so *installation, boot and service* examples for these systems are **illustrative**. RHEL and SLES need a subscription and were not tested.

# 1. What is a distribution?

**One sentence:** a distribution is the Linux kernel plus selected programs, an installer, a package system and a promise of support.

> **Analogy.** The kernel is an engine. Different companies build a truck, a bus and a car with it. All have a steering wheel, but the switch for the lights is in another place. This document shows you where the switches are.

## Families

| Family | Members | Package format | Tool | Admin group | Access control by default |
|---|---|---|---|---|---|
| RHEL | RHEL, Rocky, AlmaLinux, Oracle Linux, CentOS (history) | `.rpm` | `dnf` | `wheel` | SELinux |
| Debian | Debian, Ubuntu | `.deb` | `apt` | `sudo` | AppArmor |
| SUSE | SLES, openSUSE | `.rpm` | `zypper` | set up by you | AppArmor in SLES 15, SELinux in newer generations. Check your version |
| openEuler | openEuler, EulerOS and other vendors' systems | `.rpm` | `dnf` | `wheel` | SELinux |

## Who is who?

| System | Published by | Support | Choose it when |
|---|---|---|---|
| **RHEL** | Red Hat | Paid. About 10 years per major version | A software or hardware vendor demands it, or you need a contract |
| **Rocky Linux, AlmaLinux** | Community foundations | Free. Same major versions as RHEL | You want RHEL compatibility without a subscription |
| **Oracle Linux** | Oracle | Free to use, support is optional | Oracle Database. It has two kernels: the Red Hat compatible one and UEK (*Unbreakable Enterprise Kernel*) |
| **Ubuntu Server LTS** | Canonical | 5 years standard, longer with Ubuntu Pro | Cloud, containers, new software |
| **Debian** | Community | About 3 years + 2 years LTS | Small, stable, independent |
| **SLES** | SUSE | Paid | SAP systems, many European companies |
| **openEuler** | OpenAtom Foundation community | Community LTS, commercial versions by partners | ARM64 servers such as Kunpeng, and Chinese hardware. Document 35 |
| **EulerOS** | Huawei | Huawei | Huawei products. Document 35 |

*Check the end date on the vendor's page before each project.*

**CentOS, history and lesson.** CentOS Linux was the free rebuild of RHEL. CentOS Linux 8 ended in December 2021 and CentOS Linux 7 in June 2024. **CentOS Stream** is a different product: it shows what comes *next* in RHEL. If you still find CentOS 7 at work, it receives no public security updates. Write it into the risk register, separate it in the network, and plan the migration. Rocky, Alma and Oracle offer migration tools within the same major version. For version 7 → 9, a new installation is usually cleaner.

# 2. Identify any system in one minute

```bash
sh labs/distributions/identify.sh        # read-only
```

**Tested output, three of six systems:**

```
name        : Oracle Linux Server 9.9
id / family : ol / fedora
libc        : ldd (GNU libc) 2.34
package tool: dnf
packages    : 188, for example bash-5.1.8-9.el9.x86_64
who owns ls : coreutils-8.32-43.0.1.el9.x86_64
crypto rule : DEFAULT
admin group : wheel

name        : openEuler 24.03 (LTS)
id / family : openEuler / openEuler
libc        : ldd (GNU libc) 2.38
packages    : 135, for example bash-5.2.15-9.oe2403.x86_64
crypto rule : DEFAULT
admin group : wheel

name        : Debian GNU/Linux 12 (bookworm)
id / family : debian / debian
libc        : ldd (Debian GLIBC 2.36-9+deb12u15) 2.36
package tool: apt
packages    : 88, for example bash-5.2.15-2+b13
crypto rule : no system-wide crypto policy
admin group : sudo
```

**Read the package name:** `bash-5.1.8-9.el9.x86_64` = name, upstream version, *release of the distributor*, system, processor. **`el9`** belongs to the RHEL 9 family, **`oe2403`** to openEuler 24.03. Never install an `el9` package on openEuler only because both use RPM.

**Backporting.** RHEL-family systems keep "old" version numbers and add security corrections. A scanner that reports "nginx 1.20.1 is vulnerable" can be wrong. Check the *release* number and the advisory, not only the version.

**x86-64 or ARM64?** `uname -m` prints `x86_64` or `aarch64`. The package must have the same name part, or `noarch`.

# 3. Install a server

The steps are the same for all. Lab L1 in Document 16 does it with Ubuntu.

| Step | RHEL family, openEuler | Ubuntu Server | Debian | SLES |
|---|---|---|---|---|
| Installer | Anaconda | Subiquity | debian-installer | YaST or Agama, by version |
| Verify the image | `sha256sum -c`, then signature | `sha256sum`, `gpg --verify` | the same | the same |
| Default filesystem | XFS | ext4 (LVM optional) | ext4 | Btrfs for `/`, XFS for data |
| Automatic installation | Kickstart | autoinstall (cloud-init) | preseed | AutoYaST or Agama profile |
| Minimal choice | *Minimal Install* | *Ubuntu Server (minimized)* | only *SSH server* and *standard utilities* | *Minimal* pattern |

**Verify the download** (names are examples):

```bash
sha256sum -c --ignore-missing CHECKSUM          # must print: ...iso: OK
gpg --verify CHECKSUM.asc CHECKSUM              # proves who created the list. Compare the key fingerprint with the vendor's page
```

A correct checksum proves that the file is complete. Only the *signature* proves who made it.

**Boot media:** `dd if=system.iso of=/dev/sdX bs=4M status=progress conv=fsync` **destroys everything on the target disk**. Check the name with `lsblk` twice. On a server, use iBMC virtual media (Document 32) instead of a USB stick.

**Partition proposal for a server** (LVM, sizes are examples): `/boot/efi` 600 MB, `/boot` 1 GB, `/` 30 GB, `/var` 30 GB, `/var/log` 20 GB, `/home` 10 GB, swap by vendor recommendation, application data on its own volume. Leave free space in the volume group. A full `/var/log` then cannot stop the root filesystem.

# 4. The same task in four families

| Task | RHEL family / openEuler | Debian / Ubuntu | SLES |
|---|---|---|---|
| Refresh lists | automatic | `apt update` | `zypper refresh` |
| Install | `dnf install nginx` | `apt install nginx` | `zypper install nginx` |
| Search | `dnf search`, `dnf provides '*/bin/dig'` | `apt search`, `apt-file search` | `zypper search --provides` |
| Update all | `dnf upgrade` | `apt upgrade` | `zypper update` (SLES: `zypper patch`) |
| Only security | `dnf upgrade --security` | `unattended-upgrade` | `zypper patch --category security` |
| Who owns a file | `rpm -qf /path` | `dpkg -S /path` | `rpm -qf /path` |
| Files of a package | `rpm -ql nginx` | `dpkg -L nginx` | `rpm -ql nginx` |
| Changed files | `rpm -V nginx` | `dpkg -V nginx` | `rpm -V nginx` |
| History | `dnf history` | `/var/log/apt/history.log` | `/var/log/zypp/history` |
| Undo | `dnf history undo N` | no general undo | `snapper rollback` with Btrfs |
| Hold a version | `dnf versionlock add` | `apt-mark hold` | `zypper addlock` |
| Network | NetworkManager: `nmcli` | Netplan (Ubuntu), `/etc/network/interfaces` (Debian) | wicked, or NetworkManager in newer versions |
| Firewall | `firewall-cmd` (firewalld) | `ufw` or nftables | `firewall-cmd` |
| New initramfs | `dracut -f` | `update-initramfs -u` | `dracut -f` |
| New GRUB menu | `grub2-mkconfig -o /boot/grub2/grub.cfg` | `update-grub` | `grub2-mkconfig -o ...` |
| Apache service | `httpd` | `apache2` | `apache2` |
| Cron service | `crond` | `cron` | `cron` |
| SSH service | `sshd` | `ssh` | `sshd` |
| Support report | `sos report` | `apport`, `sos report` | `supportconfig` |

**Memory:** the *commands* change in four places: **P-N-F-A** = **P**ackages, **N**etwork, **F**irewall, **A**ccess control. Everything else is almost the same: systemd, journalctl, SSH, LVM, users, permissions, Bash.

## Network: a fixed address (illustrative)

```bash
# RHEL family, openEuler
nmcli con mod ens3 ipv4.method manual ipv4.addresses 192.0.2.10/24 ipv4.gateway 192.0.2.1 ipv4.dns 192.0.2.53
nmcli con up ens3
```

```yaml
# Ubuntu: /etc/netplan/60-static.yaml (mode 600)
network:
  version: 2
  ethernets:
    ens3:
      addresses: [192.0.2.10/24]
      routes: [{to: default, via: 192.0.2.1}]
      nameservers: {addresses: [192.0.2.53]}
```

On Ubuntu, use **`netplan try`**. It returns to the old configuration after 120 seconds if you do not confirm. This saves you when you change the network through SSH. With `nmcli`, have the iBMC or VM console open first.

# 5. Lab E1: RHEL-family package skills

**Objective:** install, check integrity, read history, undo. **Needs:** Docker, or a VM with Oracle, Rocky or Alma Linux 9. **Cleanup:** leave the container.

```bash
docker run --rm -it oraclelinux:9 bash
dnf -y install httpd
echo "# test" >> /etc/httpd/conf/httpd.conf; chmod 777 /usr/sbin/httpd
rpm -V httpd httpd-core
```

**Tested output:**

```
S.5....T.  c /etc/httpd/conf/httpd.conf
.M.......    /usr/sbin/httpd
```

**Read it:** `S` size, `5` checksum, `T` time, `M` mode (permissions), `c` = a configuration file. The first line is normal, because somebody edited the configuration. The second line is **an alarm**: the permissions of a *program* changed. This is a quick integrity check after a security incident, but a clever attacker can also change the RPM database. For this reason, compare with a clean system.

```
$ dnf provides '*/bin/dig'
bind-utils-32:9.16.23-1.el9.x86_64 : Utilities for querying DNS name servers

$ dnf updateinfo summary
    3 Security notice(s)
        2 Important Security notice(s)
        1 Low Security notice(s)
    2 Bugfix notice(s)

$ dnf versionlock add --raw 'httpd-0:2.4.*'
Adding versionlock on: httpd-0:2.4.*

$ dnf module list postgresql
postgresql 15     client, server [d] PostgreSQL server and client module
postgresql 16     client, server [d] PostgreSQL server and client module
postgresql 18     client, server [d] PostgreSQL server and client module
```

*Modules* let you choose a major version of some programs. The `dnf history undo last` command removed the version lock plugin in the test. **Undo does not restore data or changed configuration files.** It is not a backup.

# 6. Lab E2: SELinux for real life

**SELinux** (*Security-Enhanced Linux*) gives each file and process a label, and a policy says which label may touch which.

> **Analogy.** Unix permissions are the key to a door. SELinux is a badge with a colour. Even with the key, a visitor with a green badge may not enter the red area. So a hacked web server cannot read the database files.

**The classic problem:** the web page is in `/srv/app`, permissions are correct, and the browser shows "403 Forbidden".

**Tested output:**

```
$ matchpathcon /var/www/html/index.html /srv/app/index.html
/var/www/html/index.html  system_u:object_r:httpd_sys_content_t:s0
/srv/app/index.html       system_u:object_r:var_t:s0

$ semanage fcontext -a -t httpd_sys_content_t '/srv/app(/.*)?'
$ matchpathcon /srv/app/index.html
/srv/app/index.html       system_u:object_r:httpd_sys_content_t:s0

$ semanage port -l | grep ^http_port_t
http_port_t    tcp      80, 81, 443, 488, 8008, 8009, 8443, 9000
```

After the rule, `restorecon -Rv /srv/app` writes the new label on the files.

| Step | Command | Why |
|---|---|---|
| 1 Is it SELinux? | `getenforce`; `ausearch -m AVC -ts recent` | Read the refusal, do not guess |
| 2 Wrong file label | `ls -Z`, `semanage fcontext`, `restorecon` | The most frequent case |
| 3 Wrong port | `semanage port -a -t http_port_t -p tcp 8085` | Service on an unusual port |
| 4 A switch exists | `getsebool -a \| grep httpd`; `setsebool -P httpd_can_network_connect on` | A reverse proxy needs this |
| 5 Test only | `setenforce 0`, test, **`setenforce 1`** | Proves the cause in one minute, with approval. It is not a solution |

> **Do not write `SELINUX=disabled` into the configuration.** It removes a protective wall for the entire server, and when you turn it on later, the whole filesystem must be labelled again.

**AppArmor** (Ubuntu, Debian, SLES 15) works with *paths* instead of labels. `aa-status` shows the profiles, `aa-complain` only logs, `aa-enforce` blocks. A refusal is visible with `journalctl -k | grep apparmor`.

# 7. Firewall in each family

```bash
firewall-cmd --add-service=https --permanent && firewall-cmd --reload     # RHEL, openEuler, SLES
ufw allow 443/tcp                                                         # Ubuntu
nft list ruleset                                                          # the truth on every modern system
```

`firewall-offline-cmd --add-service=https` (tested) changes the configuration when firewalld is not running, for example in an image. **First allow SSH, then enable the firewall.** Keep a second session open.

# 8. Patching with a plan

| Step | RHEL family | Debian family |
|---|---|---|
| What is open? | `dnf updateinfo list --security` | `apt list --upgradable` |
| Which programs use old libraries? | `dnf needs-restarting` | `needrestart` |
| Is a restart needed? | `dnf needs-restarting -r` | `/var/run/reboot-required` |
| Go back | `dnf history undo`, older kernel in GRUB | install the older version, older kernel |

**Order:** test group → one non-critical server → one node of each cluster → rest. Snapshot or backup before. Check the service *and* one real transaction after. Kernel updates need a restart, so plan it. **Live patching** (kpatch, Livepatch, KLP) delays the restart and does not replace it.

# 9. Major upgrades

| From → to | Tool |
|---|---|
| RHEL 8 → 9 | Leapp |
| Rocky, Alma | ELevate (AlmaLinux project), or new installation |
| Ubuntu LTS → next LTS | `do-release-upgrade` |
| Debian → next | Change the source lists, `apt full-upgrade`, by the release notes |
| SLES service pack | `zypper migration` |

**Senior decision:** for servers with automation (Document 47), a **new server and data migration** is almost always better than an upgrade in place. You test in peace, and the way back is the old server.

# 10. How to choose a distribution

1. What do the *application vendor* and the *hardware vendor* support? This decides 80% of the cases.
2. Processor architecture.
3. Support contract, languages, reaction time.
4. Remaining lifetime ≥ planned life of the server.
5. Skills of the team, existing automation.
6. **As few different systems as possible.** Every additional distribution means another patch process, hardening baseline and night-time surprise.

# 10A. Inside: what happens in one installation

![The steps of a package installation](../assets/in_package.svg)

**1. Trust.** The machine downloads a list, signed by the distributor. It checks the signature with a key that is already on your disk. So a wrong key warning is a **security** message, not a nuisance. `--nogpgcheck` and `trusted=yes` switch the lock off.

**2. Solution.** The program calculates a set of versions that fits together. "Unable to resolve" means: there is no such set with *these* repositories. Mostly two repositories fight (for example a vendor and an extra repository).

**3. Order.** Unpack, then run the scripts of the package with **root** rights. An unknown package can therefore do everything. This is the reason for own mirrors and few sources.

**4. Your changed configuration.** RPM keeps your file and writes `file.rpmnew` beside it (or saves yours as `.rpmsave`). Debian asks, or writes `.dpkg-dist`. Look for these files after an upgrade: `find /etc -name '*.rpmnew' -o -name '*.rpmsave' -o -name '*.dpkg-dist'`.

**5. Old number, new security.** Enterprise distributions do not take the newest version. They bring the repair *back* into the old version (**backport**). So a scanner that only reads "OpenSSH 8.7" reports faults that are already repaired. Proof:

```bash
rpm -q --changelog openssh | grep CVE-2024       # RHEL family, openEuler
apt changelog openssh-server | grep CVE-2024     # Ubuntu, Debian
```

**6. The restart that everybody forgets.** After an update of a library, running programs still use the **old** one, which is deleted on the disk but open in memory. `needs-restarting -r` (RHEL family) and `needrestart` (Ubuntu, Debian) show it.

> **Memory sentence.** *Trust, solve, unpack, script, restart.*

**Expert questions**

1. *The update is installed, the scanner still reports it. Two reasons?* It reads only the version number (backport), or the old library is still in memory because no service was restarted.
2. *Can I always go back with `dnf history undo`?* Only if the old packages are still in the repository, and it does not turn back changed data. For databases: snapshot or backup.
3. *Why not `curl ... | sudo bash`?* No signature, no list of files, no removal, no second machine with the same result.

# 11. Revise and prove it

**Quick revision:** `/etc/os-release` identifies. `el9`, `oe2403`, `deb12` tell the origin. P-N-F-A changes, the rest stays. SELinux: read, label, port, boolean. Never mix repositories of different families.

**Interview questions with reasoning**

1. *You receive an unknown server. First three commands?* `cat /etc/os-release` (family), `uname -m` (architecture), `systemctl --failed` (state). Then I know which tools are correct.
2. *Why is Rocky Linux not simply "RHEL for free"?* The software is compatible, but there is no vendor contract, and some vendors only support RHEL. If the database vendor refuses help at 03:00, the free system was expensive.
3. *A colleague solved a problem with `setenforce 0`. What now?* I thank them for the diagnosis, turn it on again, and find the refusal in the audit log. Then I correct the label, port or boolean and write it into Ansible, so that it also survives a new installation.
4. *How do you migrate 40 CentOS 7 servers?* Inventory, group by application, check vendor support, automate the new build, move one low-risk service, measure, then in waves. The oldest public-facing servers first, because they have the highest risk.

**Practice.** (1) A file came from package `nginx`. How do you check if it was changed on Debian and on Rocky? (2) What is wrong with adding a Fedora repository to RHEL? (3) Service `httpd` is not found on Ubuntu. Why?

*Answers:* (1) `dpkg -V nginx`, `rpm -V nginx`. (2) Newer libraries replace those of the system, support is lost, and updates can break. (3) It is called `apache2` there.

**Assessment (2 hours).** Build the same web server (nginx, HTTPS, firewall, one administrator with a key, no root login) on one Debian-family and one RHEL-family VM. Write *one* instruction with two columns. A colleague must succeed with it.

# References

- Red Hat documentation: <https://docs.redhat.com> · Rocky Linux: <https://docs.rockylinux.org> · AlmaLinux: <https://wiki.almalinux.org> · Oracle Linux: <https://docs.oracle.com/en/operating-systems/oracle-linux/>
- Ubuntu Server: <https://documentation.ubuntu.com/server/> · Debian: <https://www.debian.org/doc/> · SUSE: <https://documentation.suse.com>

These pages were not opened while writing. Check support dates there.
