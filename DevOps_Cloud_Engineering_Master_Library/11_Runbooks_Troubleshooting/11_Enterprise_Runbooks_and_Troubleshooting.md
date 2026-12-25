---
title: "Enterprise Runbooks and Troubleshooting"
subtitle: "Document 11. Fourteen runbooks with nine parts each"
---

# How to use the runbooks

A **runbook** is a tested way for a known problem. It replaces memory at 3 o'clock at night. Read each one **before** you need it, and replace the example names (`app-02`, `wallet-api`, `wallet.example.com`, addresses) by your own.

**What was tested:** the methods of runbooks 2, 3, 7, 8, 9, 10 and 12 come from failures that were really caused in the labs of this library (Documents 03, 05, 06, 08, 16, 18). **Illustrative**, because no such system was available: real hardware controllers, IPsec partners, cloud accounts. Commands are checked for correct Bash syntax.

**Safety**

- Part 3 of every runbook only **reads**. `tcpdump` and `sudo` need permission in many companies.
- Part 5 **changes** systems. The mark in brackets says who may do it. It is a proposal: **[CONFIRM]** your company's rules.
- Never test a runbook for the first time in production.
- Payment-specific problems (double payment, missing callback, wrong balance) have own runbooks in **Document 23**.

# The first five minutes, for every incident

1. **Breathe, and write down the time.**
2. **Effect:** who cannot do what? Is money affected?
3. **Record** the incident, set the priority, tell the team.
4. **What changed?** Releases, firewall, certificates, partners in the last 24 hours.
5. **Save evidence**, then choose the runbook.

| You see | Runbook |
|---|---|
| Server does not answer | 1 |
| Slow, out of memory | 2 |
| `No space left on device` | 3 |
| Timeout, no route | 4 |
| Name not found | 5 |
| Partner or site by tunnel | 6 |
| Pipeline red | 7 |
| Pod or container not running | 8, 9 |
| 502, 503, 504 | 10 |
| No data, no alerts, too many alerts | 11 |
| Backup missing | 12 |
| Unknown login, strange files | 13, **call security first** |
| Cloud errors | 14 |

# Escalation, the same for all

| Time or condition | Who |
|---|---|
| At once: money unclear, signs of an attack, danger for people | Incident lead, security or Finance |
| 15 minutes without progress, high priority | Second engineer |
| 30 minutes, customers affected | Incident lead, message to management |
| 60 minutes | Management decides about emergency plans |

**Say:** *"What I know … What I tried … What I need …"*

# Root cause analysis: template for all runbooks

| Field | Text |
|---|---|
| Incident, number, date | |
| Effect: customers, payments, duration | |
| Timeline (UTC): began, noticed, decided, restored | |
| Technical cause | |
| Why was it possible? (five whys) | |
| Why was it not noticed earlier? | |
| What helped? | |
| Actions: technical, detection, process. Each with **one name and one date** | |
| Check of the actions on | |

Part 9 of each runbook gives the questions that are special for this problem.

# Runbook 1. Server unavailable

**1. Symptoms.** Monitoring reports *down*. SSH does not answer. Services on it do not work.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Network or firewall | Other servers in the same rack or network are missing too |
| System hangs, no memory | Ping works, SSH does not answer or hangs |
| Crash, restart loop | Management controller shows power on, console shows an error |
| Power or hardware | Management controller reports a fault, or does not answer either |
| It is not down | Only the monitoring cannot reach it |

**3. Diagnostic commands** (read-only)

```bash
ping -c 3 app-02; nc -vz -w 3 app-02 22          # from two different places
ip neigh show | grep 10.20.1.12                  # same network: does the hardware address answer?
ssh -o ConnectTimeout=5 app-02 'uptime; last -x | head -5'
virsh list --all                                 # virtual machine: state on the host (or the page of vCenter, Proxmox)
# physical: open the management controller (iBMC, iDRAC, iLO): power state, event log, console
```

**4. Investigation**

1. **One or many?** Many: go to runbook 4, or power.
2. Is maintenance planned? Look at the change calendar.
3. Three ways of access: application, SSH, management controller. Which one still works?
4. Open the console **before** a restart, and photograph the screen. It is often the only evidence.
5. Read the hardware event log.

**5. Resolution**

