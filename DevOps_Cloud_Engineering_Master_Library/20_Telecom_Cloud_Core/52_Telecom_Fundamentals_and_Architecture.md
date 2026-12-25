---
title: "Telecom Fundamentals and Architecture"
subtitle: "Document 52. From 2G to 5G: every element, what it does, and how a call and a data session find their way"
---

# How to use this document

A server engineer who starts in telecom meets about 60 abbreviations in the first week. This document puts them in order. Learn **one generation at a time**. The biggest beginner mistake is to mix elements of different generations in one picture.

| Part | Content |
|---|---|
| A. The idea | Three questions, access and core, planes, identities |
| B. The generations | 2G, 3G, 4G, 5G, IMS: each with its own picture |
| C. Element cards | Every element: name, job, place, neighbours, example |
| D. Across the networks | Interconnection, roaming, numbers, provisioning, security |
| E. Practice | Questions, exercise, assessment |

**Sources.** The principles follow the public standards of 3GPP, IETF and ITU, listed at the end. They are the same for every supplier. What Huawei builds from them is in Document 54. **Tested:** the 5G part, with a real small core (Document 53, chapter 8). Not tested: radio, 2G, 3G and IMS equipment.

> **Your first rule.** The standard says *what* an element must do. The supplier decides *how* it is packed. One product can contain five standard elements, and one element can be ten virtual machines.

# Part A. The idea

# 1. Three questions of every network

A mobile network answers three questions, thousands of times per second:

1. **Who are you?** Is this SIM ours, and is it real? (*authentication*)
2. **Where are you?** In which area do we call the phone? (*mobility*)
3. **What may you do, and what does it cost?** (*service, policy, charging*)

Then it carries voice or data. All 60 abbreviations are helpers for these questions.

**Analogy.** The network is a large hotel. The *radio* is the entrance and the corridors. The *core* is the reception: it checks the passport, knows your room, opens the correct doors and writes the bill.

![Access, core and the outside world](../assets/tel_big.svg)

| Word | Simple meaning |
|---|---|
| **Access network** | The part with antennas. Called RAN, *Radio Access Network* |
| **Core network** | Computers in a few data centres that decide and connect. Your future work |
| **Transport network** | Fibres and routers between both |
| **Signaling** (control plane) | Messages *about* the service: "I want to call", "let this phone in" |
| **User plane** (media) | The voice and data itself |
| **Management plane** | How engineers and tools reach the elements |

Voice is small and must arrive now. Data is big and may wait. Signaling is tiny, but if it stops, **nothing new can start**. A running call can go on for a while when signaling is dead. That is why "the calls are fine" is not proof of health.

**CS and PS**

| | CS, *Circuit Switched* | PS, *Packet Switched* |
|---|---|---|
| Idea | One reserved way for the whole call | Packets, everybody shares the way |
| Analogy | A reserved train compartment | Letters in the post |
| Used for | Voice in 2G and 3G | Data in all generations, **everything** in 4G and 5G |

# 2. Numbers that identify a customer

| Name | Full name | Looks like (test values) | Where it is used |
|---|---|---|---|
| **IMSI** | International Mobile Subscriber Identity | `999 70 0000000001` | Stored in the SIM. The network knows you by it |
| **MSISDN** | the phone number | `+999 90 000 0001` | What people dial. It **points** to an IMSI |
| **IMEI** | International Mobile Equipment Identity | 15 digits | The device, not the customer. Stolen phones |
| **TMSI, GUTI** | temporary identity | changes | Hides the IMSI on the radio |
| **SUPI, SUCI** | 5G names: permanent, and the **encrypted** form | `imsi-…`, `suci-…` | 5G does not send the permanent identity in clear text, if the operator switches protection on |
| **MCC, MNC, PLMN** | country code + network code = network identity | `999` + `70` | 999 is reserved for tests. Use it in every lab |
| **Point code** | address of an SS7 exchange | `2-0-2` | Old signaling network (Document 53) |

**Memory note:** the *number* belongs to the contract, the *IMSI* to the SIM, the *IMEI* to the phone. New phone: only the IMEI changes. New SIM, same number: only the IMSI changes. The second one is also the way of **SIM swap fraud** (Document 19).

# Part B. The generations

