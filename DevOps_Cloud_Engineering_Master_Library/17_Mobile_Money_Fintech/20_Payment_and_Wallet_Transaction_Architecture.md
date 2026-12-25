---
title: "Mobile Payment and Wallet Transaction Architecture"
subtitle: "Document 20. How a payment works inside, and why it must never happen twice"
---

# How to use this guide

Read Document 19 first. Chapters 1–4 give the ideas, chapter 5 lets you run a real small wallet API, and chapter 6 describes 15 transactions with the same 12 points. The architecture is a **fictional, vendor-neutral** example. It does not describe the internal systems of any company. API paths in chapter 6 are illustrative. Chapter 5 is tested.

# 1. The platform on one page

![A generic mobile money platform](../assets/mm_platform.svg)

| Component | Job | If it fails, the customer sees |
|---|---|---|
| API gateway | One controlled entrance: TLS, limits, routing | Nothing works in the app |
| Authentication | Proves who is calling, gives a token | Login fails, running sessions may continue |
| Payment service | Controls the steps of a payment | Payments fail, balance still visible |
| Wallet and ledger | The only place that changes money | Payments fail |
| Limits and fraud rules | Says yes or no | Everything refused, or (worse) everything allowed |
| Message queue | Keeps work that can happen a little later | SMS arrives late |
| Partner connector | Speaks the partner's language | Only bank transfers or bills are affected |
| Database | Memory of the platform | Everything fails |
| Cache (optional, for example Redis) | Fast copies: sessions, price tables | Slower, or sessions lost |

**The rule of two worlds.** Everything needed for the money happens *synchronously*, in one database transaction. Everything else (SMS, reports, points) happens *asynchronously*, through the queue. A slow SMS provider must never block a payment.

# 2. The life of a transaction

![Status model](../assets/mm_states.svg)

| Status | Exact meaning | Is money moved? | What support says |
|---|---|---|---|
| PENDING | The final result is unknown | It may be reserved or in suspense | "Please do not repeat it. We will confirm by ..." |
| SUCCESS | Booked and final | Yes | "It was completed at 18:49, reference ..." |
| FAILED | Final, not executed | No, or released | "It was not executed. You can try again." |
| REVERSED | Executed, and later undone by opposite entries | Yes, and back | "The amount was returned on ..." |
| Disputed | The customer disagrees. A *case*, not a status of the money | Unchanged | "Your case number is ..." |

**Rules for status changes:** a final status never goes back to PENDING. FAILED never becomes SUCCESS without a new, approved transaction. Every change has a time and an author.

# 3. Four promises that protect money

## 3.1 Atomicity and consistency

Debit, credit and status change belong together. The database transaction makes them one unit: all or nothing (ACID, Document 17).

## 3.2 Idempotency

**One sentence:** an operation is idempotent if repeating it does not change the result again.

> **Analogy.** The button of a lift. You can press it five times, and still one lift comes. "Give me cash" is not idempotent, unless the machine recognises your request number.

The phone sends a payment, and the network breaks. Did it work? The phone cannot know, so it must ask again. Therefore:

1. The app creates a random **idempotency key** for each *payment attempt of the customer*, not for each HTTP request.
2. Every retry uses the same key.
3. The server stores the key in a column with a **UNIQUE** constraint. The database decides who is first, even if two requests arrive in the same millisecond.
4. A repeated key returns the first result. The same key with different content is an error.

**Common mistake:** "SELECT to see if the key exists, and then INSERT". Two simultaneous requests both see nothing, and both pay. Only the constraint is safe.

## 3.3 Never lose the unknown

A timeout means *unknown*. The status stays PENDING until somebody proves the result: a status query, a callback, or the reconciliation file.

## 3.4 Audit trail

Who, what, when, from where, old and new value. The log must be protected against the people whose actions it records.

# 4. The API

**API (Application Programming Interface):** an agreed way for programs to talk. The usual form is REST over HTTPS with JSON.

