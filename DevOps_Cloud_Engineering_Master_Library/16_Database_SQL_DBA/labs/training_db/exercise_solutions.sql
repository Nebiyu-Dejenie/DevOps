-- Solutions for Document 17, chapter 16. Read-only.
SET default_transaction_read_only = on;
SET search_path = mm;
\echo E1
SELECT region, count(*) FROM customers GROUP BY region ORDER BY 2 DESC;
\echo E2
SELECT external_ref, amount, created_at FROM transactions
WHERE txn_type = 'P2P' AND status = 'SUCCESS' ORDER BY amount DESC, txn_id LIMIT 5;
\echo E3
SELECT DISTINCT failure_code FROM transactions WHERE failure_code IS NOT NULL ORDER BY 1;
\echo E4
SELECT m.category, count(*) AS payments, round(avg(t.amount), 2) AS avg_value
FROM payments p JOIN merchants m USING (merchant_id) JOIN transactions t USING (txn_id)
WHERE t.status = 'SUCCESS' GROUP BY m.category ORDER BY avg_value DESC;
\echo E5 (count only)
SELECT count(*) AS never_paid FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM wallets w JOIN transactions t ON t.src_wallet_id = w.wallet_id
                  WHERE w.customer_id = c.customer_id AND t.txn_type <> 'REVERSAL');
\echo E6
SELECT channel, count(*) AS total, round(100.0 * count(*) FILTER (WHERE status = 'FAILED') / count(*), 2) AS failed_pct
FROM transactions WHERE channel <> 'BACKOFFICE' GROUP BY channel ORDER BY failed_pct DESC;
\echo E7
WITH v AS (
  SELECT m.category, m.name, sum(t.amount) AS value,
         row_number() OVER (PARTITION BY m.category ORDER BY sum(t.amount) DESC) AS rn
  FROM payments p JOIN merchants m USING (merchant_id) JOIN transactions t USING (txn_id)
  WHERE t.status = 'SUCCESS' GROUP BY m.category, m.name)
SELECT category, rn, name, value FROM v WHERE rn <= 2 ORDER BY category, rn;
\echo E8 (first 5 days)
WITH d AS (
  SELECT created_at::date AS day, sum(amount) AS value FROM transactions
  WHERE status = 'SUCCESS' AND txn_type NOT IN ('OPENING_BALANCE','REVERSAL') AND created_at >= '2026-05-31' AND created_at < '2026-07-01'
  GROUP BY 1), x AS (SELECT day, value, value - lag(value) OVER (ORDER BY day) AS change FROM d)
SELECT * FROM x WHERE day >= '2026-06-01' ORDER BY day LIMIT 5;
\echo E9 (count only)
WITH f AS (
  SELECT w.customer_id, t.status, row_number() OVER (PARTITION BY w.customer_id ORDER BY t.created_at, t.txn_id) AS rn
  FROM transactions t JOIN wallets w ON w.wallet_id = t.src_wallet_id WHERE w.owner_type = 'CUSTOMER' AND t.txn_type <> 'REVERSAL')
SELECT count(*) AS first_txn_failed FROM f WHERE rn = 1 AND status = 'FAILED';
\echo E10
SELECT extract(hour FROM created_at)::int AS hour, round(count(*) / count(DISTINCT created_at::date)::numeric, 1) AS avg_per_day
FROM transactions WHERE txn_type NOT IN ('OPENING_BALANCE','REVERSAL') GROUP BY 1 ORDER BY 2 DESC LIMIT 3;
