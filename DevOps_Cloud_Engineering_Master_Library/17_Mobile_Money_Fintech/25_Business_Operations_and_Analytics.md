---
title: "Mobile Money Business Operations and Performance Analytics"
subtitle: "Document 25. Speak the language of the business and support it with data"
---

# How to use this guide

Document 22 teaches the techniques. This document teaches the **questions**: customers, merchants, agents, campaigns, revenue. All numbers come from the synthetic training database (`labs/business_queries.sql`, tested on PostgreSQL 16). They are not real market numbers. A real platform will look different.

# 1. The business on one page

**Revenue = active customers × transactions per customer × average value × fee rate.**

If revenue falls, one of these four factors changed. Find out which one *before* you discuss solutions.

| Word | Definition used here | Ask before you compare |
|---|---|---|
| Registered | An account exists | Does it include blocked ones? |
| Active (30 days) | At least one *successful* payment by the customer | Do deposits count? Does receiving count? |
| MAU | Monthly active users | Calendar month or 30 days? |
| Volume | Number of transactions | Some companies say "volume" for money |
| Value | Sum of money | Only successful ones? |
| ARPU | Fees ÷ active customers | Before or after commission? |
| Churn | Customers who stopped | After how many days? |
| CAC | Customer acquisition cost | Which costs are included? |
| Take rate | Fees ÷ value | |

# 2. Customers

## 2.1 The funnel: where do we lose people?

**Query B1, tested output** (customers registered in May):

```
 registered | with_wallet | made_a_payment | active_30d 
------------+-------------+----------------+------------
        202 |         202 |            195 |        195
```

**How to read it.** 7 of 202 customers (3.5%) never paid. Synthetic data is friendly. In real life, the loss between registration and first payment is usually the largest problem.

| Loss at this step | Possible reason | Who can act | What you can check |
|---|---|---|---|
| Registered, not approved | KYC pictures, waiting time | Compliance, product | Duration by step |
| Approved, no money | No agent nearby | Agent team | Agents per area |
| Money, no payment | Does not know what to do, first attempt failed | Marketing, mobile team | First failure code per customer |
| One payment only | Bad experience | Product | Time and failures before leaving |

## 2.2 Activity and value

**Query B2, tested output:**

```
  month  | active | txn_per_wallet |   fees   | arpu  
---------+--------+----------------+----------+-------
 2026-04 |   1479 |            5.8 | 19932.06 | 13.48
 2026-05 |   1671 |            6.1 | 23665.54 | 14.16
 2026-06 |   1864 |            5.9 | 25598.16 | 13.73
```

**Analysis with the formula.** From May to June, active wallets grew by 11.6%, transactions per wallet fell by about 3%, and ARPU fell by 3%. So revenue grew by 8.2% *only* because of more customers. **Recommendation:** do not celebrate growth alone. Ask why each customer uses the service a little less. *Limit:* June in the data ends on the 30th at 18:00, so a few hours are missing.

## 2.3 Retention

**Query B3** returns 99.9% and 99.7%. **A professional becomes suspicious here.** No real platform keeps 99.7% of its customers each month. The reason is the generator of the training data, which chooses customers randomly from everybody. The lesson: *if a number is too good, first check the measurement.*

**A cohort table** is the standard tool: rows = month of registration, columns = months since then, cells = percentage still active. It shows if *newer* customers stay longer than older ones.

## 2.4 Simple segments

| Segment | Rule (example) | Action |
|---|---|---|
| New | First 30 days | Guide to the second and third product |
| Regular | At least 4 payments per month | Do not disturb. Keep the service reliable |
| Slowing | Last payment 8–30 days ago | Ask, remind, check for failed payments |
| Lost | More than 30 days | Small test campaign with a control group |

> **Ethics and law.** Customer data may be used only for allowed purposes. Use groups, not names. Marketing messages need consent **[CONFIRM]**. Never look up friends, family or famous people. The audit log sees you.

# 3. Merchants

**Onboarding:** contact → documents and KYB (*Know Your Business*) → contract with commission and settlement account → till number or QR code → test payment → training → first real week with support.

**Query B6, tested output:**

```
 registered | active_in_june | active_7d | top10_share_pct 
------------+----------------+-----------+-----------------
        120 |            120 |       118 |            38.0
```

Ten merchants of 120 bring 38% of the value. This is a **concentration risk**: if one large merchant leaves, the numbers fall immediately. It is also a priority list. Monitor the payment success rate of these ten *separately*.

**Merchant health card**

