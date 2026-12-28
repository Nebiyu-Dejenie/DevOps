// Starter procedures. They only look, except where a step says "with approval". Copy one, adapt it to your system, test it in a lab.
// Format: # title · When: … · step text · $ command with {{HOST}} or {{HOST=example}} · = expected result
const BOOKS = [
`# A disk is filling up
When: alarm above 80%, or "No space left on device"
Which file system, and how fast does it grow?
$ df -hT {{PATH=/var}}
= The value of the alarm. Compare with yesterday
Is it space or the number of files?
$ df -i {{PATH=/var}}
= IUse% below 80
Where is it?
$ du -xh --max-depth=2 {{PATH=/var}} 2>/dev/null | sort -h | tail -15
= One or two directories explain most of it
Deleted, but still open files?
$ lsof -nP +L1
= Empty. If not: the program must close the file, usually with an approved restart
Which files are new and large?
$ find {{PATH=/var}} -xdev -type f -size +100M -mtime -2 -exec ls -lh {} +
= Known files
Decide who owns the data. With approval: rotate, move or extend. Never delete database or transaction files
Prove it: value now, date when it will be full again
$ df -h {{PATH=/var}}
= Below 80%, and the reason is removed`,
`# A service does not run
When: health check red, or users report an error
Is it really down? Who sees it, since when?
$ systemctl status {{SERVICE=nginx}} --no-pager -l
= active (running). Note the time of the last start
The first error, not the last
$ journalctl -u {{SERVICE=nginx}} --since '{{FROM=1 hour ago}}' --no-pager -o short-iso
= The first red line explains the rest
Does something else use the port?
$ ss -lntp
= The port belongs to this service, or is free
Disk, memory, killed by the kernel?
$ df -h
$ free -m
$ journalctl -k --since '{{FROM=1 hour ago}}' --no-pager
= No "Out of memory", no disk error
What changed? Package, configuration, certificate, password, network
Save status and log in the task. Then, with approval: correct the cause, start the service
Prove it like a user, not only with "active"
$ curl -sS -o /dev/null --max-time 10 -w '%{http_code} %{time_total}\\n' {{URL=http://127.0.0.1/}}
= 200, and the usual time`,
`# A website or API is slow or gives errors
When: users wait, 5xx, timeout
Where is the time lost?
$ curl -sS -o /dev/null --max-time 20 -w 'name %{time_namelookup} connect %{time_connect} tls %{time_appconnect} first %{time_starttransfer} all %{time_total} status %{http_code}\\n' {{URL=http://127.0.0.1/}}
= name slow: DNS. connect slow: network. first slow: application or database
All users or one? All servers or one? Ask the load balancer and compare
Is the server itself busy?
$ uptime
$ vmstat 1 5
= Load below the number of CPUs, column wa near 0, si and so 0
How many connections, in which state?
$ ss -s
= Similar to a normal day
Does the application wait for something behind it? Database, partner, queue. Look into its log at the time of the problem
What changed in the last hours?
Restore first, with approval: way back of the last change, one server out of the load balancer, more capacity
Prove it with the same command and with a real user action`,
`# Renew a certificate before it ends
When: less than 30 days left
What is delivered now, and until when?
$ echo | openssl s_client -connect {{HOST=example.com}}:{{PORT=443}} -servername {{HOST=example.com}} 2>/dev/null | openssl x509 -noout -subject -issuer -enddate -ext subjectAltName
= The name of the service is in the list of names
Where is it used? Load balancer, servers, applications, partners who trust it. Write the list
Order the new one. The private key stays on the server and is never sent by mail or chat
Do key and certificate belong together? Both lines must be equal
$ openssl x509 -in {{NEW=/etc/ssl/new.crt}} -noout -pubkey | sha256sum
$ openssl pkey -in {{KEY=/etc/ssl/new.key}} -pubout | sha256sum
= Two equal lines
Does the chain fit?
$ openssl verify -untrusted {{CHAIN=/etc/ssl/chain.crt}} {{NEW=/etc/ssl/new.crt}}
= OK
With approval, in the window: save the old files, install, check the configuration, reload
Prove it from outside, for each place of the list
$ echo | openssl s_client -connect {{HOST=example.com}}:{{PORT=443}} -servername {{HOST=example.com}} -verify_return_error 2>/dev/null | openssl x509 -noout -enddate
= The new date
Write the new end date on the page Dates`,
`# PostgreSQL: sessions wait
When: the application hangs, many connections, timeouts
How many sessions, in which state?
$ psql -X -h {{HOST=db-01}} -d {{DB=wallet}} -c "select state, wait_event_type, count(*) from pg_stat_activity where backend_type = 'client backend' group by 1, 2 order by 3 desc"
= Mostly idle, few active, none for long in "idle in transaction"
Who blocks whom?
$ psql -X -h {{HOST=db-01}} -d {{DB=wallet}} -c "select pid, pg_blocking_pids(pid) as blocked_by, now() - xact_start as since, left(query, 80) as query from pg_stat_activity where cardinality(pg_blocking_pids(pid)) > 0"
= No row
What does the first blocker do, and to whom does it belong?
$ psql -X -h {{HOST=db-01}} -d {{DB=wallet}} -c "select pid, usename, application_name, client_addr, state, xact_start, left(query, 200) as query from pg_stat_activity where pid = {{PID=1}}"
= One known program or person
Save the three results in the task
Ask the owner of that session to finish it. To end it from outside: only the database administrator, with approval. The work of this session is lost
Prove it: the second command gives no row, and a user action works`,
`# Is the PostgreSQL backup really usable?
When: every 3 months, and after each change of the backup
Newest backup, its age and size
$ ls -lht {{DIR=/backup}}
= Not older than promised, size similar to the last ones
Is the file readable?
$ pg_restore -l {{FILE=/backup/wallet.dump}}
= A list of tables, no error
Restore into an EMPTY test server, never into production. Note the start time
$ createdb -h {{TESTHOST=lab-db}} {{TESTDB=restore_test}}
$ pg_restore -h {{TESTHOST=lab-db}} -d {{TESTDB=restore_test}} --no-owner --exit-on-error {{FILE=/backup/wallet.dump}}
= No error. Note the end time
Compare with the source: number of rows and newest entry of the most important table
$ psql -X -h {{TESTHOST=lab-db}} -d {{TESTDB=restore_test}} -c "select count(*) from {{TABLE=transactions}}"
= The number fits the time of the backup
Write the minutes. Is it faster than the promised recovery time (RTO)?
Private data was copied into the test server: remove the test database as your company requires`,
`# A Kubernetes pod does not run
When: Pending, CrashLoopBackOff, ImagePullBackOff, not ready
Which pods, since when?
$ kubectl -n {{NS=default}} get pods -o wide
= Running, all containers ready, few restarts
The events at the end give the reason
$ kubectl -n {{NS=default}} describe pod {{POD=web-0}}
= No "Failed", "Unhealthy", "FailedScheduling"
What did the program say before it stopped?
$ kubectl -n {{NS=default}} logs {{POD=web-0}} --all-containers --previous --tail=50
= If there was no restart: the same command without --previous
All events in the order of time
$ kubectl -n {{NS=default}} get events --sort-by=.lastTimestamp
= Nothing new and red
What changed? Compare the last versions
$ kubectl -n {{NS=default}} rollout history deployment/{{APP=web}}
= A known version
With approval: correct the cause, or way back to the last good version
Prove it: ready, no new restart after 10 minutes, a user action works`,
`# First look at a Linux server that I do not know
When: new server, takeover, start of an incident
Am I where I think?
$ hostname -f
$ cat /etc/os-release
$ uname -m
= The expected name, system and processor type
Who works here now, and when was the last restart?
$ who
$ uptime
= Known people. Nobody makes a change now
The complete check in one step: page Tools, Server check. Paste the result on the desk
Which services listen to the network?
$ ss -lntup
= Each port has a known reason
What runs by itself?
$ systemctl list-timers --no-pager
$ ls -la /etc/cron.d
= Known jobs
Backup, monitoring, owner, contact, maintenance window: who knows it? Write the answers down`,
`# The connection to a partner is down
When: timeouts or refused connections to one other company
Name
$ getent hosts {{PARTNER=example.com}}
= The address of the contract
Is the port reachable from the correct server?
$ timeout 5 bash -c 'exec 3<>/dev/tcp/$0/$1' {{PARTNER=example.com}} {{PORT=443}} && echo open || echo "closed or filtered"
= open. "refused" at once: nothing listens there. Silence: a firewall or no route
Which way do the packets take, with which own address?
$ ip route get {{IP=192.0.2.10}}
= The interface and source address of the contract (often a VPN)
When did it work last? Write the exact time from the log
Encrypted connection: certificate and trust
$ echo | openssl s_client -connect {{PARTNER=example.com}}:{{PORT=443}} -servername {{PARTNER=example.com}} 2>&1 | grep -E 'Verify return code|error|subject='
= Verify return code: 0 (ok)
Message to the partner: time, source address, target, port, error, what we already excluded. No secrets
Agree on the next contact time and write it in the task
Prove it: one real test transaction, and both sides compare the open ones`,
`# Compare my transactions with the list of a partner
When: every day, and after each interruption
Same period, same time zone, same currency, only finished transactions?
Export both lists with reference and amount. Work only in the approved place: it is private data
Page Tools, Two lists: paste both. Nothing leaves the page
= Both sums equal, no missing reference, no double reference
Missing on one side: still open, or on the other side of midnight? Look into the next file first
Different amount or double: never correct it yourself. Give reference, both amounts and both times to the responsible person
Is one cause visible for many lines? Then open an incident
Write number and sum of the open differences, owner and date
= The difference is explained line by line`,
];
if (typeof module !== "undefined") module.exports = BOOKS;
