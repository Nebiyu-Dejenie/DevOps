-- Diagnostic queries for the runbooks in Document 23. Read-only, for the training database.
-- Run all: psql -X -d mm_training -f runbook_queries.sql
SET default_transaction_read_only = on; SET statement_timeout = '15s'; SET search_path = mm;
\echo R1 Traffic and failures per hour, last 6 hours. Zero traffic is also an alarm.
SELECT to_char(h, 'HH24:MI') AS hour, count(t.txn_id) AS total, count(*) FILTER (WHERE status='FAILED') AS failed, count(*) FILTER (WHERE status='PENDING') AS pending
FROM generate_series(date_trunc('hour', training_now()) - interval '6 hours', training_now() - interval '1 hour', interval '1 hour') h
LEFT JOIN transactions t ON t.created_at >= h AND t.created_at < h + interval '1 hour' GROUP BY h ORDER BY h;
\echo R2 One failure rate per type and channel, last 7 days
SELECT txn_type, channel, count(*) AS total, round(100.0*count(*) FILTER (WHERE status='FAILED')/count(*),1) AS failed_pct, mode() WITHIN GROUP (ORDER BY failure_code) AS main_reason
FROM transactions WHERE created_at >= training_today()-6 AND txn_type NOT IN ('OPENING_BALANCE','REVERSAL') GROUP BY 1,2 HAVING count(*) >= 50 ORDER BY 4 DESC LIMIT 8;
\echo R3 How long do transactions take? p50 and p95 in seconds
SELECT txn_type, count(*) AS done, percentile_disc(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM completed_at-created_at))::int AS p50, percentile_disc(0.95) WITHIN GROUP (ORDER BY extract(epoch FROM completed_at-created_at))::int AS p95
FROM transactions WHERE completed_at IS NOT NULL AND txn_type NOT IN ('OPENING_BALANCE','REVERSAL') AND created_at >= training_today()-6 GROUP BY 1 ORDER BY p95 DESC;
\echo R4 Age of pending transactions
SELECT txn_type, CASE WHEN a < interval '5 min' THEN '1. under 5 min' WHEN a < interval '30 min' THEN '2. 5-30 min' WHEN a < interval '1 day' THEN '3. under 1 day' ELSE '4. over 1 day' END AS age, count(*), sum(amount) AS value
FROM (SELECT txn_type, amount, training_now()-created_at AS a FROM transactions WHERE status='PENDING') x GROUP BY 1,2 ORDER BY 2,1;
\echo R5 Statement of one wallet: is the stored balance explained by its entries?
SELECT * FROM (SELECT e.created_at, t.external_ref, t.txn_type, CASE e.direction WHEN 'C' THEN e.amount ELSE -e.amount END AS change,
  sum(CASE e.direction WHEN 'C' THEN e.amount ELSE -e.amount END) OVER (ORDER BY e.created_at, e.entry_id) AS running, (SELECT balance FROM wallets WHERE wallet_id=1803) AS stored
  FROM ledger_entries e JOIN transactions t USING (txn_id) WHERE e.wallet_id=1803) s ORDER BY created_at DESC LIMIT 4;
\echo R6 Agents: deposits and withdrawals that fail most, last 30 days
SELECT a.agent_id, a.name, count(*) AS total, count(*) FILTER (WHERE t.status='FAILED') AS failed FROM transactions t JOIN (SELECT txn_id, agent_id FROM deposits UNION ALL SELECT txn_id, agent_id FROM withdrawals) d USING (txn_id) JOIN agents a USING (agent_id)
WHERE t.created_at >= training_today()-29 GROUP BY 1,2 ORDER BY failed DESC, total DESC LIMIT 5;
\echo R7 Repayments: due yesterday or earlier, still open
SELECT due_date, count(*) AS open, sum(amount_due-amount_paid) AS outstanding FROM loan_repayments WHERE due_date < training_today() AND amount_paid < amount_due GROUP BY 1 ORDER BY 1 DESC LIMIT 4;
\echo R8 Merchants paid yesterday without a settlement row, or not settled yet
SELECT p.merchant_id, count(*) AS payments, sum(t.amount) AS gross, coalesce(max(s.status),'NO ROW') AS settlement FROM payments p JOIN transactions t USING (txn_id)
LEFT JOIN settlements s ON s.merchant_id=p.merchant_id AND s.business_date=training_today()-1
WHERE t.status='SUCCESS' AND t.created_at >= training_today()-1 AND t.created_at < training_today() AND p.merchant_id IS NOT NULL GROUP BY 1 HAVING coalesce(max(s.status),'NO ROW') <> 'SETTLED' ORDER BY 3 DESC LIMIT 5;
\echo R9 Database sessions by application and state
SELECT coalesce(nullif(application_name,''),'?') AS app, state, wait_event_type, count(*), max(now()-state_change)::interval(0) AS longest FROM pg_stat_activity WHERE datname=current_database() GROUP BY 1,2,3 ORDER BY 4 DESC;
\echo R10 Settlement status by day
SELECT business_date, status, count(*), sum(net_amount) AS net FROM settlements WHERE business_date >= training_today()-3 GROUP BY 1,2 ORDER BY 1 DESC,2;