# 3. 2G and 3G: voice exchange and data beside it

![2G and 3G core](../assets/tel_2g3g.svg)

- **2G (GSM)** made digital voice and SMS. **GPRS** added a second core beside it, for packets.
- **3G (UMTS)** brought faster radio. The core stayed similar, and later the **MSC was split**: a *server* for signaling and a *media gateway* for voice. This split of "brain" and "hands" comes back in every later generation.
- The HLR is the central list of customers. The VLR is a copy for those who are in this area now.

**A call from A to B, in words.** A dials. The MSC of A asks the network of B: *where is this number?* The GMSC asks the **HLR**, the HLR asks the **VLR** where B is, and B's side gives a temporary number (MSRN). The call goes there. B's phone is called in all cells of its area (*paging*). It rings. Real message names are in Document 53, chapter 4.

# 4. NGN: the fixed network becomes software

**NGN**, *Next Generation Network*, is the same idea for **fixed** telephones: a *softswitch* controls the calls, gateways turn old telephone lines (TDM, *Time Division Multiplexing*) into IP packets. Protocols: H.248 or MGCP to the gateways, SIP between the exchanges. You meet it where old exchanges are replaced. IMS is its successor.

# 5. 4G: only packets

![4G packet core and IMS](../assets/tel_4g.svg)

**LTE** is the radio, **EPC** (*Evolved Packet Core*) the core. There is **no circuit part**. The phone receives an IP address as soon as it is on. Voice needs one of these:

| Way | Meaning | What the customer sees |
|---|---|---|
| **VoLTE** | Voice over LTE, by IMS | Fast call setup, clear voice, data goes on |
| **CSFB** | *Circuit Switched Fallback*: the phone goes back to 2G or 3G for the call | Setup some seconds longer, "4G" disappears |
| **SRVCC** | A running VoLTE call moves to 2G or 3G when 4G ends | One short gap |

If 2G and 3G are switched off, CSFB is gone. Then **every** phone needs working VoLTE. That is a frequent project today.

# 6. IMS: voice as an application

**IMS**, *IP Multimedia Subsystem*, makes calls with SIP over any IP access: 4G, 5G, Wi-Fi, fixed line.

- The phone **registers** in IMS, a second time, after it registered in 4G or 5G. So a phone can have perfect data and no voice.
- **P-CSCF** is the door, **I-CSCF** finds the correct S-CSCF, **S-CSCF** is the brain with the profile of the customer.
- **TAS** (telephony application server) gives services: call forwarding, waiting, barring.
- **MGCF** and **IM-MGW** connect to old telephone networks. **SBC** protects the border to other networks.

# 7. 5G: the core becomes a group of web services

![5G core with its services](../assets/tel_5g.svg)

Three real changes:

1. **Service-based architecture.** The functions talk to each other by HTTP/2 and JSON, like web services. They find each other through a register, the **NRF**. In the lab of Document 53 you can *read* 26 such calls for one phone.
2. **Clean split of control and user plane.** SMF decides, UPF carries. UPFs can stand near the customer (*edge*, MEC).
3. **Slices.** Several logical networks on one platform, for example one for phones, one for a factory. A slice has an **S-NSSAI**: a type (SST, 1 = normal broadband) and optionally a detail (SD).

| Term | Meaning |
|---|---|
| **NSA**, *Non-Standalone* | 5G radio with the **4G core**. The phone shows "5G", but there is no 5G core in use |
| **SA**, *Standalone* | 5G radio with 5G core. Only here you find AMF, SMF, UPF and slices |
| **VoNR** | Voice over 5G radio, by the same IMS |
| **EPS fallback** | The call moves the phone from 5G to 4G and uses VoLTE there |

**First question in any 5G ticket: NSA or SA?** The answer decides in which core you search.

# 8. The same job in four generations

This table is the most useful page of the document.