1. **[Technician]** Take the server out of the load balancer if this did not happen automatically. Customers first.
2. **[Technician]** System answers slowly: runbook 2.
3. **[Engineer, approval]** System hangs completely: restart by the management controller. First *graceful*, then *force*. A forced restart can damage data that was not written yet.
4. **[Engineer]** Does not start: read the console. Filesystem: rescue mode. Last change was a kernel: choose the previous one in the boot menu.
5. **[Vendor]** Hardware: ticket with serial number and event log.

**6. Validation.** Server answers by SSH, all services active, `last -x reboot` shows only the known restart, time correct, monitoring green for 15 minutes, back in the load balancer and receiving traffic.

**7. Rollback or recovery.** Leave it out of the load balancer as long as anything is unclear. The other servers carry the load: check that they can.

**8. Escalation.** Database or payment server: DBA and incident lead **before** a forced restart. Hardware fault: vendor at once. 15 minutes without an idea: second engineer.

**9. Questions for the root cause analysis.** Why did it stop? Why did one server matter (redundancy)? Did the alert come before the customer? Was the console access tested?

# Runbook 2. High CPU or memory

**1. Symptoms.** Slow answers, high load, processes disappear (`Out of memory`), swap used.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Real load | Requests per second rose too |
| Endless loop, bad query | One process at 100 %, load without more requests |
| Memory leak | Memory rises steadily since the last start |
| Too little for the job | Always near the limit since a new version |
| Not CPU at all | Load high, CPU idle: waiting for the disk (`wa`) |

**3. Diagnostic commands** (read-only)

```bash
uptime; nproc; vmstat 1 5
ps -eo pid,user,%cpu,%mem,rss,etime,args --sort=-%cpu | head
free -h; ps -eo pid,user,rss,args --sort=-rss | head -5
journalctl -k --since "-2h" | grep -iE 'out of memory|oom|killed process'
systemctl status wallet-api --no-pager | head -12       # Memory, Tasks
```

**4. Investigation**

1. Read `vmstat`: `r` larger than the CPUs = CPU. `si`/`so` not 0 = memory. `wa` high = disk.
2. Which process? Since when does it run (`etime`)? Is it a backup, a scan, a report?
3. Compare with the number of requests. More load or more work per request?
4. Did it begin with a release?

**5. Resolution**

1. **[Technician]** A known, harmless job (report): stop it by its own command, or lower it with `renice +10 -p PID`, if the runbook allows.
2. **[Engineer]** After a release: rollback.
3. **[Engineer]** Leak: save evidence first (memory curve, heap dump if possible), then restart one server after the other.
4. **[DBA]** Query: runbook in Document 18. Do not end database processes with `kill -9`: the whole database restarts and recovers.
5. **[Engineer]** Real load: add servers, or switch off expensive functions.

**6. Validation.** Load below the number of CPUs, memory *available* over 15 %, response time as last week, no new OOM messages for an hour.

**7. Rollback or recovery.** `renice` back, stopped jobs started again **after** the peak. Rolled back version stays until the cause is known.

**8. Escalation.** Payment or database server. OOM killer hit a database: DBA at once.

**9. Questions for the root cause analysis.** Which limit was missing (`MemoryMax`, connection pool, query timeout)? Did the trend announce it days before?

# Runbook 3. Disk space exhausted

**1. Symptoms.** `No space left on device`, database stops writing, logins fail, strange errors in many programs at once.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Logs | `/var/log` or application log large |
| Deleted but still open files | `df` full, `du` finds little |
| **Inodes** used up | `df -h` shows space, `df -i` 100 % |
| Database log (WAL, archive, binary log) grows | Replica or archive does not take it |
| Backups, core dumps, old images | One directory grows |

**3. Diagnostic commands** (read-only)

```bash
df -hT -x tmpfs; df -i -x tmpfs
du -xh --max-depth=2 /var 2>/dev/null | sort -h | tail -15
lsof -nP +L1 2>/dev/null | head                    # deleted, but still open
find /var -xdev -type f -size +500M -mtime -7 -ls 2>/dev/null
journalctl --disk-usage; docker system df 2>/dev/null
```

**4. Investigation**

