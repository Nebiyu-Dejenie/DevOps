#!/usr/bin/env bash
# Compare direct connections and the pool. Needs pgbench. PGPASSWORD must be set.
for port in 5432 6432; do
  echo "== port $port: 40 clients, a new connection for every transaction, 6 s"
  echo 'SELECT balance FROM wallets WHERE wallet_id = 100;' | pgbench -h 127.0.0.1 -p $port -U wallet -n -C -c 40 -j 4 -T 6 -f - wallet_training 2>&1 | grep -E '^(latency average|tps|number of transactions actually)|FATAL' | sort -u | head -5
done
