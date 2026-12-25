---
title: "Cloud Core Project Delivery"
subtitle: "Document 56. From the first customer meeting to support after handover: 27 stages, one complete example"
---

# How to use this document

A delivery engineer is measured by three things: the system works, the customer signs, and operations can run it without you. Technical skill gives only the first.

This document follows **one invented project** through all 27 stages. You see the important page of each document. Empty Word forms are in `12_Practical_Projects/templates`, numbers 05 to 35.

> **Everything here is invented:** operator *Tana Mobile*, addresses, numbers, dates. Product fields say [CONFIRM], because sizes, commands and limits come only from the supplier's documents for the exact release. The example uses the free 5G core of `labs/core5g`, so you can **really do** the project at home. That is the final project of the six-month program (Document 57).

![The 27 stages in five phases](../assets/dl_phases.svg)

**The project in one sentence:** Tana Mobile wants a 5G standalone data service for company customers: 20,000 subscribers, two sites, connected to its existing 4G network and its billing.

# 1. All 27 stages on two pages

**Approval** means: without this signature you do not go on.

## Phase 1. Understand (stages 1 to 4)

| No. | Stage | What the engineer really does | Tools | Document (template) | Approval | Evidence |
|---|---|---|---|---|---|---|
| 1 | Requirement collection | Asks, listens, writes numbers, repeats them back | Meeting, question list | Requirement checklist (19), minutes | Customer | Minutes confirmed by mail |
| 2 | Requirement analysis | Finds contradictions, gaps, untestable words. Makes each requirement measurable | Spreadsheet | The same, column "How it is tested" | Delivery lead | No line without a test |
| 3 | Site survey | Measures power, space, cooling, cable ways. Photos | Tape, power meter, camera, lamp | Site survey (20) | Site owner | Photos, list of deviations |
| 4 | Existing infrastructure | Reads versions, interfaces, address plans, load. **Read only** | Exports, inventory | Inventory (01, 05, 06) | Customer gives access | Dated exports |

## Phase 2. Design (stages 5 to 14)

| No. | Stage | What the engineer really does | Tools | Document | Approval | Evidence |
|---|---|---|---|---|---|---|
| 5 | Network and system design | Draws planes, functions, flows; compares two or three ways | Drawing tool | Network design (21) | Architect | Decision list with reasons |
| 6 | High-level design, HLD | Explains the solution to people who decide | Word | HLD (22) | Customer architect, operations | Signed version |
| 7 | Low-level design, LLD | Fixes every value. A second engineer checks it | Tables, Git | LLD (23) | Second engineer, customer network | Review comments closed |
| 8 | Bill of materials | Counts hardware, licences, cables, spare parts. Checks delivery time | Supplier configurator | Material list | Purchase, customer | Order equals design |
| 9 | Capacity planning | Calculates normal day, busy hour, failure, storm (Document 55, chapter 8) | Spreadsheet, dimensioning rules | Part of HLD | Architect | Assumptions written |
| 10 | Risk assessment | Collects what can go wrong, gives each an owner | Workshop, 1 hour | Risk register (26) | Project lead | Weekly review |
| 11 | Implementation plan | Orders the work, finds the critical path, books people and windows | Plan | Schedule | Customer | Dates accepted by all |
| 12 | Method of procedure, MOP | Writes each step with command, expected result, stop rule. **Tries it in the lab** | Lab, editor | MOP (25) | Reviewer, change manager | Lab log with times |
| 13 | Change request, CR | Asks for permission in the customer's process | Ticket system | Change (13) | Change board | Number, window |
| 14 | Backup and rollback plan | Tests the way back, measures the time | Lab | Rollback plan (27) | Reviewer | Restore log |

## Phase 3. Build (stages 15 to 18)

| No. | Stage | What the engineer really does | Tools | Document | Approval | Evidence |
|---|---|---|---|---|---|---|
| 15 | Installation | Counts the delivery, mounts, cables, labels, platform | Tools, checklists | Installation checklist (24) | Site owner | Photos, serial numbers |
| 16 | Configuration | Loads values from the LLD, not from memory. Files in Git | Scripts, product tools | As-built values | Second engineer | Difference to LLD = zero, or explained |
| 17 | Integration | Connects neighbour by neighbour: link, then peer, then function | Capture, test numbers | Interface test list | Owner of the neighbour | Capture of a good flow per interface |
| 18 | Commissioning | Proves that the whole is healthy: alarms, time, backup, failover, power | Test phones, monitoring | Commissioning report (29) | Delivery lead | Report, open points |

