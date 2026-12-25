---
title: "EulerOS and openEuler Practical Administration"
subtitle: "Document 35. The operating systems of the Huawei world"
---

# How to use this guide

Read Documents 16 and 34 first. This guide covers what is special.

**Sources and tests.** Statements about openEuler were checked in December 2026 against the official documentation of **openEuler 24.03 LTS SP3** (docs.openeuler.org, opened). `identify.sh` and the package queries ran in the official container image of openEuler 24.03 LTS on x86_64. A complete installation, ARM64 and EulerOS were **not** tested. EulerOS has much less public documentation: details marked **[CONFIRM]** must come from your authorised company documents.

# 1. Who is who?

| | EulerOS | openEuler |
|---|---|---|
| Published by | Huawei | Community project under the OpenAtom Foundation |
| How do you get it? | Through Huawei, normally with Huawei products and services **[CONFIRM]** | Free download |
| Support | Huawei | Community. Commercial versions are offered by partner companies |
| Package release tag | `eulerosv2rNN`, by version **[CONFIRM]** | `oe2403`, `oe2203`... |
| `/etc/os-release` | `ID="euleros"` | `ID="openEuler"` |
| Origin | A Linux distribution in the RPM world | Opened by Huawei as open source at the end of 2019 |

> **Analogy.** openEuler is a public recipe that many cooks improve. EulerOS is the dish that one restaurant serves and guarantees. If there is a problem with the dish, call the restaurant and not the recipe forum.

**Practical consequence.** A document for openEuler can help you to *understand* EulerOS. Do not run its commands on a production EulerOS server without checking them, and never install openEuler packages there.

## Versions

openEuler publishes **LTS** (*Long Term Support*) versions with service packs (SP), and innovation versions between them. The openEuler download page (seen through a search in December 2026) lists 24.03 LTS SP3 with kernel 6.6 and a planned end of life in December 2027. The project has discussed changes of the support periods. **Check the lifecycle page before every project:** <https://www.openeuler.org/en/other/lifecycle/>.

# 2. Identify the system

```bash
cat /etc/os-release; cat /etc/openEuler-release 2>/dev/null; uname -m; uname -r; rpm -q bash
```

**Tested output (container, so the kernel belongs to the host):**

```
name        : openEuler 24.03 (LTS)
id / family : openEuler / openEuler
architecture: x86_64
libc        : ldd (GNU libc) 2.38
package tool: dnf
packages    : 135, for example bash-5.2.15-9.oe2403.x86_64
```

**Attention, scripts:** `ID_LIKE` is not set to `rhel` here. A script that only checks `ID_LIKE=*rhel*` will say "unknown system". Check for the *tool* (`command -v dnf`) and not only for the name.

# 3. Processor architecture: the first decision

Huawei servers exist with two families of processors (Document 31): Intel or AMD (`x86_64`), and Kunpeng (ARM64, `aarch64`).

| Question | Why |
|---|---|
| Which installation image? | There is one for `aarch64` and one for `x86_64` |
| Is your application available for ARM64? | Java, Python and Go code usually works. Compiled programs and drivers need an ARM64 version |
| Which container images? | They need the platform `linux/arm64` |
| Console name | Often `ttyAMA0` on ARM, `ttyS0` on x86. The official Kickstart example for AArch64 uses `console=ttyAMA0` |

```bash
file /usr/local/bin/myprogram         # "ELF 64-bit LSB ... x86-64" or "ARM aarch64"
docker manifest inspect IMAGE | grep architecture
```

The error **`cannot execute binary file: Exec format error`** almost always means: program for the wrong architecture.

**KAE** (*Kunpeng Accelerator Engine*) is a library for cryptography in hardware. The official documentation describes it for the Kunpeng 920 processor, with algorithms such as AES, RSA, SM3 and SM4. It can reduce the processor load of many TLS connections. Measure with and without it.

# 4. Install openEuler

**Minimum for a physical server, from the official guide:** AArch64 or x86_64, two CPUs, 4 GB memory (8 GB recommended), 32 GB disk (120 GB recommended). Hardware must be on the compatibility list.

| Step | Action | Check |
|---|---|---|
| 1 | Compatibility: server model, RAID card, network card | List of openEuler *and* Huawei's compatibility tool |
| 2 | Download image and checksum file for the right architecture | `sha256sum openEuler-24.03-LTS-SP3-aarch64-dvd.iso` equals the published value |
| 3 | Start from DVD, USB, network (PXE), or iBMC virtual media | Installer Anaconda appears |
| 4 | Language, keyboard, **time zone** | Server time is correct |
| 5 | Software: *Minimal Install* | Add packages later, on purpose |
| 6 | Disk: LVM with separate `/var` and `/var/log` | You recognise the disk by size and serial number |
| 7 | Network and hostname | Address from the IP plan |
| 8 | Password for root, one administrator in the group `wheel` | Strong, stored in the vault |
| 9 | Restart, first login, update, hardening | Document 45 |

