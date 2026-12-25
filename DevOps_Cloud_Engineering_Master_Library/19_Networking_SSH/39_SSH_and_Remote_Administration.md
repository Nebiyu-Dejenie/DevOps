---
title: "SSH and Secure Remote Server Management"
subtitle: "Document 39"
---

# 1. The idea

**One sentence:** SSH (Secure Shell) gives you an encrypted command line on another computer, and proves the identity of both sides.

**Why it exists:** the older tool, Telnet, sent everything as readable text, including passwords. Anybody on the network path could read it.

**Analogy:** SSH is a private phone call with two identity checks. First, *you* check that the person who answers is the right one (the **host key**). Then *they* check that you are allowed to give orders (your **user key**). Only then does the conversation start, and nobody else can listen.

## Three access methods you must never confuse

| | iBMC management access | Operating system SSH | Application management |
|---|---|---|---|
| What you reach | A small separate computer on the motherboard | Linux on the main CPU | One application, such as an admin portal |
| Works when the OS is down? | **Yes**, while the server has power | No | No |
| Has its own IP address? | Yes, on the management network | Yes, on the server network | Uses the server's address and a port |
| Accounts | iBMC users | Linux users | Application users |
| Typical use | Power, console, hardware health, ISO mount | Administration and troubleshooting | Business configuration |

**Common confusion:** iBMC also offers SSH. If you open SSH to the *iBMC address*, you get the iBMC command line, not Linux. Always check the prompt before you type.

# 2. How a connection works

![SSH connection](../assets/ssh_flow.svg)

1. **TCP** connection to port 22.
2. **Key exchange:** both sides create the same secret session key, without sending it over the network.
3. **Server authentication:** the server signs with its private host key. Your client compares it with `~/.ssh/known_hosts`.
4. **User authentication:** your client proves that it owns the private key. The private key itself is **never sent**.
5. **Session:** a shell, a command, a file copy or a tunnel.

| File | Side | Purpose | Mode |
|---|---|---|---|
| `~/.ssh/id_ed25519` | Client | **Private key. Never share or copy it** | 600 |
| `~/.ssh/id_ed25519.pub` | Client | Public key. Safe to share | 644 |
| `~/.ssh/config` | Client | Your shortcuts | 600 |
| `~/.ssh/known_hosts` | Client | Host keys you already trust | 644 |
| `~/.ssh/authorized_keys` | Server | Public keys allowed to log in as this user | 600 (directory 700) |
| `/etc/ssh/sshd_config` | Server | Server settings | 600 |

**Memory hook:** the *public* key is a padlock that you may put on many doors. The *private* key opens them all, so it stays in your pocket.

# 3. First connection, step by step

`203.0.113.10` and `abebe` are placeholders.

**On the server, once (from the console):**

```bash
sudo apt install openssh-server      # RHEL family: sudo dnf install openssh-server
sudo systemctl enable --now ssh      # RHEL family: the service name is sshd
ss -ltn | grep ':22'                 # must show LISTEN
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub   # write down this fingerprint
```

**On your computer:**

```bash
ssh-keygen -t ed25519 -C "abebe laptop 2026"     # choose a passphrase
ssh-copy-id abebe@203.0.113.10                   # installs your PUBLIC key
ssh abebe@203.0.113.10
```

The first time, SSH shows the server's fingerprint and asks if you trust it. **Compare it with the one from the console.** Typing "yes" without looking removes the protection against a false server.

**From Windows** (PowerShell or Windows Terminal), OpenSSH is included in current versions. `ssh` and `ssh-keygen` work the same. `ssh-copy-id` does not exist, so use:

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh abebe@203.0.113.10 "umask 077; mkdir -p ~/.ssh; cat >> ~/.ssh/authorized_keys"
```

On **macOS** and **Linux** the commands are as shown above.

**Ed25519 or RSA?** Choose Ed25519: short, fast and strong. Use RSA with at least 3072 bits only for old systems that do not support Ed25519.

# 4. Daily work

## The config file saves time and mistakes

```
Host bastion
  HostName 203.0.113.10
  User abebe
  IdentityFile ~/.ssh/id_ed25519
  IdentitiesOnly yes

Host app-* db-*
  User abebe
  ProxyJump bastion
  ServerAliveInterval 30