## Phase 4. Prove and move (stages 19 to 24)

| No. | Stage | What the engineer really does | Tools | Document | Approval | Evidence |
|---|---|---|---|---|---|---|
| 19 | Functional test | Good cases **and** bad cases | Simulator, phones | Test plan and results (28) | Test lead | Capture or log per test |
| 20 | Acceptance test | Customer watches, or does it himself | Agreed list | The same | Customer | Signatures |
| 21 | Cutover, migration | Moves customers in small groups, watches numbers | Bridge call, dashboards | Cutover checklist (30) | Decision maker, live | Time log |
| 22 | Service verification | Tests as a customer: data, voice, SMS, roaming, bill | Test phones of all types | Checklist | Customer | Test list, billing record |
| 23 | Performance monitoring | Compares with the values before, 72 hours reinforced | Grafana, counters | Daily report (16) | Operations | Before/after table |
| 24 | Customer acceptance | Closes or lists the open points | Meeting | Acceptance (35) | Customer | Signed form |

## Phase 5. Hand over (stages 25 to 27)

| No. | Stage | What the engineer really does | Tools | Document | Approval | Evidence |
|---|---|---|---|---|---|---|
| 25 | Documents and handover | Corrects documents to reality, removes temporary access | Git, checklist | Handover (17), as-built HLD and LLD | Operations | Another person rebuilt one part from the documents |
| 26 | Knowledge transfer | Lets operations do it. Hands off the keyboard | Lab | Knowledge transfer (34) | Head of operations | "Done alone by …" |
| 27 | Support after delivery | Answers, finds causes, plans updates | Tickets | Tickets, root cause (15) | – | Same fault does not return |

# 2. Stage 1 and 2: from wish to requirement

**The customer says:** "We need a fast and very reliable 5G core for companies."

| Question to ask | Answer (invented) | Requirement |
|---|---|---|
| How many, now and in three years? | 8,000 now, 20,000 | R-01: 20,000 subscribers |
| What does "fast" mean, where do you measure? | 100 Mbit/s for one user, at the site | R-02: 100 Mbit/s downlink for one user, measured at N6 |
| What does "reliable" mean? How long may it be down? | "Never" … then: 5 minutes for one failure | R-03: loss of one instance: new sessions possible within 60 s. R-04: loss of a site: 15 minutes |
| When may we work? | Sunday 01:00 to 04:00 | R-05 |
| Who sends orders for new customers? | CRM, file each hour | R-06: provisioning by API, delay below 5 min |
| Voice? | Later | **Out of scope**, written down |

**The most valuable sentence of a delivery engineer:** "Let me repeat what I understood, and you correct me."

# 3. Stage 3: site survey, short report

> **Site DC-A, 10 February. Result: possible with two conditions.**
>
> 1. Feeds A and B of rack R4 come from the **same panel**. One fault stops the complete site. The customer installs a feed from panel 2 until 20 February (risk K-04).
> 2. The free fibre is multi-mode with LC connectors. Ordered modules are single-mode. New modules, or new fibre. Decision until 14 February.
>
> Good: free space 12U in R4 and R5, cold aisle 22 °C at 14:00, floor load confirmed by the building office, way in with lift 800 kg.  
> Not checked: grounding, because the electrician was absent. Date for this: 17 February.

Note the last line. **What you did not check belongs in the report.**

# 4. Stage 6: sample high-level design

**1. Goal.** 5G standalone data service for 20,000 company subscribers from two sites, one site may fail.

**2. Picture**

![High-level design of the invented operator](../assets/dl_hld.svg)

**3. Decisions**

