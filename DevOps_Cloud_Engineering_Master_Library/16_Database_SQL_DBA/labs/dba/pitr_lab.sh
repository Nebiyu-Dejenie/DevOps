#!/usr/bin/env bash
# Point-in-time recovery (PITR) lab. Creates two throw-away PostgreSQL clusters
# in a temporary folder on private ports. It never touches an existing cluster.
# Run as a normal user (not root) with the PostgreSQL server packages installed.
set -euo pipefail
[[ $EUID -ne 0 ]] || { echo "Run as a normal user: PostgreSQL refuses to run as root." >&2; exit 1; }
BIN=${PGBIN:-$(pg_config --bindir 2>/dev/null || true)}
[[ -x $BIN/initdb ]] || BIN=$(find /usr/lib/postgresql /usr/pgsql-* -maxdepth 2 -name bin 2>/dev/null | sort -V | tail -1)
LAB=$(mktemp -d /var/tmp/pitr.XXXXXX); P=55432; R=55433
export PGHOST=$LAB PGDATABASE=postgres
cleanup() {
  "$BIN/pg_ctl" -D "$LAB/primary" -m immediate stop >/dev/null 2>&1 || true
  "$BIN/pg_ctl" -D "$LAB/restored" -m immediate stop >/dev/null 2>&1 || true
  rm -rf "$LAB"
}
trap cleanup EXIT
sql() { local port=$1; shift; psql -X -qAt -p "$port" -v ON_ERROR_STOP=1 "$@"; }

echo "1. Create a primary with WAL archiving switched on"
mkdir "$LAB/archive"
"$BIN/initdb" -D "$LAB/primary" -A trust >/dev/null
cat >> "$LAB/primary/postgresql.conf" <<C
port = $P
listen_addresses = ''
unix_socket_directories = '$LAB'
archive_mode = on
archive_command = 'test ! -f $LAB/archive/%f && cp %p $LAB/archive/%f'
C
"$BIN/pg_ctl" -D "$LAB/primary" -l "$LAB/primary.log" -w start >/dev/null
sql $P -c "CREATE TABLE payments(id int PRIMARY KEY, amount numeric(18,2)); INSERT INTO payments SELECT g, 100 FROM generate_series(1,1000) g"

echo "2. Take a base backup and verify it"
"$BIN/pg_basebackup" -p $P -D "$LAB/restored" -X none -c fast 2>/dev/null
"$BIN/pg_verifybackup" -n "$LAB/restored"

echo "3. More business happens after the backup"
sql $P -c "INSERT INTO payments SELECT g, 100 FROM generate_series(1001,1500) g"
sleep 1; GOOD=$(sql $P -c "SELECT now()"); sleep 1
echo "   last good moment: $GOOD   rows: $(sql $P -c 'SELECT count(*) FROM payments')"

echo "4. The accident: DELETE without WHERE"
sql $P -c "DELETE FROM payments"
echo "   rows now: $(sql $P -c 'SELECT count(*) FROM payments')"
sql $P -c "SELECT pg_switch_wal()" >/dev/null
for _ in $(seq 20); do [[ $(sql $P -c "SELECT last_archived_wal IS NOT NULL AND failed_count=0 FROM pg_stat_archiver") == t ]] && break; sleep .5; done; sleep 1

echo "5. Restore the backup and replay WAL up to the good moment"
cat >> "$LAB/restored/postgresql.conf" <<C
port = $R
archive_mode = off
restore_command = 'cp $LAB/archive/%f %p'
recovery_target_time = '$GOOD'
recovery_target_action = 'promote'
C
touch "$LAB/restored/recovery.signal"
"$BIN/pg_ctl" -D "$LAB/restored" -l "$LAB/restored.log" -w start >/dev/null
for _ in $(seq 40); do [[ $(sql $R -c "SELECT pg_is_in_recovery()") == f ]] && break; sleep .5; done
N=$(sql $R -c "SELECT count(*) FROM payments")
grep -o 'recovery stopping before commit.*' "$LAB/restored.log" | head -1
echo "6. Rows in the restored cluster: $N (expected 1500)"
if [[ $N == 1500 ]]; then
  echo "PASS: recovered to just before the accident"
else
  echo "FAIL"; tail "$LAB/restored.log"; exit 1
fi
