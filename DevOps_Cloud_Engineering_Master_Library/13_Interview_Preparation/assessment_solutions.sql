-- Solutions of the SQL part of Document 27. Read-only. Training database, invented data.   psql -d mm_training -f assessment_solutions.sql
\pset footer off
\echo S1 Success rate per type in June 2026, worst first
SELECT txn_type, count(*) AS total, round(100.0 * count(*) FILTER (WHERE status = 'SUCCESS') / count(*), 1) AS success_pct
FROM mm.transactions WHERE created_at >= '2026-06-01' AND created_at < '2026-07-01' GROUP BY 1 ORDER BY 3 LIMIT 5;
\echo S2 The hour with the most failures, and the reason
SELECT date_trunc('hour', created_at) AS hour, failure_code, count(*) FROM mm.transactions WHERE status = 'FAILED' GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 3;
\echo S3 Transactions whose ledger entries do not balance (must be empty)
SELECT txn_id, sum(CASE direction WHEN 'D' THEN -amount ELSE amount END) AS difference FROM mm.ledger_entries GROUP BY 1 HAVING sum(CASE direction WHEN 'D' THEN -amount ELSE amount END) <> 0 LIMIT 5;
\echo S4 Possible double payments: same payer, receiver, amount and type within 60 seconds
SELECT count(*) AS pairs FROM (SELECT created_at - lag(created_at) OVER (PARTITION BY src_wallet_id, dst_wallet_id, amount, txn_type ORDER BY created_at) AS gap FROM mm.transactions WHERE status = 'SUCCESS') x WHERE gap <= interval '60 seconds';
\echo S5 Month by month: volume and change in percent
SELECT to_char(m, 'YYYY-MM') AS month, volume, round(100.0 * (volume / lag(volume) OVER (ORDER BY m) - 1), 1) AS change_pct
FROM (SELECT date_trunc('month', created_at) AS m, sum(amount) AS volume FROM mm.transactions WHERE status = 'SUCCESS' GROUP BY 1) x ORDER BY 1;
\echo S6 Oldest pending transactions, with age compared to the newest data
SELECT external_ref, txn_type, (SELECT max(created_at) FROM mm.transactions) - created_at AS age FROM mm.transactions WHERE status = 'PENDING' ORDER BY created_at LIMIT 3;