| Decision | Reason | Rejected |
|---|---|---|
| Control functions active on both sites | One site may fail, 15 minutes limit (R-04) | Cold standby: too slow, never tested |
| User plane at both sites, near the internet exit | Short way, no dependence between sites | One central user plane |
| Subscriber database: master in A, copy in B, third voter in a small third room | Avoids two masters | Two voters only: split brain |
| Planes separated by VRF: MGMT, SIG, USER, STOR | Security, clear faults | One network with firewall rules |
| Containers on Kubernetes [CONFIRM what the product supports] | Same platform as the customer's IT | – |

**4. Capacity.** 9.4 Gbit/s with reserve, storm 53 registrations per second (Document 55, chapter 8).

**5. Availability.** One instance: automatic. One site: automatic for user plane, **human decision** for the database master.

**6. Security.** Administration only by jump server with MFA. Keys in a vault. Customer traffic cannot reach other planes. Logs leave the system at once.

**7. Interfaces.** Radio (N2, N3), internet (N6), CRM (provisioning), billing (records each 15 min), monitoring, time, DNS.

**8. Assumptions.** A-1: radio sites support SA. A-2: at most 60% active at the same time. **If an assumption is wrong, the design is wrong. So each has an owner.**

# 5. Stage 7: sample low-level design

| Object | Parameter | Value | Source | Checked |
|---|---|---|---|---|
| Network code | MCC / MNC | 999 / 70 (test code) | R-08 | yes |
| Tracking areas | A / B | 1 to 99 / 100 to 199 | radio plan | yes |
| Slice | SST | 1 | R-02 | yes |
| Data network name | DNN | `internet`, IPv4, pool 10.45.0.0/16, MTU 1400 | IP plan | yes |
| a-amf-01 | N2 | 10.70.2.11/26, VRF SIG, VLAN 212, SCTP 38412 | IP plan 41 | yes |
| a-smf-01 | N4 | 10.70.4.11/26, VRF SIG, VLAN 214, UDP 8805 | IP plan 52 | yes |
| a-upf-01 | N3 / N4 / N6 | 10.70.3.21 / 10.70.4.21 / 10.70.6.21 | IP plan 53 | yes |
| All | Time source | 10.70.1.5, 10.70.1.6; alarm above 50 ms | R-11 | yes |
| All | Secrets | vault path `core/a/…`, never here | security | yes |

**Flow list**, from which the firewall rules are made:

| No. | From | To | Protocol, port | Why | Both directions start? |
|---|---|---|---|---|---|
| F1 | radio sites | AMF | SCTP 38412 | N2 | No, radio starts |
| F2 | radio sites | UPF | UDP 2152 | N3 | Yes |
| F3 | SMF | UPF | UDP 8805 | N4 | Yes |
| F4 | CRM | provisioning API | TCP 443, client certificate | orders | No |
| F5 | jump server | management addresses | TCP 22, 443 | operation | No |

**Test of an LLD:** give it to an engineer who was not in the meetings. Each question from this person is a missing line.

# 6. Stage 10: sample risk register

Score = chance (1 to 5) × effect (1 to 5).

| No. | Risk | C | E | Score | Measure | Owner | Until |
|---|---|---|---|---|---|---|---|
| K-01 | Radio software does not support SA; no phone can register | 3 | 5 | **15** | Test one radio site with the lab core in week 3 | Radio | 1 March |
| K-04 | Both power feeds from one panel | 2 | 5 | **10** | Feed from panel 2 | Facility | 20 Feb. |
| K-02 | Firewall of the bank network blocks SCTP | 3 | 3 | 9 | Test with real path before installation | Network | 25 Feb. |
| K-05 | Expert leaves during the project | 2 | 4 | 8 | Second person in each task | Lead | now |
| K-03 | CRM sends wrong phone number format | 4 | 2 | 8 | 100 test orders in week 5 | IT | 10 March |

A good risk has **cause, event, effect**. "Network problems" is not a risk, it is a mood.

# 7. Stage 12: sample method of procedure

This MOP is **real**: each step was run in the lab (Document 53). In your own document, commands of a product come from its manual.

**CHG-1042. Memory limit for the user plane function, with restart.** Class: change, needs approval. Effect: all data sessions stop, registration remains. Window 01:00 to 02:00. **Measured in the lab:** steps 1 to 7 two minutes, rollback R1 to R3 one minute. Rollback latest at 01:40.