1. Space or inodes?
2. `du` from top to bottom, always with `-x` (same filesystem).
3. How quickly does it grow? This decides if you have ten minutes or two days.
4. **Database directory? Stop here, call the DBA.** Never delete files in it, especially not `pg_wal`.

**5. Resolution**

1. **[Technician]** Safe helps: `journalctl --vacuum-size=500M`, old compressed logs to another disk, package cache (`apt clean`, `dnf clean all`).
2. **[Technician]** Large open log file: do not delete it. Empty it with `: > FILE` **only** if the content is saved or not needed, or start the log rotation.
3. **[Engineer]** Extend the volume: `lvextend -r` (Document 44). Works online, needs approval.
4. **[DBA]** Log archive: find out why it is not taken (archive target full, replication slot of a dead replica).
5. Then the lasting repair: rotation, retention, alert by trend.

**6. Validation.** `df -h` below 80 %, a test file can be written, services that failed are started and healthy, database accepts writes, backup of tonight has space.

**7. Rollback or recovery.** Files moved to another disk can go back. **Deleted is deleted**: therefore move first, delete later.

**8. Escalation.** Database disk over 90 %, or full in less than one hour.

**9. Questions for the root cause analysis.** Why no alert at "full in 3 days"? Which rotation is missing? Who created the large files?

# Runbook 4. Network connectivity failure

**1. Symptoms.** `Connection timed out`, partner unreachable, only one site or only one server affected.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Firewall rule | Timeout, one port or one source only |
| Route missing | `No route`, or packets go the wrong way |
| Line or port | Interface down, errors rise, many affected |
| Service does not listen | `refused` |
| Address used twice | Works and fails in turns |
| MTU too large | Small answers work, large ones hang |

**3. Diagnostic commands** (read-only)

```bash
ip -br address; ip route get 10.20.5.10
nc -vz -w 3 10.20.5.10 5432
mtr -rwc 10 10.20.5.10
ip -s link show eth0 | sed -n 3,6p                # errors, dropped
ping -M do -s 1372 -c 2 10.20.5.10                # 1372 + 28 = 1400 bytes, must not be divided
sudo tcpdump -ni eth0 host 10.20.5.10 and port 5432 -c 10
```

**4. Investigation**

1. Define: **source, destination, port, since when**.
2. Test the parts: own address → gateway → destination → port.
3. Test from a second server. This halves the possibilities.
4. `tcpdump` at the **destination**: do packets arrive? Yes, but no answer goes out: local firewall or way back. No: it is on the way.
5. Ask for changes: firewall, switch, cable, address.

**5. Resolution**

1. **[Technician]** Give the network team the facts of step 1 and 4.
2. **[Network, change]** Correct rule or route.
3. **[Data centre]** Cable, optical module, another port.
4. **[Engineer]** Use the second way (another line, another server), if it exists.

**6. Validation.** Connection from **all** sources that need it, error counters stay still for 10 minutes, a real transaction works.

**7. Rollback or recovery.** Each network change has its old configuration saved before. On routers use a timed automatic return (for example `commit confirmed`, or a planned reload that you cancel).

**8. Escalation.** Many systems affected: network lead at once. Provider line: ticket with line number and times of the interruption.

**9. Questions for the root cause analysis.** Which change? Why did the second way not help? Was the rule documented?

# Runbook 5. DNS resolution failure

**1. Symptoms.** `Could not resolve host`, `Temporary failure in name resolution`. By address it works.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Resolver not reachable | All names fail on this server |
| Wrong or old record | One name gives a wrong address |
| Zone expired, server not in step | Name servers answer differently |
| Settings overwritten | `/etc/resolv.conf` changed after a restart or VPN |
| DNSSEC, firewall for TCP 53 | Only some names, or large answers fail |

**3. Diagnostic commands** (read-only)

```bash
getent hosts wallet.example.com                   # what programs see (includes /etc/hosts)
cat /etc/resolv.conf; resolvectl status 2>/dev/null | head -15
dig wallet.example.com +short; dig @10.20.0.53 wallet.example.com +short
dig wallet.example.com +noall +answer             # with remaining time (TTL)
dig example.com SOA +short; dig wallet.example.com +trace | tail -5
```

**4. Investigation**

