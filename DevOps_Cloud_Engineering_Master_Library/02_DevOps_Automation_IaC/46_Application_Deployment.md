---
title: "Enterprise Application Deployment and Service Management"
subtitle: "Document 46. Twelve server labs, four languages, three proxies"
---

# How to use this guide

Read Documents 16 (Linux) and 02 (Ansible) first. **Tested:** `labs/app_deploy/test_runtimes.sh`, `labs/app_deploy/proxy/test_proxies.sh` and the complete Ansible deployment. Windows, IIS and hardware steps are **illustrative**.

# 1. What "deployed" means

**One sentence:** an application is deployed when it runs as a service, survives a restart, is protected, monitored, backed up, documented, and can be rolled back.

> **Analogy.** Opening a shop. The goods are in the room: that is only "copied". Open means: door, light, cash desk, alarm system, insurance, and somebody has a second key.

**The ten questions for the developer team.** Do not deploy without answers:

1. Version and checksum of the artifact?
2. Runtime and version?
3. Port, protocol, address?
4. Settings and secrets: how does it receive them?
5. Which other systems does it need?
6. Processor and memory, normal and peak?
7. Where does it write data and logs?
8. How do I see that it is *healthy*, and how that it is *ready*?
9. How does it stop, and how long does that need?
10. How do we go back?

# 2. Four languages, one behaviour

The same small service in each language is in `labs/app_deploy/`. The script starts it, waits until it is ready, sends SIGTERM while one request is still open, and measures.

**Tested output** (one small test service, not a comparison of languages):

```
runtime    ready ms  memory MB   open request at stop stop
java            173         53               answered exit 143
node            154         44               answered exit 0
python           74         18               answered exit 0
dotnet          275         66               answered exit 0
```

**What you learn**

- **`open request at stop: answered`** is the most important column. All four finish the running request before they stop. This must be programmed or offered by the framework. Without it, every update loses requests.
- Java ends with **143** (128 + 15) after a normal SIGTERM. systemd accepts that for Java only if you write `SuccessExitStatus=143`. Otherwise a clean stop looks like a failure.

| | Java | Python | Node.js | .NET |
|---|---|---|---|---|
| Artifact | `app.jar` | Wheel or directory + virtual environment | Directory + `node_modules` | `dotnet publish` output |
| Exact dependencies | Maven/Gradle | `requirements.txt` with hashes, `uv.lock` | `package-lock.json`, `npm ci` | `packages.lock.json` |
| Production server | Built in (Tomcat, Netty) | gunicorn, uvicorn | Node itself, several processes | Kestrel |
| Most important setting | `-Xmx`, or `-XX:MaxRAMPercentage` in containers | Number of workers | `NODE_ENV=production`, `--max-old-space-size` | `ASPNETCORE_URLS`, `ASPNETCORE_ENVIRONMENT` |
| Look inside | `jcmd PID Thread.print`, `jstat -gcutil PID` | `py-spy dump --pid PID` | `node --inspect` (only on localhost) | `dotnet-counters`, `dotnet-dump` |
| Typical fault | `OutOfMemoryError`, thread or connection pool empty | Missing package, wrong virtual environment | One slow calculation blocks everything | Wrong runtime version |

**Install the runtime you need, not the newest.** Check the support dates. *JDK* builds, *JRE* only runs.

# 3. The service definition

Complete file: `labs/ansible/roles/wallet_api/templates/wallet-api.service.j2`. The idea in short:

```ini
[Unit]
After=network-online.target
Wants=network-online.target
[Service]
User=wallet                              # never root
EnvironmentFile=/etc/wallet.env          # mode 0600, not in Git
ExecStart=/usr/bin/python3 /opt/wallet/current/wallet_api.py
Restart=on-failure
RestartSec=3
TimeoutStopSec=30                        # longer than the longest request
MemoryMax=300M
ProtectSystem=strict
[Install]
WantedBy=multi-user.target
```

| Task | Command |
|---|---|
| Activate a changed unit | `systemctl daemon-reload && systemctl restart wallet-api` |
| Start now and at boot | `systemctl enable --now wallet-api` |
| Status, last messages | `systemctl status wallet-api`, `journalctl -u wallet-api -n 50` |
| Why did it stop? | `systemctl show wallet-api -p Result,ExecMainStatus,NRestarts` |
| Security value | `systemd-analyze security wallet-api` → **1.3** in our test |