| No. | Step | Expected | OK |
|---|---|---|---|
| 1 | `bash core5g.sh status` and save the output | All functions *running* | |
| 2 | `bash core5g.sh attach` | Phone has an address, ping 3 of 3 | |
| 3 | `cp compose.yaml compose.yaml.CHG-1042` | Copy exists, same size | |
| 4 | Inform the monitoring team: "start CHG-1042" | Answer received | |
| 5 | In `compose.yaml`, line `upf`, add `mem_limit: 512m`. `diff compose.yaml.CHG-1042 compose.yaml` | **Exactly one** line differs | |
| 5a | `docker compose up -d upf`, wait 15 seconds | *Started* | |
| 6 | `docker compose logs --tail 5 upf` | *UPF initialize...done* | |
| 7 | **Check that hurts:** `bash core5g.sh attach` | New session, ping 3 of 3 | |
| 8 | Different from expected in step 6 or 7? | **Stop. Rollback R1 to R3** | |
| R1 | `cp compose.yaml.CHG-1042 compose.yaml` | | |
| R2 | `docker compose up -d upf` | *Started* | |
| R3 | Step 7 again | As before the change | |
| 9 | Watch 15 minutes, then inform: "end CHG-1042, result" | No new alarm | |

**Two lessons from the lab.** First: in step 6 the good message was not yet there after 4 seconds, so the procedure now says *wait 15 seconds*. Such details come only from trying. Second: while the UPF was away, the phone stayed **registered**, only its sessions were refused. A step like "check that the phone is registered" would say *OK* in a broken network. **Test what the customer uses.**

After the restart, the log of the SMF said *Remote PFCP restarted* and *PFCP restoration*: the SMF noticed the restart by the heartbeat and wrote the running session again into the new UPF. A good design repairs itself. Your procedure must still **prove** it.

# 8. Stage 13: sample change request

> **Title:** Add second user plane instance at site A  
> **Reason:** today one failure stops data for 4,000 users  
> **What changes:** new instance a-upf-02; SMF receives a second partner  
> **What does not change:** addresses of existing sessions, radio, billing  
> **Effect:** none expected. Worst case: sessions in area A reconnect, below 1 minute  
> **Tested:** lab, 2 April, three times, 38 minutes, evidence attached  
> **Rollback:** 17 minutes, tested. Decision latest at 03:00  
> **Window:** 11 April 01:00 to 04:00 local (22:00 to 01:00 UTC)  
> **People:** executes …, checks …, decides …, supplier support case …

# 9. Stage 19 and 20: sample test plan

| No. | Test | Expected | Result in the lab | State |
|---|---|---|---|---|
| T-01 | Known subscriber registers | *Registration accept* | accepted | pass |
| T-02 | Data session, ping | Address, 0% loss | 3 of 3 | pass |
| T-03 | Unknown subscriber | Rejected, no crash | reject *PLMN not allowed* | pass |
| T-04 | Wrong key | Rejected | reject, after *Synch failure* | pass, note 1 |
| T-05 | Wrong data network name | Registration good, session refused | refused | pass |
| T-06 | User plane down | Alarm, new sessions refused, others not affected | refused, **no alarm** | **fail** |
| T-07 | AMF down | Radio sees it at once, second AMF takes over | seen at once, **no second AMF** | not applicable in lab |
| T-08 | 53 registrations per second | No reject | not done | open |

Results of T-01 to T-05 and the first half of T-06 and T-07 are **tested output** of `labs/core5g`. Note 1: the cause code differs from the expected one, accepted by the test lead.

**See how honest a test list looks:** passes, one fail, one open. A list with only "pass" is not believed by an experienced customer.

# 10. Stage 21: the cutover night

![Cutover in steps, each with a way back](../assets/dl_cutover.svg)

