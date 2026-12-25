---
title: "Cloud Core Operations and Communication"
subtitle: "Document 58. The 14-point sheet for each task, telecom alarms, 19 incidents to investigate, and English for customers"
---

# How to use this document

This document stays open at work.

| Part | Use it when |
|---|---|
| A. Before you touch anything | A new task arrives |
| B. Incident method | Something is broken |
| C. 19 incidents | Training. **Read the case, decide, then look at the answer in part D** |
| D. Answers | Afterwards |
| E. Communication | You must write or speak |

**Tested** where it says so (labs of Documents 50, 51, 53, 55). Other cases are illustrative and marked *(ill.)*.

# Part A. Before you touch anything

# 1. The 14-point sheet

Copy it for each task that you have not done before.

| No. | Question | Example: "Add the new SMS centre to the signaling router" |
|---|---|---|
| 1 | What does the task mean? | Our STP must accept a new partner and send SMS messages to it |
| 2 | Why does the company need it? | New SMS platform goes live on Sunday |
| 3 | Which system? | STP pair, both sites, product and release [CONFIRM] |
| 4 | What must I know first? | Point code, two addresses per side, port, client or server, routing key, test number, contact of the partner |
| 5 | How do I investigate? | Read the present links and routes. Compare with an existing, similar partner |
| 6 | Which commands or tools? | Read-only commands of the manual, capture |
| 7 | What does each one do? | Written beside each command, with manual page |
| 8 | What do I expect? | Association up, ASP active, test SMS arrives |
| 9 | What if it is different? | Up but not active: routing context or point code |
| 10 | Possible causes | Firewall without SCTP, wrong role, typing error |
| 11 | Safe ways | Link without traffic first, then one test number, then all |
| 12 | How do I prove success? | SMS in both directions, both paths tested, no new alarm for 1 hour |
| 13 | What do I document? | As-built values, capture of a good message, time |
| 14 | How do I report? | "Link to SMSC-2 active since 14:20, 10 of 10 test SMS, both paths tested. Traffic follows on Sunday, CHG-…" |

**Point 4 decides the day.** If something is missing, ask **one** precise question: "Which side opens the association?" is better than "Please send all information".

# 2. Four classes of action

| Class | Example in the core | Example on Linux | You need |
|---|---|---|---|
| **READ-ONLY, DIAGNOSTIC** | List alarms, show link state | `ss`, `journalctl`, `df` | Permission for the system |
| **LOW-RISK OPERATIONAL** | Short trace with one test number, acknowledge an alarm | Copy a log to your directory | Team rule, inform the shift |
| **CHANGE, NEEDS APPROVAL** | New peer, route, parameter, restart of one side | `systemctl restart`, package update, firewall rule | Change, MOP, backup, rollback |
| **HIGH-RISK OR DESTRUCTIVE** | Delete subscribers, restore, both sides, upgrade | `rm -r`, `mkfs`, `DROP`, partitioning | All above, second person, customer decision, supplier support |

**A lab command is never automatically safe in production.** Check five things: is it the correct **server**, **version**, **time of day**, **load**, and **role** (active or standby)? Also reading can hurt: a trace of all customers or `du` on a full database disk can bring a busy system down.

# Part B. The incident method

# 3. Fifteen steps

| No. | Step | Say or do |
|---|---|---|
| 1 | Accept, note the time | "I take it, 09:14" |
| 2 | Define the problem in one sentence | Who, what, since when |
| 3 | Scope | One customer, area, partner, all? |
| 4 | Severity | By effect on customers, not by number of alarms |
| 5 | Inform and open the bridge | First message within 15 minutes |
| 6 | What changed? | Changes, certificates, licences, partners, power |
| 7 | Secure evidence | Alarms, logs, state, capture **before** a restart |
| 8 | Work from the common element | What do all affected ones share? |
| 9 | One hypothesis, one test | Write both down |
| 10 | **Restore first** | Switch to the healthy side, rollback, limit load |
| 11 | Decision with approval | Class of action, who says yes |
| 12 | Do one change, look, then the next | Never two at once |
| 13 | Verify as the customer | Call, data, SMS. Not only "alarm gone" |
| 14 | Observe and close | Reinforced watch, final message |
| 15 | Learn | Root cause within 5 days, actions with owner and date |

**Restore or search for the cause?** If customers suffer and a safe way back exists: restore, with evidence saved. The cause can wait until lunch, emergency calls cannot.

![Alarm flood: from 200 alarms to one](../assets/op_alarm.svg)

