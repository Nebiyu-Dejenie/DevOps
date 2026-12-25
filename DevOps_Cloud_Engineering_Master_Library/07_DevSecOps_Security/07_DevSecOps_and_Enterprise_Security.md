---
title: "DevSecOps and Enterprise Security"
subtitle: "Document 07. Security as daily engineering work"
---

# How to use this guide

**Tested** in temporary directories on Linux x86-64: HashiCorp Vault 1.18.3 with PostgreSQL 16, Nginx with ModSecurity and the OWASP Core Rule Set, gitleaks 8.21.2, pip-audit, checkov. **Illustrative:** SIEM products, cloud WAF, image signing, hardware security modules.

**Use attack examples only against your own lab.** Testing systems without written permission is a crime in most countries, also with good intentions. Hardening of Linux and Windows with scripts is in Document 45 and is not repeated here.

| Your level | Read | Do |
|---|---|---|
| Beginner | Chapters 1, 2 | Explain the layers to a colleague |
| Junior engineer | Chapters 3 to 5 | Lab S1 |
| Engineer | Chapters 6 to 8 | Labs S2, S3 |
| Senior | Chapters 9 to 12 | Risk register with five real entries |

# 1. The basic ideas

**One sentence:** DevSecOps means that security checks run automatically in every change, instead of once at the end by another department.

> **Analogy.** A car factory checks every screw during production. Checking only the finished car would be late and expensive.

**The three goals (CIA):**

| Goal | Question | Example in payments |
|---|---|---|
| Confidentiality | Who can read it? | Customer data, PIN |
| Integrity | Who can change it unnoticed? | Balance, fee, amount |
| Availability | Does it work when needed? | Salary day |

In payments, **integrity** is often the most important. A leaked table is terrible, a silently changed balance destroys the business.

| Word | Meaning |
|---|---|
| Vulnerability | A weakness |
| Threat | Someone or something that could use it |
| Risk | Probability × damage |
| Control | A measure that reduces the risk |
| CVE | Common number of a known vulnerability |
| CVSS | Severity from 0 to 10. **Not** your risk |

![Layers of defence](../assets/defence_layers.svg)

**Defence in depth:** each layer assumes that the one before it has failed. **Security by design:** ask in the design meeting, *how could someone misuse this?* A simple method is **STRIDE**: Spoofing (false identity), Tampering (changing), Repudiation ("it was not me"), Information disclosure, Denial of service, Elevation of rights.

**Example, "change phone number of a wallet":** *Spoofing*: caller pretends to be the customer. *Elevation*: support person changes numbers for friends. Controls: second factor to the **old** number, waiting time before large payments, second person, log, alert on many changes by one employee. None of these is a firewall.

# 2. Identity and access

- **Authentication:** who are you? **Authorisation:** what may you do? **Accounting:** what did you do?
- **MFA** (multi-factor authentication): something you know, have, are. Strength: security key (FIDO2) > app with code > SMS.
- **RBAC** (role-based access control): rights belong to roles, people receive roles. Exceptions to single persons are found by nobody after a year.
- **Least privilege** and **separation of duties:** who requests a refund does not approve it. Who writes code does not release it alone.
- **PAM** (privileged access management): administrator rights only for a limited time, with a ticket and a recording.

**The life of an account:** join → change of department → leave. The middle one is forgotten most: people collect rights for years. Repair: every quarter each manager confirms the list of rights. The script `user_audit.sh` (Document 47) prepares it for Linux.

**Shared accounts** (`admin`, `support1`) make every log worthless. If a system can do nothing else: password in a vault, taken out with name and time.

# 3. Secrets

A secret must not stand in: code, images, tickets, chat, wiki, command history, logs. **If it was there once, it is known.** Deleting is not enough. **Change it.**

| Level | Solution |
|---|---|
| 1 | File with rights `600`, own system user, outside Git |
| 2 | Encrypted in Git: Ansible Vault, SOPS |
| 3 | Central store: Vault, Secrets Manager, Key Vault |
| 4 | **Dynamic:** no permanent password exists any more |

## Lab S1: Vault

