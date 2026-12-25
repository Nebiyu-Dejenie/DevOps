---
title: "Huawei Cloud Core Products"
subtitle: "Document 54. What is publicly verified, what must be confirmed, and how to learn a product safely"
---

# How to use this document

This document is different from the others. **It is built from public Huawei pages only, and it says for each fact where it comes from.** It contains no Huawei commands, menus or parameters, because none could be verified. A wrong command in a core network can stop the service of a country.

| Mark | Meaning |
|---|---|
| **A** | Read directly on an official public Huawei page, December 2026 |
| **B** | Seen as a title or summary of an official Huawei page in a search result. The page itself did not open for automatic reading |
| **C** | Only from other sources. Do **not** use in work before confirmation |
| **[CONFIRM]** | You must find it in your authorized documents |

> **Limits, stated openly.** The Huawei support site and the enterprise site answered "Access Denied" to automatic reading. Product manuals need a login with a contract. So this document can tell you *names and purposes*. It cannot tell you *how to operate* them. Product names also change. Check each name again before you use it in a customer document.

# 1. First: which products are yours?

"Huawei Cloud Core" is a large family. Nobody works with all of it. Before you learn a product, answer these questions **with your manager or mentor**. The answers save you months.

| No. | Question | Why |
|---|---|---|
| 1 | Which **products**, with exact name and release? | Every manual belongs to one release |
| 2 | Voice, packet core, subscriber data, signaling, or the cloud platform below? | Five different careers in the first year |
| 3 | Which **phase**: planning, installation, integration, acceptance, or operation? | Decides which documents you need first |
| 4 | Which **operator** and which existing network? | Old interfaces decide the difficulty |
| 5 | On which **platform** does it run: virtual machines, containers, dedicated hardware? | Decides whether Kubernetes or OpenStack comes first |
| 6 | Which accounts do I receive: support site, product documents, learning, lab? | Without them you cannot learn a real product |
| 7 | What may I do alone, and what only with approval? | Your safety rule from day one |

Write the answers in your private notes. Until you have them, learn what is the same everywhere: Linux, networks, signaling, 4G and 5G (Documents 16, 39, 40, 52, 53).

# 2. The families, as Huawei presents them

Huawei Carrier calls the area **Cloud Core Network**. These solutions are named on its public pages:

![Families of the public pages, and the standard elements behind them](../assets/hw_family.svg)

| Name | What the official page says, in short | Standard elements behind it | Mark |
|---|---|---|---|
| **Single Packet Core (SPC)** | One converged packet core for 2G, 3G, 4G and 5G. Cloud-native, fewer physical network elements | SGSN, GGSN, MME, SGW, PGW, AMF, SMF, UPF (*our mapping*) | A |
| **Single Voice Core (SVC)** | Converges *five voice networks into one*: the IMS network serves CS, VoLTE and Vo5G mobile voice, and PSTN and NGN fixed voice | MSC, MGW, CSCF, TAS, SBC (*our mapping*) | A |
| **SDM** | One data centre for subscriber data: mobility management, authentication, authorization. The page names **UDM, AUSF, IMS-HSS, SAE-HSS, AAA, ENS, HLR and EIR** | as named | A |
| **SmartPCC** | Policy control for 2G to 5G: session, access, mobility and device policies. Container-based microservices | PCRF, PCF (*our mapping*) | A |
| **USC** | Converged signaling: link aggregation, load balancing, overload control, routing, protocol conversion, topology hiding, signaling firewall, for **SS7, Diameter and HTTP** | STP, DRA, SCP, SEPP (*our mapping*) | A |
| **5G MEC, private networks** | Core functions near a customer or factory | UPF at the edge, and more | A |
| **New Calling** | Voice with extra functions such as translation, based on the IMS data channel | IMS with new application servers | A |
| **ICNMaster** | Automation for planning, maintenance, optimisation: digital twin, assistants for alarms and complaints | operation tools | A |
| **Telco Cloud** | The platform under all this. *Dual-engine: OpenStack + Kubernetes* | NFVI and MANO in the ETSI model | A |

"Our mapping" means: the job is clear from the description, but the page does not list the elements. [CONFIRM] in the product description.

