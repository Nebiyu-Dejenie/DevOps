---
title: "Plan, Track and Finish"
subtitle: "Document 60. How to finish the right tasks, prove it, and lose nothing. With the pages Plan, Week, End dates and Runbooks"
---

# How to use this document

Read it once, 20 minutes, with the app open: `daily_app/daily_engineer_offline.html`, page **Plan**. Then use the app for one week. Come back to section 7.

| Your problem | Page | What it does |
|---|---|---|
| "I have 30 things. What now?" | **Plan**, *Today* | Fills your real hours, the most important first, and says why |
| "Somebody asked me something in the corridor" | **Plan**, first field | One line becomes a task with date, time, person and project |
| "I was busy all day, but with what?" | **Plan**, clock, and *Week and numbers* | Minutes per task and kind, interruptions, repeated work |
| "Nobody answers" | **Plan**, *Others owe you an answer* | List, date to ask again, finished reminder text |
| "A certificate ended and nobody knew" | *End dates* | Warns in time: 30 days for a certificate, 90 for a contract |
| "How did we do this last time?" | *Runbooks* | Step by step, with checked commands and a protocol |

# 1. One line is enough

Write the task as you think it. Below the field you see what was understood, **before** you save it.

| You write | Meaning |
|---|---|
| `friday`, `tomorrow`, `15 january`, `in 2 weeks`, `end of month`, `2027-01-15` | Date |
| `14:00`, `at 3pm`, `13:00-15:30` | Time |
| `~45m`, `~2h` | Your estimate |
| `!1`, `!3`, `urgent` | Important, low |
| `@network` | Person or team |
| `#portal` | Project |
| `every friday`, `every month`, `daily` | Repeat |

```text
Renew the certificate of the test portal friday 14:00 ~45m !1 @network #portal
```

- **Meeting notes:** paste them. Only the lines with `-`, `1.` or `[ ]` become tasks, and lines with `[x]` are left out.
- **Excel:** copy the rows with the line of names (*Task, Owner, Due, Priority*) and paste them.
- A date such as `03/04/2027` is **not** understood on purpose: in some countries it is March, in others April.

# 2. Today: a plan that is true

![The plan of a day. All data is fictional](../assets/plan_today.png)

1. Choose the time that you really have for tasks, without meetings and routine calls.
2. The page keeps 30% free, because something always comes. It fills the rest.
3. Press **Begin**. The clock runs, only for one task. The title of the browser window shows it.
4. Press **Finished**. An incident or a change asks for the proof.

**Why this order?** Your own choice (*First*), incidents, late tasks, tasks of today, important tasks, tasks that are already begun. The reason is written under each task. If you do not agree, press *First* or *Not today*. **You decide, not the page.**

**If a due task does not fit,** the page says it in the morning. Then you have three honest ways: more time, a new date, another person. Tell the people *before* the time is over.

**Your estimates learn.** After three finished tasks with estimate and clock, the page compares them. If your tasks usually need 1.5 times your estimate, it plans 1.5 times.

## Two ideas behind the plan

**Finish before you begin.** Little's Law says: average time until a task is finished = number of begun tasks ÷ tasks finished per day.

> **Example.** You finish 2 tasks per day. With 10 begun tasks, each one needs 5 days on average. With 4 begun tasks, 2 days. You do not work faster. You only begin less.

The page warns from the fourth begun task on. The number 3 is my proposal, not a law.

**Say when you will begin.** Write in the task: *When the backup is finished, I start the restore test*. In 94 studies, people with such an "if-then plan" reached their goals clearly more often than people with only a goal (effect size 0.65, medium to large). The studies are about health, study and daily life, not about operations teams.

# 3. End dates: nothing ends by surprise

| Kind | Begin so many days before |
|---|---|
| Certificate | 30 |
| Password or key change | 14 |
| Domain name | 45 |
| Licence | 60 |
| Contract or support | 90 |
| End of support of a product | 180 |

You can write another number for each entry. Is your purchasing slow? Write 120.

**The quick way for certificates:** paste the certificate on the desk. The page reads name and end date, checks the key, the names and the order of the chain, and *Remember the end date* saves it. Only the certificate, never the private key. If you paste a private key by mistake, the page warns you.

**Never write a password into this list.** Only the date of the change.

*Save for my calendar* makes a file (`.ics`) with all dates and reminders for Outlook, Google Calendar or the phone. The titles are visible there: use general words. It is a copy. After changes, save it again: most calendars recognise the same entry and update it.

# 4. Runbooks: also at three in the night

![One step of a runbook, with the judgement of the command](../assets/plan_runbook.png)

A runbook is a procedure that another person can follow without you. Ten are ready to copy:

| Runbook | Changes something? |
|---|---|
| A disk is filling up | No |
| A service does not run | No |
| A website or API is slow or gives errors | No |
| Renew a certificate before it ends | The installation, with approval |
| PostgreSQL: sessions wait | No |
| Is the PostgreSQL backup really usable? | Yes, only in a test server |
| A Kubernetes pod does not run | No |
| First look at a Linux server that I do not know | No |
| The connection to a partner is down | No |
| Compare my transactions with the list of a partner | No |

**Write your own.** One line is one step:

```text
# Restart the report service
When: the report is missing at 08:00
Did the job run?
$ journalctl -u {{SERVICE=report}} --since '{{FROM=06:00}}' --no-pager
= A line "finished" after 07:00
With approval of the shift leader: restart
Prove it: open today's report
```

- `{{SERVICE=report}}` asks for a value and proposes *report*. A value with a dangerous sign (`;`, `$`, `|`) is refused, because it could change the command.
- Each command is checked like on the desk: read-only, low-risk, change, destructive.
- *Not as expected* is a normal answer. At the end you can open an incident with the complete protocol.
- The finished run becomes a finished task with proof and minutes.

