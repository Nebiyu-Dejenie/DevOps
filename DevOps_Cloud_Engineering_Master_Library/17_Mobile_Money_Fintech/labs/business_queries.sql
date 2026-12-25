-- Business analytics queries B1-B8 for Document 25. Read-only, training database.
SET default_transaction_read_only = on; SET search_path = mm;
\echo B1 Funnel: registered in May -> wallet -> first own transaction -> active in the last 30 days
WITH c AS (SELECT c.customer_id, w.wallet_id FROM customers c LEFT JOIN wallets w USING (customer_id) WHERE c.registered_at >= '2026-05-01' AND c.registered_at < '2026-06-01'),
f AS (SELECT src_wallet_id AS wallet_id, min(created_at) AS first, max(created_at) AS last FROM transactions WHERE status='SUCCESS' AND txn_type NOT IN ('DEPOSIT','OPENING_BALANCE','LOAN_DISBURSEMENT') GROUP BY 1)
SELECT count(DISTINCT c.customer_id) AS registered, count(DISTINCT c.wallet_id) AS with_wallet, count(DISTINCT f.wallet_id) AS made_a_payment, count(DISTINCT f.wallet_id) FILTER (WHERE last >= training_today()-29) AS active_30d FROM c LEFT JOIN f USING (wallet_id);
\echo B2 Monthly active wallets, transactions per active wallet and revenue per active wallet
SELECT to_char(date_trunc('month', created_at),'YYYY-MM') AS month, count(DISTINCT src_wallet_id) AS active, round(count(*)::numeric/count(DISTINCT src_wallet_id),1) AS txn_per_wallet, sum(fee) AS fees, round(sum(fee)/count(DISTINCT src_wallet_id),2) AS arpu
FROM transactions WHERE status='SUCCESS' AND txn_type IN ('P2P','WITHDRAWAL','BILL_PAYMENT','MERCHANT_PAYMENT','BANK_TRANSFER') AND created_at >= '2026-04-01' GROUP BY 1 ORDER BY 1;
\echo B3 Retention: of the wallets that were active in a month, how many are active in the next month?
WITH a AS (SELECT DISTINCT src_wallet_id AS w, date_trunc('month', created_at)::date AS m FROM transactions WHERE status='SUCCESS' AND txn_type IN ('P2P','WITHDRAWAL','BILL_PAYMENT','MERCHANT_PAYMENT','BANK_TRANSFER'))
SELECT to_char(a.m,'YYYY-MM') AS month, count(*) AS active, count(b.w) AS also_next_month, round(100.0*count(b.w)/count(*),1) AS retention_pct FROM a LEFT JOIN a b ON b.w=a.w AND b.m=(a.m + interval '1 month')::date WHERE a.m BETWEEN '2026-04-01' AND '2026-05-01' GROUP BY 1 ORDER BY 1;
\echo B4 Revenue by product, June: which product carries the business?
SELECT txn_type, count(*) AS n, sum(amount) AS value, sum(fee) AS fees, round(100*sum(fee)/sum(sum(fee)) OVER (),1) AS fee_share_pct, round(100*sum(fee)/sum(amount),2) AS fee_pct_of_value FROM transactions WHERE status='SUCCESS' AND created_at >= '2026-06-01' AND txn_type NOT IN ('OPENING_BALANCE','REVERSAL') GROUP BY 1 ORDER BY fees DESC;
\echo B5 Channel use, June
SELECT channel, count(DISTINCT src_wallet_id) AS wallets, count(*) AS n, round(avg(amount)) AS avg_amount FROM transactions WHERE status='SUCCESS' AND created_at >= '2026-06-01' AND txn_type IN ('P2P','BILL_PAYMENT','MERCHANT_PAYMENT','BANK_TRANSFER') GROUP BY 1 ORDER BY 3 DESC;
\echo B6 Merchants: activity and concentration, June
WITH m AS (SELECT p.merchant_id, sum(t.amount) AS v, max(t.created_at)::date AS last FROM payments p JOIN transactions t USING (txn_id) WHERE t.status='SUCCESS' AND p.merchant_id IS NOT NULL AND t.created_at >= '2026-06-01' GROUP BY 1)
SELECT (SELECT count(*) FROM merchants) AS registered, count(*) AS active_in_june, count(*) FILTER (WHERE last >= training_today()-6) AS active_7d, round(100*(SELECT sum(v) FROM (SELECT v FROM m ORDER BY v DESC LIMIT 10) x)/sum(v),1) AS top10_share_pct FROM m;
\echo B7 Agents: value and commission need, June
SELECT count(DISTINCT agent_id) AS agents, sum(t.amount) FILTER (WHERE t.txn_type='DEPOSIT') AS cash_in, sum(t.amount) FILTER (WHERE t.txn_type='WITHDRAWAL') AS cash_out FROM (SELECT txn_id, agent_id FROM deposits UNION ALL SELECT txn_id, agent_id FROM withdrawals) d JOIN transactions t USING (txn_id) WHERE t.status='SUCCESS' AND t.created_at >= '2026-06-01';
\echo B8 What did the outage of 24 June cost? Observed fee of failed transfers and repeated success the same day
WITH f AS (SELECT DISTINCT src_wallet_id, amount FROM transactions WHERE failure_code='PARTNER_TIMEOUT' AND txn_type='BANK_TRANSFER' AND created_at::date='2026-06-24')
SELECT count(*) AS failed_attempts, sum(f.amount) AS value, (SELECT round(sum(fee)/sum(amount)*100,2) FROM transactions WHERE txn_type='BANK_TRANSFER' AND status='SUCCESS') AS usual_fee_pct, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM transactions s WHERE s.src_wallet_id=f.src_wallet_id AND s.amount=f.amount AND s.status='SUCCESS' AND s.created_at::date BETWEEN '2026-06-24' AND '2026-06-26')) AS later_successful FROM f;
