---
title: "Enterprise IT Operations and Leadership"
subtitle: "Document 09. ITIL practices, incidents, changes, suppliers and people"
---

# How to use this guide

Technology is half of your work. The other half is agreements, words and decisions. This guide explains the processes with small examples from a fictional payment company, *Demo Wallet*. All names and numbers are invented. The processes of your employer always win: **[CONFIRM]** the local rules.

| Your level | Read | Do |
|---|---|---|
| Beginner | Chapters 1 to 3 | Write one good ticket |
| Engineer | Chapters 4 to 7 | Write a change and an RCA |
| Senior | Chapters 8 to 11 | Service review with a supplier |
| Leader | Chapters 12 to 14 | Risk register, one difficult talk prepared |

# 1. ITIL in plain words

**ITIL** is a collection of good practices for IT services. It is not a law and not a tool.

**One sentence:** a service is only good if it gives the customer a result, and processes exist so that this does not depend on one hero.

> **Analogy.** A hospital. Emergency room = incident management. Research for the cause of a disease = problem management. Planned operation with consent = change management.

| Practice | Question | Goal |
|---|---|---|
| Incident | How do we work again, quickly? | Speed |
| Problem | Why does it happen, and how do we stop it? | No return |
| Change | How do we change without damage? | Safe speed |
| Release | What goes out together, and when? | Order |
| Service request | A normal wish (new user, access) | Comfort |
| Configuration | What do we have, and what depends on it? | Knowledge |
| Service level | What did we promise? | Trust |

The seven guiding principles of ITIL 4 in short: value first, start where you are, small steps with feedback, work together and openly, think of the whole, keep it simple, automate at the end.

# 2. Tickets

A ticket is a letter to a colleague who was not there, perhaps to yourself in three weeks.

| Bad | Good |
|---|---|
| "Server problem, please check" | "db-02: disk 94 % full since 06:10, grows 2 GB per hour, full at about 14:00. No customer effect yet. Log directory grows. DBA informed 08:20" |

The good one answers: what, where, since when, effect, what was done, what next.

**Priority = effect × urgency:**

| | Urgent | Can wait |
|---|---|---|
| **Many customers, or money wrong** | P1 | P2 |
| **One department, one partner** | P2 | P3 |
| **One person** | P3 | P4 |

# 3. Incident management

**Roles in a large incident.** One person can have two roles, but never the first two together:

| Role | Does | Does not |
|---|---|---|
| Incident lead | Keeps the overview, decides, sets the next time | Type commands |
| Technician | Investigates, repairs, says every change aloud | Answer calls |
| Communicator | Writes to customers and management | Guess the cause |
| Note taker | Times and facts | |

**Process:** recognise → record → priority → first diagnosis → escalate → **restore the service** → confirm with users → close → review.

**Restore first, search later.** If a rollback helps, roll back. But save evidence before: logs, process list, screenshot. Two minutes are enough.

**First message within 15 minutes** (example):

> *We have a problem with bank transfers since 14:05. Payments between wallets work. Our team works with the partner bank. Please do not send a transfer twice. Next message at 14:45.*

It contains effect, limits, advice and the **next time**, and no guessed cause.

# 4. Problem management and RCA

An **incident** is one fire. A **problem** is the cause of fires. A **known error** is a problem with a workaround.

**Root Cause Analysis: five whys** (fictional):

1. Why did payments fail? The database refused connections.
2. Why? All 200 connections were in use.
3. Why? Each new application server opens 50, and autoscaling started two more.
4. Why did nobody notice? No alert for the use of connections.
5. Why not? New services go live without a monitoring checklist.

**Repairs on three levels:** technical (connection pool), detection (alert at 70 %), process (checklist before go-live). If your analysis ends at a person ("Abel made a mistake"), ask on: *why was the mistake so easy?*

**Other tools:** a timeline (always), a fishbone diagram (people, process, technology, environment), and the question *"what went well?"*

**A good action has** one name, one date and a check. "Improve monitoring" is a wish. "Sara adds the alert `connections > 70 %` with a test until 14 March" is an action.

# 5. Change management

| Kind | Example | Way |
|---|---|---|
| Standard | Renew a certificate by a tested procedure | Approved once, then only recorded |
| Normal | New firewall rule, database update | Request, judgement, approval, window |
| Emergency | Close an attacked gap | Quick approval by a named person, **paper afterwards, never without** |

**A change request answers:** What? Why? Why now? Which systems and customers? What can go wrong? How do we test? How do we go back, and **until when is that possible**? Who does it, who is informed?

**The judgement of risk:** how many customers × can it be undone × did we do it before × was it tested. A change without a way back needs a much higher approval (for example deleting a column).

**Change freeze:** salary days, holidays, year end. Emergency changes remain possible.

**Is a change board (CAB) old-fashioned?** For small, tested, reversible changes a pipeline with a second person's review is safer than a meeting once per week. For large, irreversible changes several eyes are worth the time. Measure: share of changes that cause incidents.

# 6. Release management

