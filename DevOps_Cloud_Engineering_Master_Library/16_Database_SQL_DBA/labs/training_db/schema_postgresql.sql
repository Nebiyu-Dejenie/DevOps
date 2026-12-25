-- Training schema for a fictional mobile-money platform (PostgreSQL 14+).
-- DANGER: the next line deletes the whole mm schema. Run this only in the
-- training database. load_postgresql.sh checks the database name for you.
DROP SCHEMA IF EXISTS mm CASCADE;
CREATE SCHEMA mm;
SET search_path = mm;

-- The training world has a fixed "now", so answers never change.
-- On a real system you would use current_date and now().
CREATE FUNCTION training_today() RETURNS date        LANGUAGE sql IMMUTABLE AS $$ SELECT DATE '2026-06-30' $$;
CREATE FUNCTION training_now()   RETURNS timestamptz LANGUAGE sql IMMUTABLE AS $$ SELECT TIMESTAMPTZ '2026-06-30 18:00:00+03' $$;

CREATE TABLE customers (
  customer_id   bigint PRIMARY KEY,
  msisdn        varchar(15) NOT NULL UNIQUE,          -- MSISDN = the full phone number
  full_name     varchar(100) NOT NULL,
  kyc_level     smallint NOT NULL CHECK (kyc_level BETWEEN 1 AND 3),
  region        varchar(30) NOT NULL,
  status        varchar(10) NOT NULL CHECK (status IN ('ACTIVE','SUSPENDED','CLOSED')),
  registered_at timestamptz NOT NULL);
CREATE TABLE customer_accounts (
  account_id bigint PRIMARY KEY, customer_id bigint NOT NULL REFERENCES customers,
  bank_name varchar(50) NOT NULL, account_ref varchar(30) NOT NULL, linked_at timestamptz NOT NULL);
CREATE TABLE merchants (
  merchant_id bigint PRIMARY KEY, name varchar(100) NOT NULL, category varchar(30) NOT NULL,
  region varchar(30) NOT NULL, status varchar(10) NOT NULL, onboarded_at timestamptz NOT NULL);
CREATE TABLE agents (
  agent_id bigint PRIMARY KEY, name varchar(100) NOT NULL, region varchar(30) NOT NULL, status varchar(10) NOT NULL);
CREATE TABLE wallets (
  wallet_id   bigint PRIMARY KEY,
  owner_type  varchar(10) NOT NULL CHECK (owner_type IN ('CUSTOMER','MERCHANT','AGENT','SYSTEM')),
  customer_id bigint REFERENCES customers, merchant_id bigint REFERENCES merchants, agent_id bigint REFERENCES agents,
  currency    char(3) NOT NULL,
  balance     numeric(18,2) NOT NULL,                 -- never use float for money
  status      varchar(10) NOT NULL CHECK (status IN ('ACTIVE','FROZEN','CLOSED')),
  opened_at   timestamptz NOT NULL,
  CHECK (owner_type = 'SYSTEM' OR balance >= 0));     -- only internal accounts may be negative
CREATE TABLE transactions (
  txn_id          bigint PRIMARY KEY,
  external_ref    varchar(30) NOT NULL UNIQUE,
  idempotency_key varchar(40) NOT NULL UNIQUE,        -- stops one request being processed twice
  txn_type        varchar(20) NOT NULL,
  channel         varchar(12) NOT NULL,
  src_wallet_id   bigint NOT NULL REFERENCES wallets,
  dst_wallet_id   bigint NOT NULL REFERENCES wallets,
  amount          numeric(18,2) NOT NULL CHECK (amount > 0),
  fee             numeric(18,2) NOT NULL CHECK (fee >= 0),
  status          varchar(10) NOT NULL CHECK (status IN ('PENDING','SUCCESS','FAILED','REVERSED')),
  failure_code    varchar(30),
  created_at      timestamptz NOT NULL,
  completed_at    timestamptz,
  CHECK (src_wallet_id <> dst_wallet_id),
  CHECK ((status = 'PENDING') = (completed_at IS NULL)));
