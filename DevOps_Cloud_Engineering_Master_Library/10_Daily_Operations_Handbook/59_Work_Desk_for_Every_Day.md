---
title: "Work Desk for Every Day"
subtitle: "Document 59. One page for your tasks, commands, errors, changes and reports, for your whole career"
---

# How to use this document

Read it once, 15 minutes. Afterwards you need only the app: `daily_app/index.html`, or the single file `daily_app/daily_engineer_offline.html`, which works without internet.

| You have | Open | You get |
|---|---|---|
| A command from a colleague, the internet or an AI | **Desk**, paste it | *Read-only, low-risk, change, destructive* or *not known* |
| An error, a code, a log | **Desk** | Meaning, first error, next look |
| A task | **Desk** or **Tasks** | Steps, clock, finished messages |
| Too many tasks, end dates, a procedure | **Plan**, see Document 60 | A true plan for today, a clock, runbooks |
| A server check, a certificate, a slow query, two lists | **Desk** or **Tools**, see Document 60 | The problems first |
| A calculation | **Tools** | Networks, latest rollback time, availability, copy time, disk full date |
| Your manager asks "What did you do this year?" | **Tasks**, *What did I achieve?* | A list with proof |

# 1. Desk: one box

![The desk judges a command before you run it](../assets/desk_command.png)

It recognises commands, SQL, codes (SIP, HTTP, Diameter, ISUP, 4G, 5G, PostgreSQL, Linux), addresses, schedules, file rights, JSON and logs. Everything on this page is calculated in your browser.

**What the command check can do and what it cannot do**

| It does | It does not |
|---|---|
| Splits pipes, `ssh`, `sudo`, `docker exec`, `$( )` and looks at every part | Know if you are on the correct server |
| Finds hidden changes: `find -delete`, `sed -i`, `EXPLAIN ANALYZE DELETE` | Look into a script or program |
| Says *not known* instead of *safe*, also for commands of telecom equipment | Replace approval, manual or a colleague |

It is tested with more than 1,000 cases (`node test_desk.js`). Be careful all the same: when we attacked it with unusual spellings such as `ip a d` or `curl -sXDELETE`, 48 dangerous commands were first shown as read-only. They are corrected. In a new set of 360 there were still 2, also corrected. **There will be a next one.** **You press Enter, not the page.**

# 2. Tasks: a memory for your whole career

An engineer solves the same problem again after two years, and has forgotten how. Write four things for each task: *effect, cause, what I did, how I proved it*. This takes two minutes. Later you paste the same error, and the desk shows: **You did this before**.

| Kind | Special help |
|---|---|
| Request | Six steps from understanding to telling the person |
| **Incident** | Clock, reminder for the next update, timeline, first message, final message, incident report |
| **Change** | Latest time for the decision to go back, change request, handover |
| Routine | When you close it, the next date is planned |
| Project | Nine steps from requirement to acceptance |

An incident or a change can be closed only with proof. This is on purpose.

**The living document of an incident** is an old rule of large operations teams: one place, always current, most important information on top, and kept for the analysis afterwards (see References). Your timeline is this document.

# 3. The day, the week, the year

| When | Do | Time |
|---|---|---|
| Morning | Desk: *Needs you now*. Shift: checks | 10 min |
| Each new task | Write it in your own words, ask the one missing question | 2 min |
| Each command that you do not know | Paste it first | 10 s |
| Before going home | Close tasks with proof, handover | 5 min |
| Friday | Waiting partners, *Week* summary to your manager | 15 min |
| Month | One restore test planned, one old runbook corrected, backup of your record | 1 h |
| Quarter | Access review, certificates, contracts, skills | 2 h |
| Year | *Year* summary: CV, salary talk, next goal | 1 h |

# 4. Certificates: the rule has changed

Public TLS certificates live shorter each year. Who still renews by hand will have an outage.

