---
title: "DNS, DHCP, NTP, LDAP and Network Services"
subtitle: "Document 43. The invisible services on which everything depends"
---

# How to use this guide

Lab N1 (`labs/network_services_lab.sh`) starts all four main services in private network namespaces and removes them afterwards. All blocks marked **Tested output** come from it, on Ubuntu 24.04 with BIND 9.18, Kea, chrony and OpenLDAP. RADIUS, TACACS+, IPsec and the Huawei examples are **illustrative**.

> **Why it matters:** if one of these services fails, every application looks broken, and nobody suspects the real cause. "It is always DNS" is a joke with a true core.

![What happens when a new server starts](../assets/net_services.svg)

# 1. DNS: the telephone book

**One sentence:** DNS (*Domain Name System*) translates names into addresses and other data.

**How a question travels:** the application asks the *stub resolver* of the system → `/etc/hosts` → the **recursive resolver** of the company → a root server → the server for `.com` → the **authoritative** server for `example.com` → the answer returns and is kept in the cache for its **TTL** (*time to live*).

| Record | Meaning | Example |
|---|---|---|
| A / AAAA | Name → IPv4 / IPv6 | `app1 A 10.20.0.11` |
| CNAME | Another name (alias) | `api CNAME app1` |
| PTR | Address → name (reverse) | `11 PTR app1.bank.lab.` |
| MX | Mail server | `MX 10 mail` |
| NS, SOA | Who is responsible, serial number | |
| SRV | Service with port | `_ldap._tcp SRV 0 100 389 ns1` |
| TXT | Text: SPF, DKIM, proof of ownership | |
| CAA | Who may issue certificates | |

## Build an authoritative server

```
$TTL 300
@     IN SOA ns1.bank.lab. admin.bank.lab. ( 2026122501 3600 900 604800 60 )
      IN NS  ns1
ns1   IN A   10.20.0.2
app1  IN A   10.20.0.11
api   IN CNAME app1
```

- `2026122501` is the **serial number**: date + counter. If you forget to increase it, the secondary servers keep the old zone.
- `admin.bank.lab.` means the address *admin@bank.lab*.
- **The dot at the end matters.** `ns1.bank.lab` without a dot becomes `ns1.bank.lab.bank.lab`.
- `recursion no; allow-transfer { none; };` An authoritative server does not answer foreign questions and does not give its list to everybody.

**Always check before loading.** Tested output:

```
$ named-checkzone bank.lab bank.lab.zone
zone bank.lab/IN: loaded serial 2026122501
OK
--- with a typing mistake
bank.lab.zone:11: near '10.20.0.': bad dotted quad
zone bank.lab/IN: loading from master file failed: bad dotted quad
```

## Ask questions

```
app1.bank.lab A            10.20.0.11
api.bank.lab A             app1.bank.lab. 10.20.0.11
_ldap._tcp.bank.lab SRV    0 100 389 ns1.bank.lab.
reverse 10.20.0.11         app1.bank.lab.
status: NXDOMAIN
status: REFUSED   (not our zone, recursion is off)
```

| Status | Meaning | Next step |
|---|---|---|
| NOERROR with answer | Good | |
| NOERROR, empty | Name exists, but not this record type | Asked for AAAA, only A exists? |
| **NXDOMAIN** | The name does not exist | Typing mistake, wrong zone |
| **SERVFAIL** | The resolver could not finish | Authoritative server down, DNSSEC error |
| **REFUSED** | Not allowed | Wrong server, access list |
| Timeout | No answer | Firewall, UDP **and TCP** 53 |

**Method:** `dig name` → `dig @company-resolver name` → `dig @authoritative-server name` → `dig +trace name`. The place where the answer changes contains the fault. `getent hosts name` shows what the *application* sees, including `/etc/hosts`.

**Changing an address safely:** lower the TTL to 60 a day before → change → check all resolvers → raise the TTL. The cache of others is the reason why "DNS needs time".

**Senior points:** at least two servers in different failure domains; separate internal and external view (*split horizon*); separate resolver and authoritative server; DNSSEC signs answers; log queries for security, because malware also uses DNS.

# 2. DHCP: automatic addresses

**One sentence:** DHCP (*Dynamic Host Configuration Protocol*) gives a device its address, mask, gateway and DNS server.

**Memory: D-O-R-A** = Discover, Offer, Request, Acknowledge. UDP ports 67 (server) and 68 (client). Discover is a *broadcast*, therefore it stays in its VLAN. A **DHCP relay** on the router (`dhcp relay` on Huawei VRP, `ip helper-address` on Cisco) carries it to a central server.

**Tested output:**