| Indicator | Healthy | Action if not |
|---|---|---|
| Payments per day | Near its own average | Call. Is the cashier trained? Is the terminal broken? |
| Failure rate | Below 5% **[agree on a limit]** | Look at the codes first |
| Refund rate | Low and stable | Possible quality problem or fraud |
| Settlement | On the promised day | Document 24 |

# 4. Agents

An agent needs both kinds of money: **cash** for withdrawals and **e-float** for deposits. A deposit *reduces* e-float and increases cash. A withdrawal does the opposite.

**Query B7, tested output:** 40 agents, cash in 1,677,870, cash out 1,065,935 in June.

Together the agents received about 612,000 more cash than they paid out. So their e-float runs empty, and they must bring cash to the bank and buy new float. **Operational idea:** forecast per agent: *float today − average net deposits per hour × hours until refill*. If the result is negative, send a warning in the morning, and not after the customer has been refused.

# 5. Revenue

**Query B4, tested output (June):**

```
     txn_type      |  n   |   value    |   fees   | fee_share_pct | fee_pct_of_value 
-------------------+------+------------+----------+---------------+------------------
 WITHDRAWAL        | 2013 | 1065935.00 | 10659.35 |          41.6 |             1.00
 P2P               | 3432 | 1848983.00 |  9236.60 |          36.1 |             0.50
 BANK_TRANSFER     |  832 |  447322.00 |  3575.23 |          14.0 |             0.80
 BILL_PAYMENT      | 1232 |  710808.00 |  2126.98 |           8.3 |             0.30
 MERCHANT_PAYMENT  | 3573 | 2011207.00 |     0.00 |           0.0 |             0.00
```

**Three insights**

1. Withdrawals bring 41.6% of the fees. This means that the business earns when customers *leave* electronic money. If merchant payments succeed, withdrawals will fall. This is strategically right and financially painful. Management must know it before it happens.
2. Merchant payments show 0 fees here, because the merchant's commission is taken at settlement. **A report without settlement data would call the most important product worthless.** Always ask where each kind of revenue is recorded.
3. The technical priority list follows from the table: an hour without withdrawals costs more in fees than an hour without bill payments.

# 6. Channels

```
 channel | wallets |  n   | avg_amount 
---------+---------+------+------------
 ANDROID |    1760 | 5381 |        546
 USSD    |    1382 | 2596 |        575
 IOS     |     827 | 1092 |        539
```

*Question:* 1,760 + 1,382 + 827 = 3,969, but only 1,864 wallets were active in June. Why? *(One wallet can use several channels. Never add distinct counts.)*

# 7. Campaigns: did it work?

**Wrong:** "We paid cashback, and payments grew by 20%. Success!" Perhaps it was the week of salaries.

**Right: a control group.** Choose customers at random. Group A gets the offer, group B gets nothing. Compare the same period.

**Worked example (invented numbers):**

| | A: offer | B: control |
|---|---|---|
| Customers | 10,000 | 10,000 |
| Paid at least once | 2,400 (24%) | 2,000 (20%) |

- **Real effect (uplift):** 4 percentage points = 400 additional customers, *not* 2,400.
- **Cost:** 2,400 × 10 cashback = 24,000. Per additional customer: **60**.
- **Is it chance?** The standard error of the difference is √(0.24·0.76/10,000 + 0.20·0.80/10,000) = 0.0058. 0.04 ÷ 0.0058 ≈ 6.9. More than 2 means: very unlikely to be chance.
- **Decision:** worth it only if one additional customer brings more than 60 in margin. Measure again after 60 days, because some people come only for cashback.

**What operations must do before a campaign:** expected peak × 2 load check, change freeze, limits against abuse (one person with many wallets), dashboard, contact list, and a switch to stop the campaign.

# 8. What did an outage cost?

**Query B8, tested output** for 24 June:

```
 failed_attempts |  value   | usual_fee_pct | later_successful 
-----------------+----------+---------------+------------------
             158 | 76397.00 |          0.80 |                0
```

- **Direct fee loss:** 76,397 × 0.8% ≈ ETB **611**.
- **Repeated successfully later with the same amount:** 0. So we assume that the money was lost and not only delayed.
- **Not measured:** complaints, support time, lost trust, contract penalties.

*Say honestly:* "The direct loss is small. The reason to act is that 74.6% of bank transfers failed that day." The strongest argument is not always the financial one.

# 9. The weekly business report