| HTTP code | Meaning in a payment | May the client repeat it? |
|---|---|---|
| 200, 201 | Known result. *Read the status in the body: it can be FAILED* | Not necessary |
| 202 | Accepted, not finished | No. Ask for the status |
| 400, 422 | The request is wrong | No. Correct it |
| 401, 403 | Not logged in, not allowed | After a new login |
| 409 | Conflict with the current state | No. Read the state |
| 429 | Too many requests | Later, with pauses |
| 500, 502, 503, 504 | Server or partner problem. **The payment may exist** | Yes, with the **same** key |

**Callback (webhook):** the partner calls *you* when the result is ready. Three rules: verify the signature, accept repeated deliveries, and never overwrite a different final status.

**Retry with pauses:** 1 s, 2 s, 4 s, 8 s, plus a small random time. Thousands of phones that retry at the same second are an attack on your own system.

**Circuit breaker:** after many errors, stop calling the partner for a short time and answer immediately. The queue stays short, and other payments continue.

# 5. Lab P1: run a small wallet platform

**Objective:** see idempotency, double entry, suspense, a partner timeout and a callback with your own eyes.
**Files:** `labs/wallet_api/`. **Needs:** PostgreSQL, Python 3, `pip install -r requirements.txt`.
**Safety:** the API has no user login. It listens only on 127.0.0.1. Never put it on a public network.

## 5.1 Start it

```bash
cd 17_Mobile_Money_Fintech/labs/wallet_api
createuser -P wallet                                   # choose a lab password
createdb -O wallet wallet_training
read -rs -p 'Lab password: ' PGPASSWORD; export PGPASSWORD    # not visible, not in the shell history
export DATABASE_URL='postgresql://wallet@127.0.0.1/wallet_training'
psql "$DATABASE_URL" -f schema.sql -f seed.sql
MODE=timeout python3 partner_simulator.py &            # a partner that answers too late
export CALLBACK_SECRET=lab PARTNER_URL=http://127.0.0.1:8086 PARTNER_TIMEOUT=1
python3 wallet_api.py
```

## 5.2 Pay, and pay "again"

**Tested output** (dates shortened):

```
$ curl -X POST /v1/transactions -H 'Idempotency-Key: demo-1' -d '{"src":100,"dst":200,"amount":"25.50"}'
{"ref": "TX261225294CB46E96", "kind": "P2P", ..., "status": "SUCCESS", "failure_code": null, ...}
[HTTP 201]
--- the same request again
{"ref": "TX261225294CB46E96", "kind": "P2P", ..., "status": "SUCCESS", "failure_code": null, ...}
[HTTP 200]
--- the same key, but amount 99.00
{"error": "KEY_REUSED", "message": "This key was used for a different request"}
[HTTP 422]
```

The second answer has the **same reference**. The customer paid once.

## 5.3 The partner does not answer

```
$ curl -X POST /v1/transactions -H 'Idempotency-Key: demo-2' -d '{"kind":"BANK_TRANSFER","src":100,"amount":"40"}'
{"ref": "TX2612253DD5C35504", ..., "status": "PENDING", "completed_at": null}
[HTTP 202]
$ curl /v1/wallets/100
{"wallet_id": 100, "balance": "878.00", "status": "ACTIVE"}
```

The 40 have left the wallet, but they are not lost: they wait in the suspense wallet 9. Now the partner sends a signed callback with `FAILED`, and the ledger shows the complete story:

```
        ref         | wallet_id | direction | amount 
--------------------+-----------+-----------+--------
 TX2612253DD5C35504 |       100 | D         |  40.00
 TX2612253DD5C35504 |         9 | C         |  40.00
 TX2612253DD5C35504 |         9 | D         |  40.00
 TX2612253DD5C35504 |       100 | C         |  40.00
```

The balance is 918.00 again. **Nothing was deleted.** An auditor can read what happened.

## 5.4 Run the tests

```bash
DATABASE_URL=... python3 -m unittest -v test_wallet_api      # deletes and recreates the demo tables
```