**Directory standard:** `/opt/APP/releases/VERSION` (programs, owner root), `/opt/APP/current` (link), `/etc/APP` or `/etc/APP.env` (settings), `/var/lib/APP` (data), logs to the journal. The service user can *read* the program but not change it.

# 4. Three proxies, one job

A reverse proxy takes over TLS, distribution, limits and logs. `labs/app_deploy/proxy/` has the same function for Nginx, Apache and HAProxy.

**Tested output.** Two servers behind each proxy, 100 requests, one server is killed in the middle:

```
nginx: TLS 1.3 200, TLS 1.1 refused          (the same for apache and haproxy)
nginx, one of two servers dies: 100 x HTTP 200
apache, one of two servers dies: 99 x HTTP 200  1 x HTTP 502
haproxy, one of two servers dies: 100 x HTTP 200
nginx, both servers dead: HTTP 502
apache, both servers dead: HTTP 503
haproxy, both servers dead: HTTP 503
```

**Read it:** the proxies hide the failure for GET requests, because they repeat them on the other server. One Apache request was lost in our run at the moment of the failure. For **POST** they must not simply repeat, otherwise a payment can be executed twice. This is why the wallet API has idempotency keys.

| | Nginx | Apache | HAProxy |
|---|---|---|---|
| Strength | Static files + proxy | Old applications, `.htaccess`, many modules | Load balancing, measurements, active checks |
| Active health check | Only in the commercial version. Free: passive (`max_fails`) | `mod_proxy_hcheck` | **Included** |
| Test the configuration | `nginx -t` | `apachectl configtest` | `haproxy -c -f FILE` |
| Apply without interruption | `systemctl reload nginx` | `systemctl reload apache2` | `systemctl reload haproxy` |

**Always: test → reload → check.** `restart` breaks open connections, and if the file is wrong, nothing starts again.

**The error numbers tell you the layer**

| Code | Meaning | Look at |
|---|---|---|
| 502 | Proxy reached nobody, or received nonsense | Is the application running? Port? |
| 503 | No healthy server, or overload limit | Health check, maintenance mode |
| 504 | Application answers too slowly | Database, partner, timeout |
| 499 (Nginx) | The *client* gave up | Slow application |
| 413 / 414 | Request too large | Limit in the proxy |
| 421, wrong page | Host name or SNI does not fit | `server_name` |

**The application must know the real client:** `X-Forwarded-For` and `X-Forwarded-Proto`. Trust these headers *only* if they come from your proxy. Anybody can send them.

## TLS certificate and domain

1. Name in DNS points to the proxy. 2. Create the key and the request: `openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout app.key -out app.csr -subj "/CN=app.bank.lab" -addext "subjectAltName=DNS:app.bank.lab"`. 3. The CA signs. 4. File order: **server certificate, then intermediate**. 5. Key: mode 0600. 6. Test: `openssl s_client -connect HOST:443 -servername NAME`. 7. Alarm 30 days before the end (`cert_check.py`, Document 47). Public certificates become shorter and shorter, so automate them with ACME.

# 5. The platform for the twelve labs

![Twelve servers in four zones](../assets/server_platform.svg)

**One procedure for all: R-A-H-O-N-U-S-D-S-A-M-B-T-D.** Requirements → Architecture → Hardware or VM → Operating system → Network → Users → Security → Dependencies → Services → Application → Monitoring → Backup → Test → Documentation.

**Common part for each Linux server ("the base")**, automated with cloud-init and Ansible (Document 47):

- VM from the template, name, fixed address, DNS entry forward and reverse, time.
- Personal accounts with keys, root login off, `harden_linux.sh` or your baseline (Document 45).
- Updates, monitoring agent, log forwarding, backup job, entry in the CMDB.

**Acceptance for each server:** it survives a restart without a hand, the audit has no unexplained failure, monitoring sees a stopped service, a restore was done, and a colleague can follow the document.

## Lab sheets

**Sizes are starting values for a lab.** For production, measure (Document 09).

### 1. Linux web server

| | |
|---|---|
| **Goal, size** | Static page over HTTPS. 1 vCPU, 1 GB, 20 GB |
| **Install** | `apt install nginx`. Page in `/var/www/site`, owner root. SELinux: `restorecon -R /var/www/site` |
| **Ports** | 443 from users, 80 only for a redirect |
| **Test** | `curl -I https://web1.bank.lab` → 200, header `Strict-Transport-Security` |
| **Monitor, back up** | HTTP check, certificate date. Content is in Git |
| **Typical fault** | 403: directory without `x` for www-data, or wrong SELinux label |

### 2. Windows Server