| Job | 2G / 3G voice | 2G / 3G data | 4G | 5G |
|---|---|---|---|---|
| Base station | BTS, NodeB | the same | eNodeB | gNodeB |
| Who lets the phone in, knows the area | MSC with VLR | SGSN | **MME** | **AMF** |
| Who controls the session | MSC | GGSN | SGW-C, PGW-C | **SMF** |
| Who carries the user data | MGW | GGSN | SGW-U, PGW-U | **UPF** |
| Customer data | HLR | HLR | **HSS** | **UDM** with UDR |
| Secret keys, authentication | AuC | AuC | HSS | **AUSF** with UDM |
| Policy, quality | – | PCRF (later) | **PCRF** | **PCF** |
| Finding other functions | fixed tables, point codes | DNS | DNS | **NRF** |
| Protocol of customer data | MAP | MAP | **Diameter** | **HTTP/2** |
| Protocol of the user tunnel | circuits, RTP | GTP | GTP-U | GTP-U |

# Part C. Element cards

# 9. How to read the cards

Each line: what the name means, its job, where it stands, its neighbours, one example. Learn five per day with the cards in the daily app. An old name in a ticket ("the HLR is slow") often means a modern product that does several of these jobs.

# 10. Voice elements, 2G and 3G

| Element | Full name | Job in one sentence | Where it stands, neighbours | Example |
|---|---|---|---|---|
| **MSC** | Mobile Switching Centre | Connects calls and SMS, lets phones in | Core. To BSC/RNC, HLR, VLR, other MSC | It decides that a call goes to another operator |
| **MSC Server** | control half of the split MSC | Only signaling | Core. To MGW by H.248 (Mc) | Orders the MGW: connect these two voice streams |
| **GMSC** | Gateway MSC | First MSC for calls from outside; asks the HLR | Border | A call from a fixed line arrives here |
| **VLR** | Visitor Location Register | Copy of the data of phones that are here now | Usually inside the MSC | After a VLR loss, phones must register again |
| **HLR** | Home Location Register | Master data: number, IMSI, services, current area | Core, central, redundant. By MAP to MSC, SGSN | Barring of international calls is stored here |
| **AuC** | Authentication Centre | Holds the secret key of each SIM, makes challenges | With the HLR | The key itself never leaves it |
| **EIR** | Equipment Identity Register | List of blocked devices | Core | A stolen phone is refused by IMEI |
| **MGW** | Media Gateway | Carries and converts voice | Core or border. Controlled by the MSC Server | Changes a TDM channel into RTP packets |
| **STP** | Signaling Transfer Point | Router for SS7 messages | Between all SS7 elements | The lab in Document 53, chapter 4 |

# 11. IMS elements

| Element | Full name | Job in one sentence | Where it stands, neighbours | Example |
|---|---|---|---|---|
| **P-CSCF** | Proxy Call Session Control Function | First contact of the phone in IMS | Border, often inside the SBC. To S-CSCF, and to PCRF/PCF for voice quality | Asks for a reserved voice channel |
| **I-CSCF** | Interrogating CSCF | Asks the HSS which S-CSCF is responsible | IMS core | First registration of the day |
| **S-CSCF** | Serving CSCF | Registers the customer, routes the calls, calls the application servers | IMS core. To HSS by Diameter Cx | Refuses a call because the profile does not allow it |
| **TAS / MMTel AS** | Telephony Application Server | Forwarding, waiting, barring, conference | IMS. To S-CSCF by SIP | "Forward when busy" |
| **MGCF** | Media Gateway Control Function | Translates SIP and ISUP | Border to the old network | VoLTE customer calls a 2G phone |
| **IM-MGW** | IMS Media Gateway | The voice part of this border | With MGCF | Converts the voice codec |
| **MRF** | Media Resource Function | Announcements, conferences | IMS | "The number is not available" |
| **BGCF** | Breakout Gateway Control Function | Chooses where to leave IMS | IMS | Selects the MGCF for a country |
| **SBC** | Session Border Controller | Guard for SIP and voice at a border: hides, limits, repairs | Between phone and IMS, and between operators | Stops a flood of registrations |

# 12. Packet core elements, 4G

