#!/usr/bin/env bash
# Document 22, lab O6: what two transactions see at the same time. Uses its own table lab.iso, drops it at the end.
set -euo pipefail
DB=${1:-mm_training}; q() { psql -X -q -At -d "$DB" "$@"; }
[ "$DB" = mm_training ] || { echo "training database only"; exit 1; }
for level in 'READ COMMITTED' 'REPEATABLE READ' 'SERIALIZABLE'; do
  q -c 'CREATE SCHEMA IF NOT EXISTS lab; DROP TABLE IF EXISTS lab.iso; CREATE TABLE lab.iso(id int PRIMARY KEY, bal int); INSERT INTO lab.iso VALUES (1,100),(2,100)'
  echo "== $level"
  # Rule of the business: wallets 1 and 2 together must never go below 0. Each session checks the rule and then takes 150 from ITS wallet.
  for id in 1 2; do
    q <<SQL >"/tmp/iso.$$.$id" 2>&1 &
BEGIN ISOLATION LEVEL $level;
SELECT 'session $id sees total ' || sum(bal) FROM lab.iso;
SELECT pg_sleep(1);
UPDATE lab.iso SET bal = bal - 150 WHERE id = $id AND (SELECT sum(bal) FROM lab.iso) >= 150;
SELECT pg_sleep(0.5);
COMMIT;
SQL
  done; wait; grep -h . /tmp/iso.$$.? | sort; rm -f /tmp/iso.$$.?
  echo "final total: $(q -c 'SELECT sum(bal) FROM lab.iso')"
done
q -c 'DROP TABLE lab.iso'