| | |
|---|---|
| **Goal, size** | Domain controller or IIS. 2 vCPU, 4–8 GB, 60 GB |
| **Install** | Document 36, labs W1 and W2 |
| **Ports** | AD: 53, 88, 135, 389, 445, 464, 636, 3268 and dynamic RPC, only internal. RDP only from the jump server |
| **Test** | `dcdiag /q`, login of a test user |
| **Back up** | System state |
| **Typical fault** | Client uses the wrong DNS server |

### 3. Database server

| | |
|---|---|
| **Goal, size** | PostgreSQL. 4 vCPU, 16 GB, separate fast volume for data |
| **Install** | Document 17: installation, parameters, roles, `pg_hba.conf` |
| **Ports** | 5432 **only** from application servers and backup server |
| **Test** | `db_check.sh`, a write and read test, restart |
| **Monitor, back up** | Connections, locks, lag, disk. pgBackRest or `pg_basebackup` + WAL, weekly restore test |
| **Typical fault** | `no pg_hba.conf entry`: the rule for address, user or encryption is missing |

### 4. Application server (Java or .NET)

| | |
|---|---|
| **Goal, size** | Business application. 2–4 vCPU, 4–8 GB |
| **Install** | JRE from the distribution, `/opt/APP/releases`, unit with `-Xmx` at about 50–70% of the memory |
| **Ports** | 8080 only from the proxy |
| **Test** | Health address, clean stop (chapter 2) |
| **Monitor** | Heap after garbage collection, threads, connection pool |
| **Typical fault** | Killed by OOM: `-Xmx` is not the total memory of the process |

### 5. API server

| | |
|---|---|
| **Goal, size** | Wallet API with Ansible. 2 vCPU, 2 GB |
| **Install** | `ansible-playbook site.yml` (Document 02, lab A1), **tested** |
| **Ports** | 443 from outside. 8085 only local. `/metrics` closed from outside |
| **Test** | `/health/ready` → 200. Same payment twice → one booking |
| **Typical fault** | *ready* fails, *live* is good: the database is not reachable |

### 6. Reverse proxy

| | |
|---|---|
| **Goal, size** | HAProxy or Nginx, **two servers** with a shared address (VRRP, Document 42). 2 vCPU, 2 GB |
| **Install** | Files from chapter 4, **tested** |
| **Test** | Stop one application server under load: no failed GET. Stop one proxy: the address moves |
| **Monitor** | Healthy servers per pool, 5xx rate, connections |
| **Typical fault** | Health check asks for the wrong host name and marks all servers as dead |

### 7. DNS and DHCP

| | |
|---|---|
| **Goal, size** | BIND + Kea + chrony, two servers. 1 vCPU, 1 GB |
| **Install** | Document 43, lab N1, **tested in namespaces** |
| **Test** | `dig` against both servers, a new client receives an address |
| **Back up** | Zones in Git, lease database |
| **Typical fault** | Serial number not increased |

### 8. Monitoring server

| | |
|---|---|
| **Goal, size** | Prometheus, Alertmanager, Grafana. 2 vCPU, 4–8 GB, 100 GB |
| **Install** | Document 06 |
| **Ports** | 9100 (agents) from the monitoring server. Web interface only internal with login |
| **Test** | Stop a service → the alarm reaches a telephone |
| **Typical fault** | Nobody monitors the monitoring: use a *dead man's switch* |

### 9. Log server

| | |
|---|---|
| **Goal, size** | rsyslog + OpenSearch or Loki. 4 vCPU, 8–16 GB, disk by calculation |
| **Calculate** | 50 servers × 200 MB per day × 90 days = 900 GB, before compression and copies |
| **Install** | Document 06 |
| **Test** | `logger "test $(uuidgen)"` on a client → found on the server in seconds |
| **Security** | Server administrators cannot delete their own logs |
| **Typical fault** | Wrong time zone: messages seem to be missing |

### 10. Backup server

| | |
|---|---|
| **Goal, size** | restic, Borg or a product. Storage = data × copies × growth |
| **Install** | Document 08 |
| **Security** | The backup server **pulls**, or uses append-only storage. A stolen application server must not be able to delete backups. Not in the domain |
| **Test** | Monthly restore on another server, with time measured |
| **Typical fault** | Job green, but the most important directory was never included |

### 11. Virtualization host

