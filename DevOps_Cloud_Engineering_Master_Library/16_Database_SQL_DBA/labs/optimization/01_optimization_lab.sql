-- Document 22, labs O1-O5. Works in its own schema "lab" of the TRAINING database only.
-- Run as the database owner: psql -X -d mm_training -f 01_optimization_lab.sql
-- Cleanup: DROP SCHEMA lab CASCADE;   (removes only this lab)
\set ON_ERROR_STOP on
SELECT current_database() = 'mm_training' AS ok \gset
\if :ok
\else
  \echo 'This is not the training database. Stopped.'
  \quit
\endif
SET search_path = mm;
DROP SCHEMA IF EXISTS lab CASCADE; CREATE SCHEMA lab;

\echo === O1 Partitioning by month
CREATE TABLE lab.txn (txn_id bigint, created_at timestamptz NOT NULL, txn_type text, status text, amount numeric(18,2), PRIMARY KEY (txn_id, created_at)) PARTITION BY RANGE (created_at);
DO $$
DECLARE m date := date_trunc('month', (SELECT min(created_at) FROM mm.transactions));
BEGIN
  WHILE m <= mm.training_today() LOOP
    EXECUTE format('CREATE TABLE lab.txn_%s PARTITION OF lab.txn FOR VALUES FROM (%L) TO (%L)', to_char(m,'YYYYMM'), m, m + interval '1 month');
    m := m + interval '1 month';
  END LOOP;
END $$;
CREATE TABLE lab.txn_default PARTITION OF lab.txn DEFAULT;          -- alarm if rows ever arrive here
INSERT INTO lab.txn SELECT txn_id, created_at, txn_type, status, amount FROM transactions;
ANALYZE lab.txn;
SELECT tableoid::regclass AS partition, count(*) FROM lab.txn GROUP BY 1 ORDER BY 1;
EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF) SELECT sum(amount) FROM lab.txn WHERE created_at >= '2026-06-01' AND created_at < '2026-07-01';
EXPLAIN (COSTS OFF) SELECT sum(amount) FROM lab.txn WHERE to_char(created_at,'YYYY-MM') = '2026-06';

\echo === O2 Materialized view
CREATE MATERIALIZED VIEW lab.daily AS
SELECT created_at::date AS day, txn_type, count(*) AS n, count(*) FILTER (WHERE status='FAILED') AS failed, sum(amount) FILTER (WHERE status='SUCCESS') AS value, sum(fee) FILTER (WHERE status='SUCCESS') AS fees
FROM transactions GROUP BY 1,2;
CREATE UNIQUE INDEX ON lab.daily (day, txn_type);                   -- needed for CONCURRENTLY
REFRESH MATERIALIZED VIEW CONCURRENTLY lab.daily;
SELECT day, sum(n) AS n, sum(value) AS value FROM lab.daily GROUP BY 1 ORDER BY 1 DESC LIMIT 3;

\echo === O3 Trigger: an audit that nobody can forget
CREATE TABLE lab.wallets AS SELECT * FROM mm.wallets; ALTER TABLE lab.wallets ADD PRIMARY KEY (wallet_id);
CREATE TABLE lab.wallet_audit (at timestamptz DEFAULT clock_timestamp(), who text DEFAULT session_user, wallet_id bigint, old_balance numeric, new_balance numeric);
CREATE FUNCTION lab.log_balance() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO lab.wallet_audit (wallet_id, old_balance, new_balance) VALUES (OLD.wallet_id, OLD.balance, NEW.balance);
  RETURN NULL;                                                      -- ignored for an AFTER trigger
END $$;
CREATE TRIGGER wallet_balance_audit AFTER UPDATE OF balance ON lab.wallets FOR EACH ROW WHEN (OLD.balance IS DISTINCT FROM NEW.balance) EXECUTE FUNCTION lab.log_balance();
UPDATE lab.wallets SET balance = balance + 1 WHERE wallet_id = 1803;
SELECT who, wallet_id, old_balance, new_balance FROM lab.wallet_audit;

\echo === O4 Procedure: copy or delete in small batches, with a commit after each batch
CREATE TABLE lab.old_logs AS SELECT g AS id, now() - g * interval '1 minute' AS at FROM generate_series(1, 50000) g;
CREATE INDEX ON lab.old_logs (at);
CREATE PROCEDURE lab.purge_logs(keep interval, batch int) LANGUAGE plpgsql AS $$
DECLARE n int; total int := 0; rounds int := 0;
BEGIN
  LOOP
    DELETE FROM lab.old_logs WHERE ctid = ANY (ARRAY(SELECT ctid FROM lab.old_logs WHERE at < now() - keep LIMIT batch));
    GET DIAGNOSTICS n = ROW_COUNT; EXIT WHEN n = 0;
    total := total + n; rounds := rounds + 1; COMMIT;               -- short locks, vacuum can work, can be stopped safely
  END LOOP;
  RAISE NOTICE 'deleted % rows in % batches', total, rounds;
END $$;
CALL lab.purge_logs('7 days', 5000);
SELECT count(*) AS kept FROM lab.old_logs;

\echo === O5 Migration in safe steps: add a mandatory column without a long lock
SET lock_timeout = '2s';                                            -- give up instead of blocking all payments
CREATE TABLE lab.customers AS SELECT * FROM mm.customers;
ALTER TABLE lab.customers ADD COLUMN language text;                                             -- 1 expand: instant, old application still works
ALTER TABLE lab.customers ALTER COLUMN language SET DEFAULT 'am';                               -- 2 new rows are correct
UPDATE lab.customers SET language = 'am' WHERE language IS NULL;                                -- 3 backfill (large table: in batches, see O4)
ALTER TABLE lab.customers ADD CONSTRAINT language_present CHECK (language IS NOT NULL) NOT VALID; -- 4 instant, checks new rows only
ALTER TABLE lab.customers VALIDATE CONSTRAINT language_present;                                 -- 5 checks old rows, does not block writes
ALTER TABLE lab.customers ALTER COLUMN language SET NOT NULL;                                   -- 6 uses the proof, no second scan
ALTER TABLE lab.customers DROP CONSTRAINT language_present;                                     -- 7 contract
SELECT count(*) AS customers, count(language) AS with_language FROM lab.customers;