| Issued from | Longest life |
|---|---|
| 15 March 2026 | 200 days |
| 15 March 2027 | 100 days |
| 15 March 2029 | 47 days |

**What to do:** make a list of all certificates (also in load balancers, partners, mobile apps with pinning), monitor the end date at 45, 21 and 7 days, automate the renewal (ACME), and test that the service really *loads* the new file. Certificates of your own internal authority follow your own rules.

```bash
echo | openssl s_client -connect HOST:443 -servername HOST 2>/dev/null | openssl x509 -noout -enddate   # READ-ONLY
```

# 5. Private data

**How it works.** Two filters, one after the other:

1. **Known forms:** passwords, tokens, keys, addresses, telephone numbers, IMSI, PIN, names of users and servers.
2. **Unknown words:** the page knows about 22,000 ordinary and technical words. Every other word is hidden: names of people, customers, servers, projects.

On the page *Desk* you then see the exact text, and only your second press sends it (a short text without any hidden word goes at once). The other Claude buttons (study answers, work messages, drills) use the same filters, but without this preview. The same value keeps the same name (`HOST-1`), so a log can still be analysed, and the answer shows you the real names again. They come back only in your browser.

| You want to | Do this |
|---|---|
| Show a harmless word | Press it below the text |
| Always hide your company, customers and projects | *Tools*, *Hide private data*, second field |
| Send a text to a supplier or forum | *Tools*, *Hide private data*, copy |

**Why two filters?** We tested the first one alone with 114 realistic texts that it had never seen: **58 still showed something private.** With the second filter: 1 of 30 new texts, corrected. Remember the principle for firewalls and rights too: *a list of what is forbidden always forgets something. Allow what you know, stop the rest.*

**What it still cannot do**

- A name that is also an ordinary word (*Price*, *Sun*), or a password such as `summer` in a normal sentence.
- Amharic words: they are not checked. The page warns you.
- The exact number can be harmless and the story still private: "the bank next to the stadium lost data".
- Some companies forbid every external tool. Then use only the offline file, where this is allowed.

# 6. So that it lasts for ten years

1. **Backup each month:** *Proof*, *Save backup as a file*. The file is plain text (JSON) and can be read without this app.
2. Keep two copies in private places. Never in a public repository.
3. Test the restore once a year in another browser. You know why.
4. The app is twelve files without any framework. No subscription, no server. If it breaks, any engineer can repair it. After a change: `node test_desk.js`, `node test_work.js`, `node test_read.js`, then `python3 build_single.py`.

# 7. Exercises

1. Paste `tar czf /backup/etc.tgz /etc && rm -rf /etc/old`. Which part is dangerous, and what would you do instead?
2. Paste `SELECT * FROM payments WHERE id=5 FOR UPDATE`. Why is it not read-only?
3. A window ends at 04:00, the way back needs 25 minutes and the checks 10. Latest decision?
4. Load balancer 99.95%, application 99.9%, database 99.5%, one behind the other. How many days per year are lost?
5. Write the last problem that you solved as a finished task with proof.

**Answers.** 1. The second. `mv` to a directory with the date, delete after a week. 2. It locks the row until the end of the transaction: payments may wait. 3. 03:25. 4. 99.35%, about 2.4 days. 5. Read it tomorrow: would you understand it in five years?

# References

- Living incident document: Google SRE Book, chapter 14, <https://sre.google/sre-book/incident-response/>
- Work log and record of results: <https://jvns.ca/blog/brag-documents/>, <https://blog.pragmaticengineer.com/work-log-template-for-software-engineers/>
- Certificate lifetimes (ballot SC-081v3): <https://www.digicert.com/blog/tls-certificate-lifetimes-will-officially-reduce-to-47-days>
- SQLSTATE codes: <https://www.postgresql.org/docs/current/errcodes-appendix.html>. Telecom code names: protocol tables of Wireshark
- Document 60 (plan, week, end dates, runbooks), Document 51 (cockpit in the terminal), Document 58 (14 points, communication)
