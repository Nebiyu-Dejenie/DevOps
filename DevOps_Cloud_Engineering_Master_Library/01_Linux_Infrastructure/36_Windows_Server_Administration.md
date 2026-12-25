---
title: "Enterprise Windows Server Administration"
subtitle: "Document 36. Active Directory, DNS, DHCP, IIS and PowerShell for a Linux-minded engineer"
---

# How to use this guide

**Honest status of the tests.** No Windows Server was available while writing. Windows commands are standard cmdlets, but they are **illustrative**: run them in your own lab. The script `Get-ServerHealth.ps1` was run with PowerShell 7.4 on *Linux*, where its Windows-only checks are skipped. `New-LabUsers.ps1` was only checked for syntax. Microsoft offers a free evaluation version of Windows Server (normally 180 days) for a lab.

# 1. What Windows Server is

**One sentence:** Windows Server is Microsoft's operating system for services such as user accounts, files, web applications and databases.

Most companies use Linux for applications and Windows for **identity**: the question "who are you?" for all employees. For this reason, a Linux engineer must also understand Active Directory.

| Linux | Windows Server |
|---|---|
| root, sudo | Administrator, "Run as administrator", UAC |
| systemd service, `systemctl` | Windows service, `Get-Service` |
| `/etc` text files | Registry, Group Policy, configuration files |
| `journalctl` | Event Viewer, `Get-WinEvent` |
| cron, timer | Task Scheduler |
| apt, dnf | Roles and features, MSI, winget, WSUS |
| `/`, one tree | `C:\`, `D:\`, drive letters |
| rwx, ACL | NTFS permissions (ACL) |
| Bash (text) | PowerShell (**objects**) |
| SSH | RDP, WinRM, and also OpenSSH |

## Editions and installation types

- **Standard / Datacenter:** they differ mainly in the rights for virtual machines and some features. Licences are counted by processor cores, plus access licences (CAL). **Licensing is a cost and legal question. Ask the responsible person.**
- **Server Core:** no graphical desktop. Fewer updates, smaller attack surface. Recommended for domain controllers.
- **Desktop Experience:** with a graphical interface. Easier for learning.

You cannot simply change from one type to the other afterwards. Decide before the installation.

## Architecture in five lines

*User mode* runs applications and services. *Kernel mode* runs the kernel, drivers and the hardware abstraction. The **registry** is a database with settings of the system and programs. **`svchost.exe`** hosts several services in one process, therefore you see it many times. **LSASS** handles logins and is a favourite target of attackers.

# 2. Installation and first hour

1. VM: 2 processors, 4 GB memory (8 GB with desktop), 60 GB disk. On KVM or Proxmox, load the **VirtIO driver** image, because the installer cannot see the disk without it.
2. Choose *Standard Evaluation (Desktop Experience)* for the first lab.
3. First configuration:

```powershell
Rename-Computer -NewName DC01
Get-NetAdapter
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 192.0.2.10 -PrefixLength 24 -DefaultGateway 192.0.2.1
Set-DnsClientServerAddress -InterfaceAlias "Ethernet" -ServerAddresses 192.0.2.10
Set-TimeZone -Id "E. Africa Standard Time"
Restart-Computer
```

On Server Core, the program `sconfig` offers the same steps in a menu. **Server Manager** shows and manages roles on several servers. **Windows Admin Center** does it in the browser.

# 3. PowerShell: the most important skill

**The main idea:** Bash passes *text*, and PowerShell passes *objects* with properties. You do not cut columns, you ask for a property.

```powershell
Get-Process | Sort-Object WS -Descending | Select-Object -First 3 Name, Id, @{n='MB'; e={[int]($_.WS/1MB)}}
```

| Need | Command |
|---|---|
| Find a command | `Get-Command *service*` |
| Help with examples | `Get-Help Restart-Service -Examples` |
| What properties does it have? | `Get-Service W32Time \| Get-Member` |
| Filter | `Where-Object Status -eq 'Stopped'` |
| For each | `ForEach-Object { ... }` |
| Save | `Export-Csv report.csv -NoTypeInformation`, `ConvertTo-Json` |
| **Test without changing** | `-WhatIf` |
| Ask before each change | `-Confirm` |

**Names are Verb-Noun:** `Get` reads, `Set` changes, `New` creates, `Remove` deletes. So `Get-` is safe for investigation.

**Two versions:** *Windows PowerShell 5.1* is included in Windows. *PowerShell 7* (`pwsh`) is installed separately and runs on Linux as well. Some old modules need 5.1.

**Execution policy** (`RemoteSigned`, `AllSigned`) protects against accidents, not against attackers. Do not set it to `Unrestricted` or `Bypass` for the entire server.

## Lab W1: a health report as a script

`labs/windows/Get-ServerHealth.ps1` checks disks, memory, services, ports and the system log, writes JSON, and changes nothing.

```powershell
.\Get-ServerHealth.ps1 -Service W32Time,MSSQLSERVER -Port db01.bank.lab:1433 -JsonPath C:\Reports\health.json
```

**Tested output, with PowerShell 7.4 on Linux** (some lines removed):

```
Check                State Detail
-----                ----- ------
Disk /               PASS  21.4% free of 252 GB
Port 127.0.0.1:5432  PASS  connection accepted
Port 127.0.0.1:1     FAIL  no connection
Memory               SKIP  needs Windows
```

**A real mistake that the test found:** started with `pwsh -File script.ps1 -Port a:1,b:2`, as the Task Scheduler does, PowerShell passes the list as *one text*. The first version tested one strange port. The script now splits the text. Lesson: test a script in the way in which it will be started.

# 4. Active Directory

**One sentence:** Active Directory Domain Services (AD DS) is a central directory of users, computers and groups, with one login for all.

> **Analogy.** A company with one reception. The reception knows every employee and gives each one a badge for the day. The doors only check the badge. They do not keep their own lists of employees.

| Term | Meaning |
|---|---|
| Domain | A group of accounts under one administration, for example `bank.lab` |
| Domain controller (DC) | A server with a copy of the directory. **Always at least two** |
| Forest | One or more domains that trust each other. The real security border |
| OU | Organisational unit: a folder for delegation and policies |
| Group | Collects users for permissions |
| Kerberos | The login protocol with tickets. It needs a **time difference below 5 minutes** |
| LDAP | The language to query the directory (Document 43) |
| FSMO roles | Five special tasks that only one DC does at a time |
| SYSVOL | Shared folder with policies and scripts |
| Global catalog | A partial index of all objects in the forest |

## Lab W2: build a domain

**Objective:** a domain with two OUs, users and a policy. **Needs:** isolated lab network. **Risk:** a second DHCP server disturbs a real network, so use a separate virtual bridge.

```powershell
Install-WindowsFeature AD-Domain-Services -IncludeManagementTools
Install-ADDSForest -DomainName bank.lab -InstallDns           # asks for the recovery password (DSRM), then restarts
New-ADOrganizationalUnit -Name Staff -Path "DC=bank,DC=lab"
.\New-LabUsers.ps1 -CsvPath users.csv -OU 'OU=Staff,DC=bank,DC=lab' -WhatIf      # first look, then without -WhatIf
New-ADGroup -Name GG_Finance_RW -GroupScope Global -Path "OU=Staff,DC=bank,DC=lab"
Add-ADGroupMember GG_Finance_RW -Members almaz.training
```

**Verify:** `dcdiag /q` prints nothing if everything is good. `repadmin /replsummary` shows the replication. `Get-ADDomainController -Filter *` lists the controllers. `nltest /dsgetdc:bank.lab` works from a member server.

**Permissions: A-G-DL-P.** **A**ccounts go into **G**lobal groups (the role: *Finance staff*). These go into **D**omain **L**ocal groups (the access: *FinanceShare read-write*), and these receive the **P**ermission. A new employee needs one membership and not fifty permissions.

**Protect the directory**

- Separate administrator accounts: daily work without rights, administration with another account.
- Very few members in *Domain Admins*.
- Windows LAPS gives each server a different local administrator password.
- Back up the **system state** of at least two DCs. Practise the recovery of a deleted object (AD Recycle Bin).
- Never restore a DC from an old VM snapshot without knowing the consequences.

## Group Policy

A **GPO** (*Group Policy Object*) sends settings to computers and users. Order: **L-S-D-OU** (Local, Site, Domain, OU). The last one wins, except when a higher policy is *enforced*.

```powershell
gpresult /h C:\Temp\gp.html      # which policies really arrived, and why not?
gpupdate /force
```

Test a policy on a test OU first. A wrong firewall policy for the whole domain is an incident for the entire company.

# 5. DNS and DHCP on Windows

Active Directory finds its services with DNS records of type SRV. **If DNS is wrong, Active Directory is wrong.** Clients must use the DCs as DNS servers, not a public resolver.

```powershell
Add-DnsServerResourceRecordA -ZoneName bank.lab -Name app1 -IPv4Address 192.0.2.11 -CreatePtr
Resolve-DnsName _ldap._tcp.dc._msdcs.bank.lab -Type SRV
Install-WindowsFeature DHCP -IncludeManagementTools
Add-DhcpServerInDC -DnsName dc01.bank.lab                     # authorise it in the domain
Add-DhcpServerv4Scope -Name Office -StartRange 192.0.2.100 -EndRange 192.0.2.150 -SubnetMask 255.255.255.0
Set-DhcpServerv4OptionValue -ScopeId 192.0.2.0 -Router 192.0.2.1 -DnsServer 192.0.2.10
```

# 6. Files, permissions, storage

**NTFS permissions** apply locally and through the network. **Share permissions** apply only through the network. If both apply, the *stricter* one wins. Practical rule: share permission "Authenticated Users: Full control", and make the real rules with NTFS. A **Deny** entry usually wins over Allow, so use it rarely.

```powershell
New-SmbShare -Name Finance -Path D:\Finance -FullAccess "Authenticated Users" -FolderEnumerationMode AccessBased
icacls D:\Finance
Get-SmbOpenFile                                              # who has a file open?
Get-SmbServerConfiguration | Select-Object EnableSMB1Protocol    # must be False
```

Other storage roles: *Storage Spaces* (software RAID), *DFS* (one name for several shares, replication), *iSCSI target*, volume shadow copies ("previous versions", not a backup).

# 7. Remote access

| Way | Port | Use | Protection |
|---|---|---|---|
| **RDP** (Remote Desktop Protocol) | 3389 TCP/UDP | Graphical work | Only through VPN or RD Gateway, NLA, MFA. **Never open to the internet** |
| **WinRM / PowerShell Remoting** | 5985 HTTP, 5986 HTTPS | Automation, Ansible | Kerberos in the domain. HTTPS outside |
| **OpenSSH Server** | 22 | Same tools as for Linux | Keys. Document 39 |

```powershell
Enter-PSSession -ComputerName app01                                  # one server
Invoke-Command -ComputerName app01,app02 -ScriptBlock { Get-Service W3SVC }   # many servers
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd; Set-Service sshd -StartupType Automatic
```

On Windows, the keys of *administrators* are in `C:\ProgramData\ssh\administrators_authorized_keys`, and not in the profile of the user. This is the most frequent reason why a key "does not work".

**Double-hop problem:** from your PC to server A it works, and from A to file server B it says "access denied". Kerberos does not pass your identity on by default. Solutions: call B directly, or resource-based constrained delegation.

# 8. IIS, the web server

```powershell
Install-WindowsFeature Web-Server -IncludeManagementTools
New-WebAppPool -Name WalletPool
New-Website -Name Wallet -PhysicalPath C:\inetpub\wallet -ApplicationPool WalletPool -Port 443 -Ssl -HostHeader app.bank.lab
Get-Website; Get-WebAppPoolState WalletPool
```

An **application pool** is the process (`w3wp.exe`) of an application. One pool per application, so that a fault affects only one. Logs: `C:\inetpub\logs\LogFiles`. **503** = the pool is stopped. **500.19** = error in `web.config`. **401** = authentication. ASP.NET Core needs the *Hosting Bundle*.

# 9. Services, logs, updates, backup

```powershell
Get-Service | Where-Object { $_.StartType -eq 'Automatic' -and $_.Status -ne 'Running' }
Get-WinEvent -FilterHashtable @{LogName='System'; Level=1,2; StartTime=(Get-Date).AddHours(-24)} | Group-Object ProviderName
```

| Event ID | Log | Meaning |
|---|---|---|
| 4624 / 4625 | Security | Login successful / failed. Look at the *logon type*: 3 = network, 10 = RDP |
| 4740 | Security | Account locked. The event names the source computer |
| 4720, 4728, 4732 | Security | User created, member added to a group |
| 1102 | Security | **Audit log deleted. Alarm** |
| 7031, 7034 | System | Service ended unexpectedly |
| 41, 6008 | System | Restart without a clean shutdown |
| 1000 | Application | Application crash |

**Updates.** Security updates come monthly, normally on the second Tuesday. WSUS, Microsoft Configuration Manager or Azure Update Manager distribute them. Rings: test → 10% → rest. Domain controllers one after the other, never together.

**Backup.** *Windows Server Backup* (`wbadmin`) or a company product. For a DC: `wbadmin start systemstatebackup -backuptarget:E:`. Test the recovery (Document 08).

# 10. Firewall and hardening

```powershell
Get-NetFirewallProfile | Select-Object Name, Enabled                 # all three must be True
New-NetFirewallRule -DisplayName "Wallet API" -Direction Inbound -Protocol TCP -LocalPort 8443 -RemoteAddress 192.0.2.0/24 -Action Allow
```

Never turn the firewall off "for a test". Create one precise rule. Document 45 has the hardening checklist.

# 11. Performance and troubleshooting

| Counter | Watch if |
|---|---|
| `\Processor(_Total)\% Processor Time` | Above 80% for minutes |
| `\Memory\Available MBytes` | Below 10% of the total |
| `\PhysicalDisk(*)\Avg. Disk sec/Read` | Above 0.020 (20 ms) |
| `\System\Processor Queue Length` | More than 2 per core for a long time |

**Five investigations**

1. **User cannot log in.** Event 4625 with its status code, account locked (4740)? Time difference? DC reachable (`nltest /sc_query:bank.lab`)? If "the trust relationship failed": `Test-ComputerSecureChannel -Repair`, with approval.
2. **Service does not start.** `Get-WinEvent` in *System*, then *Application*. Password of the service account expired? Better use a **gMSA**, whose password Windows manages itself.
3. **Disk C: full.** Do not delete from `C:\Windows\WinSxS` by hand. `Dism /Online /Cleanup-Image /StartComponentCleanup`. Check IIS logs, dumps, `C:\Windows\Temp`.
4. **System files damaged.** `DISM /Online /Cleanup-Image /RestoreHealth`, then `sfc /scannow`.
5. **Port in use.** `Get-NetTCPConnection -LocalPort 443 | Select-Object OwningProcess`, then `Get-Process -Id`.

# 12. Senior view

- **Identity is the crown jewel.** Whoever controls the domain, controls the company. Tier model: administrators of the directory never log in to normal servers.
- **Automate the build** (Ansible with WinRM or SSH, Desired State Configuration). A server that was built by clicking cannot be rebuilt at night.
- **Integration with Linux:** SSSD or `realm join` connects Linux to AD, so that one leaving employee is blocked everywhere at once.
- **Cost:** count the cores before you add a host to the cluster.

# 12A. Inside: how a Windows login really works

![Kerberos: tickets and not passwords](../assets/in_kerberos.svg)

**Analogy.** You show your passport once in the morning and get a day ticket. For each ride you show the day ticket and get a ride ticket. The driver never sees your passport.

This is **Kerberos**. It explains nearly all strange login problems:

| What you see | Mechanism | Proof |
|---|---|---|
| Nobody can log in, "clock skew" | Tickets have a time. More than 5 minutes difference is refused (default) | `w32tm /query /status` |
| You were added to a group, still *access denied* | The groups are in the ticket. The old ticket is still valid | Log off and on, or `klist purge` |
| By name it works, by IP address not | Tickets are for **names** (SPN, service principal name). By address Windows falls back to the older NTLM, which is often forbidden | `klist`, `setspn -L ACCOUNT` |
| One computer: *trust relationship failed* | The computer has its own password in the domain. After an old snapshot it does not fit any more | `Test-ComputerSecureChannel` |

**The order of group policies:** local → site → domain → organisational unit. The **last** one wins, except when one is *enforced*. Do not guess: `gpresult /h report.html` shows which policy won.

**Why DNS is everything.** A computer finds its domain controller by DNS records (`_ldap._tcp.dc._msdcs.DOMAIN`). A server with the DNS of the internet provider cannot find its domain. In a Windows network with "strange" faults, test DNS first, then the time.

> **Memory sentence.** *Name, time, ticket.*

**Expert questions**

1. *Why should you not restore a domain controller from an old snapshot?* The other controllers already know newer changes. Modern systems detect this, older ones become silently different. Restore by the documented way, or build a new one and let it copy the data.
2. *What is dangerous about a service account with a service name (SPN) and a weak password?* Every user can get a ticket for it and try passwords offline. Use *group managed service accounts*.
3. *Only one office has slow logins. Why?* It uses a controller far away. Check *Sites and Services*: is the network of this office assigned to a site?

# 13. Revise and prove it

**Memory: A-G-DL-P** for permissions, **L-S-D-OU** for policies, "**DNS first**" for each Active Directory problem.

**Interview questions with reasoning**

1. *Users can log in, but a new policy does not arrive on one server. What do you check?* `gpresult`: is the computer in the right OU? Does a filter block it? Then DNS and SYSVOL access, and the replication between the DCs.
2. *Why at least two domain controllers?* If the only one fails, nobody can log in, and DNS fails too. And one DC must be patched while the other works.
3. *Where do you see who deleted the folder?* Only if object auditing was enabled *before*. If not, I say honestly that we cannot prove it, restore the data, and activate auditing.
4. *Bash or PowerShell?* PowerShell for Windows and AD, because of objects. Bash for Linux. Ansible above both.

**Practice.** (1) Share: Read. NTFS: Modify. What can the user do through the network? (2) What does `-WhatIf` do? (3) A Linux server cannot log in to AD, with "Clock skew too great". What is the cause?

*Answers:* (1) Read. (2) Shows the action without doing it. (3) The time difference is above 5 minutes. Repair NTP.

**Assessment (3 hours, your lab).** Domain, two OUs, five users from a CSV, one share by A-G-DL-P, one policy, IIS with HTTPS from an internal certificate, OpenSSH with a key, health report as a scheduled task. *Evidence:* screenshots, scripts in Git, `dcdiag` output.

# References

- Windows Server documentation: <https://learn.microsoft.com/windows-server/>
- PowerShell documentation: <https://learn.microsoft.com/powershell/>
- Windows Server evaluation: <https://www.microsoft.com/evalcenter>

These pages were not opened while writing. Check edition limits and support dates there.