```

Now `ssh app-01` goes through the bastion automatically. `ssh -G app-01` prints the final settings for a host, which is useful when something is unexpected.

## Copy files

```bash
scp report.csv app-01:/tmp/                 # simple copy
sftp app-01                                 # interactive
rsync -avn --delete ./site/ app-01:/srv/site/   # -n = dry run. Read the result, then remove -n
```

## Bastion (jump server)

**Purpose:** servers with financial data are not reachable from office computers. Everybody enters through one hardened, monitored host. `ProxyJump` keeps your private key on your own computer: the bastion only forwards encrypted data.

> **Avoid agent forwarding (`ssh -A`)** through shared servers. While you are connected, root on that server can use your keys. `ProxyJump` does not have this problem.

## Tunnels

| Type | Command | Use |
|---|---|---|
| Local (`-L`) | `ssh -N -L 5433:db-01:5432 bastion` | Your computer's port 5433 reaches the database behind the bastion |
| Remote (`-R`) | `ssh -N -R 9000:localhost:3000 server` | The *server's* port 9000 reaches a service on your computer |
| Dynamic (`-D`) | `ssh -N -D 1080 bastion` | A SOCKS proxy |

**How to read `-L a:host:b`:** open port *a* here. Traffic goes to *host:b*, **as seen from the SSH server**. A tunnel can bypass a firewall policy, so use it at work only when it is permitted.

# 5. Lab: build all of this safely

**Script:** `labs/ssh_lab.sh`. **Objective:** see logins, a jump host, a tunnel, and five failures with their real messages. It starts two private SSH servers on 127.0.0.1 and does not touch the system's SSH.

**Prerequisites:** a lab VM, root, `openssh-server`, `curl`, `python3`. **Cleanup:** automatic.

**Tested output** (OpenSSH 9.6, Ubuntu 24.04; key fingerprints change on each run):

```
### 1. Create key pairs (a real key should have a passphrase: leave out -N '')
256 SHA256:zqFGJ1qRWJNX5E9ddKcupGAYKFs70SmvRO3h3vMPS8g lab-admin (ED25519)

### 2. Start two servers: bastion (port 2201) and app (port 2202)

### 3. Key login works
logged in, server side port: 2201

### 4. Jump through the bastion to app (ProxyJump)
reached app, server side port: 2202

### 5. Copy a file with scp and check it
copy is identical

### 6. Local port forwarding: local 8081 -> through bastion -> 127.0.0.1:8080
hello from the hidden web service

### 7. FAILURE: wrong key -> Permission denied
root@127.0.0.1: Permission denied (publickey).
server log:
Connection closed by authenticating user root 127.0.0.1 port 44310 [preauth]

### 8. FAILURE: nothing listens on the port -> Connection refused
ssh: connect to host 127.0.0.1 port 2299: Connection refused

### 9. FAILURE: bad permissions on authorized_keys (StrictModes)
root@127.0.0.1: Permission denied (publickey).
Authentication refused: bad ownership or modes for file /root/sshlab.XXXXXX/authorized_keys

### 10. FAILURE: server host key changed
@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @
Host key verification failed.
Fix, ONLY after confirming the change is legitimate:
# Host [127.0.0.1]:2202 found: line 2
works again

### 11. FAILURE: broken configuration is caught by sshd -t before a restart
/root/sshlab.XXXXXX/broken.conf: line 13: Bad configuration option: PermitRootLogon