| Time | Step | Who decides |
|---|---|---|
| 16:00 before | **Go / no-go.** Backup done? Rollback tested? People reachable? No other change? One "no" = no | Customer, with you |
| 00:00 | Write down numbers: sessions, success rate, payments per minute | you |
| 00:15 | 1% of users: own staff | you |
| 00:45 | 5%, one area | decision maker |
| 01:30 | 25% | decision maker |
| 02:30 | 100%, or stop here and continue next week | decision maker |
| 03:00 | Latest time for the decision to go back | decision maker |
| 04:00 | Business check: test calls, one bill, one payment | customer |
| 72 h | Reinforced watch, daily report | operations |

**Agree on the numbers before the night.** "If registration success is below 97% for 5 minutes, we go back." At 02:00 nobody discusses well.

# 11. Stage 24 to 27: acceptance and handover

**Sample acceptance**

> The customer accepts the system **with three open points**: (1) alarm for user plane failure, owner delivery, until 5 May; (2) load test, until 10 May; (3) manual page 14, until 10 May. No open point stops the service. Warranty begins on 1 May. Operation is with Tana Mobile from 1 May, 08:00.

**Handover is finished when** operations did these six things **alone**, while you only watched: daily check, restart of one instance, new test subscriber, capture and reading of a registration, restore of the configuration, ticket to the supplier with complete data.

**Remove your own access.** Accounts, keys, VPN of the project team. The list of removed accounts belongs to the handover.

# 12. What a supplier ticket needs

A bad ticket costs two days. A good one has: product, **exact release**, site, time with time zone, what happened, how many affected, what changed before, what you already checked, logs and capture of the correct minute, one good example for comparison, severity with reason, your phone.

# 13. Typical failures of projects

| Failure | Early sign | Cure |
|---|---|---|
| Requirement discovered at acceptance | "We thought that is clear" | Requirement list signed in week 2 |
| Design from memory of the last project | No reasons in the design | Each decision with a rejected alternative |
| Firewall rules at the last minute | No flow list | Flow list in the LLD, test with the real path early |
| Time zones | Two people at different hours | Always local time **and** UTC |
| Test only of good cases | All tests pass on the first day | One third negative tests |
| Nobody at the customer can operate it | Questions stay the same each week | Operations takes part from the design on |

# 14. Practice: deliver your own core

Two weekends in the homelab. You are the engineer, a friend is the customer.

1. Write 8 requirements with numbers. The friend signs.
2. HLD on two pages, LLD as a table, flow list.
3. Build two VMs: control in one, user plane in the other. Firewall only from the flow list.
4. MOP for "add a second subscriber" and "change the address pool". The friend executes, **you say nothing**. Improve the text.
5. Run the 8 tests. Repair T-06: an alarm when the user plane is away (idea: `ops.py` or Prometheus checks UDP 8805 state, or test registration with ping each minute).
6. Cutover, acceptance form, handover with the six tasks.

**Evidence for your portfolio:** all documents without private data, one capture, one page "what I would do differently".

# 15. Interview questions

**What is the difference between HLD and LLD?** HLD explains and justifies the solution for people who decide. LLD holds each value for people who type.

**A customer asks at 01:30 for a small extra change in the window. Your answer?** "I understand that it helps. It is not in the approved procedure and not tested. I write it down, and we plan it. Tonight we finish what is approved."

**Step 7 of your MOP shows a different result, and you believe it is harmless. What do you do?** I stop. I compare with the lab log, ask the reviewer, and the decision maker decides before the latest rollback time. My belief is not evidence.

**How do you know that a delivery is finished?** The customer signed, open points have dates, operations works alone, my access is removed.

# 16. Assessment

| Level | Proof |
|---|---|
| Aware | You explain the 27 stages in five phases without paper |
| Practised | Requirement list, HLD and LLD of your lab |
| Independent | Another person executed your MOP without a question |
| Proficient | A complete delivery with acceptance form, one failed test included and solved |

**Memory note:** *Understand, design, build, prove, hand over.* And: *no step without expected result, no change without way back.*

# References

- Library: Document 09 (change and people), 13 templates in `12_Practical_Projects/templates`, Document 55 (capacity, room)
- ITIL is a trademark of its owner; the terms change, incident and problem are used in the common sense
- 3GPP TS 23.501 for interfaces: <https://www.3gpp.org/specifications>
- Next: Document 57, the program, or Document 58, daily operation.
