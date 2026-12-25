---
title: "Mobile Money and Digital Financial Services"
subtitle: "Document 19. From zero to the language of the business"
---

# How to use this guide

You maintain a platform that moves other people's money. This guide gives you the business language behind the tables and logs. Rules differ by country and by company. Where you see **[CONFIRM]**, ask your compliance, finance or product team for the real value. All examples use a fictional provider and the training database.

# 1. Money and banks in fifteen minutes

**One sentence:** a financial institution keeps promises about money, and its systems must prove each promise.

- **Bank:** takes deposits, gives loans, and is supervised by a regulator (normally the central bank).
- **Microfinance institution (MFI):** offers small loans and savings, often to people without a bank history.
- **Mobile money provider:** gives each customer an electronic account, the **wallet**, connected to a phone number.
- **Payment service provider (PSP):** moves payments for merchants. A **payment gateway** is its technical entrance.
- **Switch:** a central system that carries payments between institutions.

**The main idea: e-money.** When a customer gives 100 in cash to an agent, the wallet shows 100. This is *electronic money*: a promise. For every unit of e-money, the provider must hold real money, normally in a protected **trust account** at a bank.

> **Analogy.** A cloakroom gives you a ticket for your coat. The ticket is e-money. The coat is the money in the trust account. If there are more tickets than coats, somebody will go home cold. Counting tickets and coats every day is called **reconciliation**.

![The participants](../assets/mm_ecosystem.svg)

## Vocabulary

| Term | Simple meaning |
|---|---|
| Wallet | An account inside the platform. It can belong to a customer, merchant, agent or the system itself |
| MSISDN | The full international phone number. Often the user name of the wallet |
| USSD (Unstructured Supplementary Service Data) | The `*123#` menu. It works on simple phones without internet |
| Agent | A shop that changes cash into e-money and back |
| Float | The e-money and cash an agent needs in order to serve customers |
| Super agent, dealer | A larger partner that supplies agents with float |
| Biller | A company that receives bill payments: water, electricity, school |
| Settlement | The real transfer of the money that is owed |
| Suspense account | A temporary place for money whose final destination is not yet known. It must return to zero |
| KYC (Know Your Customer) | Checking who the customer is |
| AML/CFT | Anti-Money Laundering and Combating the Financing of Terrorism |
| STR | Suspicious Transaction Report, sent to the authority by *compliance*, never by operations |
| ARPU | Average Revenue Per User |
| PAR 30 | Portfolio At Risk: loans with a payment more than 30 days late |

# 2. The products

| Product | Customer need | How the provider earns | The usual operational problem |
|---|---|---|---|
| Deposit (cash in) | Put cash into the wallet | Usually free for the customer. The provider *pays* the agent | Agent has no e-float |
| Withdrawal (cash out) | Get cash | Customer fee, shared with the agent | Agent has no cash |
| Transfer (P2P, person to person) | Send money | Fee | Sent to a wrong number |
| Merchant payment | Pay in a shop, often by QR code | Merchant commission | Merchant did not get the notification |
| Bill payment | Pay without a queue | Fee from biller or customer | Paid, but the biller did not update the account |
| Bank transfer | Move money between bank and wallet | Fee, shared with the partner | Partner timeout |
| Digital loan | Small money, quickly | Facilitation fee or interest | Repayment not collected on the due date |
| Airtime, bundles | Top up the phone | Commission | Double top-up after a retry |

## Digital lending

A lending bank or MFI usually provides the money and carries the licence. The platform provides the channel and the data. The life of a loan is: **offer → score → contract → disbursement → instalments → repaid, or late → collection → written off**.

- **Principal** is the amount that was lent. **Total repayable** = principal + interest and fees.
- **Overdue** is a repayment whose date has passed. **Default** is defined by the contract **[CONFIRM]**.
- A *technical* failure in the repayment job makes good customers look late. For this reason, loan jobs are business critical even if no customer calls.

**Practice with real numbers.** In the training data (query Q07), 102 instalments are overdue with ETB 117,180 outstanding: 14 are 1–7 days late, 40 are 8–30 days late, and 48 are more than 30 days late. Which group should a friendly reminder reach first, and why? *(The first. The debt is new, and most of these customers only forgot.)*

# 3. Customers, KYC and limits

Registration connects a person, a phone number and an identity document. Many countries use levels:

| Level (example) | Evidence | Limits |
|---|---|---|
| 1 Basic | Phone number and basic data | Low |
| 2 Standard | Checked identity document | Medium |
| 3 Full | Document, address, sometimes a visit | High |

The training table `mm.customers.kyc_level` uses the same three numbers. The real levels and limits are set by regulation **[CONFIRM]**.

**What this means for maintenance**

- A payment that fails with `LIMIT_EXCEEDED` is normally *correct behaviour*. Do not "repair" it.
- KYC pictures and data are very sensitive. Never copy them into a ticket, chat or test system.
- A blocked wallet can be the result of a legal request. **Never unblock it because a customer or colleague is in a hurry.** The request goes to compliance.
- *Tipping off* means telling a customer that they are under investigation. In many countries it is a crime. The safe sentence is: "I cannot see the reason. The responsible team will contact you."

# 4. Double-entry bookkeeping

**One sentence:** every movement of money has two sides, and both sides are equal.