| Element | Full name | Job in one sentence | Where it stands, neighbours | Example |
|---|---|---|---|---|
| **MME** | Mobility Management Entity | Lets phones in, follows them, pages them | Control. eNodeB (S1-MME, SCTP), HSS (S6a, Diameter), SGW (S11, GTP-C) | Refuses a phone that the HSS does not know |
| **HSS** | Home Subscriber Server | Customer data and keys for 4G and IMS | Central database | Contains the allowed APNs |
| **SGW** | Serving Gateway | Fixed point while the phone moves | User path. eNodeB (S1-U), PGW (S5/S8) | Holds data while the phone sleeps |
| **PGW** | Packet Data Network Gateway | Door to the internet; gives the IP address, counts | Border. PCRF (Gx), charging (Gy, Gz) | Roaming customers use the PGW at home |
| **PCRF** | Policy and Charging Rules Function | Decides speed, quality, blocking | Control. PGW by Diameter Gx | After 10 GB, slower speed |
| **CG / OCS** | Charging Gateway / Online Charging System | Collects usage records / asks for credit in real time | Billing border | Prepaid balance is empty: session ends |
| **SGSN, GGSN** | Serving / Gateway GPRS Support Node | The same jobs as MME+SGW and PGW, for 2G and 3G | Packet core | Modern products do both together |

# 13. 5G core functions

| Function | Full name | Job in one sentence | Neighbours (reference point) | Example |
|---|---|---|---|---|
| **AMF** | Access and Mobility Management Function | The door: registration, mobility, paging | gNB (N2), phone (N1), SMF (N11) | Sends "Registration reject" |
| **SMF** | Session Management Function | Creates data sessions, chooses the UPF, gives the IP address | UPF (N4, PFCP), PCF (N7), UDM (N10) | "PDU session establishment reject" |
| **UPF** | User Plane Function | Carries, counts and limits the user data | gNB (N3), internet (N6), other UPF (N9) | The only one that sees every packet |
| **AUSF** | Authentication Server Function | Performs the authentication | AMF (N12), UDM (N13) | Compares the answer of the SIM |
| **UDM** | Unified Data Management | Customer data and identity logic | AMF (N8), SMF (N10), UDR (N35) | Decrypts the SUCI |
| **UDR** | Unified Data Repository | The database under UDM and PCF | UDM, PCF | Holds the record itself |
| **PCF** | Policy Control Function | Quality and policy | SMF (N7), AMF (N15), AF (N5) | Voice gets a guaranteed channel |
| **NRF** | Network Repository Function | Register: who offers which service, where | everybody | If it is gone, nobody finds a new partner |
| **NSSF** | Network Slice Selection Function | Selects the slice | AMF (N22) | Phone of a factory gets the factory slice |
| **SCP** | Service Communication Proxy | Optional middle point for the HTTP calls | between functions | In the lab, all calls go through it |
| **BSF** | Binding Support Function | Remembers which PCF has which session | PCF, AF | Voice finds the same PCF |
| **SEPP** | Security Edge Protection Proxy | Guard between two operators | N32 | Only door for 5G roaming signaling |
| **NEF, AF** | Network Exposure Function, Application Function | Safe interface for outside applications | N33 | A bank asks about SIM changes, with consent and contract |

# Part D. Across the networks

# 14. Interconnection and roaming

**Interconnection:** customers of two operators can call each other. It needs signaling links, voice links, a contract, test cases and a common way to count minutes.

**Roaming:** your customer is in the network of another operator.

![Roaming in 4G: home routed](../assets/tel_roam.svg)

1. The foreign MME sees the foreign IMSI and finds the home network from MCC and MNC.
2. It asks the **home HSS** (Diameter S6a, usually over an exchange network, IPX).
3. Data go back to the **home PGW** (*home routed*), or leave directly in the foreign country (*local breakout*).

Typical faults: a new partner's address range is missing in a firewall, a realm is not routed, the customer has no roaming right in the HSS, the certificate at the SEPP is too old.

# 15. Numbers and number portability

- International form: `+` country code, area or operator code, number. Rule: ITU-T E.164, at most 15 digits.
- Numbers are analysed **digit by digit from the left**. A new range must be opened in **your** tables and in those of **all** partners.
- **Number portability:** the number stays, the operator changes. So the first digits no longer say who owns the number. A database is asked before the call.
- **Emergency numbers** have their own rules and tests, by national law. Never change their routing as a side effect.

# 16. Provisioning: how a customer comes into the network

![Provisioning](../assets/tel_prov.svg)

The shop sells a SIM. The business system (CRM) sends an order to the **provisioning system**. It writes to HLR/HSS/UDM, IMS, charging. Four systems must agree.