A release bundles changes and brings them out in order. Checklist: version and content list, tests passed, migration tried, rollback tried, support informed, monitoring ready, time chosen, *go or no-go* by a named person, watch time after it. Techniques (rolling, blue-green, canary) in Document 03.

# 7. Service levels

- **SLA** (Service Level Agreement): promise to the customer, with consequences.
- **OLA** (Operational Level Agreement): promise between internal teams.
- **UC** (Underpinning Contract): promise of the supplier to you.

**The chain rule:** you cannot promise 4 hours, when your supplier needs 8.

**Calculate availability** (fictional month): 30 days = 43,200 minutes. Outage 95 minutes, of which 30 in an agreed window. 65 / 43,200 = 0.15 % → 99.85 %. With a promise of 99.9 % (43 minutes) the goal is **missed**, although "99.85" sounds beautiful. Read the exact definition: *Does maintenance count? Is measured per month or per year? Who measures?*

# 8. Suppliers

**Before the contract:** what happens at 3 o'clock at night? Response time or **solution** time? Data at the end of the contract? Where are the data? Right to audit? Subcontractors?

**An escalation that works:**

> *Ticket 48213, open since 09:10. Effect: 1,200 customers cannot transfer money to your bank. Your contract: response within 30 minutes. Now 95 minutes without an answer. We need a named engineer by 11:00. Otherwise we call your service manager, as agreed in level 2. Evidence: three references with times attached.*

Facts, contract, demand, time. No anger. Keep a table with the **escalation levels**: level 1 support line, level 2 service manager, level 3 director, each with name, phone, time.

**Monthly service review (30 minutes):** numbers against the contract, three largest incidents, open actions, changes in the next month, risks. Write the minutes the same day.

# 9. Escalation inside

Escalation is not a complaint. It is a call for help with a time.

| When | To whom |
|---|---|
| 15 minutes without progress at P1 | Second engineer, incident lead |
| Money may be wrong | Finance and incident lead, **at once** |
| Signs of an attack | Security, **at once**, do not clean up |
| Decision above your rights | Incident lead |
| 60 minutes P1 | Management, by the lead |

**Sentence to remember:** *"I need help. What I know: … What I tried: … What I need: …"* Nobody serious will blame you. Silence for two hours is what people remember.

# 10. Documentation

| Kind | For | Test |
|---|---|---|
| Runbook | Tired colleague at night | New colleague can follow it |
| Architecture | Understanding | One page with a picture |
| Decision record (ADR) | "Why did we…?" | Context, options, decision, consequences |
| Report | Management | First sentence contains the message |

Rules: owner and date on every page. Next to the code if possible. Correct it **when you use it**. Delete the old. A wrong runbook is worse than none.

# 11. Capacity and resources

Technical capacity is in Document 48. For people: 40 hours are not 40 hours. Meetings, interruptions, holidays. Plan **60 %** for projects in an operations team, and less in months with many changes. If everybody is planned to 100 %, the first incident destroys every date.

**Bus factor:** how many people may be ill before nobody can do the job? If the answer is one, the next training is decided.

# 12. Operational risk

| Risk | Probability (1–5) | Damage (1–5) | Value | Control | Owner | Check date |
|---|---|---|---|---|---|---|
| Only one person knows the settlement job | 4 | 4 | 16 | Runbook, second person runs it twice | Ops lead | 31 March |
| Old database without support | 3 | 5 | 15 | Upgrade project, network separated until then | DBA lead | 30 June |
| One internet provider at site B | 2 | 4 | 8 | Second line | Network | 30 Sept |

(Invented.) Four answers to a risk: **avoid, reduce, transfer** (insurance, contract), **accept**. Accepting is allowed, but signed by a person with that right, and with a date.

# 13. Communication with stakeholders

| Audience | Wants to know | Do not send |
|---|---|---|
| Customer | Does it work? What should I do? | Server names |
| Management | Effect, risk, cost, decision needed | Log lines |
| Developer | Exact error, time, how to repeat it | "It is broken" |
| Regulator | Facts, times, measures | Guesses. Send only by the official contact |

**Message first.** *"We recommend replacing the storage before October. Without it, payments may stop during the December peak. Cost … . We need a decision by 15 May."* Then the reasons.

**Say bad news early.** "The date is in danger, here are two ways" on Tuesday is professional. The same news on Friday evening is a loss of trust.

## Small English corrections for this job

| Often written | Better | Why |
|---|---|---|
| "Kindly do the needful" | "Please restart the service and confirm by 15:00" | Say exactly what and when |
| "The issue is resolved from our side" | "We corrected the route at 14:20. Please test and confirm" | Facts and next step |
| "Server got down" | "The server went down at 09:12" | *go down*, with time |
| "We are facing an issue since morning" | "We have been facing an issue since 08:00" | Present perfect with *since* |
| "Please revert back" | "Please reply" | *revert* means to go back to an old state, dangerous in a change ticket! |
| "Discussed about the change" | "Discussed the change" | No *about* after discuss |

# 14. Leading people