PASS: lab complete (cleanup runs automatically)
```

**Things to notice**

- Step 7: the client only says "Permission denied". The reason is in the **server** log. Always look at both sides.
- Step 9: file mode 666 on `authorized_keys` was enough to refuse a correct key.
- Step 11: `sshd -t` found the error before a restart could lock everybody out.

# 6. Seven failures

Start with `ssh -v user@host`. It prints each stage, so you see where it stops.

| Message | It means | Check, in this order |
|---|---|---|
| **Connection refused** | The host answers, but nothing listens on that port (or a firewall *rejects*) | Correct port? From the console: `systemctl status sshd`, `ss -ltn` |
| **Connection timed out** | No answer at all | Is the host up? Route? VPN? A firewall that *drops*? Compare `nc -vz HOST 22` from another place |
| **No route to host** | A router or the last network says it is unreachable | Host down, wrong VLAN, or a firewall reject |
| **Permission denied (publickey)** | Network fine, identity refused | Right user? `ssh -v` shows which key is offered. Server: `journalctl -u ssh`, permissions on `~`, `.ssh`, `authorized_keys`. SELinux: `restorecon -Rv ~/.ssh`. Account locked or expired? `AllowUsers`? |
| **Host key verification failed** | The server's identity is different from last time | Was the server reinstalled? **Ask before you continue.** Then `ssh-keygen -R HOST` |
| **Could not resolve hostname** | DNS problem | `dig NAME`. Try the IP address |
| **Too many authentication failures** | Your agent offered too many keys | Set `IdentitiesOnly yes` and `IdentityFile` |

Slow login (10 to 30 seconds) and then normal: often reverse DNS (`UseDNS`), or an unreachable LDAP server.

# 7. Server hardening

`/etc/ssh/sshd_config.d/10-hardening.conf`:

```
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowGroups ssh-users
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
AllowAgentForwarding no
ClientAliveInterval 300
ClientAliveCountMax 2
LogLevel VERBOSE
```

If you use multi-factor authentication (MFA) through PAM, `KbdInteractiveAuthentication` must stay on. Then set `AuthenticationMethods publickey,keyboard-interactive`.

> **In `sshd_config`, the FIRST value found wins.** Files in `sshd_config.d` are normally included at the top, so they win over the main file. Cloud images can contain `50-cloud-init.conf`, which may switch passwords on again. Check the real result with `sudo sshd -T | grep -i passwordauth`.

**Change procedure that never locks you out**

1. Get approval, and make sure console access works (Proxmox or iBMC).
2. Keep your current session **open**.
3. `sudo cp -a /etc/ssh/sshd_config{,.$(date +%F)}`, then edit.
4. `sudo sshd -t`. No output means the syntax is correct.
5. `sudo systemctl reload ssh` (RHEL family: `sshd`). Open sessions survive.
6. Test in a **second** window. Only then close the first.
7. **Rollback:** restore the copy and reload.

**Changing the port** reduces automatic noise in the logs. It is not real security. If you do it, also change the firewall and the SELinux label (`semanage port -a -t ssh_port_t -p tcp 2222`). On recent Ubuntu versions `ssh.socket` can own the port, so check `systemctl status ssh.socket`.

# 8. Enterprise practice

| Need | Solution |
|---|---|
| Hundreds of servers, people join and leave | An SSH **certificate authority**: the server trusts one CA key, and users get certificates that expire in hours. Examples: OpenSSH CA, HashiCorp Vault |
| Know exactly who did what | Named accounts, sudo logs, session recording in a PAM (Privileged Access Management) system |
| Automation accounts | A separate key per system, limited in `authorized_keys`: `from="10.0.5.10",command="/opt/backup.sh",restrict ssh-ed25519 AAAA...` |
| Emergency access | A "break-glass" account: sealed, alerted on use, changed after use |

**Key rotation:** add the new key → test it → remove the old key → verify that the old key is refused. Never remove first.

**A private key was leaked. What now?** Remove its public key from every server *immediately*, look for logins with that fingerprint (`LogLevel VERBOSE` records it), then report a security incident. Changing the passphrase does not help, because the attacker has a copy.

# 9. Windows remote administration

| Method | Port | Use |
|---|---|---|
| RDP (Remote Desktop Protocol) | 3389 | Full desktop. Never expose it to the internet. Use a gateway or VPN with MFA |
| WinRM / PowerShell Remoting | 5985 HTTP, 5986 HTTPS | Commands and automation on many servers |
| OpenSSH Server | 22 | Optional feature. Useful in mixed environments |

```powershell
Enable-PSRemoting -Force                                  # on the server, as administrator (on by default on Windows Server)
Test-WSMan -ComputerName SRV01
Enter-PSSession -ComputerName SRV01                       # interactive
Invoke-Command -ComputerName SRV01,SRV02 { Get-Service W32Time }   # many servers
```

(Illustrative: these Windows commands were not run while preparing this document.)

# 10. Revision, questions and assessment

**Remember:** *Refused: nobody is home. Timeout: the road is blocked. Denied: the guard does not know you.*

**Interview questions**

1. *How does key authentication work, and is the private key sent?* No. The client signs data that belongs to this session, and the server checks the signature with the public key.
2. *A new server gives "host key verification failed". What do you do?* I find out **why** first. If a reinstallation is documented, I compare the new fingerprint through the console and replace the old entry. If nobody can explain it, I stop and report a possible interception.
3. *You changed `sshd_config` and now nobody can log in.* I use the console (iBMC or Proxmox), run `sshd -t`, restore the backup, reload and test. Then I correct the procedure: keep one session open, and test before closing it.
4. *Why use a bastion if you already have a VPN?* A VPN gives network access. A bastion adds one point for control and recording, and reduces the number of reachable servers.

**Practice:** (1) Which mode must `authorized_keys` have? (2) What does `ssh -N` do? (3) In `-L 5433:db:5432`, who resolves the name `db`? (4) Why is `IdentitiesOnly` useful? **Answers:** 600; no remote command, tunnel only; the SSH server; it stops the client from offering every key in the agent.

**Assessment (90 minutes, two VMs, no notes):** key login only, root login off, a working `ProxyJump`, a tunnel to a database, one automation key limited to one command, then repair three SSH faults that a colleague (or a random script) created.

# References

- OpenSSH manual pages: <https://www.openssh.com/manual.html>
- `man ssh_config`, `man sshd_config`, `man ssh-keygen` (section CERTIFICATES)
- Microsoft, OpenSSH for Windows: <https://learn.microsoft.com/windows-server/administration/openssh/openssh_overview>
- Microsoft, PowerShell remoting: <https://learn.microsoft.com/powershell/scripting/security/remoting/running-remote-commands>