# 4. Alarms and numbers

**Reading a flood of alarms**

1. Sort by **first time**, oldest on top. Look at the first 60 seconds.
2. Go **down** the layers: power, server, network, platform, function, service. The deepest one is usually the cause.
3. Group by common object: same host, switch, site, partner.
4. Write one sentence: "At 02:14 switch leaf-3 lost power, 186 alarms follow from it."

| Tool | Use | In the library |
|---|---|---|
| **Prometheus, Grafana** | Metrics, dashboards, alerts | Documents 06, 48, tested |
| **Zabbix** | Agent, templates, triggers in one product, often in classic IT. Idea: *item* (value), *trigger* (limit), *action* (message) | not tested |
| **Supplier's management system** | Alarms and counters of the core | [CONFIRM] |
| **Central logs** | Events of all systems with one time | Documents 06, 48 |

**Good alarms for a small core** (from our lab): registration success below limit, no PFCP association, each SCTP partner, sessions fall by 30% in 5 minutes, end-to-end test phone fails 2 times. The last one found in the lab what all "process is running" checks missed.

# Part C. Nineteen incidents

# 5. How to train with them

Cover part D. For each case write: *(a) first question to the person, (b) first three read-only commands, (c) your two favourite causes, (d) class of the repair.* Then compare. Give yourself: 1 point for a good question, 1 for the correct layer, 1 for the cause, 1 for a safe repair. With Claude: `/mentor incident 12`, it plays the colleague.

| No. | Message that you receive |
|---|---|
| 1 | "srv-db-02 does not answer to ping. The application still works." |
| 2 | "Since the audit yesterday I cannot log in by SSH: *Permission denied (publickey)*." |
| 3 | "After the restart the service `bill-export` does not start. It worked for a year." |
| 4 | "Application says *FATAL: sorry, too many clients already*." |
| 5 | "Disk of the log server 100%. I deleted 20 GB, still 100%." |
| 6 | "CPU of the user plane server is at 100% on two cores since installation." |
| 7 | "Application on the new server cannot reach the database. From my laptop it works." |
| 8 | "MME and HSS of the new site do not come together. Ping is good." |
| 9 | "Some servers find the name `crm.tana.lab`, others do not. Since one hour." |
| 10 | "Voice has gaps, always from 10 to 12. Data is good." |
| 11 | "The link to the SS7 partner is up, but no traffic flows since the maintenance at his side." |
| 12 | "New phones do not register in IMS. Data works. Old registrations still make calls." |
| 13 | "Calls to one other operator end after 30 seconds, exactly." |
| 14 | "Interface ens5 is down on one of two core servers. Customers notice nothing." |
| 15 | "Pod `pcf-1` restarts every four minutes. 71 restarts." |
| 16 | "The deployment of release 2.4 stopped in the middle. Half of the pods are new." |
| 17 | "Upgrade of the night: after step 9 success rate falls from 99.2% to 91%. 02:35, latest rollback 03:00." |
| 18 | "A new gNodeB of supplier X must come into our network tomorrow. It does not connect to the AMF." |
| 19 | "A company customer reports: sometimes for two minutes no data, four times today. Our monitoring is green." |

# Part D. Answers

# 6. Servers and platform

**1. No ping, application works.** Ping is only one protocol. Probably the firewall blocks ICMP, or you ping the wrong address. *Read:* `nc -zv srv-db-02 5432`, second path (management address), ask what changed. **Do not restart a database because of a ping.** Class: read-only.

**2. SSH after the audit.** *Question:* what was changed yesterday? *Read:* `ssh -v`, does the client offer the correct key? From the console: `journalctl -u ssh`, `sshd -T | grep -iE "allow|pubkey"`, `namei -l ~/.ssh/authorized_keys`. Causes: `AllowUsers` or `AllowGroups` new, rights of the home directory, old key type refused. Keep one open session while you change. Class: change. *Tested in the drills.*

**3. Service does not start after restart.** *Read:* `systemctl status`, `journalctl -u bill-export -b`. "It worked for a year" means: **nobody tested a restart for a year.** Typical: mount not in `fstab`, directory in `/run` vanished, a change of configuration months ago, never loaded until today, dependency starts later. Class: change. *Tested.*

**4. Too many clients.** *Read:* `SELECT state, count(*) FROM pg_stat_activity GROUP BY 1`. Many *idle in transaction*: application forgets to close. Raising `max_connections` hides it and costs memory. Restore: end the old idle sessions **with approval**. Durable: connection pool, `idle_in_transaction_session_timeout`. See Documents 18 and 23.