Ten tests passed on PostgreSQL 16. Three are worth reading: ten simultaneous retries pay once, 30 crossing transfers do not deadlock, and after *every* test the books must balance.

## 5.5 A real bug from this lab

The first version of the API locked the wallets in a fixed order and still failed in the crossing test:

```
ERROR:  deadlock detected
DETAIL:  Process 15659 waits for ShareLock on transaction 1134; blocked by process 15658.
 Process 15659: SELECT ... FROM wallets WHERE wallet_id = ANY(ARRAY[100,101]) ORDER BY wallet_id FOR UPDATE
 Process 15658: SELECT ... FROM wallets WHERE wallet_id = ANY(ARRAY[101,100]) ORDER BY wallet_id FOR UPDATE
```

**Why?** The `INSERT INTO transactions` came first. Its foreign keys to `wallets` silently take a `FOR KEY SHARE` lock on both wallet rows. Two requests both held this shared lock, and then both asked for the exclusive `FOR UPDATE`. Each waited for the other.

**The correction:** `FOR NO KEY UPDATE`. It protects the balance in the same way, but it does not conflict with foreign-key checks, because the key does not change.

**Lesson:** a correct idea ("fixed order") is not a proof. A test with real parallel requests is.

**Troubleshooting:** `DATABASE_UNAVAILABLE` → is PostgreSQL running, and is the password correct? `BAD_SIGNATURE` → the signature must be calculated from exactly the same bytes as the body. **Cleanup:** stop both programs, `dropdb wallet_training`, `dropuser wallet`.

**Enterprise use:** the same patterns appear in every payment platform. In interviews, draw chapter 5.3 on paper.

# 6. Fifteen transactions, twelve points each

Read one per day. Cover the right column and explain each point aloud.

## 1. Wallet registration

| Point | Wallet registration |
|---|---|
| Business purpose | Create an account that can hold e-money |
| Customer interaction | Enters the phone number, confirms an SMS code, chooses a PIN |
| Application workflow | Validates the number format, never stores the PIN |
| Backend processing | Checks that the number is new, creates customer and wallet in one transaction |
| API communication | POST /customers with an idempotency key; SMS provider |
| Database operations | INSERT customers, wallets, audit_logs |
| Status | PENDING_VERIFICATION → ACTIVE (illustrative names) |
| Financial records | None. The balance starts at 0 |
| Security controls | One-time code with expiry and attempt limit; PIN stored only as a slow hash or in an HSM |
| Monitoring | Started against completed registrations, SMS delivery time |
| Error handling | SMS late: allow a new code, limit the number of codes |
| Reconciliation | Wallets without a customer, customers without a wallet |

## 2. Customer onboarding (KYC)

| Point | Customer onboarding (KYC) |
|---|---|
| Business purpose | Know the customer and set the limits |
| Customer interaction | Sends an identity document and a photo |
| Application workflow | Checks picture quality, uploads over TLS |
| Backend processing | Compares the data, screens lists, gives a level |
| API communication | Identity or KYC provider, often asynchronous |
| Database operations | UPDATE kyc_level through the service, INSERT audit_logs |
| Status | SUBMITTED → APPROVED or REJECTED |
| Financial records | None. Limits change |
| Security controls | Encryption, few people with access, retention period |
| Monitoring | Waiting time, share of rejections |
| Error handling | Provider down: keep the case in a queue, do not approve automatically |
| Reconciliation | Levels in the platform against decisions in the KYC system |

## 3. Deposit (cash in)

| Point | Deposit (cash in) |
|---|---|
| Business purpose | Change cash into e-money |
| Customer interaction | Gives cash and phone number to an agent, receives an SMS |
| Application workflow | The *agent* app starts the request |
| Backend processing | Checks agent float and customer limit, then books |
| API communication | POST /deposits from the agent app |
| Database operations | transactions, deposits, 2 ledger entries, 2 balances |
| Status | PENDING → SUCCESS or FAILED |
| Financial records | Agent D, customer C |
| Security controls | Agent login on a known device, amount limits, splitting rules |
| Monitoring | Success rate per agent, float level |
| Error handling | No answer in the agent app: check the status before a second try |
| Reconciliation | Agent cash count against e-float |