- **Blameless** does not mean without responsibility. It means: we want the truth more than a guilty person.
- **Delegate** result, limits and date, not each step. Ask: *what do you need from me?*
- **Feedback**: situation, behaviour, effect. *"In the call at 14:00 you interrupted the partner three times. They stopped giving details. Next time let us collect questions first."*
- **On-call** is work. Fair rotation, rest after a night, fewer alerts (Document 06).
- **Praise in public, correct in private.**
- **Grow successors.** A leader whose holiday is dangerous has not finished the work.

**A difficult talk, prepared:** a very good engineer changes production without tickets. Goal: change of behaviour, not victory. Facts: two dates. Effect: 40 minutes of search for a colleague. Ask for their view: *what makes the process so slow for you?* Agree: standard changes get a short way, everything else a ticket. Date for a check.

## Scenario

*Friday, 16:30. Sales promised a customer a new interface for Monday. Tests are not finished. The director asks you: "Can it go live tonight?"*

A strong answer: *"Technically we can start it. Two of nine tests are open, both about repeated payments. The risk is double payments over the weekend with half a team. I recommend Monday 09:00 with the complete team. If tonight is necessary, we can open it for this one customer with a limit of 100 payments, and I need your written decision."*

It contains the facts, the risk in business words, a recommendation, an alternative and a clear owner of the decision. It is neither "no" nor "yes, somehow".

# 14A. Inside: why the processes work

![How the ITIL practices feed each other](../assets/in_itil.svg)

**The loop.** An incident practice alone makes you a good fire brigade. Only the way *problem → change → knowledge* makes the number of fires smaller.

**The arithmetic of tickets (Little's law).** Open tickets = new tickets per day × days until one is closed. Example: 20 per day × 3 days = 60 open. You can make this number smaller only by fewer new tickets (repair causes) or shorter time (fewer hand-overs). More pressure on people changes neither of them.

**Where does the time of an incident go?** Divide it: *began → noticed → right person → cause known → repaired → confirmed*. In many teams the biggest parts are "noticed" and "right person", not the repair. Measure your last ten incidents with these five parts before you buy a tool.

**Why small changes are safer.** One change with ten parts has ten suspects when it fails, and going back removes nine good parts. Ten changes with one part each have one suspect.

**Why blame costs money.** If a mistake is punished, the next one is hidden, and you lose the first 30 minutes of the timeline. Ask *"What made this step look right at that moment?"*.

> **Memory sentence.** *Restore, learn, change, remember.*

**Expert questions**

1. *MTTR (mean time to repair) became better, the customers are still angry. Why?* A mean hides one very long outage, and MTTR often begins at the alarm, not at the fault. Show the longest incident and the lost transactions.
2. *Your change board rejects nothing. Is that good?* It is probably only a delay. Make small, repeated, tested changes *standard* (approved in advance) and use the time for the risky ones.
3. *Two managers want two different priorities. What do you do?* I show effect and urgency in one table, propose one order, and ask for **one** decision with a name and a time.

# 15. Revise and prove it

> **Memory sentence.** *Incident: put out the fire. Problem: find the matches. Change: move furniture with a plan.*

## Interview questions

**1. Difference between incident and problem?** Restore against cause. Example. *Mention that you can close an incident while the problem stays open.*

**2. Tell me about a large failure.** Use STAR: Situation, Task, Action, Result, plus *what I learned*. **Use only a true story of yours.** Prepare it in writing (Document 13).

**3. A developer wants a change without approval, "only one line".** Listen, check if it is a standard change, show the quick way. No exception through friendship. *They test character, not knowledge.*

**4. How do you handle a supplier who does not react?** Contract, facts, levels, times. Plan B.

**5. Two P1 incidents at the same time?** Effect on customers and money decides, second lead, tell management openly what waits.

## Practice

1. A certificate renewal that the team did 20 times by the same procedure: which kind of change?
2. Correct: "Kindly revert back on the below issue at the earliest."
3. Promise 99.5 % per month, outage 4 hours in 30 days. Kept?
4. Rewrite as an action: "We should be more careful with firewall changes."
5. Your colleague caused an outage and is ashamed. First sentence?

**Answers.** (1) Standard. (2) "Please reply about the issue below by 15:00 today." (3) 0.5 % of 720 h = 3.6 h. No. (4) "From 1 April each firewall change needs a second person's review in the ticket. Owner: network lead. Check: 10 random changes on 30 April." (5) For example: "Thank you for saying it at once, that saved us time. Let us look together at how the system allowed it."

## Assessment

- [ ] One real ticket rewritten so that a stranger understands it.
- [ ] One change request with a rollback time limit, reviewed by a colleague.
- [ ] One RCA (also of a private failure, such as your home lab) with three levels of repair.
- [ ] A message to customers for an invented incident, written in ten minutes.
- [ ] A risk register with five entries, owner and date.

# 16. References

- ITIL 4 (PeopleCert), ISO/IEC 20000, *Site Reliability Engineering* (Google), PagerDuty incident response guide (`response.pagerduty.com`)
- Templates: folder 12. Related: Documents 06, 08, 10, 11, 29