**Read it with the engineer's eye.** Marketing pages say *what for*, never *how*, and never the limits. A sentence like "guarantees 99.999% availability" is a promise about a design, not about your site.

# 3. Product names in manuals and tickets

Colleagues will not say "Single Packet Core". They use product names. These names appear as entries of the carrier support site:

| Group of the support site | Entries seen | Mark |
|---|---|---|
| 5G Core | UNC, UDG, UDM, INCE, UPCF, UEG, UDN, UDC, USPF, UCBC | B |
| 4G packet core | CloudUGW, CloudUSN, CloudCG, CloudEPSN, CloudePDG, CloudUDN | B |
| CS & IMS | CloudIMS | B |

| Statement often heard | State |
|---|---|
| CloudUSN is the control part, CloudUGW the gateway, CloudCG the charging gateway; together "CloudEPC" | C. From an unofficial copy. Very probable, still [CONFIRM] |
| UNC holds control functions such as AMF and SMF, UDG the user plane | C. Usual reading of the names. [CONFIRM] with the product description |
| CloudMSC, CloudMGW, an SBC with the number SE2980 | C. No official page could be opened. [CONFIRM] |
| **UEN**, a small 5G core for private networks with AMF, SMF, UPF, UDM, PCF, AUSF in one system | B |

**A trap:** *Huawei Cloud*, the public cloud for companies, is a different business. Its "IMS" means *Image Management Service*, not IP Multimedia Subsystem. A search mixes them. Always add "carrier" or "core network" to the search.

# 4. Classic elements and where they went

| You read in an old document | Standard job | Look in the present for |
|---|---|---|
| MSC, softswitch, NGN | Voice control, circuits, fixed voice | Voice core |
| MGW, UMG | Voice stream | Voice core, media part |
| HLR, HSS | Subscriber data | SDM |
| SGSN, GGSN, USN, UGW | Packet core | Packet core |
| SPS, STP, DRA | Signaling routing | USC |
| ATCA | A standard for telecom hardware with plug-in boards | Replaced by servers and Telco Cloud. The SDM page itself mentions the way *from ATCA-based sites to CloudDB sites* (A) |

The short names UMG, USN, UGW and SPS in this table have mark **C**: they are used in the industry, but no official page could be opened. [CONFIRM]

# 5. The platform: Telco Cloud

What is verified:

- Telco Cloud is mapped to the **NFVI and MANO** parts of the ETSI NFV architecture (A, Huawei blog 2023). Document 55 explains these words.
- *Dual-engine: OpenStack + Kubernetes*, for virtual machines, containers in virtual machines, containers on bare metal, and bare metal servers (A).
- The page names **FusionSphere OpenStack**, and says that *Kubernetes capabilities are provided through FusionStage* (A).
- It says that common hardware of other companies is accommodated (A). So **do not assume a Huawei server** below a Huawei core.

Not verified: how the products FusionSphere, FusionStage and *Telco Converged Cloud* relate in your release, version combinations, tools for installation. [CONFIRM]

![Layers, and who is responsible](../assets/hw_layers.svg)

**The question that decides every incident is: in which layer?** Each layer has its own team, its own alarms and its own supplier contact. Draw this picture for **your** site, with real names, in the first month.

# 6. What you will do with a product, and what to look for in its manual

This is vendor-neutral. For each task, the right column tells you which chapter to open in the authorized documents.

| Task | Principle that is always true | Find in the manual [CONFIRM] |
|---|---|---|
| **Architecture** | Services run in groups with a leader or a load balancer. State is kept in a database, or nowhere | *Product Description*: components, redundancy, limits |
| **Deployment models** | One site, two sites active/standby, two sites active/active, user plane at the edge | Supported network plans |
| **Capacity** | Subscribers, sessions, throughput, transactions per second: **four limits**, the first one that is reached counts | Dimensioning rules, always with traffic model |
| **Licences** | Functions and quantities are bought. Without licence: refused, limited or only an alarm | Licence items, validity, what happens on expiry |
| **Integration** | Each interface: protocol, addresses, both names, routes, security, test case | Interface description, protocol conformity |
| **Provisioning** | One interface for the business system, one record per subscriber | Provisioning interface and its error codes |
| **Backup** | Configuration, subscriber data, licences, certificates, and the platform itself | What is saved, how long a restore takes |
| **Upgrade, expansion** | Exact path from release to release, health check first, one instance first | *Upgrade guide*, *release notes*, known problems |
| **Alarms** | Alarm = number, name, object, severity, reason, handling | *Alarm reference*: read the handling text **before** you act |
| **Performance** | Counters in intervals, compare with the same hour of last week | *Performance counter reference*, formula of each KPI |
| **Acceptance** | Test cases are agreed **before** installation | Commissioning and acceptance guide |

