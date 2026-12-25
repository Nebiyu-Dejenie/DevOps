#!/usr/bin/env bash
# Disaster drill with two PostgreSQL servers: failover with measured RTO and RPO, protection against two primaries, failback. About 40 seconds.
# Uses only temporary servers in a temporary directory (ports 55431, 55432). Run as root (changes to user postgres) or as a normal user.
set -euo pipefail
B=${PGBIN:-$(ls -d /usr/lib/postgresql/*/bin | tail -1)}
[ "$(id -u)" -ne 0 ] || { cp "$0" /tmp/dr_drill.$$; chmod 755 /tmp/dr_drill.$$; trap 'rm -f /tmp/dr_drill.$$' EXIT; cd /; runuser -u postgres -- env PGBIN="$B" bash /tmp/dr_drill.$$; exit; }
D=$(mktemp -d /tmp/drlab.XXXX); export PGHOST=$D PGUSER=postgres PGDATABASE=postgres PATH=$B:$PATH
trap 'for i in a b; do pg_ctl -D "$D/$i" -m immediate stop >/dev/null 2>&1 || true; done; kill "${W:-0}" 2>/dev/null || true; rm -rf "$D"' EXIT
A=55431 S=55432; q() { psql -qXAt -p "$1" -c "$2"; }; now() { date +%s%3N; }; step() { printf '\n=== %s\n' "$*"; }
step "1. Site A is primary, site B copies it"
initdb -D "$D/a" -U postgres -A trust --data-checksums >/dev/null
printf "listen_addresses=''\nunix_socket_directories='%s'\nwal_log_hints=on\nwal_keep_size=256MB\nhot_standby=on\n" "$D" >> "$D/a/postgresql.conf"
pg_ctl -D "$D/a" -o "-p $A" -l "$D/a.log" -w start >/dev/null
q $A "create table payments(id bigserial primary key, amount numeric not null, at timestamptz default clock_timestamp())"
pg_basebackup -p $A -D "$D/b" -R -X stream -C -S site_b; pg_ctl -D "$D/b" -o "-p $S" -l "$D/b.log" -w start >/dev/null; sleep 1
q $A "select 'replication: ' || state || ', mode ' || sync_state from pg_stat_replication"
step "2. Customers pay. Every confirmed payment is written down outside the database"
echo $A > "$D/target"; : > "$D/confirmed"; : > "$D/errors"
( while :; do id=$(psql -qXAt -p "$(cat "$D/target")" -c "insert into payments(amount) values (10) returning id" 2>/dev/null) && echo "$(date +%s%3N) $id" >> "$D/confirmed" || { date +%s%3N >> "$D/errors"; sleep 0.1; }; done ) & W=$!
sleep 4; echo "confirmed so far: $(wc -l < "$D/confirmed")"
step "3. DISASTER: the line between the sites breaks, and 2 seconds later site A dies"
pkill -STOP -f "postgres: walreceiver" -P "$(head -1 "$D/b/postmaster.pid")" 2>/dev/null || true; sleep 2; T0=$(now); pg_ctl -D "$D/a" -m immediate stop >/dev/null; echo "site A is dead"
step "4. Decision and failover"
sleep 3; echo "detected and decided after 3 s (in reality: minutes. People need the most time)"
pkill -9 -f "postgres: walreceiver" -P "$(head -1 "$D/b/postmaster.pid")" 2>/dev/null || true; for _ in $(seq 30); do pg_isready -q -p $S && break; sleep 0.2; done
pg_ctl -D "$D/b" -w promote >/dev/null; echo $S > "$D/target"; n=$(wc -l < "$D/confirmed"); until [ "$(wc -l < "$D/confirmed")" -gt "$n" ]; do sleep 0.05; done; T1=$(sed -n "$((n + 1))p" "$D/confirmed" | cut -d' ' -f1)
echo "RTO measured: $(( (T1 - T0) / 100 ))00 ms from the failure to the first confirmed payment"; sleep 2
step "5. What is lost? Compare the confirmed payments with site B"
kill $W; wait $W 2>/dev/null || true; head -"$n" "$D/confirmed" | awk '{print $2}' | sort > "$D/before"; T=$(head -"$n" "$D/confirmed" | tail -1 | cut -d' ' -f1)
q $S "select id from payments where at < to_timestamp($T/1000.0) + interval '100 ms'" | sort > "$D/atb"; lost=$(comm -23 "$D/before" "$D/atb" | wc -l); first=$(comm -23 "$D/before" "$D/atb" | sort -n | head -1)
echo "confirmed before the failure: $n, missing at site B: $lost"; [ "$lost" = 0 ] || echo "RPO measured: $(( T - $(awk -v i="$first" '$2==i{print $1; exit}' "$D/confirmed") )) ms of confirmed payments. These need reconciliation"
step "6. Site A comes back. It must NOT become a second primary"
echo "timeline A: $(pg_controldata "$D/a" | awk -F: '/Latest checkpoint.s TimeLineID/{print $2+0}'), timeline B: $(q $S 'select timeline_id from pg_control_checkpoint()') -> the histories separated"
pg_ctl -D "$D/a" -o "-p $A" -l "$D/a.log" -w start >/dev/null; q $A "copy (select id, amount, at from payments) to stdout" > "$D/saved_a.csv"; pg_ctl -D "$D/a" -m fast -w stop >/dev/null; echo "first the data of A was saved: $(wc -l < "$D/saved_a.csv") rows (needed to clarify the lost payments)"
q $S "checkpoint"; q $S "select pg_create_physical_replication_slot('site_a')" >/dev/null; pg_rewind -D "$D/a" --source-server="host=$D port=$S user=postgres dbname=postgres" 2>&1 | tail -1
printf "primary_conninfo='host=%s port=%s user=postgres'\nprimary_slot_name='site_a'\n" "$D" "$S" > "$D/a/postgresql.auto.conf"; touch "$D/a/standby.signal"; pg_ctl -D "$D/a" -o "-p $A" -l "$D/a.log" -w start >/dev/null; sleep 2
q $S "select 'A follows B: ' || state from pg_stat_replication"
step "7. Failback: planned, therefore without loss"
q $S "insert into payments(amount) select 1 from generate_series(1,1000)"; T0=$(now); pg_ctl -D "$D/b" -m fast -w stop >/dev/null
echo "B stopped cleanly. A has replayed everything: $(q $A 'select count(*) from payments') rows"; pg_ctl -D "$D/a" -w promote >/dev/null; q $A "insert into payments(amount) values (5)"; echo "A is primary again after $(( $(now) - T0 )) ms, rows: $(q $A 'select count(*) from payments')"
