-- The same questions in MySQL 8 dialect.
-- Note: STORED is a reserved word in MySQL, so the PostgreSQL alias "stored" fails here. Compare with business_queries.sql (PostgreSQL). Read-only.
USE mm_training;
SET SESSION TRANSACTION READ ONLY;
SELECT 'Q01 registered today' AS question;
SELECT COUNT(*) AS registered_today FROM customers WHERE registered_at >= '2026-06-30' AND registered_at < '2026-06-30' + INTERVAL 1 DAY;
SELECT 'Q04 failures, last 7 days (no FILTER clause in MySQL: use SUM(condition))' AS question;
SELECT DATE(created_at) AS day, COUNT(*) AS total, SUM(status = 'FAILED') AS failed,
       ROUND(100 * SUM(status = 'FAILED') / COUNT(*), 1) AS failed_pct
FROM transactions WHERE created_at >= '2026-06-24' GROUP BY DATE(created_at) ORDER BY day;
SELECT 'Q09 duplicates within 60 seconds' AS question;
WITH x AS (
  SELECT external_ref, amount, created_at,
         LAG(external_ref) OVER w AS previous_ref, TIMESTAMPDIFF(SECOND, LAG(created_at) OVER w, created_at) AS gap_seconds
  FROM transactions WHERE status = 'SUCCESS'
  WINDOW w AS (PARTITION BY txn_type, src_wallet_id, dst_wallet_id, amount ORDER BY created_at))
SELECT COUNT(*) AS duplicate_pairs FROM x WHERE gap_seconds <= 60;
SELECT 'C2 stored balance against ledger' AS question;
SELECT w.wallet_id, w.balance AS stored_balance, l.bal AS from_ledger, w.balance - l.bal AS difference
FROM wallets w JOIN (SELECT wallet_id, SUM(IF(direction = 'C', amount, -amount)) AS bal FROM ledger_entries GROUP BY wallet_id) l USING (wallet_id)
WHERE w.balance <> l.bal ORDER BY 1;
SELECT 'EXPLAIN: customer statement' AS question;
EXPLAIN SELECT txn_id, amount, created_at FROM transactions WHERE src_wallet_id = 829 ORDER BY created_at DESC LIMIT 10;