1. One name or all? One server or all?
2. `getent` and `dig` different → look into `/etc/hosts` and `nsswitch.conf`.
3. Ask every name server directly. Different answers or different serial numbers → copy between them is broken.
4. Changed recently? Then the old answer lives until the TTL ends.

**5. Resolution**

1. **[Technician]** Clear the local cache: `resolvectl flush-caches`.
2. **[Engineer]** Correct the resolver setting in the **tool that manages it** (netplan, NetworkManager), not in the file it writes.
3. **[DNS team, change]** Correct the record, raise the serial number.
4. **[Engineer, emergency only]** A line in `/etc/hosts`, with ticket and an **end date**. Forgotten lines cause the next incident.

**6. Validation.** All name servers give the same correct answer, `getent` on the affected servers too, application works without a special entry.

**7. Rollback or recovery.** Old record is in the change ticket. Before planned changes lower the TTL to 300 seconds one day earlier.

**8. Escalation.** All names fail: this is a large incident, because almost everything needs DNS.

**9. Questions for the root cause analysis.** Are there two resolvers in different places? Is DNS monitored from outside?

# Runbook 6. VPN or tunnel failure

**1. Symptoms.** Partner or site not reachable by private addresses. Tunnel *down*, or *up* without traffic.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Key or certificate expired | Log: authentication failed |
| Settings differ | Log: `no proposal chosen` |
| UDP 500/4500 blocked | No answer at all |
| Tunnel up, route missing | Counter for sent bytes rises, received stays 0 |
| MTU | Login works, large data hang |
| Address overlap | Only some addresses fail |

**3. Diagnostic commands** (read-only)

```bash
sudo ipsec statusall 2>/dev/null || sudo swanctl --list-sas     # strongSwan
sudo wg show                                                     # WireGuard: time of the last handshake
ip route get 172.20.8.10
sudo tcpdump -ni any 'udp port 500 or udp port 4500' -c 10
ping -M do -s 1322 -c 2 172.20.8.10
journalctl -u strongswan --since "-1h" --no-pager | tail -30
```

**4. Investigation**

1. Tunnel up or down? Two different problems.
2. **Down:** read the log on *both* sides. The side that **receives** usually writes the better reason.
3. **Up:** counters in both directions. Then routes, then firewall inside the tunnel.
4. When does the certificate end? Did somebody change the public address?

**5. Resolution**

1. **[Technician]** Collect: time, both public addresses, log lines (never the key), and send them to the partner's network contact.
2. **[Network, change]** Correct the settings with the partner **in one call**, both sides at the same time.
3. **[Security]** New key by a safe way, not by e-mail.
4. **[Network]** Second tunnel or second provider.

**6. Validation.** Traffic in both directions, a real request to the partner works, tunnel survives a renewal of the key (watch longer than its lifetime, often 1 to 8 hours).

**7. Rollback or recovery.** Saved configuration of both sides. Leave the old tunnel in place until the new one is proven.

**8. Escalation.** Partner's network team by the contact list. Payments affected: incident lead.

**9. Questions for the root cause analysis.** Who watches the end date of keys? Is there a test through the tunnel every minute?

# Runbook 7. CI/CD pipeline failure

**1. Symptoms.** Pipeline red, or it waits forever. Releases stop.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Real test failure | Same test fails locally |
| Unstable test | Fails and passes without a change |
| Environment | Disk of the runner full, image not available |
| Credentials expired | 401, 403 |
| New version from outside | Failed without own change, versions not fixed |
| Security stop | Scanner found something |

**3. Diagnostic commands** (read-only)

```bash
git log --oneline -5 origin/main
gh run list --limit 5; gh run view RUN_ID --log-failed | head -60       # GitHub
df -h /; docker system df                                              # on the own runner
bash 03_Git_CICD_GitOps/labs/pipelines/pipeline.sh                      # the same steps on your computer (lab)
```

**4. Investigation**

1. Which **step**, and which is the **first** error line? Later errors are often consequences.
2. Did the last good run use the same code? Then something outside changed.
3. Repeat **once**. Passes now: unstable test, make a ticket for it.
4. In a deployment step: in which state is production now? Half old, half new?

**5. Resolution**

1. **[Developer]** Code or test: correct it, or `git revert`, so that others can work.
2. **[Engineer]** Runner: clean, fix versions, renew the credential.
3. **[Security]** Finding: repair or exception with date. **Never** switch the scanner off to become green.
4. **[Engineer]** Deployment stopped halfway: complete rollback first, then search.