**Several servers?** Use **Kickstart**. The guide describes semi-automatic and fully automatic installation with `inst.ks=http://.../openEuler-ks.cfg`. Document 47 has an example.

# 5. Daily administration

Because openEuler uses `dnf`, `rpm`, `systemd`, NetworkManager, firewalld and SELinux, most commands of the RHEL column in Document 34 work the same way.

```bash
dnf check-update                                    # what is new?
dnf updateinfo list --security                      # security notices, if the repository provides them
dnf install nginx
systemctl enable --now nginx
nmcli device status; nmcli con show
firewall-cmd --permanent --add-service=https && firewall-cmd --reload
getenforce; ausearch -m AVC -ts recent
```

**Repositories.** The default file `/etc/yum.repos.d/openEuler.repo` contains, among others, `OS`, `everything` and `EPOL` (*extra packages for openEuler Linux*), seen in the container. A bank network usually has no direct internet access. So create an **internal mirror**:

```bash
dnf install -y dnf-plugins-core createrepo_c        # on a synchronisation server
dnf reposync --repoid=update --download-metadata -p /srv/mirror
```

(illustrative) Test new packages for a week in the test environment, then publish the same snapshot for production. Everybody gets the same versions.

# 6. openEuler's own tools

You will meet these names. All are described in the official documentation, and most are **optional**.

| Tool | What it does | Caution |
|---|---|---|
| **SysCare** | Live patches for the kernel and user-mode programs, without a restart | Does not replace a planned restart |
| **sysmonitor** | Watches the system and writes to `/var/log/sysmonitor.log` | Integrate this log into your central logging |
| **A-Tune** | Recommends and sets system parameters for a workload | Test each change. Record the old values |
| **A-Ops, gala** | Operation and diagnosis, including vulnerabilities and anomalies | Check resource use and maturity for your version |
| **iSulad** | A light container engine | Kubernetes and Docker knowledge helps, commands differ in detail |
| **secGear** | Programming with protected areas (enclaves) | For developers |
| **ShangMi** (SM2, SM3, SM4) | Chinese standard cryptography | Use what your regulator and partners require |
| **security tool** | `openEuler-security.service` applies the default hardening at the first start. Rules of your own go into `security.conf` | Do not edit the default file. Test before production |

**Terminal timeout.** Some openEuler systems end an idle shell session automatically by a `TMOUT` setting. This is a security rule and not a network fault. Use `tmux` for long, approved work.

# 7. Lab EU1: first contact in a container

**Objective:** use openEuler without a server. **Needs:** Docker. **Cleanup:** `docker rmi`. **Risk:** none for the host.

```bash
docker run --rm -it openeuler/openeuler:24.03-lts bash
cat /etc/openEuler-release          # openEuler release 24.03 (LTS)
rpm -qa | wc -l                     # 135 in our test
grep '^\[' /etc/yum.repos.d/*.repo  # names of the repositories
```

**Troubleshooting:** *Failed to download metadata* means that `repo.openeuler.org` is not reachable. This happened in our own test, because the network policy did not allow this host. This is normal in companies, and the solution is an internal mirror, not a bypass.

# 8. Lab EU2: a complete server in a VM (do this yourself, not tested here)

1. VM with 2 processors, 8 GB memory, 60 GB disk in Proxmox. Architecture x86_64, except if your host is ARM.
2. Install by chapter 4. Take a snapshot.
3. Fixed address with `nmcli`, SSH key, root login off, firewall on.
4. Run `labs/distributions/identify.sh`, `labs/server_healthcheck.sh` and `07_DevSecOps_Security/labs/hardening/audit_linux.sh`.
5. Install PostgreSQL and the demo wallet API (Document 20), with SELinux in enforcing mode.
6. Write a page "Differences to Ubuntu that surprised me".

**Pass:** the API works after a restart, SELinux is `Enforcing`, and the audit has no FAIL without a written reason.

# 9. Troubleshooting

| Symptom | Probably | First command |
|---|---|---|
| `Exec format error` | Wrong architecture | `file PROGRAM`; `uname -m` |
| Driver does not load after a kernel update | Module built for the old kernel | `modinfo NAME \| grep vermagic`; `uname -r`; `dkms status` |
| Package conflict with `el9` | Foreign repository | `rpm -qa --qf '%{VENDOR} %{NAME}\n' \| sort` |
| Service works by hand, not with systemd | SELinux | `ausearch -m AVC -ts recent` |
| SSH session ends after minutes | `TMOUT` | `echo $TMOUT` |
| Old SSH client is refused | Stronger cryptographic rules | `ssh -vv`; update the *client* |
| Support asks for information | | `sos report`, or the vendor's tool. Remove secrets before you send it |