**The best moment to write a runbook** is the third time. The page *Week* shows you which tasks came three times.

# 5. The week: 15 minutes that save hours

![Numbers and review of a week. All data is fictional](../assets/plan_week.png)

Each Friday, five steps on one page:

| Step | Decision |
|---|---|
| 1. Late | Today, in one week, or *Will not be done* |
| 2. No answer yet | Ask again, the text is ready |
| 3. Older than 3 weeks without a date | A date, or remove it |
| 4. Finished without proof | Write the result while you remember it |
| 5. Report | Copy the week, or everything for Excel |

*Will not be done* is a good decision. A list with 80 old tasks is not a plan, and nobody reads it.

**Toil** is work that is manual, comes again, could be automated and leaves nothing better behind. Google's teams try to keep it below 50% of their time. First you must see it: use the clock for two weeks. Then *Is it worth to automate?* calculates:

> **Example.** Unlocking users: 15 minutes, 20 times a month = 5 hours a month. Building a safe script: 8 hours. Care: 15 minutes a month. It pays back after 1.7 months.

First write the runbook. What you cannot describe, you cannot automate.

# 6. New tools for the daily work

| Tool | You paste | You get |
|---|---|---|
| **Server check** | Output of a script that only reads (`ops_tool/look.sh`) | Problems first: load, memory, disk, failed services, stopped programs, clock |
| **Slow query** | `EXPLAIN (ANALYZE, BUFFERS)` of PostgreSQL | Where the time goes, and the usual reason |
| **Two lists** | My transactions, the list of a partner (Excel or CSV) | Missing, different, double, and the proof that the sums fit |
| **Command builder** | 16 usual jobs: large files, logs, port test, tunnel, backup | A command with correct quotes, checked |
| **Certificate** | The certificate or the whole chain | End date, names, key, order |
| **Decode** | Base64, web address, expired token, hexadecimal | Readable text |
| **Real availability** | Start and end of all outages | Percent, and the minutes that are left |
| **Automate or not?** | Minutes, how often, hours to build | When it pays back |

**Server check in three steps:** copy the script, paste it into the terminal, paste the output on the desk. It needs no root and writes nothing. One look is one moment: save a healthy day, then you can compare.

**Two lists** never leave your browser. All the same, real transactions are private data. Work only in the place that your company has approved. Never correct a difference yourself: give both amounts and times to the responsible person.

**Remember for EXPLAIN:** `ANALYZE` really runs the statement. An `UPDATE` really updates.

# 7. Your first week

| Day | Do | Finished when |
|---|---|---|
| 1 | Write all open tasks, one per line. Choose your hours | The plan shows today |
| 2 | Use the clock for every task | Minutes at 3 tasks |
| 3 | Enter five end dates, one with a pasted certificate | The desk shows the nearest |
| 4 | Take *First look at a Linux server* and use it in your **lab** | One protocol with real values |
| 5 | Review of the week. Copy the report | One late task has a decision |

# 8. What was tested, and what not

| Part | Result |
|---|---|
| Reading one line | First test with 64 new lines: **10 were misunderstood**. Corrected. Then 40 other new lines: 2 misunderstood, both only the kind of task, no date. So read the preview |
| Two lists | 400 random pairs of lists against a second program: first **105 wrong** (it chose the wrong column), after the correction 0 |
| Query plans | 10 real plans of PostgreSQL 16 |
| Certificates | 115 certificate authorities of Ubuntu compared with Node.js, and 5 own ones |
| Server check | Real: Ubuntu 24.04, Debian 12 with systemd, openEuler 24.03, Oracle Linux 9, Alpine. A sick server only with invented values |
| Command builder | 400 attacks with dangerous values: none ran as a command |
| Commands of the runbooks | In the lab: Linux, PostgreSQL 16, a local web server with TLS, Kubernetes 1.31 with a crashing program (there the text of the first crash could not be read) |

**Not tested:** Euler or Huawei servers with real hardware, databases other than PostgreSQL 16, real Outlook and phone calendars (the file was read with another program), real bank or partner files. The thresholds (80% disk, 12% memory …) are usual starting values. Use the limits of your company.

# 9. Exercises

1. Write one line for: every Friday, 30 minutes, check the backup, project *safety*.
2. You have 6 hours, 30% reserve, and tasks of 90, 90, 60 and 60 minutes. Which fit?
3. You finish 3 tasks a day and 15 are begun. How long does one need on average?
4. A list of a partner has the same sum as yours. Is everything correct?
5. The plan shows *Expected 1 rows, came 4,001*. What do you do first?

**Answers.** 1. `Check the backup every friday ~30m #safety`. 2. 252 minutes: 90 + 90 + 60 = 240. The last one tomorrow. 3. 5 days. 4. No: one missing and one double transaction can have the same amount. Compare each reference. 5. `ANALYZE` of this table, with the agreement of the database administrator. Then look at the plan again.

# References

- Little's Law and fewer begun tasks: <https://aws.amazon.com/blogs/enterprise-strategy/deliver-faster-by-limiting-work-in-progress>
- If-then plans, 94 studies: <https://cancercontrol.cancer.gov/brp/research/constructs/implementation-intentions>
- Toil: Google SRE Book, chapter 5, <https://sre.google/sre-book/eliminating-toil/>
- Query plans: <https://www.postgresql.org/docs/current/using-explain.html>
- Calendar files: RFC 5545, <https://icalendar.org/iCalendar-RFC-5545/3-1-content-lines.html>
- Document 59 (desk, tasks, private data), Document 51 (terminal), Document 58 (communication)