**6. Validation.** A new run is completely green, the deployed version is the wanted one (`wallet_build_info`), smoke test passed.

**7. Rollback or recovery.** Production goes back to the last good version: `helm rollback` or `git revert` with GitOps.

**8. Escalation.** Urgent security repair must go out and the pipeline is broken: release lead decides about the documented manual way with two people.

**9. Questions for the root cause analysis.** Why did it pass on the developer's computer? Which version was not fixed? How long was the main branch red?

# Runbook 8. Kubernetes pod failures

**1. Symptoms.** Pods `CrashLoopBackOff`, `ImagePullBackOff`, `Pending`, `OOMKilled`, or running without traffic.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Program error, missing setting | Exit code 1, logs |
| Image | `ErrImagePull` |
| No place | `Pending`, `FailedScheduling` |
| Memory limit | `OOMKilled`, 137 |
| Check wrong or dependency away | `Running`, but 0/1 |
| Labels | Service without endpoints |

**3. Diagnostic commands** (read-only)

```bash
kubectl config current-context                    # the right cluster?
kubectl -n wallet get pods -o wide
kubectl -n wallet describe pod POD | tail -25     # events
kubectl -n wallet logs POD --previous --tail=50
kubectl -n wallet get endpointslices
kubectl -n wallet get events --sort-by=.lastTimestamp | tail -20
kubectl get nodes; kubectl top nodes
```

**4. Investigation**

1. One pod, all pods of a service, or all on one node?
2. Follow the table in Document 05, chapter 12 (failure gallery, tested).
3. Compare the running version with the one before: `helm history`.
4. All on one node: look at the node (disk pressure, network).

**5. Resolution**

1. **[Engineer]** After a release: `helm rollback wallet REVISION`.
2. **[Engineer]** Setting: correct it in **Git**, not by `kubectl edit`.
3. **[Engineer]** Node ill: `kubectl cordon NODE`, then drain by change.
4. **[Engineer]** Memory: measure first, then a higher limit by the normal way.
5. Deleting a pod helps only when a single one is stuck. It is not a repair.

**6. Validation.** All pods ready, restarts do not rise for 15 minutes, endpoints filled, request through the ingress works.

**7. Rollback or recovery.** `helm rollback` (tested in lab K2). A changed database schema is not rolled back by it.

**8. Escalation.** API server does not answer, several nodes `NotReady`, storage problem: platform lead.

**9. Questions for the root cause analysis.** Would a readiness check have stopped the release? Was the limit set by measurement?

# Runbook 9. Docker container failures

**1. Symptoms.** Container `Exited` or `Restarting`, or runs and does not answer.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Program ends | Exit code 1, 2 |
| Memory limit | 137, `OOMKilled=true` |
| Command or architecture wrong | 126, 127, `exec format error` |
| Port used or bound to 127.0.0.1 inside | `port is already allocated`, or refused |
| Volume rights | `Permission denied` |
| Disk of the host full | All containers behave strangely |

**3. Diagnostic commands** (read-only)

```bash
docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Image}}'
docker logs --tail 50 --timestamps NAME
docker inspect -f 'exit {{.State.ExitCode}} oom {{.State.OOMKilled}} restarts {{.RestartCount}}' NAME
docker inspect -f '{{json .Mounts}}' NAME; docker port NAME
docker stats --no-stream; df -h /var/lib/docker
```

**4. Investigation**

1. Exit code first: it says in which world to search.
2. Which image exactly (digest), and when did it change?
3. Does it work with the **same** image on another host? Then the host is the cause.
4. Inside: `docker exec NAME` with `id`, `ls -ln` on the volume.

**5. Resolution**

1. **[Engineer]** Start the last good version again: set the tag in the Compose file, `docker compose up -d NAME`.
2. **[Engineer]** Rights: correct the owner of the volume to the number of the user in the container.
3. **[Engineer]** Clean images: `docker image prune` (only unused ones). **Never** `--volumes` without a list of all volumes.
4. Change the Compose file in Git.

**6. Validation.** `healthy` in `docker ps`, restart count stands still, real request works, data still there.

