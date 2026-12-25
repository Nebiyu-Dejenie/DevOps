-- Our side of the reconciliation, read-only. Same business days as the partner file.
SET default_transaction_read_only = on;
\copy (SELECT external_ref, amount, status, created_at::date AS business_date FROM mm.transactions WHERE txn_type='BANK_TRANSFER' AND created_at >= mm.training_today()-7 AND created_at < mm.training_today() ORDER BY 1) TO 'ours.csv' WITH (FORMAT csv, HEADER)
\copy (SELECT external_ref, partner_amount AS amount, partner_status AS status, business_date FROM mm.reconciliation_records ORDER BY 1) TO 'partner.csv' WITH (FORMAT csv, HEADER)
