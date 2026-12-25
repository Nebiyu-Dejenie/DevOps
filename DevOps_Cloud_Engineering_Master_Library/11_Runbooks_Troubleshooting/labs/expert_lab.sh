#!/usr/bin/env bash
# Three experiments that experts know from experience. Changes nothing outside its own container and its own test table.
#   bash expert_lab.sh queue            why 95 % load is not "5 % free"            (Python only)
#   bash expert_lab.sh throttle         slow although the CPU is not full          (Docker, root)
#   bash expert_lab.sh lockqueue        one harmless ALTER TABLE stops all reads   (PostgreSQL LAB database: PGDATABASE, PGUSER)
set -euo pipefail
queue() { python3 - <<'P'
import random
random.seed(7); print("load   average time in the system, one request needs 10 ms of work")
for load in (.5, .7, .8, .9, .95):
    t = free = total = 0.0; n = 400000
    for _ in range(n):
        t += random.expovariate(load / 10); free = max(free, t) + random.expovariate(1 / 10); total += free - t
    print(f"{load:4.0%}   {total / n:6.0f} ms   (theory: {10 / (1 - load):.0f} ms)")
P
}
throttle() { local img=${IMG:-python:3.12-slim}; for t in 1 8; do echo "limit 1 CPU, $t busy threads:"; docker run --rm --cpus 1 "$img" sh -c "for i in \$(seq $t); do timeout 5 sh -c 'while :; do :; done' & done; wait; grep -E 'nr_periods|nr_throttled' /sys/fs/cgroup/cpu.stat 2>/dev/null || grep -E 'nr_periods|nr_throttled' /sys/fs/cgroup/cpu/cpu.stat" | sed 's/^/   /'; done; }
lockqueue() { local q=(psql -qXAt -v ON_ERROR_STOP=1); "${q[@]}" -c "drop table if exists lab_lockq; create table lab_lockq(id int); insert into lab_lockq values (1)" 2>/dev/null
  "${q[@]}" -c "begin; select * from lab_lockq; select pg_sleep(8); commit" >/dev/null & sleep 1                     # 1. a slow report only READS
  "${q[@]}" -c "alter table lab_lockq add column note text" & sleep 1                                                # 2. a tiny change waits for the report
  local a; a=$(date +%s%N); "${q[@]}" -c "select count(*) from lab_lockq" >/dev/null; echo "a simple SELECT behind the waiting ALTER: $((($(date +%s%N) - a) / 1000000)) ms"; wait   # 3. every new reader waits for the change
  "${q[@]}" -c "begin; select * from lab_lockq; select pg_sleep(6); commit" >/dev/null & sleep 1
  "${q[@]}" -c "set lock_timeout='500ms'" -c "alter table lab_lockq add column note2 text" 2>&1 | sed 's/^/with lock_timeout: /' || true
  a=$(date +%s%N); "${q[@]}" -c "select count(*) from lab_lockq" >/dev/null; echo "the same SELECT: $((($(date +%s%N) - a) / 1000000)) ms"; wait; "${q[@]}" -c "drop table lab_lockq"; }
case ${1:-} in queue|throttle|lockqueue) "$1" ;; *) sed -n 2,6p "$0"; exit 2 ;; esac