**7. Rollback or recovery.** Old image is still on the host or in the registry. Volumes were not touched.

**8. Escalation.** Volume lost or damaged: stop everything, call the owner of the data, runbook 12.

**9. Questions for the root cause analysis.** Was the tag movable (`latest`)? Was there a health check and a memory limit?

# Runbook 10. Application downtime

**1. Symptoms.** Customers cannot work. Errors 502, 503, 504, or no answer.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Release or configuration | Began at a change |
| Database | Many or all functions, `ready` fails |
| Partner | Only one function |
| Certificate | Browser warning, apps fail suddenly at a full hour |
| Overload | Slow first, then 503 |
| Everything before the server | Servers green, no requests arrive |

**3. Diagnostic commands** (read-only)

```bash
curl -sS -o /dev/null -m 10 -w '%{http_code} dns %{time_namelookup} tcp %{time_connect} tls %{time_appconnect} total %{time_total}\n' https://wallet.example.com/health/ready
curl -s http://127.0.0.1:8085/health/live; curl -s http://127.0.0.1:8085/health/ready     # on the server
systemctl status nginx wallet-api --no-pager | grep -E 'Active|Main PID'
journalctl -u wallet-api --since "-15min" --no-pager | tail -40
echo | openssl s_client -connect wallet.example.com:443 -servername wallet.example.com 2>/dev/null | openssl x509 -noout -enddate
```

**4. Investigation**

1. Announce the incident, first message within 15 minutes.
2. **Outside or inside?** The first two commands divide the way.
3. 502 = web server reaches no application. 503 = application says "not ready". 504 = application too slow.
4. `live` good and `ready` bad → database or another dependency.
5. What changed in the last two hours? (releases, firewall, certificate, partner)

**5. Resolution**

1. **[Engineer]** Release → rollback, at once.
2. **[Engineer]** Configuration of Nginx: `nginx -t` before every reload.
3. **[DBA]** Database: Document 18.
4. **[Engineer]** Overload: switch off expensive functions, add servers, limit requests.
5. **[Engineer]** Partner: switch off only this function with a clear message.

**6. Validation.** A real payment from outside works, errors below the goal for 15 minutes, **open payments** get a final status, reconciliation of the time of the outage without difference.

**7. Rollback or recovery.** Previous version, saved configuration, standby site (Document 08) by decision of the incident lead.

**8. Escalation.** Always for payment services. Money unclear: Finance.

**9. Questions for the root cause analysis.** Time until detected, until decided, until restored: which one was the longest? That is the one to improve.

# Runbook 11. Monitoring and alerting failure

**1. Symptoms.** Dashboards show *No data*. Or worse: silence during an outage. Or a flood of 300 messages.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Prometheus stopped or disk full | All dashboards empty |
| Exporter or firewall | One target `down` |
| Alertmanager or message service | Alert active, no message |
| Silence forgotten | Alert in state *suppressed* |
| Login of the message service expired | Error in the Alertmanager log |
| Metric renamed by a release | One panel empty, rule never true |

**3. Diagnostic commands** (read-only)

```bash
curl -s http://PROMETHEUS:9090/-/healthy; curl -s http://ALERTMANAGER:9093/-/healthy
curl -s http://PROMETHEUS:9090/api/v1/targets | python3 -c "import json,sys; [print(t['labels']['job'], t['scrapeUrl'], t['lastError']) for t in json.load(sys.stdin)['data']['activeTargets'] if t['health']!='up']"
amtool --alertmanager.url=http://ALERTMANAGER:9093 silence query
amtool --alertmanager.url=http://ALERTMANAGER:9093 alert query
promtool check config prometheus.yml; df -h /var/lib/prometheus
```

**4. Investigation**

1. **You are blind now.** Check the payment service by hand from outside every 10 minutes, and tell the team.
2. Go along the chain: target → Prometheus → rule → Alertmanager → message service → phone.
3. *No data* since when? Compare with releases and firewall changes.
4. Flood: what is the common cause (network, one database)?

**5. Resolution**

1. **[Engineer]** Correct the link that is broken.
2. **[Engineer]** Disk full: shorten the storage time, not delete files of the database by hand.
3. **[Engineer]** Flood: one silence **with end time**, then grouping and inhibition.
4. **[Engineer]** Send a test alert after every repair.

