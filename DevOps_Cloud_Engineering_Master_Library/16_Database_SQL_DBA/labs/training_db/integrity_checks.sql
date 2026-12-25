-- Financial integrity checks. Read-only. A healthy platform returns 0 rows for
-- C1, C2, C3 and C4. This training database has planted faults: find them.
SET default_transaction_read_only = on;
SET search_path = mm;

\echo C1 Transactions whose debits and credits do not balance (must be 0 rows)
SELECT txn_id, sum(CASE direction WHEN 'D' THEN amount ELSE -amount END) AS imbalance
FROM ledger_entries GROUP BY txn_id
HAVING sum(CASE direction WHEN 'D' THEN amount ELSE -amount END) <> 0;

\echo C2 Wallets whose stored balance differs from their ledger
SELECT w.wallet_id, w.balance AS stored, coalesce(l.bal, 0) AS from_ledger, w.balance - coalesce(l.bal, 0) AS difference
FROM wallets w
LEFT JOIN (SELECT wallet_id, sum(CASE direction WHEN 'C' THEN amount ELSE -amount END) AS bal
           FROM ledger_entries GROUP BY wallet_id) l USING (wallet_id)
WHERE w.balance <> coalesce(l.bal, 0) ORDER BY 1;

\echo C3 Successful transactions with no ledger entries, or failed ones that moved money
SELECT t.txn_id, t.status, count(e.entry_id) AS entries
FROM transactions t LEFT JOIN ledger_entries e USING (txn_id)
GROUP BY t.txn_id, t.status
HAVING (t.status IN ('SUCCESS','REVERSED') AND count(e.entry_id) = 0)
    OR (t.status IN ('FAILED','PENDING')   AND count(e.entry_id) > 0);

\echo C4 Settlement rows that do not equal the successful payments of that day
SELECT s.settlement_id, s.merchant_id, s.business_date, s.gross_amount AS settled, x.gross AS should_be
FROM settlements s
JOIN (SELECT p.merchant_id, t.created_at::date AS d, sum(t.amount) AS gross
      FROM payments p JOIN transactions t USING (txn_id) WHERE t.status = 'SUCCESS' GROUP BY 1, 2) x
  ON x.merchant_id = s.merchant_id AND x.d = s.business_date
WHERE s.gross_amount <> x.gross ORDER BY 1;

\echo C5 Who touched the wallets found in C2?
SELECT actor, action, object_id AS wallet_id, created_at FROM audit_logs
WHERE action = 'MANUAL_BALANCE_UPDATE' ORDER BY created_at;

\echo C6 Hours with an unusual failure rate (more than 20%, at least 20 transactions)
SELECT date_trunc('hour', created_at) AS hour, count(*) AS total,
       count(*) FILTER (WHERE status = 'FAILED') AS failed,
       round(100.0 * count(*) FILTER (WHERE status = 'FAILED') / count(*), 1) AS failed_pct,
       mode() WITHIN GROUP (ORDER BY failure_code) AS main_reason
FROM transactions GROUP BY 1
HAVING count(*) >= 20 AND count(*) FILTER (WHERE status = 'FAILED') > 0.2 * count(*) ORDER BY 1;
