#!/usr/bin/env bash
# Document 22, lab O7: streaming replication, lag, failover. Everything lives in ONE new directory and on ports 5441/5442.
# Run as a normal user (not root) with the PostgreSQL 16 binaries. It does not touch any existing cluster.
set -euo pipefail
BIN=${BIN:-/usr/lib/postgresql/16/bin}; W=$(mktemp -d /var/tmp/repl.XXXX); P=5441; S=5442
cleanup() { for d in primary standby; do "$BIN/pg_ctl" -D "$W/$d" -m immediate stop >/dev/null 2>&1 || true; done; rm -rf "$W"; }
trap cleanup EXIT
q() { psql -X -At -h "$W" -p "$1" -d postgres -c "$2"; }
echo "1. create the primary"
"$BIN/initdb" -D "$W/primary" -A trust --no-sync >/dev/null      # trust: only for this private lab socket
printf "port=%s\nunix_socket_directories='%s'\nlisten_addresses=''\nwal_level=replica\n" $P "$W" >> "$W/primary/postgresql.conf"
"$BIN/pg_ctl" -D "$W/primary" -l "$W/p.log" -w start >/dev/null
q $P "CREATE ROLE repl REPLICATION LOGIN" ; q $P "SELECT pg_create_physical_replication_slot('standby1')" >/dev/null
q $P "CREATE TABLE pay AS SELECT g AS id FROM generate_series(1,1000) g"
echo "2. copy it and start the standby"
"$BIN/pg_basebackup" -h "$W" -p $P -U repl -D "$W/standby" -R -S standby1 --no-sync -c fast
sed -i "s/^port=.*/port=$S/" "$W/standby/postgresql.conf"
"$BIN/pg_ctl" -D "$W/standby" -l "$W/s.log" -w start >/dev/null; sleep 1
echo "primary sees: $(q $P "SELECT state, sync_state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS lag_bytes FROM pg_stat_replication")"
echo "standby is in recovery: $(q $S 'SELECT pg_is_in_recovery()'), rows: $(q $S 'SELECT count(*) FROM pay')"
echo "3. a standby refuses writes"; q $S "INSERT INTO pay VALUES (0)" 2>&1 | head -1 || true
echo "4. a mistake is replicated too"; q $P "DELETE FROM pay WHERE id > 900" ; sleep 0.5; echo "standby rows: $(q $S 'SELECT count(*) FROM pay')"
echo "5. pause the replay, write, look at the lag"; q $S "SELECT pg_wal_replay_pause()" >/dev/null; sleep 0.3; q $P "INSERT INTO pay SELECT generate_series(2001,30000)" ; sleep 0.5
echo "lag in bytes: $(q $P "SELECT pg_wal_lsn_diff(sent_lsn, replay_lsn) FROM pg_stat_replication")"; q $S "SELECT pg_wal_replay_resume()" >/dev/null; sleep 0.7; echo "after resume: $(q $S 'SELECT count(*) FROM pay') rows"
echo "6. the primary dies, the standby is promoted"; "$BIN/pg_ctl" -D "$W/primary" -m immediate stop >/dev/null
t=$(date +%s%N); q $S "SELECT pg_promote()" >/dev/null; q $S "INSERT INTO pay VALUES (99999)"; echo "writable after $(( ($(date +%s%N)-t)/1000000 )) ms, rows: $(q $S 'SELECT count(*) FROM pay')"
echo "7. never start the old primary again as it is: it is a second truth (split brain). Rebuild it with pg_basebackup or pg_rewind."
