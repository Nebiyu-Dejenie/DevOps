-- PostgreSQL morning health check. Read-only.
\echo 1. Uptime, role (false = primary, true = replica)
SELECT version() AS version, date_trunc('second', now() - pg_postmaster_start_time()) AS uptime, pg_is_in_recovery() AS is_replica;
\echo 2. Connections used (warn above 80%)
SELECT count(*) AS used, current_setting('max_connections')::int AS max,
       round(100.0 * count(*) / current_setting('max_connections')::int, 1) AS pct FROM pg_stat_activity;
\echo 3. Long-running or idle-in-transaction sessions (healthy: 0 rows)
SELECT pid, usename, state, date_trunc('second', now() - xact_start) AS txn_age, left(query, 50) AS query
FROM pg_stat_activity WHERE xact_start < now() - interval '5 minutes' AND pid <> pg_backend_pid() ORDER BY xact_start;
\echo 4. Database sizes, cache hit ratio, deadlocks since last stats reset
SELECT datname, pg_size_pretty(pg_database_size(datname)) AS size,
       round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 1) AS cache_hit_pct, deadlocks, xact_rollback
FROM pg_stat_database WHERE datname IS NOT NULL AND datname NOT LIKE 'template%' ORDER BY 1;
\echo 5. Tables with many dead rows (autovacuum behind?)
SELECT schemaname || '.' || relname AS table, n_live_tup, n_dead_tup, last_autovacuum FROM pg_stat_user_tables
WHERE n_dead_tup > 10000 AND n_dead_tup > 0.2 * n_live_tup ORDER BY n_dead_tup DESC LIMIT 10;
\echo 6. Replicas and lag in bytes (run on the primary; 0 rows = no replicas connected)
SELECT client_addr, state, sync_state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS lag_bytes FROM pg_stat_replication;
\echo 7. WAL archiving (failed_count must not grow)
SELECT archived_count, failed_count, last_archived_time, last_failed_time FROM pg_stat_archiver;
\echo 8. Transaction ID age (plan action above 1 billion; hard limit is about 2 billion)
SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database ORDER BY 2 DESC LIMIT 3;
