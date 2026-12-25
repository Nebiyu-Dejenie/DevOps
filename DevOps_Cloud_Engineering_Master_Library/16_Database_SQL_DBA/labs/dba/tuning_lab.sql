-- Query tuning lab: measure, index, measure again. Safe to repeat.
SET search_path = mm;
SET max_parallel_workers_per_gather = 0;     -- simpler plans for learning
DROP INDEX IF EXISTS ix_txn_src_created, ix_txn_pending, ix_ledger_wallet;

\echo === 1. Customer statement query, no index
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF)
SELECT txn_id, amount, status, created_at FROM transactions
WHERE src_wallet_id = 829 ORDER BY created_at DESC LIMIT 10;

CREATE INDEX ix_txn_src_created ON transactions (src_wallet_id, created_at DESC);
ANALYZE transactions;

\echo === 2. Same query, with the composite index
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF)
SELECT txn_id, amount, status, created_at FROM transactions
WHERE src_wallet_id = 829 ORDER BY created_at DESC LIMIT 10;

\echo === 3. A partial index holds only the few rows we look for
CREATE INDEX ix_txn_pending ON transactions (created_at) WHERE status = 'PENDING';
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF)
SELECT txn_id FROM transactions WHERE status = 'PENDING' AND created_at < training_now() - interval '30 minutes';
SELECT relname AS index, pg_size_pretty(pg_relation_size(oid)) AS size
FROM pg_class WHERE relname IN ('ix_txn_src_created','ix_txn_pending') ORDER BY 1;

\echo === 4. A function on the column: every index entry is read and filtered (no Index Cond)
CREATE INDEX ix_txn_created ON transactions (created_at);
EXPLAIN (COSTS OFF) SELECT count(*) FROM transactions WHERE created_at::date = '2026-06-24';
\echo === 5. The same question as a range: the index jumps straight to the day (Index Cond)
EXPLAIN (COSTS OFF) SELECT count(*) FROM transactions WHERE created_at >= '2026-06-24' AND created_at < '2026-06-25';
DROP INDEX ix_txn_created;
