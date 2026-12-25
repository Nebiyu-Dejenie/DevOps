-- Core training tables for MySQL 8. The database name is fixed, so nothing else is touched.
DROP DATABASE IF EXISTS mm_training;
CREATE DATABASE mm_training CHARACTER SET utf8mb4;
USE mm_training;
CREATE TABLE customers (
  customer_id BIGINT PRIMARY KEY, msisdn VARCHAR(15) NOT NULL UNIQUE, full_name VARCHAR(100) NOT NULL,
  kyc_level TINYINT NOT NULL, region VARCHAR(30) NOT NULL, status VARCHAR(10) NOT NULL, registered_at DATETIME NOT NULL) ENGINE=InnoDB;
CREATE TABLE wallets (
  wallet_id BIGINT PRIMARY KEY, owner_type VARCHAR(10) NOT NULL, customer_id BIGINT NULL, merchant_id BIGINT NULL, agent_id BIGINT NULL,
  currency CHAR(3) NOT NULL, balance DECIMAL(18,2) NOT NULL, status VARCHAR(10) NOT NULL, opened_at DATETIME NOT NULL,
  FOREIGN KEY (customer_id) REFERENCES customers(customer_id), CHECK (owner_type = 'SYSTEM' OR balance >= 0)) ENGINE=InnoDB;
CREATE TABLE transactions (
  txn_id BIGINT PRIMARY KEY, external_ref VARCHAR(30) NOT NULL UNIQUE, idempotency_key VARCHAR(40) NOT NULL UNIQUE,
  txn_type VARCHAR(20) NOT NULL, channel VARCHAR(12) NOT NULL, src_wallet_id BIGINT NOT NULL, dst_wallet_id BIGINT NOT NULL,
  amount DECIMAL(18,2) NOT NULL, fee DECIMAL(18,2) NOT NULL, status VARCHAR(10) NOT NULL, failure_code VARCHAR(30) NULL,
  created_at DATETIME NOT NULL, completed_at DATETIME NULL,
  FOREIGN KEY (src_wallet_id) REFERENCES wallets(wallet_id), FOREIGN KEY (dst_wallet_id) REFERENCES wallets(wallet_id)) ENGINE=InnoDB;
CREATE TABLE ledger_entries (
  entry_id BIGINT PRIMARY KEY, txn_id BIGINT NOT NULL, wallet_id BIGINT NOT NULL, direction CHAR(1) NOT NULL,
  amount DECIMAL(18,2) NOT NULL, created_at DATETIME NOT NULL,
  FOREIGN KEY (txn_id) REFERENCES transactions(txn_id), FOREIGN KEY (wallet_id) REFERENCES wallets(wallet_id)) ENGINE=InnoDB;