## 4. Withdrawal (cash out)

| Point | Withdrawal (cash out) |
|---|---|
| Business purpose | Change e-money into cash |
| Customer interaction | Asks for the amount, confirms with the PIN |
| Application workflow | Shows agent name and fee before the PIN |
| Backend processing | Checks balance *including the fee*, books, then confirms to the agent |
| API communication | POST /withdrawals |
| Database operations | transactions, withdrawals, transaction_fees, ledger |
| Status | PENDING → SUCCESS or FAILED |
| Financial records | Customer D amount + fee, agent C, fee income C |
| Security controls | PIN, one-time code for large amounts, SIM-swap check |
| Monitoring | Large withdrawals after a device change |
| Error handling | The agent gives cash only after SUCCESS on *their* screen |
| Reconciliation | Agent balance, fee and commission totals |

## 5. Wallet-to-wallet transfer

| Point | Wallet-to-wallet transfer |
|---|---|
| Business purpose | Send money to a person |
| Customer interaction | Enters number and amount, *checks the receiver's name*, enters the PIN |
| Application workflow | Shows name and fee, sends one key per attempt |
| Backend processing | Locks both wallets in a fixed order, checks, books |
| API communication | POST /transfers with Idempotency-Key |
| Database operations | transactions, transfers, ledger, balances in ONE database transaction |
| Status | SUCCESS or FAILED, normally within a second |
| Financial records | Sender D, receiver C, fee |
| Security controls | PIN, daily limit, fraud rules |
| Monitoring | p95 time, failure codes |
| Error handling | Retry with the *same* key |
| Reconciliation | Internal check C1–C3 |

## 6. Merchant payment

| Point | Merchant payment |
|---|---|
| Business purpose | Pay for goods |
| Customer interaction | Scans a QR code or enters a till number |
| Application workflow | Reads the QR code, shows the merchant name |
| Backend processing | Checks that the merchant is active, books, notifies the merchant |
| API communication | POST /payments, webhook to the merchant |
| Database operations | transactions, payments, ledger |
| Status | SUCCESS → REFUNDED in part or in full, if supported |
| Financial records | Customer D, merchant C. Commission now or at settlement |
| Security controls | Signed QR code or name display, signed webhook |
| Monitoring | Success per merchant, webhook delay |
| Error handling | Webhook failed: repeat with growing pauses, offer a status query |
| Reconciliation | Merchant sales list against payments, then settlement |

## 7. Bill payment

| Point | Bill payment |
|---|---|
| Business purpose | Pay a utility or school |
| Customer interaction | Enters the bill number, sees name and amount |
| Application workflow | Asks for the bill before it asks for money |
| Backend processing | Validates at the biller, books, informs the biller |
| API communication | Biller: GET bill, POST payment |
| Database operations | transactions, payments.bill_ref, ledger |
| Status | PENDING until the biller confirms |
| Financial records | Customer D, biller or suspense C |
| Security controls | Masked bill data, limits |
| Monitoring | Failures per biller |
| Error handling | Biller does not answer: PENDING, never a second payment |
| Reconciliation | Daily biller file |

## 8. Bank transfer

| Point | Bank transfer |
|---|---|
| Business purpose | Move money between wallet and bank |
| Customer interaction | Chooses bank and account, confirms the name |
| Application workflow | Shows 'in process' honestly |
| Backend processing | Debits the wallet to *suspense*, commits, then calls the bank |
| API communication | Connector to bank or switch, callback with signature |
| Database operations | transactions, transfers, ledger with suspense |
| Status | PENDING → SUCCESS or FAILED |
| Financial records | Customer D, suspense C. Later suspense D, bank position C, or back |
| Security controls | Mutual TLS or signature, allowed addresses, limits |
| Monitoring | Timeout rate, age of pending items |
| Error handling | Timeout = unknown. Query the status, then reconcile |
| Reconciliation | Partner file, Document 24 |