| | |
|---|---|
| **Goal, size** | Proxmox VE or another hypervisor on *compatible* hardware |
| **Install** | Document 38, lab V2. Hardware: Documents 31–33 |
| **Network** | Management separate, bond of two ports, VLAN trunk |
| **Test** | One VM created, moved, backed up, restored. One network cable removed |
| **Typical fault** | VLAN missing on the trunk |

### 12. Secure jump server

| | |
|---|---|
| **Goal, size** | The only way for administrators. 1 vCPU, 2 GB, minimal system |
| **Install** | Document 39 (bastion, ProxyJump) + Document 45. MFA with a FIDO2 key (`ssh-keygen -t ed25519-sk`) or the company's login |
| **Rules** | No private keys on it. Session recording, short sessions, allowed destinations only |
| **Test** | Direct SSH from the office to a server is refused, through the jump server it works |
| **Emergency** | Second jump server, or console through iBMC |

# 6. Deployment day: the checklist

**Before:** change approved, artifact with checksum present, tested in the staging environment with the same version, backup and *restore* known, rollback written with a time limit, monitoring open, contacts informed.

**During:** one server out of the load balancer → deploy → smoke test → in again → watch 5 minutes → next. Write each step with its time.

**Decision points:** "If the success rate falls below 98% for 5 minutes, we go back. No discussion." Decide this *before* the change.

**After:** business test, compare error rate and latency with the hour before, close the change, inform, delete old releases except the last three.

# 7. Troubleshooting a deployment

**Method: P-L-C-D-N** = Process, Log, Configuration, Dependencies, Network.

| Symptom | First command | Usual cause |
|---|---|---|
| Service starts and stops again | `journalctl -u APP -n 50` | Missing variable, wrong path, port in use |
| `status=203/EXEC` | `ls -l PROGRAM` | Not executable, wrong first line, wrong architecture |
| `status=217/USER` | `id APP` | User does not exist |
| `Permission denied` although root can do it | `systemctl cat APP` | Sandbox (`ProtectSystem`), SELinux |
| Works on the server, not from outside | `ss -ltnp` | Listens on 127.0.0.1, firewall |
| Works for one minute, then slow | Connections to the database | Pool too small or leak |
| Only one of three servers has errors | Compare version, settings, time | Drift |
| Old version still visible | Cache, second instance, wrong link | `readlink -f /opt/APP/current` |

**Scenario.** After release 2.3, 10% of payments fail. Two of ten servers have old settings, because the pipeline skipped them while they were in maintenance. *Evidence:* the metric per server shows it in one minute. *Solution:* remove both from the pool, run Ansible, compare, put them back. *Improvement:* a server may enter the pool only if its version is equal to the wanted version.

# 8. Senior view

- Reduce the number of ways: one standard for Java, one for Python. Every exception costs operation for years.
- The operation team accepts a service with a *production readiness review*: the ten questions, a runbook, alarms, load test, restore.
- Put `VERSION` into the health answer and into the metrics. In an incident, "what is running?" must take five seconds.

# 9. Revise and prove it

**Memory:** "**Copied is not deployed.**" 502 = nobody at home, 503 = closed, 504 = too slow.

**Interview questions with reasoning**

1. *502 after a deployment. What do you do?* The proxy lives, the application does not answer. `systemctl status`, log, port. If the cause is not clear in five minutes and customers are affected, I roll back first and investigate afterwards.
2. *How do you update without an interruption?* Several instances, readiness check, draining, clean stop, compatible database. I measured it: rolling had 0 errors, recreate lost requests.
3. *The application must write into its program directory. Do you allow it?* I ask why. Logs go to the journal, uploads to `/var/lib/APP`. A program that can change itself is a gift for attackers.

**Practice.** (1) What does exit code 143 mean? (2) Why must a proxy not repeat POST? (3) Which two things does a health check for *readiness* include?

*Answers:* (1) Ended by SIGTERM. (2) Double execution. (3) The program runs, and its necessary dependencies answer.

**Assessment.** Build labs 3, 5, 6, 8 and 12 as VMs in your homelab, connect them as in the picture, and give a colleague (or me) your documentation. *Pass:* another person can rebuild the API server in one hour only with your text.

# References

- systemd: `man systemd.service`, `man systemd.exec` · Nginx: <https://nginx.org/en/docs/> · Apache: <https://httpd.apache.org/docs/2.4/> · HAProxy: <https://docs.haproxy.org>
- Java: <https://docs.oracle.com/en/java/> · Node.js: <https://nodejs.org/docs/> · .NET: <https://learn.microsoft.com/dotnet/> · Mozilla TLS generator: <https://ssl-config.mozilla.org>