**6. Validation.** `up` is 1 for all targets, a test alert reaches the **phone** of the person on call, the *Watchdog* arrives at the external service.

**7. Rollback or recovery.** Configuration from Git, last good version. `promtool` check before each load.

**8. Escalation.** Longer than 30 minutes blind: incident lead, and watch by hand in shifts.

**9. Questions for the root cause analysis.** Who watches the monitoring? When was the last alert test? Which outage did we **not** see in this time?

# Runbook 12. Backup failure

**1. Symptoms.** Job failed, too small, too old, or the restore test failed.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Target full or not reachable | `No space left`, timeout |
| Login changed | Permission denied |
| Database or disk error | Error while **reading**: maybe damaged data! |
| Job did not start | No log at all |
| Runs too long | Still active in the morning |

**3. Diagnostic commands** (read-only)

```bash
ls -lht /backup/daily | head -5; df -h /backup
systemctl list-timers --all --no-pager | grep -i backup; journalctl -u backup --since yesterday --no-pager | tail -30
sha256sum -c /backup/daily/SHA256SUMS
pg_restore --list /backup/daily/wallet.dump | head -5       # is the file readable?
restic snapshots --latest 3; restic check
```

**4. Investigation**

1. When was the **last good** one? This is your real RPO now. Say this number aloud.
2. Failed at reading → possible damage of the original. DBA at once, do not overwrite older backups.
3. Size against the last seven days.
4. Is somebody planning a risky change today? Stop it.

**5. Resolution**

1. **[Technician]** Repair the target (space by the retention rule, not by deleting any file).
2. **[DBA]** Start the backup again now, if the load allows, otherwise at the next quiet hour.
3. **[Engineer]** Correct login or timer.
4. **Restore test** of the new backup, not only a look at its size.

**6. Validation.** New backup with normal size, checksum good, restored into a temporary database, number of rows plausible, alert for *missing success* works.

**7. Rollback or recovery.** Older backups stay until the new one is proven. Never shorten the retention during this incident.

**8. Escalation.** Second failure in a row, read error of the database, or repository damaged: DBA and incident lead.

**9. Questions for the root cause analysis.** Why was it noticed only now? Is there an alert on the **absence** of success?

# Runbook 13. Security incident

**1. Symptoms.** Unknown login, malware message, changed files, strange traffic, ransom note, leaked password.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Stolen login | Success after many failures, new country |
| Gap in a public service | Strange requests, new files in the web directory |
| Insider | Normal login, unusual amount of data |
| Mistake | Public storage, password in Git |
| False alarm | Scanner of the own team, planned test |

**3. Diagnostic commands** (read-only)

```bash
# read only, output to another machine. Do not install anything on the server.
date -u; who; last -Fi | head -20; lastb -Fi 2>/dev/null | head
ss -tnp state established; ps -eo pid,ppid,user,lstart,args --sort=start_time | tail -25
find /etc /usr/local/bin /var/www -xdev -type f -mtime -2 -ls 2>/dev/null
getent passwd | awk -F: '$3==0 || $3>=1000 {print $1,$3,$7}'; ls -la /etc/cron* /var/spool/cron 2>/dev/null
```

**4. Investigation**

1. **Call security first.** Note time and what you saw. Use the phone, not a chat that the attacker may read.
2. Do **not**: switch off, restart, delete, "clean", or accuse someone.
3. Which data, which accounts, which other systems with the same password?
4. Security decides: watch or separate.

**5. Resolution**

1. **[Security + incident lead]** Separate the server in the network (VLAN, security group), keep it **running** for evidence.
2. **[Security]** Copy of memory and disk, with a record who had it when.
3. **[Engineer]** Block accounts, end sessions, change **all** secrets that were on the machine, also keys of services.
4. **[Engineer]** New installation from a clean source, data from a backup **before** the attack.
5. **[Management, legal]** Reports to authorities, partners and customers. Periods can be short: **[CONFIRM]**.

**6. Validation.** Way in is known and closed, new system hardened (Document 45), no new sign for weeks with closer watching, changed secrets tested.

**7. Rollback or recovery.** There is no rollback to an attacked system. Older clean backup and reconciliation.

**8. Escalation.** **Always and at once.** Customer data or money: management and legal within the hour.