A **ledger** is the list of all movements. Each transaction creates at least one **debit (D)** and one **credit (C)**. For the provider, a customer's wallet is a *liability*: money it owes to that customer. Therefore:

- **Credit** a customer wallet = its balance goes **up**.
- **Debit** a customer wallet = its balance goes **down**.

This feels wrong at first, because your bank card also says "debit" from the *bank's* point of view. It is the same logic.

**Example: a payment of 200 with a fee of 2, paid by the sender**

| Entry | Account | D | C |
|---|---|---|---|
| 1 | Sender wallet | 200 | |
| 2 | Receiver wallet | | 200 |
| 3 | Sender wallet | 2 | |
| 4 | Fee income account | | 2 |
| | **Total** | **202** | **202** |

If the totals differ, the system has created or destroyed money. This must be impossible.

**Balance or ledger: which one is true?** The stored balance is a convenient copy. The ledger is the evidence. If they differ, investigate (integrity check C2, Document 17). A correction is a new, approved *adjustment entry*. You never change an old entry, in the same way as an accountant never uses an eraser.

**The three equations to remember**

1. Per transaction: debits = credits.
2. Per wallet: stored balance = credits − debits.
3. For the whole provider: total e-money of all wallets = money in the trust account (plus or minus timing differences that are explained).

# 5. Running the business

| Activity | What the business does | What it asks you | Useful SQL (Document 17) |
|---|---|---|---|
| Acquisition | Finds new customers | How many registered, and how many are *active* after 7 days? | Q01, Q02 |
| Activation | Makes the first payment easy | Why does the first transaction fail? | E9 |
| Retention | Keeps customers | Who stopped using the wallet? | Document 25 |
| Merchant development | Signs and trains merchants | Which merchants are quiet? | Q05 |
| Agent network | Places float where people need it | Which agents fail most often? | R6, Document 23 |
| Campaigns | Cashback, bonus | Did it bring new behaviour or only cost money? | Document 25 |
| Lending | Offers and collects loans | How much is overdue? | Q07 |
| Finance | Settles and closes the day | Does everything match? | Q11, C1–C4 |

> **Registered is not active.** 1,000,000 registered wallets with 5% activity are 50,000 customers. Always ask which definition a number uses.

## Risks that an engineer must recognise

- **Social engineering:** a caller pretends to be support and asks for the PIN. *You never ask for a PIN or one-time code.*
- **SIM swap:** a criminal gets a new SIM card for the victim's number. A sign is a new device and a large withdrawal in the same hour.
- **Insider abuse:** a colleague changes a balance or a phone number. This is why there are audit logs and the *four-eyes principle*.
- **Agent fraud:** splitting one large deposit into many to earn more commission.
- **Technical double payment:** a retry without idempotency (Document 20).

If you see a sign of fraud, save the evidence, tell security or compliance, and do not contact the suspect yourself.

# 6. Senior view

- **A technical number becomes useful when it has a business owner.** "Error rate 3%" is technical. "3 of 100 customers cannot pay the school fee today, on the last day of registration" is a decision.
- **Priority follows the calendar.** Salary days, holidays, tax dates and school registration bring peaks. Keep a business calendar beside the change calendar, and do not deploy before a peak.
- **Availability has a price in both directions.** Estimate: transactions per hour × average fee = direct loss. Then add complaints, lost trust and possible penalties. Say clearly that the second part is an estimate.
- **Segregation of duties is a protection for you.** If you cannot change a balance, nobody can accuse you of it.

# 7. Revise and prove it

**Memory: the five Rs of a payment platform:** *Register, Route, Record, Reconcile, Report.*

**Interview questions with reasoning**

1. *Why is a customer wallet a liability?* The provider owes this money. If the customer asks for cash, it must pay. For this reason a credit increases the wallet.
2. *Total e-money is higher than the trust account. What now?* Do not change data. First check timing: money in transit and cut-off times. Then look for duplicates and manual changes. An unexplained difference goes to Finance and risk immediately, because customer money is not covered.
3. *A manager wants you to raise the limit of one VIP customer in the database.* I explain that limits are a regulatory control, and I give the approved path. A direct change would bypass the audit trail and could break the licence conditions.
4. *What is the difference between authorisation, clearing and settlement?* Authorisation: may this payment happen? Clearing: exchange and match the records. Settlement: the money moves between institutions.

**Practice.** (1) Write the ledger entries for a withdrawal of 500 with a customer fee of 10, of which the agent receives 6. (2) A deposit is recorded in the wallet, but the agent took no cash. Who loses? (3) Which equation of chapter 4 finds a manual balance change?

*Answers:* (1) Customer D 500, agent C 500; customer D 10, fee income C 10; fee income D 6, agent commission C 6. Total 516 = 516. (2) The agent: the e-float is gone and there is no cash for it. (3) The second.

**Assessment.** Explain to a colleague, in five minutes and without notes, how 100 in cash becomes a school payment and finally arrives in the school's bank account. Name each participant, each ledger entry and each control. *Evidence:* a recording or a drawing.

# References

- GSMA, Mobile Money programme: <https://www.gsma.com/mobilemoney>
- National Bank of Ethiopia, directives for payment instruments (an example of a regulator): <https://nbe.gov.et>
- Financial Action Task Force, recommendations on customer due diligence: <https://www.fatf-gafi.org>

These pages were not opened while writing. Check the current rules with your compliance team.
