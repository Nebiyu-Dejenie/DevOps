#!/usr/bin/env bash
# PostgreSQL connection and health. Only SELECT, with a time limit of 5 seconds.
# Usage: PGHOST=... PGUSER=... PGDATABASE=... bash db_check.sh      (password from ~/.pgpass, never in the command)   Exit: 0 OK, 1 warning, 2 critical
set -uo pipefail
export PGCONNECT_TIMEOUT=5 PGOPTIONS='-c statement_timeout=5000 -c default_transaction_read_only=on'; W=0
T0=$(date +%s%N); OUT=$(psql -XAtF'|' -c "
select 'connections', round(100.0*count(*)/current_setting('max_connections')::int), count(*)||' of '||current_setting('max_connections') from pg_stat_activity
union all select 'longest transaction', coalesce(round(extract(epoch from max(now()-xact_start))/60),0), coalesce(max(now()-xact_start)::interval(0)::text,'none') from pg_stat_activity where pid<>pg_backend_pid() and backend_type='client backend'
union all select 'blocked sessions', count(*), 'waiting for a lock' from pg_stat_activity where wait_event_type='Lock'
union all select 'transaction ids', round(100.0*max(age(datfrozenxid))/2000000000), 'share of the limit' from pg_database
union all select 'replica lag', coalesce(max(extract(epoch from replay_lag)),0)::int, count(*)||' replicas' from pg_stat_replication
union all select 'archive failures', case when last_failed_time>coalesce(last_archived_time,'-infinity') then 1 else 0 end, 'failed: '||failed_count from pg_stat_archiver" 2>&1) || { echo "CRITICAL no connection: $(tail -1 <<<"$OUT")"; exit 2; }
echo "OK       connection and check in $((($(date +%s%N) - T0) / 1000000)) ms"
while IFS='|' read -r name v text; do
  case $name in connections) w=75 c=90;; 'longest transaction') w=10 c=60;; 'blocked sessions') w=1 c=10;; 'transaction ids') w=20 c=50;; 'replica lag') w=30 c=300;; *) w=1 c=1;; esac
  s=OK; [ "$v" -ge "$w" ] && { s=WARNING; [ $W -lt 1 ] && W=1; }; [ "$v" -ge "$c" ] && { s=CRITICAL; W=2; }; printf '%-9s%s: %s (%s)\n' "$s" "$name" "$v" "$text"
done <<<"$OUT"; exit $W
