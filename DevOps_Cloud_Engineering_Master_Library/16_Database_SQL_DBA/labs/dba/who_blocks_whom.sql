-- Read-only: show blocked sessions and who blocks them. Useful in production.
SELECT a.pid AS blocked_pid, a.usename AS blocked_user, now() - a.query_start AS waiting,
       left(a.query, 60) AS blocked_query, b.pid AS blocking_pid, b.state AS blocking_state,
       now() - b.xact_start AS blocking_txn_age, left(b.query, 60) AS blocking_last_query
FROM pg_stat_activity a
CROSS JOIN LATERAL unnest(pg_blocking_pids(a.pid)) AS x(pid)
JOIN pg_stat_activity b ON b.pid = x.pid
ORDER BY waiting DESC;