CREATE TABLE payments    (payment_id    bigint PRIMARY KEY, txn_id bigint NOT NULL UNIQUE REFERENCES transactions, merchant_id bigint NOT NULL REFERENCES merchants, bill_ref varchar(30));
CREATE TABLE transfers   (transfer_id   bigint PRIMARY KEY, txn_id bigint NOT NULL UNIQUE REFERENCES transactions, transfer_kind varchar(10) NOT NULL);
CREATE TABLE deposits    (deposit_id    bigint PRIMARY KEY, txn_id bigint NOT NULL UNIQUE REFERENCES transactions, agent_id bigint NOT NULL REFERENCES agents);
CREATE TABLE withdrawals (withdrawal_id bigint PRIMARY KEY, txn_id bigint NOT NULL UNIQUE REFERENCES transactions, agent_id bigint NOT NULL REFERENCES agents);
CREATE TABLE loan_accounts (
  loan_id bigint PRIMARY KEY, customer_id bigint NOT NULL REFERENCES customers, principal numeric(18,2) NOT NULL,
  total_repayable numeric(18,2) NOT NULL, disbursed_at timestamptz NOT NULL, status varchar(10) NOT NULL);
CREATE TABLE loan_repayments (
  repayment_id bigint PRIMARY KEY, loan_id bigint NOT NULL REFERENCES loan_accounts, instalment_no int NOT NULL,
  due_date date NOT NULL, amount_due numeric(18,2) NOT NULL, amount_paid numeric(18,2) NOT NULL,
  txn_id bigint REFERENCES transactions, UNIQUE (loan_id, instalment_no));
CREATE TABLE transaction_fees (fee_id bigint PRIMARY KEY, txn_id bigint NOT NULL REFERENCES transactions, fee_type varchar(20) NOT NULL, amount numeric(18,2) NOT NULL);
CREATE TABLE reversals (
  reversal_id bigint PRIMARY KEY, original_txn_id bigint NOT NULL UNIQUE REFERENCES transactions,  -- UNIQUE: reverse only once
  reversal_txn_id bigint NOT NULL UNIQUE REFERENCES transactions, reason varchar(40) NOT NULL, created_at timestamptz NOT NULL);
CREATE TABLE settlements (
  settlement_id bigint PRIMARY KEY, merchant_id bigint NOT NULL REFERENCES merchants, business_date date NOT NULL,
  gross_amount numeric(18,2) NOT NULL, commission numeric(18,2) NOT NULL, net_amount numeric(18,2) NOT NULL,
  status varchar(10) NOT NULL, UNIQUE (merchant_id, business_date));
CREATE TABLE reconciliation_records (               -- the partner bank's file, loaded as received
  recon_id bigint PRIMARY KEY, partner varchar(30) NOT NULL, external_ref varchar(30) NOT NULL,
  partner_amount numeric(18,2) NOT NULL, partner_status varchar(10) NOT NULL, business_date date NOT NULL);
CREATE TABLE audit_logs (
  audit_id bigint PRIMARY KEY, actor varchar(30) NOT NULL, action varchar(40) NOT NULL,
  object_type varchar(20) NOT NULL, object_id bigint NOT NULL, created_at timestamptz NOT NULL);
CREATE TABLE ledger_entries (                       -- double-entry bookkeeping: debits = credits per transaction
  entry_id bigint PRIMARY KEY, txn_id bigint NOT NULL REFERENCES transactions, wallet_id bigint NOT NULL REFERENCES wallets,
  direction char(1) NOT NULL CHECK (direction IN ('D','C')), amount numeric(18,2) NOT NULL CHECK (amount > 0), created_at timestamptz NOT NULL);
-- Secondary indexes are left out on purpose. You add them in the tuning lab.