# 10. Migration: CentOS to openEuler

1. Inventory: packages, services, versions, kernel modules, architecture.
2. Is each vendor's support confirmed **in writing** for the exact version?
3. Build a new server with automation, move the data, test, change the traffic, keep the old one for the way back.
4. Test the special points: name of network cards, Python version, cipher rules, SELinux, time zone, monitoring agent, backup agent.

**Senior decision.** openEuler makes sense for Kunpeng hardware, if the regulator or strategy prefers it, or if Huawei supports the solution on it. It is not a goal by itself. Ask: *who answers the telephone at 03:00?*

# 10A. Inside: what is different on a big ARM server

![NUMA: near and far memory](../assets/in_numa.svg)

Most work is the same as on every Linux system. Four things are different and explain most surprises. **[VERIFY]** each number with the manual of your real server.

**1. Many cores, several memory groups (NUMA, non-uniform memory access).** Memory has a near and a far side. A database that runs on group 0 and has its memory on group 1 is slower without any error message.

```bash
lscpu | grep -i numa ; numactl -H       # how many groups, which CPUs, how "far"
numastat -p PID                         # is the memory of a process near or far?
cat /sys/class/net/eth0/device/numa_node    # to which group is the network card connected?
```

**2. Page size.** Memory is given in pages. x86-64 uses 4 KiB. An ARM64 kernel can be built for 4 KiB **or 64 KiB**. Some programs were built for only one of them and end with *"Unsupported system page size"*. Look **before** a migration: `getconf PAGESIZE`.

**3. Different instructions.** A binary for x86-64 answers *"cannot execute binary file: Exec format error"*. Containers are the same: the image must contain `linux/arm64`. Java, Python and shell move easily, but look for hidden native parts: `find . -name '*.so' -exec file {} +`.

**4. Weaker memory order.** An ARM processor may show writes to other cores in another order than x86-64. Correct programs use locks and do not notice it. A program with a hidden mistake runs for years on x86-64 and fails rarely on ARM. So a migration needs a **load test for days**, not only a function test.

> **Memory sentence.** *Near, page, binary, order.*

**Expert questions**

1. *The new server has 128 cores, but the program is not faster than on 32. Why?* One lock, or memory far away, or the program is limited by the disk. Measure one group with `numactl --cpunodebind=0 --membind=0` and compare.
2. *Is a container image from the internet ready for this server?* `docker manifest inspect NAME` shows the architectures. Build your own for both with `docker buildx`.
3. *Who supports you?* EulerOS is a commercial product, openEuler a community project, and several companies sell distributions that are based on it. Write into the service document **which one** you have, and until which date it gets repairs. **[CONFIRM]**

# 11. Revise and prove it

**Memory: "Open recipe, closed kitchen."** openEuler = public recipe. EulerOS = Huawei's kitchen. First question always: **A-V-S** = Architecture, Version, Support.

**Interview questions with reasoning**

1. *Is EulerOS the same as openEuler?* No. They are related, but publisher, support, packages and versions differ. For a production question on EulerOS, I use Huawei's documents.
2. *Your Java application runs on x86. Can it run on Kunpeng?* Java code is portable, but native libraries in the JAR files, the JDK itself and tools need an aarch64 build. I list native parts, run the tests on ARM and compare the performance.
3. *SysCare removes the need for restarts, right?* It reduces urgent restarts for some errors. Not every change can be patched live, and an unrestarted server hides configuration errors that appear only at boot.

**Practice.** (1) Which file part shows openEuler 24.03? (2) Why does a script with `if [ "$ID_LIKE" = rhel ]` fail? (3) Which two lists do you check before installing on a physical server?

*Answers:* (1) `oe2403`. (2) openEuler has no such value. (3) openEuler's compatibility list, and Huawei's for the server model.

**Assessment.** Lab EU2 plus an oral explanation: "What would you check before you run a command from an openEuler guide on our EulerOS server?"

# References

- openEuler 24.03 LTS SP3 server documentation (opened: installation preparations, Kickstart, security hardening, SysCare, sysmonitor, A-Tune, KAE, ShangMi): <https://docs.openeuler.org/en/docs/24.03_LTS_SP3/server/index.html>
- openEuler compatibility list: <https://www.openeuler.org/en/compatibility/>
- Huawei Enterprise support, for EulerOS and server compatibility (open it in your browser with your account): <https://support.huawei.com/enterprise/>