```
any client:      got 10.20.0.100/24 router 10.20.0.1 dns 10.20.0.2 domain bank.lab lease 600s
reserved client: got 10.20.0.11/24 router 10.20.0.1 dns 10.20.0.2 domain bank.lab lease 600s
```

The second client has a **reservation**: its hardware address (MAC) always receives the same IP address. Servers use fixed addresses or reservations.

| Problem | Evidence | Reason |
|---|---|---|
| Address `169.254.x.x` | `ip a` | No DHCP answer: server, relay, VLAN |
| Wrong gateway | `ip r`; `tcpdump -ni eth0 port 67 or port 68` | A **foreign DHCP server** in the VLAN |
| Pool empty | Server log | Lease too long, pool too small |
| Duplicate address | `arping -D -I eth0 ADDRESS` | Fixed address inside the pool |

Protection against foreign servers: *DHCP snooping* on the switch.

# 3. NTP: the correct time

**One sentence:** NTP (*Network Time Protocol*, UDP 123) keeps clocks together.

**Why it is critical in finance:** order of transactions, valid tokens and certificates, Kerberos (5 minutes), one-time codes, and comparison of logs from different servers.

**Stratum** is the distance to an atomic clock or satellite: stratum 1 has the clock itself, and stratum 2 asks stratum 1. Use at least **four** sources: with two different clocks, you do not know which one is wrong.

```
# /etc/chrony/chrony.conf (Debian) or /etc/chrony.conf (RHEL)
server ntp1.bank.lab iburst
server ntp2.bank.lab iburst
makestep 1.0 3
```

`makestep 1.0 3`: only during the first three measurements may the clock *jump*. Afterwards it is slowly corrected, because a jump back creates transactions "before" their predecessors.

**Tested output:** `System clock wrong by -0.000006 seconds (ignored)`. In operation, `chronyc tracking` shows *System time* (difference) and *Leap status: Normal*, and `chronyc sources -v` marks the selected source with `^*`.

Store times in the database as UTC or with a time zone, and show local time only on the screen.

# 4. LDAP: the directory

**One sentence:** LDAP (*Lightweight Directory Access Protocol*) is the language for asking a central directory of people and groups.

```
dc=bank,dc=lab                         base
├── ou=people
│   └── uid=almaz     uidNumber, homeDirectory, userPassword (hash)
└── ou=groups
    └── cn=dba        memberUid: almaz
```

**DN** (*Distinguished Name*) is the complete path: `uid=almaz,ou=people,dc=bank,dc=lab`. **Bind** = log in. **Filter:** `(&(objectClass=person)(uid=almaz))`, where `&` = and, `|` = or, `!` = not.

**Tested output:**

```
without login:   No such object (32)
wrong password:  ldap_bind: Invalid credentials (49)
correct login:   dn: uid=almaz,ou=people,dc=bank,dc=lab
                 uidNumber: 5001
                 dn: cn=dba,ou=groups,dc=bank,dc=lab
                 memberUid: almaz
```

Without login, the server says "no such object" and not "forbidden". It does not tell strangers that something is there. **Remember this when you search for a fault:** error 32 can also mean missing permission.

**Ports:** 389 (with StartTLS) and 636 (LDAPS). In the lab, the connection is not encrypted, because it never leaves the namespace. In a real network, passwords travel only through TLS.

**Connect Linux servers:** SSSD (`sssd.conf`, `realm join bank.lab` for Active Directory). It also keeps a cache, so that logins work during a short failure. **Always keep one local emergency account**, with its password in the vault and an alarm on its use.

# 5. AAA: RADIUS and TACACS+

**AAA** = Authentication, Authorisation, Accounting.

| | RADIUS | TACACS+ |
|---|---|---|
| Transport | UDP 1812, 1813 | TCP 49 |
| Encryption | Only the password field, by a weak method. Prefer RadSec/TLS or an isolated network | The body, by an old method |
| Typical use | Wi-Fi, VPN, 802.1X | Administration of network devices |
| Strength | Widely supported | Permission for *each command* |

Huawei devices also know **HWTACACS**, a protocol similar to TACACS+. Free servers: FreeRADIUS, `tac_plus-ng`. Always configure a local account as the fallback for the case that the AAA server is down.

# 6. SNMPv3 and syslog

**SNMP** (*Simple Network Management Protocol*) reads values such as port counters from devices. Versions 1 and 2c send the "community" (password) in clear text. **Use version 3 with `authPriv`:** login and encryption.

```bash
snmpget -v3 -l authPriv -u monitor -a SHA-256 -A "$AUTH" -x AES -X "$PRIV" 192.0.2.1 sysUpTime.0
```

*Polling:* the server asks. *Trap/inform:* the device reports, UDP 162. An *inform* is confirmed, a *trap* is not.