**5. Disk still full after deleting.** Deleted file is still open: `lsof +L1`. Reload the program with approval. *Tested.*

**6. 100% CPU on the user plane.** *Question:* does it use DPDK? Then it is normal by design. Look at dropped packets and throughput against capacity. Good answer to the customer: "The function reads the card permanently. Two cores at 100% are the design. We watch packet loss, it is zero." *(ill.)*

**7. New server cannot reach the database.** From the laptop is another path. *Read on the new server:* `getent hosts db`, `ip route get`, `nc -zv db 5432`. *Refused* = listens elsewhere, *timeout* = firewall, *no pg_hba.conf entry* = database allows, but not this address. *Tested.*

**14. Interface down, nobody notices.** Redundancy did its job. **Now you have none.** Severity is not "low", but "service good, protection lost". *Read:* `ip -s link`, `ethtool ens5`, switch port, was somebody in the room? Check first that the second path is really healthy, **then** touch the first. Repair today, not "at the next maintenance".

**15. Pod restarts each four minutes.** Regular = something counts. *Read:* `kubectl describe pod` (*OOMKilled*, or *Liveness probe failed*), `logs --previous`. Memory leak against limit, or a probe that is stricter than the start time. Do not only raise the limit: look at the growth curve. *(ill. here, similar case in Document 05)*

**16. Deployment stopped halfway.** *Read:* `kubectl rollout status`, events of the new pods. The old pods still serve: **Kubernetes protected you.** Do not delete them. Undo (`kubectl rollout undo`, change class), then search. Question: can old and new version use the same database at the same time?

# 7. Network

**9. Name found by some servers only.** Different resolvers, or old cache. *Read:* `resolvectl status` on a good and a bad server, `dig @each-server crm.tana.lab`. One of two DNS servers has old data: serial number of the zone. "Since one hour" fits to TTL and to a zone change. *Tested in Document 43.*

**10. Gaps in voice, 10 to 12 o'clock.** Full line at busy time, and voice has no priority, or one device in the path removes the DSCP mark. *Read:* interface use and drops per queue, RTP statistics, DSCP in captures at both ends. In our lab the delay was 290 ms without and 0.5 ms with a voice queue. *Tested.*

**8. MME and HSS do not come together, ping good.** Ping proves nothing about SCTP, port 3868 or Diameter. *Read:* capture. INIT without answer: firewall. ABORT: nobody listens. Connection, CER, then closed: **names**. `Origin-Host` or realm is not what the other side configured, letter by letter. *Tested: names of the good case.*

**18. New gNodeB does not connect.** Order: route and VLAN → SCTP 38412 → *NG Setup Request* → answer. *NG Setup Failure* with cause *unknown PLMN*: network code, tracking area or slice does not fit to the AMF. Ask for both configurations as a table and compare: PLMN, TAC, slice, addresses. Then it works in ten minutes instead of a day. *Tested: the good case.*

# 8. Telecom services

**11. SS7 partner: up, no traffic.** Up is not active. *Read:* ASP state, *routing context*, point code. After his maintenance he probably has a new routing context or came back as *inactive*. In our lab an STP dropped messages to an unknown point code **without any answer**. Send him: time, your state, one capture. *Tested.*

**12. New registrations in IMS fail, old ones work.** Old ones need no HSS now. So: way S-CSCF to HSS (Diameter Cx), HSS overload, or a full table or licence of registrations. **Warning:** old registrations end one after another, usually within an hour. So the incident grows by itself. Severity high from the first minute. *(ill.)*

**13. Calls end after exactly 30 seconds** (often 32). Exact times are **timers**. SIP: the 200 OK was answered, but the **ACK did not arrive**. The other side repeats 200 OK for 32 seconds (64 × T1 in RFC 3261), then ends. *Read:* ladder of one call: is there an ACK, and to which address did it go? Cause: wrong `Contact` or `Record-Route` at the border, NAT. Same method: 300 s, 1,800 s = session timer or firewall. *(ill.)*

**17. Upgrade night, 91% at 02:35.** You have 25 minutes, the way back needs 17. So **8 minutes** remain for a decision, not for research. Secure logs and a capture (2 minutes), ask: is the agreed limit broken? Then **go back**. Searching until 02:58 is the classic mistake: then the rollback ends after the window. *Say:* "91% is below our limit of 97%. Rollback takes 17 minutes. I recommend to start now."