| What the customer says | Often it means |
|---|---|
| "New SIM, no network at all" | Record missing in HSS/UDM, or wrong key loaded |
| "Internet works, calls do not" | IMS profile missing, or VoLTE not active |
| "I paid for roaming, it does not work" | Order failed in the middle: CRM says yes, HSS says no |
| "SMS arrive, but I cannot send" | SMS centre number or service right |

**Compare the systems, not the opinions**: read the record in each of the four, and find the first difference. It is the same work as the reconciliation of payments in Document 19.

# 17. Security of the core

| Risk | Protection |
|---|---|
| Foreign networks ask by SS7 or Diameter where a customer is, or take over SMS | Signaling firewall: which request may come from whom. SMS codes are therefore a weak second factor |
| Attack from the management network | Own network, jump server, MFA, named accounts, recorded sessions |
| Default passwords, old software | Hardening list before acceptance, patch plan |
| Phone attacks the core over the user plane | UPF never routes customer packets to N2, N3, N4 or management addresses |
| Customer data in captures | A capture contains IMSI, numbers, SMS text. Handle it as personal data: only with permission, filter, encrypt, delete by date |
| Keys of SIM cards | Only in the secured database or hardware module. Never in a file or mail |

> Lawful interception exists in every country, under strict law. As an engineer you do not touch it, do not ask for details, and send every request to the responsible office.

# Part E. Practice

# 18. Interview questions

**A phone shows "5G" but has no 5G core. How is that possible?** Non-standalone: 5G radio, 4G core. I check for the MME, not the AMF.

**Customer has data but no calls. Where do you begin?** Data works, so authentication, radio and packet core are good. I look at IMS: is the phone registered there? Is the IMS session (its own APN) up? One customer, one phone model or all?

**HLR, HSS, UDM: what is common, what different?** Same job, customer data and authentication. Different generation and protocol: MAP, Diameter, HTTP/2. Products often combine them, so that all generations see one record.

**Why separate control and user plane?** They grow for different reasons. Signaling grows with the number of phones, user data with traffic. Separate, I can add UPFs near the customers without touching control, and a control update does not stop packets.

**The HSS is down for five minutes. What happens?** Phones that are registered continue. New registrations, area changes that need the HSS and roaming fail. When it comes back, all come at the same time: a *signaling storm*. So recovery needs overload protection.

# 19. Exercises with answers

1. **Put in the correct generation:** MME, GMSC, UPF, PCRF, P-CSCF, SGSN, AUSF. *Answer:* 4G; 2G/3G; 5G; 4G (and later 3G); IMS, used with 4G and 5G; 2G/3G data; 5G.
2. **A new SIM: "no service". Three other new SIMs from the same box too.** *Answer:* not radio, not phone. Compare the records: probably the box was not provisioned or has wrong keys. Check one IMSI in HSS/UDM, then the job of the provisioning system.
3. **All phones of one area lose service, their calls end. Other areas are fine.** *Answer:* site, transport or base station controller there. Core elements serve all areas, so the core is less probable. Check the alarms of the links first.
4. **Draw 4G with VoLTE from memory.** Compare with chapter 5. Count your mistakes, repeat after two days.

# 20. Assessment

| Level | Proof |
|---|---|
| Aware | You explain access, core, signaling and user plane with your own analogy |
| Practised | You draw 4G and 5G from memory and name the neighbours of MME, AMF, SMF, UPF |
| Independent | For six customer complaints you name the first element to check, with reason |
| Proficient | You read a capture of a registration and explain each message (Document 53) |

**Memory note:** *Who are you: HSS, UDM. Where are you: MME, AMF. What may you: PCRF, PCF. Who carries: PGW, UPF.*

# References

- 3GPP TS 23.002, network architecture; TS 23.401, 4G packet core; TS 23.228, IMS; TS 23.501 and 23.502, 5G system and its procedures; TS 33.501, 5G security: <https://www.3gpp.org/specifications>
- ITU-T E.164 (telephone numbers), E.212 (network codes): <https://www.itu.int/rec/T-REC-E>
- Open5GS, the free core used in the lab: <https://open5gs.org/open5gs/docs/>
- Next: Document 53, protocols and call flows, with the lab.