```bash
ADMIN_URL=postgresql://USER:PASSWORD@127.0.0.1/training bash labs/vault/vault_lab.sh     # about 20 seconds
```

**1. Sealed at the start.** Vault encrypts its data with a key that it does not store. The key is cut into five parts, and three are needed (Shamir). No single person can open it. **Tested:** `Unseal Progress 1/3`, `2/3`, then `Sealed false`.

**2. Least privilege.** The application logs in with its own identity and may read only its own path:

```
own secret: readable
payroll:    permission denied
```

**3. Dynamic password.** The application asks, Vault creates a database user, and removes it again:

```
user v-approle-wallet-SA9JxKeq2sYzTMikvWhB-1798194861
now:           login works
after 8 s:     login refused
user still exists: 0
```

In production the time is one hour, for example, and the application renews it. A stolen password is worthless soon, and the user name in the database log shows exactly which application and when.

**4. Encryption as a service.** The wallet can encrypt a phone number, but not decrypt it. Only another role can:

```
stored in the database: vault:v1:XURdFWeGPSWiWvdJ660UEs56VF+neEb...
wallet decrypts: permission denied
admin decrypts:  +251900000001
```

**5. Audit log.** Every access with time, path and result, and the secret itself only as a hash:

```
10:33:41 read kv/data/wallet ok
10:33:41 read kv/data/payroll DENIED
```

A denied request in this log is interesting: wrong configuration or a visitor. Make an alert.

**6. Seal.** One command closes everything in an emergency. Think before: all applications that need new secrets will stop.

**Never do this in production:** one person with all keys, no TLS, root token kept. Production: three or five nodes, TLS, automatic unseal by a key service, root token revoked after the setup, tested backup (`vault operator raft snapshot save`).

# 4. Security in the pipeline

| Step | Finds | Tools (examples) |
|---|---|---|
| Before the commit | Secrets | gitleaks |
| Code | Typical mistakes (SAST) | Semgrep, SonarQube, CodeQL |
| Packages | Known vulnerabilities (SCA) | pip-audit, npm audit, Dependabot |
| Infrastructure code | Open ports, no encryption | checkov, Trivy |
| Image | Vulnerable packages, root | Trivy, Grype |
| Running test system | Behaviour (DAST) | OWASP ZAP |
| Before production | Signature, list of parts (SBOM) | cosign, Syft |

## Lab S2: three scanners stop a bad project

```bash
bash labs/scan/scan_all.sh       # invented project in a temporary directory
```

**Tested output (shortened):**

```
1. secrets in the whole history (gitleaks). The key was deleted in the last commit
  RuleID:      github-pat
  File:        settings.ini
  -> STOP THE PIPELINE
2. known vulnerabilities in packages (pip-audit)
  requests 2.19.1: 10 findings, for example PYSEC-2018-28, repaired in ['2.20.0']
  jinja2 2.10: 12 findings, for example PYSEC-2021-66, repaired in ['2.11.3']
  -> STOP THE PIPELINE
3. infrastructure code and Dockerfile (checkov)
  Check: CKV_DOCKER_3: "Ensure that a user for the container has been created"
  -> STOP THE PIPELINE
```

The numbers of findings change with time, because new vulnerabilities become known.

**Three honest observations from this lab:**

- The key was deleted, and the scanner still found it, because Git keeps the history.
- With a **random** key without a known form, the scanner missed 1 of 6. With a known form (such as `ghp_…`) the rule fits exactly. **A green scan is not a proof.** It lowers the risk, it does not remove it.
- The invented project opens the database port 5432 to the **whole internet**, and checkov did not report it (tested separately: only a side finding). Its rules look for other ports, such as 22 and 3389. Own rules and human review stay necessary.

**How to begin without anger in the team:** first only show results for some weeks. Then stop only for *new critical* findings. Then add old ones with a date. A pipeline with 900 red findings on the first day will be switched off on the second.

# 5. Vulnerabilities and patches

**The process:** find (scanner weekly, inventory!) → judge → repair → check again → report.

**Judge, not only CVSS:**

| Question | Raises | Lowers |
|---|---|---|
| Is it attacked in the real world (CISA KEV list, EPSS value)? | yes | no sign |
| Reachable from the internet? | yes | only by the jump server |
| Which data? | Payments | Canteen menu |
| Is the vulnerable part used? | yes | library not loaded |