**Syslog** sends events: severity 0 (emergency) to 7 (debug). Use TCP with TLS (port 6514) for important logs, because UDP loses messages exactly when there are problems. Document 06 builds the central server.

# 7. Proxies, load balancers, TLS

- **Forward proxy:** protects *clients* and controls what they may open.
- **Reverse proxy:** stands in front of *servers*: TLS, limits, several applications behind one address.
- **Load balancer:** distributes. *Layer 4* sees addresses and ports. *Layer 7* understands HTTP.

Methods: round robin, least connections, hash of the client address. **Health checks** remove a sick server. Document 46 builds one with Nginx and HAProxy and measures a failure.

**Certificates.** Your key + request (CSR) → certificate authority (CA) signs → server sends certificate **and intermediate** → client checks name, date, chain. Lab M2 in Document 21 shows the errors. Internal services need an internal CA, automatic renewal (ACME) and an expiry alarm.

# 8. VPN and IPsec

**One sentence:** a VPN (*Virtual Private Network*) builds an encrypted tunnel through a foreign network.

| Kind | Use |
|---|---|
| IPsec site-to-site | Office ↔ data centre, partner bank |
| IPsec / SSL remote access | Employee ↔ company |
| WireGuard | Modern, small, simple. Good for labs and servers |

**IPsec in two phases.** *Phase 1* (IKE, UDP 500 and 4500 behind NAT): both sides prove who they are and create a protected control channel. *Phase 2* (ESP, IP protocol 50): the tunnel for the data. Both sides must agree on: encryption, integrity, DH group, lifetime, and **the networks** (*traffic selectors*).

| Symptom | Probably |
|---|---|
| Phase 1 does not start | Address, UDP 500/4500 blocked, wrong key or certificate |
| Phase 1 up, phase 2 not | Different networks or proposals |
| Tunnel up, no traffic | Route, firewall, NAT applied to the VPN traffic |
| Ping works, large transfers stop | **MTU**: the tunnel needs about 60–80 bytes. Reduce the TCP MSS |
| Stops every few hours | Different lifetimes, failed key renewal |

**Partner change:** both sides must change together. Prepare a table with all parameters, a telephone call and a rollback time.

# 9. Run lab N1

**Objective:** all four services from zero in 20 seconds. **Needs:** root in a lab VM, packages named at the top of the script. **Safety:** private namespaces, the host network is not changed. **Cleanup:** automatic.

```bash
sudo bash labs/network_services_lab.sh
```

**Tasks:** (1) Add `web2` with an address and test it. (2) Remove the reservation: which address does the client receive? (3) Change the SOA and forget the serial: what does a secondary do? (4) Watch D-O-R-A with `tcpdump` (add it to the script).

**Troubleshooting:** port already used → another service on the same namespace name. `slapadd` fails → a leading space in the LDIF file. On Ubuntu, AppArmor can forbid unusual paths for `named`, so look at `journalctl -k`.

# 10. Revise and prove it

**Memory:** *DHCP says who you are, DNS says where the others are, NTP says when, LDAP says who may.*

**Interview questions with reasoning**

1. *An application cannot reach `db1`, but ping by address works.* The network is good, the name is not. `getent hosts db1` on the server, then `dig` at each resolver. Common: old cache, wrong search domain, `/etc/hosts`.
2. *After a move, 10% of the customers still use the old server.* Resolvers or applications ignore the TTL. Java can cache names for a long time. I keep the old server as a proxy for some days and look at its log.
3. *All Kerberos logins fail at once.* All = a common dependency: time, DNS or the domain controllers. I look at `chronyc tracking` first, because it takes five seconds.
4. *How do you design DNS for a bank?* Two resolvers per site, authoritative servers separate, changes through Git with an automatic zone check, monitoring of the answer and not only the port, and TTL chosen by how quickly we must react.

**Practice.** (1) `169.254.3.7`: what happened? (2) What is the difference between NXDOMAIN and SERVFAIL? (3) Why four time sources?

*Answers:* (1) No DHCP answer. (2) The name does not exist / the resolver failed. (3) To find and outvote a wrong one, also when one is missing.

**Assessment (90 min).** Build DNS + DHCP + NTP for a network of your choice in VMs. A colleague inserts one fault. Find it within 15 minutes and write the evidence.

# References

- BIND 9 Administrator Reference Manual: <https://bind9.readthedocs.io> · Kea: <https://kea.readthedocs.io> · chrony: <https://chrony-project.org/documentation.html> · OpenLDAP: <https://www.openldap.org/doc/>
- RFC 1034/1035 (DNS), RFC 2131 (DHCP), RFC 5905 (NTP), RFC 4511 (LDAP), RFC 3411–3418 (SNMPv3): <https://www.rfc-editor.org>