**Alarm reading in five steps:** 1. number and object. 2. first time, not last time. 3. is it a cause or a consequence? (one broken link makes 200 alarms) 4. what changed? 5. handling text of the manual for **your** release.

**KPIs you will hear every day.** The words are common, the exact formula belongs to the product.

| KPI | Idea | Typical wrong conclusion |
|---|---|---|
| Registration or attach success rate | good attempts / all attempts | One broken device that tries each second pulls the rate down |
| Session setup success rate | the same for data sessions | Wrong data network name of one company customer |
| Paging success rate | phones that answered | Low at night: phones are off |
| Call setup success rate, answer ratio | calls connected; calls answered | Answer ratio also falls when people do not pick up |
| CPU, memory, sessions against licence | reserve | Average hides one full instance |

# 7. Commands: how to learn them without inventing

Many Huawei telecom products use a command language called **MML**, *Man-Machine Language*. The general form is public knowledge: an operation, an object, and parameters (C: general industry knowledge, [CONFIRM] for your product):

```text
<OPERATION> <OBJECT> : <PARAMETER>=<VALUE>, … ;
```

**This library gives no real command.** Use this method for your own list, from your authorized manual:

| Column | Example of what you write |
|---|---|
| Purpose in simple words | Show the state of links to HSS |
| Command, copied from the manual, with document name, issue, page | … |
| Product and release | … |
| Class | read-only / low risk / needs approval / high risk |
| Expected output, own lab picture without real data | … |
| Seen by | mentor, date |

**Learn the reading commands first.** In many command languages the first word shows the danger: words for *list* and *display* read; *add, modify, remove, set, reset, block, activate* change. **The manual decides, not the word.** A reading command on a busy system can also cost much load: ask before large queries.

# 8. Risk classes for every action

| Class | Examples (generic) | Before you do it |
|---|---|---|
| **READ-ONLY** | Show alarms, states, versions, counters | Own account, permission for the system |
| **LOW-RISK OPERATIONAL** | Export a log, acknowledge an alarm, start a short filtered trace | Work rule of the team; tell the shift |
| **CHANGE, NEEDS APPROVAL** | Add a peer, change a route, parameter, licence file, restart of one redundant instance | Change number, method of procedure, backup, rollback, window |
| **HIGH-RISK OR DESTRUCTIVE** | Delete subscriber data, format, restore over live data, restart of both sides, upgrade | All above, supplier support online, second person, decision of the customer |

# 9. Learning paths for each family

First the common base (weeks 1 to 12 of Document 57). Then **one** path:

| If your answer in chapter 1 is | Learn in this order | Free lab here |
|---|---|---|
| **Voice core** | SIP, SDP, RTP → IMS registration, VoLTE → ISUP, SIGTRAN → number analysis → SBC → codecs, voice quality | `labs/sip`, `labs/sigtran` |
| **Packet core** | IP routing, MTU → GTP, PFCP → 4G attach → 5G registration → policy, charging → user plane performance | `labs/core5g`, `labs/network` |
| **Subscriber data** | Databases, replication (Documents 16 to 18) → HLR, HSS, UDM records → provisioning, reconciliation → key security | `labs/core5g`: read and change the test record |
| **Signaling** | SCTP → SS7 layers, M3UA → Diameter → HTTP/2 → overload, firewall | `labs/sigtran`, `core5g.sh diameter` |
| **Telco Cloud** | Linux, KVM → networks, storage → OpenStack → Kubernetes → NFV → automation | Documents 05, 38, 55 |

# 10. Documents and courses: what exists

