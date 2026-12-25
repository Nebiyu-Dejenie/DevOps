#!/usr/bin/env bash
# Build the training database in PostgreSQL. Usage: ./load_postgresql.sh [dbname]
# Uses the normal libpq settings (PGHOST, PGPORT, PGUSER, ~/.pgpass).
set -euo pipefail
cd "$(dirname "$0")"
DB=${1:-mm_training}
# Safety: schema_postgresql.sql drops a schema, so refuse any non-training name.
[[ $DB == *training* ]] || { echo "Refusing: the database name must contain 'training'." >&2; exit 1; }

[[ -f csv/transactions.csv ]] || python3 generate_data.py csv
psql -X -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DB'" | grep -q 1 || createdb "$DB"
psql -X -q -v ON_ERROR_STOP=1 -d "$DB" -c "ALTER DATABASE \"$DB\" SET timezone='Africa/Addis_Ababa'; ALTER DATABASE \"$DB\" SET search_path=mm,public"
PGOPTIONS='-c client_min_messages=warning' psql -X -q -v ON_ERROR_STOP=1 -d "$DB" -f schema_postgresql.sql
# Order matters: a table must be loaded after the tables it refers to.
for t in customers customer_accounts merchants agents wallets transactions payments transfers deposits withdrawals \
         loan_accounts loan_repayments transaction_fees reversals settlements reconciliation_records audit_logs ledger_entries; do
  psql -X -q -v ON_ERROR_STOP=1 -d "$DB" -c "\\copy mm.$t FROM 'csv/$t.csv' WITH (FORMAT csv, HEADER)"
done
psql -X -q -d "$DB" -c "ANALYZE"
psql -X -d "$DB" -c "SELECT status, count(*) FROM mm.transactions GROUP BY status ORDER BY status"
