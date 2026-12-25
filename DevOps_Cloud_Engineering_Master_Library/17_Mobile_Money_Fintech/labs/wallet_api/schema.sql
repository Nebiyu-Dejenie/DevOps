-- Demo wallet database (PostgreSQL 14+). Fictional data only.
CREATE TABLE IF NOT EXISTS wallets (
  wallet_id bigint PRIMARY KEY,
  kind      text NOT NULL CHECK (kind IN ('CUSTOMER','MERCHANT','SYSTEM')),
  balance   numeric(18,2) NOT NULL DEFAULT 0,
  status    text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','FROZEN')),
  CHECK (kind = 'SYSTEM' OR balance >= 0));            -- last defence against overspending
CREATE TABLE IF NOT EXISTS transactions (
  ref             text PRIMARY KEY,
  idempotency_key text NOT NULL UNIQUE,                -- the rule that stops a double payment
  request_hash    text NOT NULL,                       -- same key with another body is an error
  kind            text NOT NULL CHECK (kind IN ('P2P','BANK_TRANSFER','REVERSAL')),
  src bigint NOT NULL REFERENCES wallets, dst bigint NOT NULL REFERENCES wallets,
  amount numeric(18,2) NOT NULL CHECK (amount > 0),
  status text NOT NULL CHECK (status IN ('PENDING','SUCCESS','FAILED','REVERSED')),
  failure_code text, reverses text UNIQUE REFERENCES transactions,   -- UNIQUE: reverse only once
  created_at timestamptz NOT NULL DEFAULT now(), completed_at timestamptz);
CREATE TABLE IF NOT EXISTS ledger (
  entry_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ref text NOT NULL REFERENCES transactions, wallet_id bigint NOT NULL REFERENCES wallets,
  direction char(1) NOT NULL CHECK (direction IN ('D','C')), amount numeric(18,2) NOT NULL CHECK (amount > 0),
  created_at timestamptz NOT NULL DEFAULT now());
-- System wallets: 1 = cash position, 9 = bank suspense (money on its way to or from the partner)
INSERT INTO wallets(wallet_id, kind) VALUES (1,'SYSTEM'),(9,'SYSTEM') ON CONFLICT DO NOTHING;