So a CVSS 7.5 on the public payment server comes **before** a 9.8 on an isolated test machine.

**If you cannot patch** (old system, no support): separate it in the network, switch off the function, WAF rule, more watching. Write an exception with **owner and end date**. An exception without an end is a decision nobody took.

Maintenance windows and stop rules: Document 48.

# 6. Firewalls and WAF

| | Network firewall | WAF (web application firewall) |
|---|---|---|
| Sees | Addresses, ports, connections | HTTP: address, form fields, headers |
| Stops | "Internet to port 5432" | SQL injection, script injection |
| Does not stop | Attacks through the allowed port 443 | Logic errors: customer A reads the account of B |

## Lab S3: WAF

```bash
bash labs/waf/waf_lab.sh
```

**Tested output:**

```
=== watching only
  SQL injection                      HTTP 200
  attacks written to the log: 3
=== blocking
  normal request                     HTTP 200
  SQL injection                      HTTP 403
  script injection (XSS)             HTTP 403
  path traversal                     HTTP 403
  customer called O'Brien            HTTP 200
=== why? (log of the SQL injection)
  rule 942100: SQL Injection Attack Detected via libinjection
```

**The method:** first *watch only* for some weeks, look for normal requests that would be blocked (**false positives**), make narrow exceptions, then block. The customer O'Brien is the famous test: an apostrophe is not an attack.

**A WAF does not repair the program.** The repair for SQL injection is parameters instead of text joined together:

```python
cur.execute("SELECT * FROM users WHERE id = " + user_input)      # WRONG: open for injection
cur.execute("SELECT * FROM users WHERE id = %s", (user_input,))  # right: input stays data
```

# 7. Containers and Kubernetes

Document 05 shows the working rules: not root, read-only files, no extra rights, network rules that are **tested**, small images. In addition:

- Scan images at build **and** daily in the registry.
- **Sign** images, and let the cluster accept only signed ones (cosign with Kyverno, for example).
- No access to the Docker socket for containers. `/var/run/docker.sock` inside a container is the same as root on the host.
- Admission rules: forbid `privileged`, `hostPath`, `latest`.

# 8. Certificates, encryption, data

| Data | Protection |
|---|---|
| On the way | TLS 1.2 or 1.3, internally too. Between services mTLS (both show a certificate) |
| Stored | Disk or database encryption protects against a **stolen disk**, not against a stolen database login |
| Single fields | Application encryption (lab S1, part 4) |
| PIN | Never stored readable, never in logs. In real payment systems protected by an HSM (hardware security module) |
| Test systems | Synthetic or masked data. **Never a copy of production** |

**Certificates:** a list with owner and end date, automatic renewal (ACME), alarm 30 and 7 days before. The script `cert_check.py` is in Document 47. The maximum life of public certificates becomes shorter step by step, so renewal by hand has no future. **[VERIFY]** current limits (CA/Browser Forum).

# 9. Audit logging and detection

**Must be logged centrally:** logins (good and bad), rights changed, administrator actions, access to customer data, changes of fees and limits, stop of logging itself.

**Rules:** correct time, not deletable by the same administrators, no secrets inside, a defined time of storage.

**Seven detections with a high value:**

1. Login of a person from two countries within an hour.
2. New administrator.
3. Many failed logins, then **one success**.
4. Audit log stopped or empty.
5. Large data export at an unusual time.
6. A support employee opens far more customer profiles than colleagues.
7. A login of the emergency account.

**SIEM** (security information and event management) collects and connects such events. Without people who read the alarms it is only an expensive disk.

# 10. When it happens

| Phase | Do | Do not |
|---|---|---|
| Recognise | Write down times, call the security team | Investigate alone for hours |
| **Contain** | Separate the server from the network, block the account | **Switch it off** (memory is lost), or delete files |
| Remove | Find the way in, reinstall from a clean source | "Clean" a system and trust it |
| Recover | Clean backup, new secrets, watch closely | Return to normal the same hour |
| Learn | Report, duties to authorities | Look for a guilty person |

