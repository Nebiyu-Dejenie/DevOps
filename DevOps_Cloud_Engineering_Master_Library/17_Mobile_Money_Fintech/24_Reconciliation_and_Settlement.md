---
title: "Financial Transaction Reconciliation and Settlement"
subtitle: "Document 24. Prove that every unit of money is where it should be"
---

# 1. The idea

**One sentence:** reconciliation compares two independent records of the same money, and settlement pays what the comparison proves.

> **Analogy.** You and a friend share expenses. At the end of the month you compare your two lists before anybody pays. The comparison is reconciliation. The payment is settlement. If you pay first, you will argue later.

**Why is it needed if the software is correct?** Because two companies have two databases, and one network between them. A message can get lost *after* the partner has paid. No program can remove this problem completely. Reconciliation finds it.

![The daily cycle](../assets/mm_recon.svg)

## Vocabulary

| Term | Meaning |
|---|---|
| Business date | The accounting day. It can differ from the calendar day |
| Cut-off | The moment when a business day closes |
| Matched | Same reference, amount and final status on both sides |
| Exception, break | An item that does not match |
| Ageing | How long an exception has been open |
| Gross / net | Before / after commission and fees |
| Nostro account | "Our account at your bank" |
| Adjustment | A new, approved entry that corrects a difference |
| T+1 | Settlement one day after the transaction day |

# 2. Three levels of reconciliation

| Level | Compare | Finds | Owner (example) |
|---|---|---|---|
| 1. Internal | Transactions ↔ ledger ↔ stored balances | Software faults, manual changes | Platform team, Finance |
| 2. Partner | Our transactions ↔ partner file | Lost answers, duplicates, wrong amounts | Reconciliation team |
| 3. Bank | Settlement instructions ↔ bank statement | Payments not executed, wrong account, bank fees | Finance |

A platform is only safe when **all three** are done. A perfect partner match does not find a wallet that somebody changed by hand.

# 3. The daily procedure

| Step | What to do | Check |
|---|---|---|
| 1 | Close the business day at the agreed cut-off | Both sides use the same time zone and the same cut-off |
| 2 | Receive the partner file through a protected channel (SFTP or API) | File name, date, checksum or signature, not received before |
| 3 | Check the file *before* loading | Number of records and total equal the trailer or control record. An empty file is an incident |
| 4 | Load it as received, into its own table | Never "repair" the partner's file |
| 5 | Match | First by reference, then compare status and amount |
| 6 | Classify and assign each exception | An owner and a date for each one |
| 7 | Correct through the approved function | Four eyes, with evidence |
| 8 | Run it again | Exceptions are closed, not hidden |
| 9 | Settle and compare the bank statement | The amount arrived |

**Idempotent loading.** If the job runs twice, the result must be the same. Put a UNIQUE rule on (partner, business date, file name) and load in one database transaction.

# 4. The exception matrix

This table is the heart of the subject. Learn to say the *risk* of each line: who has the money now?

| Ours | Partner | Meaning | Who has the money? | Safe next action |
|---|---|---|---|---|
| SUCCESS | SUCCESS | Matched | The receiver | Settle |
| SUCCESS | missing | The partner does not know it | We hold it. The customer thinks it was paid | Ask the partner, then approved reversal |
| SUCCESS | FAILED | Contradiction | We hold it | Confirm, then approved reversal |
| FAILED | SUCCESS | **We lose money** | The receiver has it. Our customer was not charged | Finance decides: book or recover |
| PENDING | SUCCESS | The answer was lost | The receiver. Our customer's money waits in suspense | Complete it with the approved function |
| PENDING | missing | Perhaps it never arrived | Suspense | Written status from the partner, then release |
| missing | SUCCESS | **Unknown payment** | The receiver | High priority: lost record or fraud |
| SUCCESS 219 | SUCCESS 220 | Different amounts | One side is wrong | Compare the original request |
| two records | one record | Possible double charge | We hold too much | Refund process |

> **A timeout is not a failure.** If you release the customer's money after a timeout and the partner did pay, the company has paid twice. For this reason the demo API in Document 20 keeps the status PENDING.

# 5. Lab R1: reconcile seven days

**Objective:** find and classify every difference between the platform and the partner bank.
**Needs:** the training database (Document 17) and Python 3. **Changes nothing:** all database access is read-only. **Cleanup:** delete the three CSV files.

```bash
cd 17_Mobile_Money_Fintech/labs/reconciliation
psql -X -d mm_training -f export_ours.sql          # writes ours.csv and partner.csv
python3 reconcile.py ours.csv partner.csv exceptions.csv; echo "exit code $?"
```

**Tested output:**

```
ours     records   374   success   191   value    93,156.00
partner  records   206   success   206   value   102,727.00

exception               items        value
COMPLETE_PENDING           10     6,924.00
PAID_BUT_FAILED_HERE        7     2,993.00
UNKNOWN_PENDING             6     3,798.00
MISSING_AT_PARTNER          5     1,850.00
AMOUNT_DIFFERS              4     1,222.00
MISSING_HERE                3     1,500.00

35 exceptions written to exceptions.csv
exit code 2
```

## Explain the difference with a bridge

The totals differ by 102,727 − 93,156 = **9,571**. "35 exceptions" is not an explanation. A *bridge* is:

