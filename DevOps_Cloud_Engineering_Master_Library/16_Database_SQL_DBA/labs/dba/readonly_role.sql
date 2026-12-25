-- Create a safe read-only role for investigations. Run as a superuser in the training database.
-- No password is set here on purpose: set one interactively with  \password mm_reader
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mm_reader') THEN CREATE ROLE mm_reader LOGIN; END IF;
END $$;
GRANT USAGE ON SCHEMA mm TO mm_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA mm TO mm_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA mm GRANT SELECT ON TABLES TO mm_reader;     -- future tables too
ALTER ROLE mm_reader SET default_transaction_read_only = on;                   -- a second safety net
ALTER ROLE mm_reader SET statement_timeout = '30s';                            -- a bad query cannot run for hours
ALTER ROLE mm_reader SET idle_in_transaction_session_timeout = '60s';
ALTER ROLE mm_reader CONNECTION LIMIT 5;

-- Prove it
SET ROLE mm_reader;
SELECT count(*) AS can_read FROM mm.customers;
\echo The next statement must fail with "permission denied":
UPDATE mm.wallets SET balance = 0;
RESET ROLE;