Reporting periods to regulators and customers can be **very short** (hours to a few days). Legal and compliance decide. **[CONFIRM]** the contact list now. The runbook is in Document 11.

A maintenance technician **reports and preserves**. Separating a payment server, telling customers and informing authorities are decisions of the incident lead and management.

# 11. ISO 27001 and other rules

**ISO/IEC 27001** describes a *management system* for information security (ISMS): know your risks, decide, act, check, improve. Its Annex A lists 93 controls in four groups (2022 edition): organisational (37), people (8), physical (14), technological (34).

What it means for an engineer: **evidence.** *Written* rule, *followed* rule, *provable*.

| Auditor asks | Good evidence |
|---|---|
| How are changes approved? | Three random changes with ticket, approval, test |
| Who has administrator rights? | List, and the last quarterly review with signatures |
| Do backups work? | Report of the last restore test with times |
| How fast do you patch? | Report: found, repaired, exceptions with dates |

**PCI DSS** applies when you process card data. Local central bank rules apply for mobile money. **[CONFIRM]** which rules apply to you. This guide does not replace legal advice. **CIS Benchmarks** give concrete settings (Document 45).

# 12. Senior view

- Speak about risk in money and time, not in CVSS: *"With this gap one stolen laptop is enough to stop payments for two days."*
- The best control is the one people do not work around. If the safe way is slower than the unsafe way, people take the unsafe one.
- Measure four numbers: days to patch critical findings, share of people with MFA, age of the last restore test, number of exceptions past their date.
- **Third parties:** which supplier has access to production? When was it last used?
- Backups are your last line against ransomware. They need another administrator, another account, and time protection (Document 08).

> **Memory sentence.** *Few rights, short secrets, tested walls, watched logs, safe backups.*

# 13. Revise and prove it

## Interview questions

**1. A password was committed to Git by mistake. What do you do?** First **change** the password, then check the log for misuse, then clean the history if needed, then add a scanner. *Many say "delete the commit" first. That is the trap.*

**2. Encryption at rest is on. Is the data safe?** Against stolen disks. Not against SQL injection or stolen logins.

**3. What does "shift left" mean?** Checks earlier in the process. *Add that running systems must still be watched.*

**4. How do you prioritise 500 vulnerabilities?** Attacked, reachable, important data, then CVSS. Group by one base image: often one update repairs 200.

**5. WAF or secure code?** Both, but code is the repair and WAF buys time.

**6. How do you protect against your own administrators?** Separate duties, second person, central logs with other owners, limited time rights. *Say it calmly. It also protects the administrators from suspicion.*

## Practice

1. Order by urgency: (a) CVSS 9.8, test server without network; (b) CVSS 7.5, internet, attacked now; (c) CVSS 8.8, internal HR system.
2. Which STRIDE letter: "the employee says he never changed the fee"?
3. Vault is sealed after a restart at 03:00. What stops working?
4. Name two controls against a support employee who reads customer data out of curiosity.
5. Why "watch only" first for a WAF?

**Answers.** (1) b, c, a. (2) R, Repudiation. Remedy: personal accounts and logs. (3) New secrets, renewals, encryption service. Applications with a valid password continue for a time. (4) Access only with an open ticket, alert on unusual numbers, reason must be entered, regular samples. (5) To find normal requests that would be blocked.

## Assessment

- [ ] Vault lab ran, and you wrote a policy for a second application that cannot read the first.
- [ ] You put one scanner into a real pipeline (own project).
- [ ] WAF lab: you made one false positive and a narrow exception for it.
- [ ] You wrote a risk register with five entries: risk, probability, damage, control, owner, date.
- [ ] You explained the first 15 minutes of a security incident without notes.

# 14. References

- `owasp.org` (Top 10, ASVS, Core Rule Set), `developer.hashicorp.com/vault`, `cisa.gov/kev`, `first.org/epss`, `cisecurity.org`
- NIST SP 800-61 (incident handling), NIST Cybersecurity Framework 2.0, ISO/IEC 27001:2022 (paid standard)
- Related: Documents 45 (hardening), 05 (containers), 06 (logs), 08 (backup), 11 (security runbook)
