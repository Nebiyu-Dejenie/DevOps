-- Three demo wallets with opening balances, booked as double entries. Safe to run twice.
INSERT INTO wallets(wallet_id, kind) VALUES (100,'CUSTOMER'),(101,'CUSTOMER'),(200,'MERCHANT') ON CONFLICT DO NOTHING;
WITH t AS (
  INSERT INTO transactions(ref, idempotency_key, request_hash, kind, src, dst, amount, status, completed_at)
  VALUES ('OPEN-100','OPEN-100','-','P2P',1,100,1000,'SUCCESS',now()), ('OPEN-101','OPEN-101','-','P2P',1,101,500,'SUCCESS',now())
  ON CONFLICT DO NOTHING RETURNING ref, src, dst, amount),
l AS (INSERT INTO ledger(ref, wallet_id, direction, amount)
  SELECT ref, src, 'D', amount FROM t UNION ALL SELECT ref, dst, 'C', amount FROM t)
UPDATE wallets w SET balance = balance + d.delta
FROM (SELECT wallet, sum(x) AS delta FROM (SELECT src AS wallet, -amount AS x FROM t UNION ALL SELECT dst, amount FROM t) s GROUP BY wallet) d
WHERE w.wallet_id = d.wallet;