**9. Questions for the root cause analysis.** How did they get in, how long were they inside, which signal did we have and not see? Blameless, but complete.

# Runbook 14. Cloud service outage

**1. Symptoms.** Errors from cloud services, console slow, many services in one region at once.

**2. Possible causes**

| Cause | Sign |
|---|---|
| Provider problem | Status page, several customers report |
| Own quota or limit | `LimitExceeded`, `Throttling` |
| Own change | Began with a Terraform run |
| Access or payment | Role changed, invoice not paid |
| One zone | Only servers in one zone |

**3. Diagnostic commands** (read-only)

```bash
aws sts get-caller-identity
aws health describe-events --region us-east-1 --filter eventStatusCodes=open      # needs a support plan
aws ec2 describe-instance-status --filters Name=instance-status.status,Values=impaired
az resource list --query "length(@)"; gcloud compute regions describe europe-west3 --format='value(status)'
git log --since=yesterday --oneline -- terraform/
```

**4. Investigation**

1. Status page **and** your own measurement. Status pages react late.
2. Exclude your own change and quota within 5 minutes.
3. Which of your services are affected, and which way still works?
4. Zone, region or global service (identity, DNS)? This decides which reserve helps.

**5. Resolution**

1. **[Engineer]** One zone: take it out of the load balancer.
2. **[Engineer]** Reduce: switch off functions that need the service, use queues.
3. **[Incident lead]** Region: decide about failover with the numbers of Document 08 (RPO!). An outage of one hour is sometimes cheaper than a failover.
4. **[Engineer]** **No** large changes and no restarts now: new servers may not start during the outage.
5. Support ticket with highest priority, message to customers without blaming.

**6. Validation.** Provider reports the end **and** your own measurement is normal, queues worked off, open payments clarified, autoscaling normal.

**7. Rollback or recovery.** Failback is a planned change on another day.

**8. Escalation.** After 15 minutes: provider support and account manager. After 30 minutes with effect on customers: decision about failover.

**9. Questions for the root cause analysis.** Which dependency was a surprise? What could work without this service? Contract credit requested?

# Break and repair: 14 drills

`labs/drill.sh` breaks **one** thing on the lab server of Document 50 and shows you only the ticket of the customer. You repair it with these runbooks, and the script grades you. Faults: website, firewall, forbidden, certificate, secret, memory, balancer, lock, connections, dns, deleted, backup, login, monitoring. All 14 were tested (broken, noticed, repaired). How to train with it: Document 51, chapter 6.

Two lessons from building it:

- **Two faults at once are normal.** In the backup drill the timer is off *and* the script cannot be executed. After each repair test the whole way, not only the part that you repaired.
- **`set -o pipefail` and `grep -q` do not like each other.** `grep -q` stops at the first match, the program before it gets a broken pipe, and a correct result is reported as a failure. My firewall check was wrong because of this, not the firewall.

# Practice

Work in pairs. One person reads a situation and answers questions as "the system". The other one leads the incident aloud.

1. *02:40. app-02 does not answer. The other two servers work. The management controller shows "power on".* Which step comes before the restart?
2. *`df -h` shows 45 % and programs report "No space left".* Next command?
3. *The tunnel to the partner is up, sent bytes rise, received bytes stay 0.* What do you ask the partner?
4. *After a release all pods are `Running`, `READY 0/1`.* Are customers affected, when `maxUnavailable` is 0?
5. *A colleague wants to restart the server with the strange login "to be safe".* Your answer?

**Answers.** (1) Open the console and take a picture, check that two servers carry the load. No hurry: customers are served. (2) `df -i`. (3) If our packets arrive, and if the route back to **our** network goes into the tunnel. (4) No, the old pods still work. The release only waits. Roll it back calmly. (5) "Please don't. We would lose the memory and the traces. Security is on the phone."

# Assessment

- [ ] You used runbooks 3, 8 and 10 in the labs, with your own time measured.
- [ ] You adapted three runbooks to real names of your environment (without secrets).
- [ ] A colleague followed one of them without help. You corrected the place where they stopped.
- [ ] One RCA with all fields filled in.

# References

Documents 05, 06, 07, 08, 16, 18, 23, 43, 49. `sre.google/books`, `response.pagerduty.com`.
