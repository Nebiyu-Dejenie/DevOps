#!/usr/bin/env bash
# Central log server with rsyslog: messages arrive, the server is away, the client keeps them on disk, nothing is lost. About 20 seconds.
# Works in a temporary directory with own configuration, does not touch the rsyslog service. Production adds TLS (package rsyslog-gnutls, port 6514).
set -euo pipefail
D=$(mktemp -d /tmp/loglab.XXXX); trap 'kill $(cat "$D"/*.pid 2>/dev/null) 2>/dev/null || true; sleep 1; rm -rf "$D"' EXIT; mkdir "$D"/{central,q,cq,sq}
cat > "$D/server.conf" <<C
global(workDirectory="$D/sq")
module(load="imtcp")
template(name="perhost" type="string" string="$D/central/%HOSTNAME%/%\$YEAR%-%\$MONTH%-%\$DAY%.log")
input(type="imtcp" port="10514" address="127.0.0.1" ruleset="remote")
ruleset(name="remote") { action(type="omfile" dynaFile="perhost" template="RSYSLOG_FileFormat") }
C
cat > "$D/client.conf" <<C
global(workDirectory="$D/cq" localHostname="app1")
module(load="imuxsock" SysSock.Use="off")
input(type="imuxsock" Socket="$D/log")
action(type="omfwd" target="127.0.0.1" port="10514" protocol="tcp" template="RSYSLOG_ForwardFormat"
       queue.type="LinkedList" queue.filename="central" queue.maxDiskSpace="1g" queue.saveOnShutdown="on"
       action.resumeRetryCount="-1" action.resumeInterval="2" keepalive="on")
C
start() { rsyslogd -f "$D/$1.conf" -i "$D/$1.pid" -C; sleep 1; }; count() { cat "$D"/central/*/*.log 2>/dev/null | grep -c "$1" || true; }
send() { for i in $(seq "$2"); do echo "$1 payment $i booked"; done | logger -u "$D/log" -t wallet; }
for c in server client; do rsyslogd -N1 -f "$D/$c.conf" 2>&1 | grep -i error || echo "configuration $c: ok"; done
start server; start client
send first 100; sleep 2; echo "1. server is up:               sent 100, received $(count first)"
kill "$(cat "$D/server.pid")"; sleep 1; send second 200; sleep 1; echo "2. server is down:             sent 200, received $(count second)"
start server; for _ in $(seq 12); do [ "$(count second)" -ge 200 ] && break; sleep 1; done; echo "3. server is back:             received $(count second) of 200"
echo "4. one directory per computer: $(ls "$D/central")"; tail -1 "$D"/central/app1/*.log
