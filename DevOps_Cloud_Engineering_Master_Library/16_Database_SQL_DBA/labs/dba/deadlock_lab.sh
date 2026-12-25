#!/usr/bin/env bash
# Two transfers lock the same two wallets in opposite order => deadlock.
# Everything is rolled back or cancelled out; balances are the same afterwards.
set -euo pipefail
DB=${1:-mm_training}
[[ $DB == *training* ]] || { echo "Refusing: not a training database." >&2; exit 1; }
run() { psql -X -q -d "$DB" 2>&1 | sed "s/^/[$1] /"; }

echo "--- Bad: A locks 100 then 101, B locks 101 then 100"
run A <<'S' &
BEGIN;
UPDATE mm.wallets SET balance = balance + 0 WHERE wallet_id = 100;
SELECT pg_sleep(1);
UPDATE mm.wallets SET balance = balance + 0 WHERE wallet_id = 101;
ROLLBACK;
S
run B <<'S' &
BEGIN;
UPDATE mm.wallets SET balance = balance + 0 WHERE wallet_id = 101;
SELECT pg_sleep(1);
UPDATE mm.wallets SET balance = balance + 0 WHERE wallet_id = 100;
ROLLBACK;
S
wait
echo "--- Good: both lock the lower wallet_id first, so one simply waits"
for s in A B; do run $s <<'S' &
BEGIN;
SELECT wallet_id FROM mm.wallets WHERE wallet_id IN (100, 101) ORDER BY wallet_id FOR UPDATE;
ROLLBACK;
S
done
wait
