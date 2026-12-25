#!/usr/bin/env bash
# Load the core tables of the training database into MySQL 8.0.19 or newer.
# Usage: ./load_mysql.sh [mysql client options, for example --socket=/path -u user -p]
set -euo pipefail
cd "$(dirname "$0")"
CSV=../training_db/csv
[[ -f $CSV/transactions.csv ]] || python3 ../training_db/generate_data.py "$CSV"
M=(mysql --local-infile=1 "$@")
"${M[@]}" < schema_mysql.sql
load() { # table, column list, SET clause
  "${M[@]}" mm_training -e "SET time_zone='+03:00', unique_checks=0;
    LOAD DATA LOCAL INFILE '$CSV/$1.csv' INTO TABLE $1 FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '\"'
    LINES TERMINATED BY '\r\n' IGNORE 1 LINES ($2) SET $3;"
}
load customers "customer_id,msisdn,full_name,kyc_level,region,status,registered_at" "customer_id=customer_id"
load wallets "wallet_id,owner_type,@c,@m,@a,currency,balance,status,opened_at" "customer_id=NULLIF(@c,''),merchant_id=NULLIF(@m,''),agent_id=NULLIF(@a,'')"
load transactions "txn_id,external_ref,idempotency_key,txn_type,channel,src_wallet_id,dst_wallet_id,amount,fee,status,@f,created_at,@d" "failure_code=NULLIF(@f,''),completed_at=NULLIF(@d,'')"
load ledger_entries "entry_id,txn_id,wallet_id,direction,amount,created_at" "entry_id=entry_id"
"${M[@]}" -t mm_training -e "SELECT status, COUNT(*) AS n FROM transactions GROUP BY status ORDER BY status"
