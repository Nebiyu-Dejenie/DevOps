-- The 12 business questions, answered on the training database. Read-only.
-- Run:  psql -X -d mm_training -f business_queries.sql
-- mm.training_today() is the fixed "today". On a real system use current_date.
SET default_transaction_read_only = on;
SET search_path = mm;

\echo Q01 How many customers registered today?
SELECT count(*) AS registered_today
FROM customers
WHERE registered_at >= training_today() AND registered_at < training_today() + 1;

\echo Q02 How many active wallets exist? (open vs really used in the last 30 days)
SELECT count(*) AS open_customer_wallets,
       count(*) FILTER (WHERE EXISTS (
         SELECT 1 FROM transactions t
         WHERE t.src_wallet_id = w.wallet_id AND t.status = 'SUCCESS' AND t.txn_type <> 'REVERSAL'
           AND t.created_at >= training_today() - 30)) AS used_last_30_days
FROM wallets w
WHERE owner_type = 'CUSTOMER' AND status = 'ACTIVE';

\echo Q03 What is the total transaction volume (count) and value (money), by type?
SELECT txn_type, count(*) AS volume, sum(amount) AS value_etb
FROM transactions
WHERE status = 'SUCCESS' AND txn_type NOT IN ('OPENING_BALANCE','REVERSAL')
GROUP BY txn_type ORDER BY value_etb DESC;

\echo Q04 How many transactions failed in the last 7 days, and why?
SELECT failure_code, count(*) AS failed,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct_of_failures
FROM transactions
WHERE status = 'FAILED' AND created_at >= training_today() - 6
GROUP BY failure_code ORDER BY failed DESC;

\echo Q05 Which 5 merchants have the highest transaction volume?
SELECT m.merchant_id, m.name, count(*) AS payments, sum(t.amount) AS value_etb
FROM payments p
JOIN transactions t ON t.txn_id = p.txn_id
JOIN merchants m    ON m.merchant_id = p.merchant_id
WHERE t.status = 'SUCCESS'
GROUP BY m.merchant_id, m.name ORDER BY payments DESC, value_etb DESC LIMIT 5;

\echo Q06 What are the daily payment totals (last 7 days, days without payments included)?
SELECT d::date AS day, count(t.txn_id) AS payments, coalesce(sum(t.amount), 0) AS value_etb
FROM generate_series(training_today() - 6, training_today(), interval '1 day') d
LEFT JOIN transactions t ON t.created_at >= d AND t.created_at < d + interval '1 day'
     AND t.status = 'SUCCESS' AND t.txn_type IN ('MERCHANT_PAYMENT','BILL_PAYMENT')
GROUP BY d ORDER BY d;

\echo Q07 How many loan repayments are overdue, and by how much?
SELECT CASE WHEN training_today() - due_date <= 7  THEN '1. 1-7 days'
            WHEN training_today() - due_date <= 30 THEN '2. 8-30 days'
            ELSE '3. over 30 days' END AS age_bucket,
       count(*) AS overdue_instalments, sum(amount_due - amount_paid) AS outstanding_etb
FROM loan_repayments
WHERE amount_paid < amount_due AND due_date < training_today()
GROUP BY 1 ORDER BY 1;

\echo Q08 What is the daily revenue from transaction fees (last 7 days, net of reversals)?
SELECT e.created_at::date AS day,
       sum(CASE WHEN e.direction = 'C' THEN e.amount ELSE -e.amount END) AS net_fee_etb
FROM ledger_entries e
WHERE e.wallet_id = 2                       -- wallet 2 = internal FEES account
  AND e.created_at >= training_today() - 6
GROUP BY 1 ORDER BY 1;

\echo Q09 Which transactions look duplicated (same payer, payee and amount within 60 seconds)?
WITH x AS (
  SELECT txn_id, external_ref, src_wallet_id, dst_wallet_id, amount, created_at,
         lag(external_ref) OVER w AS previous_ref, created_at - lag(created_at) OVER w AS gap
  FROM transactions WHERE status = 'SUCCESS'
  WINDOW w AS (PARTITION BY txn_type, src_wallet_id, dst_wallet_id, amount ORDER BY created_at))
SELECT previous_ref, external_ref, src_wallet_id, dst_wallet_id, amount, gap
FROM x WHERE gap <= interval '60 seconds' ORDER BY created_at;

\echo Q10 Which transactions are stuck in PENDING (older than 30 minutes)?
SELECT txn_type, count(*) AS stuck, sum(amount) AS value_etb, min(created_at) AS oldest
FROM transactions
WHERE status = 'PENDING' AND created_at < training_now() - interval '30 minutes'
GROUP BY txn_type;

\echo Q11 Which bank transfers need reconciliation (last 7 completed days)?
WITH ours AS (
  SELECT external_ref, amount, status FROM transactions
  WHERE txn_type = 'BANK_TRANSFER' AND created_at >= training_today() - 7 AND created_at < training_today()),
cmp AS (
  SELECT CASE WHEN o.external_ref IS NULL              THEN 'at partner, missing in our system'
              WHEN r.external_ref IS NULL AND o.status = 'SUCCESS' THEN 'ours SUCCESS, missing at partner'
              WHEN r.external_ref IS NULL AND o.status = 'PENDING' THEN 'ours PENDING, not at partner'
              WHEN r.external_ref IS NULL              THEN 'ok (failed on our side only)'
              WHEN o.status <> r.partner_status        THEN 'status differs: ours ' || o.status || ', partner SUCCESS'
              WHEN o.amount <> r.partner_amount        THEN 'amount differs'
              ELSE 'ok (matched)' END AS result, coalesce(o.amount, r.partner_amount) AS amount
  FROM ours o FULL JOIN reconciliation_records r USING (external_ref))
SELECT result, count(*) AS items, sum(amount) AS value_etb FROM cmp GROUP BY result ORDER BY result;

\echo Q12 How does activity compare: June against May?
SELECT to_char(date_trunc('month', created_at), 'YYYY-MM') AS month, count(*) AS volume, sum(amount) AS value_etb,
       round(100.0 * (sum(amount) / lag(sum(amount)) OVER (ORDER BY date_trunc('month', created_at)) - 1), 1) AS value_change_pct
FROM transactions
WHERE status = 'SUCCESS' AND txn_type NOT IN ('OPENING_BALANCE','REVERSAL')
  AND created_at >= '2026-05-01' AND created_at < '2026-07-01'
GROUP BY date_trunc('month', created_at) ORDER BY 1;