| From our success total to the partner's total | ETB |
|---|---|
| Our successful transfers | 93,156 |
| + paid by the partner, still pending here | + 6,924 |
| + paid by the partner, failed here | + 2,993 |
| + paid by the partner, unknown here | + 1,500 |
| − success here, missing at the partner | − 1,850 |
| + net difference of the four wrong amounts | + 4 |
| **Partner total** | **102,727** |

The bridge closes to zero, so *every* unit is explained. This is the standard you should ask for each day. Note that `UNKNOWN_PENDING` does not appear: it is in neither success total, but it still needs an answer.

**Troubleshooting**

| Problem | Likely reason |
|---|---|
| Almost nothing matches | Different reference format: spaces, leading zeros, a prefix |
| Exceptions only around midnight | Different cut-off or time zone |
| Everything matches, the total differs | Duplicate lines, or a filter on one side |
| `no data. An empty file is an incident` | The partner's export failed. Do not mark the day as reconciled |

**Enterprise use:** the same logic runs as a scheduled job, stores each exception in a table with its history, and sends an alert when the *value* or the *age* passes a limit.

# 6. Settlement

**Net settlement for a merchant = successful payments − refunds − commission.**

Example: payments 10,000, refunds 300, commission 1% on 10,000 = 100. Net = **9,600**. *Is commission also returned for a refund?* This is a contract question **[CONFIRM]**.

```sql
-- Are the settlement rows correct and complete for yesterday? (training data)
SELECT business_date, status, count(*), sum(net_amount) AS net
FROM   mm.settlements WHERE business_date >= mm.training_today() - 3
GROUP  BY 1, 2 ORDER BY 1 DESC, 2;
```

**Tested output:**

```
 business_date | status  | count |    net    
---------------+---------+-------+-----------
 2026-06-29    | PENDING |    78 | 109458.34
 2026-06-28    | SETTLED |    78 |  98525.78
 2026-06-27    | SETTLED |    74 |  96570.57
```

On 30 June, a PENDING settlement for the 29th is normal with T+1. On 1 July it would be late. **The status alone says nothing. Status plus age does.**

**Checks before the payment file leaves**

1. Sum of settlement rows = sum of matched payments (integrity check C4 finds two wrong rows in the training data).
2. No merchant has two rows for one business date. A UNIQUE rule enforces it.
3. Bank account changes of the last days were confirmed by a second channel. Criminals like to change account numbers.
4. Two people release the file. The person who prepares it does not approve it.
5. The same file cannot be sent twice.

# 7. Refund, reversal, chargeback, adjustment

| Word | Started by | What happens |
|---|---|---|
| Reversal | Provider | Undo a transaction with the opposite entries. Allowed only once |
| Refund | Merchant | A new payment back to the customer. It can be partial |
| Dispute | Customer | A case is opened. The status of the transaction does not change yet |
| Chargeback | Card issuer or scheme | The money is taken back by the rules of the card network |
| Adjustment | Finance | Corrects a proven difference, with approval |

**All of them add entries. None of them deletes or changes an old one.**

# 8. Senior view: control design

- **Measure ageing, not only number.** Ten exceptions from today are normal. One exception that is 40 days old is a control failure.
- **Suspense accounts must have an owner.** Report their balance daily. A suspense balance that only grows hides a fault.
- **Automate matching, not judgement.** A rule can safely complete "PENDING here, SUCCESS there, same amount". A rule must not book "missing here".
- **Set tolerance on paper.** If Finance accepts rounding up to 0.01, write it into the procedure. Without a written rule, engineers begin to invent one.
- **Protect the file.** Use SFTP with keys, or a signature. A partner file is an instruction to pay.

# 9. Revise and prove it

**Memory: C-M-C-C.** *Collect, Match, Classify, Correct.*

**Interview questions with reasoning**

1. *10 transfers are pending here and successful at the partner. Can you run an UPDATE?* No. The update would change the status without the ledger entries, the notification and the audit trail. I use the approved completion function, or ask for a controlled correction with two approvals, and then I reconcile again.
2. *The partner says, "Our file is always right."* A file is evidence, not truth. I compare single references, request times and the partner's own transaction number. If necessary, we use the bank statement as a third source.
3. *How do you reconcile 20 million rows?* Load both sides into tables with an index on the reference, partition by business date, and use a full join in the database. Compare hashes or totals per hour first, so that only the hours with differences need details.

**Practice.** (1) Which exception has the highest risk for the company, and which for the customer? (2) Payments 5,000, one refund of 200, commission 2% on payments, not returned for refunds: net? (3) Why must the partner file never be edited?

*Answers:* (1) Company: failed here but paid by the partner, or unknown payments. Customer: success here but missing at the partner. (2) 5,000 − 200 − 100 = 4,700. (3) It is evidence, and after a change nobody can prove what was received.

**Assessment (90 min, no notes).** Write your own SQL for the matrix, produce the bridge for a period your colleague chooses, and write a half-page report for Finance with three actions, owners and dates. *Pass:* the bridge closes to zero.

# References

- PostgreSQL documentation, joins between tables: <https://www.postgresql.org/docs/16/tutorial-join.html>
- Document 17 (integrity checks), Document 20 (idempotency), Document 23 (runbooks 19 and 20)