## 9. Loan disbursement

| Point | Loan disbursement |
|---|---|
| Business purpose | Pay out an approved loan |
| Customer interaction | Reads the terms, accepts, enters the PIN |
| Application workflow | Shows the total to repay and the dates |
| Backend processing | Scores, creates contract and schedule, books |
| API communication | Credit scoring, lender |
| Database operations | loan_accounts, loan_repayments, transactions, ledger |
| Status | APPROVED → DISBURSED |
| Financial records | Lender position D, customer C |
| Security controls | Consent, evidence of accepted terms, one active loan rule |
| Monitoring | Approvals per hour, disbursement failures |
| Error handling | Contract exists but no money: do not create a second loan |
| Reconciliation | Lender's list of loans |

## 10. Loan repayment

| Point | Loan repayment |
|---|---|
| Business purpose | Collect the instalment |
| Customer interaction | Pays, or accepts automatic collection |
| Application workflow | Shows the open amount |
| Backend processing | Nightly job takes the due amount, also in part, by the contract rule |
| API communication | Usually internal, plus the lender's API |
| Database operations | loan_repayments.amount_paid, transactions, ledger |
| Status | DUE → PARTLY PAID → PAID or OVERDUE |
| Financial records | Customer D, lender position C |
| Security controls | Only by contract; protect a minimum balance if required **[CONFIRM]** |
| Monitoring | Job finished? Number of instalments due against processed |
| Error handling | Job stopped in the middle: restart must not collect twice |
| Reconciliation | Open instalments against the lender's file |

## 11. Transaction fee

| Point | Transaction fee |
|---|---|
| Business purpose | Pay for the service |
| Customer interaction | Sees the fee *before* the PIN |
| Application workflow | Shows the fee that the server calculated |
| Backend processing | Uses the price table with valid-from dates |
| API communication | Price service or table |
| Database operations | transaction_fees, ledger |
| Status | Same as its transaction |
| Financial records | Payer D, fee income C, then commission |
| Security controls | Price changes need approval and a second person |
| Monitoring | Fee per transaction against the expected value |
| Error handling | Wrong price table: stop, estimate the number affected, refund by an approved batch |
| Reconciliation | Fee ledger against finance system (Q08) |

## 12. Reversal

| Point | Reversal |
|---|---|
| Business purpose | Undo a wrong transaction |
| Customer interaction | Calls support with the reference |
| Application workflow | Support tool, not the customer app |
| Backend processing | Checks that the original is SUCCESS and not reversed, and that the receiver has funds |
| API communication | POST /transactions/{ref}/reverse |
| Database operations | New transaction, UNIQUE link to the original, ledger |
| Status | Original → REVERSED |
| Financial records | The opposite entries |
| Security controls | Two people, reason code, limit |
| Monitoring | Reversals per employee and day |
| Error handling | Receiver already spent the money: dispute process |
| Reconciliation | Every reversal has exactly one original |

## 13. Refund

| Point | Refund |
|---|---|
| Business purpose | Merchant gives money back |
| Customer interaction | Returns the goods |
| Application workflow | Merchant app or portal |
| Backend processing | Checks refunded total ≤ original amount |
| API communication | POST /payments/{ref}/refunds |
| Database operations | New transaction linked to the payment |
| Status | New transaction: SUCCESS |
| Financial records | Merchant D, customer C |
| Security controls | Merchant role, limits |
| Monitoring | Refund rate per merchant |
| Error handling | Not enough merchant balance: take it from the next settlement, if the contract allows |
| Reconciliation | Included in the net settlement |

## 14. Settlement