| Source | What it gives | State |
|---|---|---|
| <https://carrier.huawei.com/en/products/core-network> | Solutions and purposes, white papers | Open, read for this document |
| <https://support.huawei.com/carrierindex/en/hwe/index.html> | Entry to carrier product documents | Login and contract for most manuals. Not readable automatically |
| Huawei support page of **CloudIMS**, with manuals and drawing symbols | Voice core | B. Look for it from the support entry |
| **HedEx Lite** | The free reader program for Huawei document packages. Named in the menu of the carrier site (A) | The packages themselves need rights |
| Huawei Talent, <https://e.huawei.com/en/talent/> | Courses and certifications | Did not open automatically. Open it in your browser |
| **5G core certification**: HCIA-5G-Core, HCIP-5G-Core | Names and exam numbers are listed by private exam sites only | **C. Confirm on Huawei Talent before you pay or plan** |

**Which certificate first?** Useful in this order: (1) a Linux or network certificate that proves your base, for example HCIA-Datacom, (2) the core certificate that your team accepts. A certificate opens the door. The work begins with the lab evidence. **Avoid "exam dumps"**: they break the rules of the exam and teach nothing.

# 11. What to ask from your company

Bring only material that you are **allowed** to use, and never put it into a public repository.

- [ ] Product description and release notes of your products
- [ ] Network plan of your project, without customer data
- [ ] One old, finished method of procedure as an example
- [ ] Alarm reference, performance counter reference
- [ ] Access to a training lab or simulator
- [ ] A mentor: one hour per week, with prepared questions

**A good first question to a mentor:** "I read chapter 3 of the product description. I understand that the session function selects the user plane by area. In our project, which table decides this, and may I see it in read-only mode?" It shows work, not only need.

# 12. Exercises with answers

1. A colleague writes: "Run this command to free the sessions", without manual page. *What do you answer?* **Answer:** thank you, please send the document name, release and page, and the change number. Until then I only read.
2. *Which statement is safe in a customer document?* (a) "The product supports 2G to 5G." (b) "According to product description X, issue 5, release Y supports …". **Answer:** (b).
3. *A manual for release 20.1 describes a parameter. Your system has 20.2.* **Answer:** find the manual for 20.2 and the change list. The parameter may have a new default.
4. *Take the picture of chapter 5 and fill it for the free 5G core lab.* **Answer:** hardware: your Proxmox host; virtualisation: KVM; platform: Docker; functions: Open5GS; management: your scripts and Grafana.

# 13. Interview questions

**What do you know about Huawei Cloud Core?** "From public documents: packet core, voice core, subscriber data, policy and signaling solutions, on a Telco Cloud with OpenStack and Kubernetes. I have not operated these products yet. I have built a free 5G core, captured complete registrations, and repaired user plane and provisioning faults. So the product is new to me, the conversation between the functions is not."

This answer is strong **because it is honest**. A specialist hears an invented experience in two minutes.

**How would you prepare for an unknown product?** Exact release, product description, release notes, alarm reference, then read-only work with a mentor, then lab, then a small approved change.

# 14. Assessment

| Level | Proof |
|---|---|
| Aware | You name the families and their standard elements |
| Practised | The layer picture of **your** site exists, checked by a colleague |
| Independent | 20 read-only commands in your own list, each with manual page and mentor signature |
| Proficient | You wrote a method of procedure that was approved with few corrections |

**Memory note:** *Name, release, page.* No command without these three.

# References (official, public)

- Core network: <https://carrier.huawei.com/en/products/core-network>, with the pages [SPC](https://carrier.huawei.com/en/products/core-network/spc), [SVC](https://carrier.huawei.com/en/products/core-network/svc), [SDM](https://carrier.huawei.com/en/products/core-network/sdm), [SmartPCC](https://carrier.huawei.com/en/products/core-network/SmartPCC), [USC](https://carrier.huawei.com/en/products/core-network/usc), [MEC](https://carrier.huawei.com/en/products/core-network/mec), [New Calling](https://carrier.huawei.com/en/products/core-network/newcalling), [ICNMaster](https://carrier.huawei.com/en/products/core-network/adn)
- Telco Cloud: <https://carrier.huawei.com/en/products/core-network/telco-cloud>
- Huawei blog, NFV and Telco Cloud, 2023: <https://blog.huawei.com/2023/06/27/nfv-telco-cloud-next-decade/>
- UEN (B): <https://e.huawei.com/en/products/wireless/cloud-core/uen>