> **Mobile money, week 26, 22–28 June (synthetic data)**  
> **1. Result in one sentence.** Merchant payments grew by about 1% to ETB 489,714 (872 payments), but one hour of partner outage disturbed bank transfers on Wednesday.  
> **2. Numbers.** Active customers, volume, value, fees, failure rate: this week, last week, same week last month.  
> **3. What happened and why.** Facts first, assumptions marked.  
> **4. Risk.** Ten merchants bring 38% of the value.  
> **5. Decision needed.** Approve the automatic partner alert (owner, date).

**Rules:** one page. The same definitions each week. Complete periods only. Every number has a query. Every problem has an owner.

**English for reports.** Say "increased **by** 5%" (the difference) and "increased **to** 105" (the result). "Percentage points" compare two percentages: from 20% to 24% is +4 percentage points, or +20 percent. *Revenue* is what comes in, and *profit* is what remains.

# 10. Senior view: from analysis to influence

- **Start with the decision.** "Which of these three problems do we solve first?" is better than "Here is a dashboard."
- **Offer options with prices:** do nothing, small, large. Recommend one.
- **Unit economics:** fee − agent commission − SMS − partner cost − infrastructure cost per transaction. A growing product with a negative unit result loses faster.
- **Guard the metric.** If agents are paid per deposit, they will split deposits. *When a measure becomes a target, it stops being a good measure* (Goodhart's law).

# 10A. Inside: take a number apart

![The tree of the revenue](../assets/in_metric.svg)

**One sentence:** a business number is a *tree*. When the top moves, one leaf moved first. Find the leaf before you discuss reasons.

Fee income = active customers × payments per customer × average value × fee rate. If income falls by 9 %, calculate the change of each of the four. Mostly one or two explain nearly all.

**The trap of the mixture (Simpson's paradox).** Success rate of two weeks:

| Channel | Week 1 | Week 2 |
|---|---|---|
| App | 882 of 900 = 98.0 % | 591 of 600 = 98.5 % |
| USSD | 80 of 100 = 80.0 % | 328 of 400 = 82.0 % |
| **All** | **962 of 1,000 = 96.2 %** | **919 of 1,000 = 91.9 %** |

Both channels became **better**, but the total became **worse**, because more people used the weaker channel. The headline "quality falls" would be wrong. The correct question is: *why did customers leave the app?*

**Three rules against wrong conclusions**

1. Always show the number of cases. 100 % of 3 payments says nothing.
2. Compare the same weekday, the same part of the month, and look for holidays and salary days.
3. *After* is not *because*. Look for a group that did not get the change, and compare.

> **Memory sentence.** *Split first, explain second.*

**Expert questions**

1. *Payments grow by 20 %, income is flat. Which three reasons do you check?* More free or small payments, a campaign without a fee, and more payments by a channel with a high agent commission.
2. *Management wants one number for "health". What do you give?* The number of customers who successfully paid this week. It falls for outages, bad service and lost customers.
3. *How do you say that the campaign did not work?* First the result with a comparison group, then what we learned, then one proposal. No adjectives.

# 11. Revise and prove it

**Memory: A-A-R-R-R** *(Acquisition, Activation, Retention, Referral, Revenue)*.

**Interview questions with reasoning**

1. *Registrations doubled, revenue did not change. Explain.* The new accounts are not active. I look at the funnel by source. Perhaps agents get a bonus per registration.
2. *The business asks for a list of customers with names and balances for a campaign.* I ask for the purpose and approval. I offer a segment with IDs inside the platform, so that no personal list leaves the system.
3. *Two departments report different numbers of active customers.* Both may be right. I compare the definitions, then the time zone, then the filter for status. Then I propose one definition in a metric dictionary.

**Practice.** (1) ARPU rises and revenue falls. How? (2) Calculate: control 5%, campaign 5.5%, 1,000 customers each. Would you invest? (3) Write a recommendation for merchant 40 (−44%, Document 22) with a limit.

*Answers:* (1) Many low-value customers left. (2) Difference 0.5 points, standard error ≈ 1 point: this can easily be chance. Test with more customers. (3) For example: "Call this week and ask about terminal and staff. The merchant has few payments, so the decline may be random."

**Assessment.** Prepare the weekly report for a week your colleague chooses, in 90 minutes, from the training database. Present it in 5 minutes to somebody who is *not* an engineer. *Pass:* the listener can repeat the message and the decision.

# References

- GSMA, State of the Industry Report on Mobile Money (yearly): <https://www.gsma.com/mobilemoney>
- Documents 17 (SQL), 19 (products), 22 (methods), 24 (settlement)