| Point | Settlement |
|---|---|
| Business purpose | Pay partners and merchants what is owed |
| Customer interaction | The merchant sees 'paid to bank' |
| Application workflow | Portal shows gross, commission and net |
| Backend processing | End-of-day job sums matched payments and creates the payment file |
| API communication | Bank file or API |
| Database operations | settlements, ledger |
| Status | PENDING → SETTLED or REJECTED |
| Financial records | Merchant wallet D, bank position C |
| Security controls | Two approvals, protected account data, file signature |
| Monitoring | Finished before the cut-off? Total against yesterday |
| Error handling | Rejected account: hold, correct the data with evidence |
| Reconciliation | Bank statement |

## 15. Reconciliation

| Point | Reconciliation |
|---|---|
| Business purpose | Prove that both sides agree |
| Customer interaction | None |
| Application workflow | Internal tool |
| Backend processing | Loads files, matches, classifies |
| API communication | SFTP or API |
| Database operations | reconciliation_records, exceptions |
| Status | OPEN → ASSIGNED → CLOSED |
| Financial records | Only approved adjustments |
| Security controls | Read-only matching job, four eyes for corrections |
| Monitoring | Exceptions by value and age |
| Error handling | File missing: alert, do not close the day |
| Reconciliation | This *is* the reconciliation |


# 7. Senior view: scale and design decisions

- **The hot wallet.** One large merchant receives 500 payments per second. Every payment locks the same row, so they wait in a line. Solutions: write only ledger entries and sum the balance later, or split the wallet into several sub-wallets. The price is a balance that is a few seconds old. For a *receiving* wallet this is acceptable. For a *paying* wallet it is not.
- **Do not hold a database lock while you call a partner.** The demo commits first and calls afterwards. If you call inside the transaction, a slow partner uses all your database connections, and *every* product stops.
- **Outbox pattern.** "Commit to the database and send to the queue" are two systems. If the program stops between them, the message is lost. Write the message into an `outbox` table in the same transaction, and let a separate worker send it.
- **Saga.** When several services must act, each step has a compensating step. Reserve, pay, confirm. If "pay" fails, release.
- **Balance reads from a replica** can show an old balance. After a payment, read from the primary, or the customer believes the payment failed and pays again.
- **Capacity.** Plan for the peak minute, not for the average day. If 60% of the daily volume comes in 4 hours, 1,000,000 transactions per day mean about 42 per second on average in these hours, and perhaps three times more in the peak minute. Measure your own shape.

# 8. Revise and prove it

**Memory: I-A-L-U.** *Idempotent, Atomic, Ledger, Unknown stays pending.*

**Interview questions with reasoning**

1. *Two identical requests arrive in the same millisecond. What happens?* Both try to insert the same key. The UNIQUE index lets one continue, and the second waits for the first to commit. Then it finds the existing row and returns the same result. In our lab, nine of ten requests got the stored answer.
2. *The app shows an error, but the money is gone. Explain it to a developer.* The server completed the payment, but the answer was lost. The app must ask for the status with its key and may not show "failed" after a timeout.
3. *Why not use a distributed transaction across the bank and our database?* The partner's system is not under our control, and locks would stay open during every network problem. We accept a short time of uncertainty, make it visible as PENDING, and close it by reconciliation.

**Practice.** (1) Which HTTP codes need the same key in a retry? (2) Where is the money during PENDING in the lab? (3) Why is the PIN not in this document's API?

*Answers:* (1) Timeouts and 5xx. (2) In suspense wallet 9. (3) The demo has no login. A real system never receives or logs a PIN in clear text.

**Assessment.** Break the lab yourself: remove the UNIQUE constraint in a copy of the database and repeat the ten-request test. Explain the result with the ledger. Then draw the complete flow of a bank transfer with timeout, and defend each arrow for ten minutes.

# References

- PostgreSQL 16, explicit locking (row-level lock modes): <https://www.postgresql.org/docs/16/explicit-locking.html> (opened)
- RFC 9110, HTTP semantics (idempotent methods, status codes): <https://www.rfc-editor.org/rfc/rfc9110>
- OWASP API Security: <https://owasp.org/www-project-api-security/>