**19. Sometimes no data, monitoring green.** Your monitoring looks at averages and at your side. *Questions:* exact times, which device, which place, which address? Compare the four times with **everything**: his calls, area changes, session release, address pool, one of two user planes, one of two links (every second session is affected!). Put a test phone with a ping each second at his place. *Say:* "We believe you. Our monitoring does not show it, so we need our own measurement at your site."

# Part E. Communication

# 9. Five short messages that you need

**First message in an incident**

> Since 09:12 (UTC+3) about 4% of our data customers in the northern area cannot open new sessions. Calls and existing sessions work. We are investigating the user plane at site A. Next information at 09:45.

**Daily update**

> **Done:** connection to SMSC-2 active, 10 of 10 test messages. **Today:** route on second site, CHG-1050, 14:00. **Blocked:** firewall rule for path B. I need it from the network team until 12:00.

**Bad news to a customer**

> The cutover cannot take place on Saturday. Our test of the way back needed 52 minutes, and the window allows 20. We will not take this risk with your customers. I propose 25 April. The rest of the plan stays unchanged. I am sorry for the change.

**Asking for missing information**

> To prepare the connection, I need three values from your side: the point code, both IP addresses, and which side opens the association. With them, I can finish the design by Thursday.

**Meeting minutes**

> **Decided:** window 11 April, 01:00 to 04:00. **Open:** test numbers (Tana Mobile, 2 April). **Not decided:** load test, next meeting.

# 10. Weak and strong English

| Weak | Strong | Why |
|---|---|---|
| "The system has a problem." | "New data sessions fail since 09:12." | What, since when |
| "It should work now." | "Three test calls and one data session were successful at 10:05." | Evidence |
| "Kindly do the needful." | "Please open port 2905 (SCTP) from A to B by Thursday." | One clear request |
| "It is your side's fault." | "Our INIT leaves at 10:02:11. We see no answer. Could you capture at the same time?" | Facts, not blame |
| "I will try." | "I will send the result by 15:00." | A promise with time |
| "We didn't touch nothing." | "We made no change since Monday." | One negation is enough |
| "The issue was resolved since yesterday." | "The issue was resolved yesterday. / has been resolved since yesterday." | Tense |
| "He informed that…" | "He informed **us** that…" | *Inform* needs a person |

| Word | Meaning | Example |
|---|---|---|
| *outage / degradation* | nothing works / works badly | "Partial degradation of voice" |
| *workaround / fix* | way around / real repair | "As a workaround, we moved traffic" |
| *to roll back* | return to the old state | "We rolled back at 02:40" |
| *to escalate* | ask the next level | "I escalate to supplier support" |
| *mitigate* | reduce the effect | "Mitigated at 09:31, cause unknown" |
| *lead time* | time until delivery | "Lead time is six weeks" |
| *as-built* | as it really is now | "As-built documents" |
| *punch list* | list of open points at acceptance | "Two items on the punch list" |

# 11. Difficult conversations: practise aloud

**Customer:** "You promised zero interruption. Now 40 minutes. I want a name!"

- *Bad:* "It was the network team."
- *Good:* "You are right to be angry. 40 minutes is not what we promised. What I know: … What we do not know yet: … You receive the cause in writing by Friday, with the measures. Is anything still not working on your side now?"

**Manager:** "Just restart it, quickly."

- *Good:* "Gladly. A restart ends about 3,000 sessions and deletes the traces. Give me two minutes to save them. Do you approve the restart at 10:20?"

**Colleague, very experienced:** "We never needed a rollback plan."

- *Good:* "Then we will hopefully never use it. I need ten minutes to write it, and the customer asks for it."

**You do not know the answer:** "I do not know. I will find out and tell you by 16:00." This sentence builds more trust than any other in this chapter.

# 12. Assessment

| Level | Proof |
|---|---|
| Aware | You sort ten actions into the four classes without mistake |
| Practised | 10 of 19 cases with at least 3 of 4 points |
| Independent | 16 of 19. A written incident report that needs no question |
| Proficient | You lead a simulated incident with three people and speak to the "customer" each 20 minutes |

**Memory note:** *Scope, change, common element. Restore, prove, write.*

# References

- Document 09 (people, change), Document 11 (more runbooks), Document 51 (cockpit, drills), Document 53 (protocol faults)
- Templates 13, 14, 15, 25, 27, 32, 33 in `12_Practical_Projects/templates`
- SIP timers: RFC 3261, <https://www.rfc-editor.org/rfc/rfc3261>
