---
title: "Signaling Protocols and Call Flows"
subtitle: "Document 53. SIP, SS7 over IP, Diameter, GTP, PFCP and HTTP/2, with four labs that show every message"
---

# How to use this document

Signaling is a conversation between machines. When a call fails, the reason is almost always written in that conversation. This document teaches you to read it.

| Part | Content | Lab |
|---|---|---|
| A. Map | Which protocol in which generation, how to read a capture | – |
| B. SS7 and SIGTRAN | Old and still alive | `labs/sigtran` |
| C. SIP, SDP, RTP | Voice over IP and IMS | `labs/sip` |
| D. Diameter, GTP, PFCP, HTTP/2 | 4G and 5G | `labs/core5g` |
| E. Troubleshooting | One method for all | all |

**Tested output.** Everything marked "Tested output" comes from these labs, run on Ubuntu 24.04 with Kamailio, osmo-stp, Open5GS 2.7.2, UERANSIM 3.2.6 and tshark. They are free programs, not Huawei products. The sequence diagrams of chapters 5, 8 and 9 follow the 3GPP standards and were **not** run in a lab, because no IMS core and no radio is available.

> **Privacy first.** A capture in a real network contains phone numbers, identities, places and sometimes SMS text. You need permission, a narrow filter, a short time, encrypted storage and a deletion date. In a lab, use network code 999-70 and invented numbers.

# Part A. The map

# 1. Which protocol belongs where

**Do not mix the columns.** An MME never speaks MAP to an HLR in its normal work, and an AMF never speaks Diameter to an HSS.

| | 2G, 3G | 4G | 5G standalone | IMS (with 4G, 5G) |
|---|---|---|---|---|
| Customer data | MAP | Diameter S6a | HTTP/2 (N8, N10) | Diameter Cx, or HTTP/2 in newer releases |
| Radio to core | BSSAP, RANAP | S1AP | NGAP | – |
| Call control | ISUP, BICC | – | – | SIP |
| Data session control | GTP-C | GTP-C (S11, S5) | HTTP/2 and PFCP (N4) | – |
| User data | circuits, RTP, GTP-U | GTP-U | GTP-U | RTP |
| Policy | – | Diameter Gx, Rx | HTTP/2 (N7, N5) | Rx or N5 |
| Transport below | MTP, or SCTP with M3UA | SCTP, UDP, TCP | SCTP, UDP, TCP | UDP, TCP, SCTP |

| Protocol | Full name | One sentence | Port |
|---|---|---|---|
| **SCTP** | Stream Control Transmission Protocol | Like TCP, but with several streams, several addresses, and whole messages | – |
| **M3UA** | MTP3 User Adaptation | Carries SS7 messages over SCTP | 2905 |
| **SIP** | Session Initiation Protocol | Text messages that set up calls | 5060, with TLS 5061 |
| **SDP** | Session Description Protocol | The part inside SIP: "send voice to this address with this codec" | – |
| **RTP / RTCP** | Real-time Transport (Control) Protocol | The voice packets / the report about their quality | agreed in SDP |
| **Diameter** | (a joke: twice RADIUS) | Questions about customers, policy, credit | 3868 |
| **GTP-C / GTP-U** | GPRS Tunnelling Protocol | Control of the tunnel / the tunnel with user data | 2123 / 2152 |
| **PFCP** | Packet Forwarding Control Protocol | SMF gives orders to UPF | 8805 |
| **NGAP / S1AP** | NG / S1 Application Protocol | Base station and AMF / MME | 38412 / 36412 |
| **HTTP/2, TLS** | – | Service calls in the 5G core, encrypted in production | product setting |
| **DNS** | Domain Name System | Finds gateways and partners by name | 53 |

# 2. Four patterns explain most faults

![What you see tells you where to look](../assets/sig_map.svg)

Learn this picture before any protocol detail. **Count messages first**: request without answer, answer with error, or good answer and bad service. Then read the one message that matters.

# 3. Capture and read

On Linux, `tcpdump` or `tshark` record, Wireshark shows. On supplier equipment use its own trace function, with its manual. [VERIFY]

```bash
tcpdump -i any -w /tmp/n2.pcap -c 5000 'sctp port 38412'       # -c: stop after 5000 packets, so that the disk does not fill
capinfos /tmp/n2.pcap                                           # time, size, number of packets
tshark -r /tmp/n2.pcap -q -z io,phs                             # which protocols are inside
tshark -r /tmp/n2.pcap -Y 'ngap' -T fields -e frame.time_relative -e ip.src -e ip.dst -e _ws.col.Info
```

| Question | Wireshark display filter |
|---|---|
| All SIP errors | `sip.Status-Code >= 400` |
| One call | `sip.Call-ID == "…"`, or menu *Telephony, VoIP Calls, Flow Sequence* |
| Voice quality | menu *Telephony, RTP, RTP Streams*: lost packets, jitter |
| SCTP links that end | `sctp.chunk_type in {6, 7, 14}` (abort, shutdown) |
| Diameter answers with an error | `diameter.Result-Code != 2001` |
| 4G or 5G reject messages | `nas-5gs.mm.message_type == 0x44` (registration reject) |
| One customer | `e212.imsi == "999700000000001"` |

**Two traps.** (1) Port 7777 is not known as HTTP/2: use *Decode As*, or `-d tcp.port==7777,http2`. (2) One SCTP packet can contain **several** messages. A filter that excludes packets with acknowledgements also hides the answers that travel in the same packet. This happened while this lab was built: half of the call seemed to be missing.

# Part B. SS7 and SIGTRAN

# 4. SS7: the network behind the telephone network

**SS7**, *Signaling System No. 7*, is a separate network only for signaling. Every exchange has a number, the **point code**. Routers between them are called **STP**, *Signaling Transfer Point*.

| Layer | Name | Job |
|---|---|---|
| Application | **MAP** | HLR questions, SMS, roaming |
| Dialogue | **TCAP** | Question and answer belong together |
| Addressing | **SCCP** | Finds the partner by *global title*, a number like a phone number |
| Calls | **ISUP** | Sets up and releases calls |
| Network | **MTP** level 1 to 3 | Links and routes by point code |

**SIGTRAN** means: the same upper layers, but MTP is replaced by IP. **M3UA over SCTP** is the common form.

**Why SCTP and not TCP?** *Several streams*: one lost message does not stop all other calls. *Multihoming*: one association uses two addresses on both sides, so one network path may die. *Messages stay whole*. *A four-way start* with a cookie protects against floods.

**Lab: two exchanges and one STP**

```bash
sudo bash labs/sigtran/ss7.sh call
```

![M3UA start, call, and loss](../assets/flow_m3ua.svg)

**Tested output**, shortened:

```text
A: point code 1-0-1 is active, routing context 1
B: point code 2-0-2 is active, routing context 2
 0.40  A -> 2-0-2  IAM  initial address: please set up a call
 0.42  B -> 1-0-1  ACM  address complete: it rings
 0.92  B -> 1-0-1  ANM  answer: charging starts
 1.94  A -> 2-0-2  REL  release
 1.94  B -> 1-0-1  RLC  release complete: circuit is free
```

Read the program `exchange.py`: 80 lines, and you see that signaling is only bytes with a clear order.

**A link has three levels. All must be good:**

| Level | Good state | If not |
|---|---|---|
| 1. SCTP association | established | Address, port 2905, firewall that does not know SCTP, second path |
| 2. M3UA: ASP | up, then **active** | One side waits for the other. Who is client, who is server? |
| 3. Routing key, routing context | the same on both sides | Association is up, but no traffic. Compare point codes and context |

**Tested faults**

| Case | What you see | Lesson |
|---|---|---|
| `nostp` | `INIT` answered by `ABORT` | The computer is alive, but no program listens on the port |
| `peerdown` | The STP sends **DUNA**: destination unavailable | The STP tells you which point code is gone. The fault is behind it |
| `unknown` | IAM goes out, **nothing** comes back | This STP dropped the message without a word. No answer does not mean "network down" |

# 5. A voice call in 2G and 3G

![Voice call between two mobile customers](../assets/flow_cs.svg)

Three numbers, three jobs: the **MSISDN** is dialled, the **IMSI** finds the record, the **MSRN** (*Mobile Station Roaming Number*) is a temporary number, valid only for this call, so that the network can route to the correct MSC.

| Where it stops | Think of |
|---|---|
| After *Send Routing Information* | HLR link, number not in the HLR, number portability |
| After *Provide Roaming Number* | B is switched off, VLR lost its data, no free roaming numbers |
| After IAM | Route to the other MSC, circuits all busy, number analysis |
| After ACM, never ANM | B simply does not answer. Not a fault |
| ANM is there, but silence | Media gateway, not signaling |

**REL has a cause number.** 16 normal, 17 busy, 1 unallocated number, 3 no route, 34 no circuit, 38 network out of order, 41 temporary failure. **The cause plus its *location* tells you which network ended the call.**

# Part C. SIP, SDP, RTP

# 6. SIP in ten minutes

SIP looks like HTTP: a request, a number as answer, header lines.

| Request | Meaning | | Answer | Meaning |
|---|---|---|---|---|
| REGISTER | I am here, at this address | | 100, 180, 183 | trying, ringing, progress |
| INVITE | I want a call | | 200 | good |
| ACK | I got your final answer to INVITE | | 401, 407 | show who you are (normal!) |
| BYE | end of an answered call | | 404, 480, 484 | unknown, not reachable now, number incomplete |
| CANCEL | end before the answer | | 408, 486, 487, 488 | no answer in time, busy, cancelled, codec not accepted |
| OPTIONS | are you alive? | | 5xx, 6xx | server fault, refused everywhere |

| Header | Why it matters in troubleshooting |
|---|---|
| `Call-ID`, tags in `From` and `To` | Identify **one** call |
| `Via` | The way back for answers |
| `Record-Route`, `Route` | Who stays in the way until the end |
| `Contact` | Where to send the next request directly |
| `CSeq` | Which request an answer belongs to |

**Lab: one server, two phones, 9 cases, in one container**

```bash
cd labs/sip && docker build -t mm-sip . && docker run --rm mm-sip call show
```

![Registration and call](../assets/flow_sip.svg)

**Tested output**, call part:

```text
  0.58  A     -> PROXY  INVITE sip:999000002@ims.lab
  0.58  PROXY -> A      SIP/2.0 100 trying
  0.58  PROXY -> B      INVITE sip:999000002@127.0.0.22:5060
  0.58  B     -> PROXY  SIP/2.0 180 Ringing
  1.23  B     -> PROXY  SIP/2.0 200 OK
  1.23  A     -> PROXY  ACK sip:999000002@127.0.0.22:5060
  3.83  A     -> PROXY  BYE sip:999000002@127.0.0.22:5060
-- voice (RTP)
  127.0.0.21 40000 -> 127.0.0.22 40000   g711A   100 packets, 0 lost
```

The first `REGISTER` always gets **401**. That is not a fault: the server sends a random number, the phone answers with a calculation from its secret. The secret itself never travels.

**SDP, the important three lines**

```text
c=IN IP4 127.0.0.21                 send voice to this address
m=audio 40000 RTP/AVP 8             to this port, codec number 8
a=rtpmap:8 PCMA/8000                8 = G.711 A-law
```

**RTP numbers:** G.711 sends one packet each 20 ms: 50 per second, 160 bytes of voice each. With all headers about 87 kbit/s per direction on Ethernet. 1,000 calls: about 87 Mbit/s and 50,000 packets per second in each direction. **Packets per second** is often the limit, not Mbit/s.

| Quality | Good | Customers complain |
|---|---|---|
| Lost packets | below 1% | above 3% |
| Jitter, changes of delay | below 30 ms | above 50 ms |
| Delay in one direction | below 150 ms | above 400 ms |

# 7. SIP faults, each one tested

| Case | Final message | Where to look |
|---|---|---|
| `busy` | 486 | Nothing. Normal |
| `notregistered` | 480 after 0.0 s | B is not registered. Check registration of B, not the call |
| `wrongpassword` | 401 two times | A second 401 after an answer = wrong secret, or wrong account |
| `dead` | INVITE goes to B **three times** (0, 0.5, 1.5 s), then 408 after 3 s | B is registered but not there. Path, NAT, or phone lost its network |
| `codec` | 488 | No common codec. Compare `m=` lines |
| `cancel` | 200 for CANCEL, 487 for INVITE | Normal: A stopped before the answer |
| `incomplete` | 484 | Number analysis, wrong format |
| `oneway` | **All SIP messages are perfect**, one side hears nothing | See below |

**One-way voice**, tested output:

```text
999000002: sent 100 voice packets to 127.0.0.21, heard 0   <-- ONE-WAY OR NO VOICE
999000001: sent 100 voice packets to 127.0.0.99, heard 100
```

B wrote a wrong address (`.99`) into its SDP. A sends exactly where it was told. In real life the reason is mostly a private address behind NAT, a firewall that allows SIP but not the RTP port range, or a wrong address on a gateway. **Method:** read `c=` and `m=` in **both** SDPs. Then look at both sides: does the RTP leave, does it arrive?

# 8. Registration in IMS, and a VoLTE call

![Registration in IMS](../assets/flow_imsreg.svg)

The idea is the same as in the lab: REGISTER, 401, REGISTER, 200. New are the HSS questions by **Diameter Cx** and the answer that the **SIM** calculates (AKA). After it, an encrypted connection (IPsec) protects phone and P-CSCF.

![VoLTE call](../assets/flow_volte.svg)

What makes VoLTE different from a normal internet call: **the network reserves a channel.** P-CSCF asks PCRF or PCF, and the packet core creates a special bearer with priority (4G: QCI 1 for voice, QCI 5 for IMS signaling; 5G: 5QI 1 and 5).

**A call fails during setup: where?**

| Last good message | Meaning | Look at |
|---|---|---|
| INVITE, no 100 | P-CSCF not reached | IMS data session, P-CSCF address, IPsec |
| 100, then 403 or 404 | S-CSCF refuses | Profile, number analysis, barring |
| INVITE at the side of B, nothing back | B cannot be paged | B not registered, bad radio, MME/AMF paging |
| 183, then 580 or 503 | No voice channel | PCRF/PCF, Rx or N5, bearer refused by radio |
| 200 and ACK, then BYE after about 30 s | Media check failed or ACK lost | RTP path, SBC inactivity timer |

# Part D. 4G and 5G

# 9. Diameter

A **peer** connection begins with an introduction: **CER / CEA**, *Capabilities Exchange*. Then a watchdog (DWR / DWA) asks regularly "are you alive?". Each message is a list of fields, **AVP**, *Attribute Value Pair*.

**Tested output**, MME and HSS of the lab (`core5g.sh diameter`):

```text
MME -> HSS   Capabilities-Exchange Request(257)
HSS -> MME   Capabilities-Exchange Answer(257)
Origin-Host = mme.gradiant        Auth-Application-Id = 3GPP S6a/S6d (16777251)
CONNECTED TO 'hss.gradiant'
```

| Problem | Typical text or code | Check |
|---|---|---|
| Peers do not connect | no CEA, connection closed | Host name in the configuration must equal `Origin-Host` of the other side, **letter by letter** |
| No common application | 5010 | One side does not offer S6a |
| Cannot deliver | 3002 | Realm route in the Diameter agent (DRA) |
| Customer unknown | 5001 | Record in the HSS |
| Too busy | 3004 | Overload. Do not repeat faster |

On S6a the attach of a phone is two pairs: **AIR / AIA** (give me authentication data) and **ULR / ULA** (this customer is now at my MME, send me the profile).

# 10. GTP: a tunnel for a moving customer

The phone moves, but its IP address must stay. So its packets travel inside another packet, between fixed elements:

```text
[ outer IP: gNodeB -> UPF ][ UDP 2152 ][ GTP-U, TEID 0x1717 ][ inner IP: 10.45.0.31 -> internet ][ data ]
```

**TEID**, *Tunnel Endpoint Identifier*, says which customer session this is. **Each side chooses its own TEID**, so the two directions have different numbers. Tested in the lab: `0x00001717` up, `0x00000002` down.

> **The MTU trap.** The tunnel adds 36 bytes or more (outer IP 20, UDP 8, GTP 8, often 8 more). A path with MTU 1500 therefore carries at most about 1,456 bytes of customer packet. Too big packets disappear: small pages open, big downloads hang. Either the transport has a larger MTU, or the phone gets a smaller one (the lab gives 1,400).

# 11. A complete 5G registration, message by message

```bash
sudo bash labs/core5g/core5g.sh up        # 11 network functions, 1 base station, database
sudo bash labs/core5g/core5g.sh attach
```

![5G registration and data session](../assets/flow_5g.svg)

**Tested output**, control plane:

```text
8.37  gNB  AMF   InitialUEMessage, Registration request
8.66  AMF  gNB   Authentication request
8.69  gNB  AMF   Authentication response
8.84  AMF  gNB   Security mode command
8.86  gNB  AMF   Security mode complete
9.18  AMF  gNB   InitialContextSetupRequest, Registration accept
9.38  gNB  AMF   Registration complete, PDU session establishment request
9.69  SMF  UPF   PFCP Session Establishment Request
9.72  UPF  SMF   PFCP Session Establishment Response
9.79  AMF  gNB   PDUSessionResourceSetupRequest, PDU session establishment accept
9.84  gNB  AMF   PDUSessionResourceSetupResponse
9.87  SMF  UPF   PFCP Session Modification Request
```

**Behind it, 26 service calls.** The most important ones, tested:

| To | Call | Meaning |
|---|---|---|
| AUSF | `POST /nausf-auth/v1/ue-authentications` | Please check this customer |
| UDM | `POST /nudm-ueau/v1/suci-0-999-70-…/generate-auth-data` | Give me a challenge |
| UDR | `GET …/authentication-subscription` | Read key data from the database |
| UDM | `PUT …/registrations/amf-3gpp-access` | He is at my AMF now |
| UDM | `GET …/am-data`, `smf-select-data` | What may he do, which data networks |
| PCF | `POST /npcf-am-policy-control/v1/policies` | Mobility policy |
| SMF | `POST /nsmf-pdusession/v1/sm-contexts` | Create a data session |
| UDM | `GET …/sm-data?…dnn=internet` | Speed and address type |
| PCF | `POST /npcf-smpolicycontrol/v1/sm-policies` | Quality rules |
| AMF | `POST /namf-comm/v1/…/n1-n2-messages` | Send this to the phone and the base station |

**Names are a system:** `n` + function + service + version. `nudm-sdm` is the service *subscriber data management* of the UDM. If you can read a web server log, you can read a 5G core.

**First attach of a new SIM.** In the first run the phone answered *Authentication failure (Synch failure)*, and the AMF asked again. Reason: the counter in the SIM and the counter in the database differ. The network corrects it. **One** synch failure after a restore or a new SIM is normal, many are not.

# 12. 5G faults, each one tested

| Case | What the network says | Read it like this |
|---|---|---|
| `unknown` | *Registration reject (PLMN not allowed)* in 0.3 s, no authentication | The UDR has no record. Compare IMSI and provisioning |
| `wrongkey` | Authentication request, *Synch failure*, then reject *Protocol error* | Key in SIM and database differ |
| `baddnn` | Registration **good**, data refused: *DNN not supported or not subscribed in the slice* | Name of the data network in phone and profile |
| `upfdown` | Registration **good**, *PDU session establishment reject (Network failure)*, repeated each second | Control plane healthy, user plane dead. N4: SMF to UPF |
| `amfdown` | SCTP SHUTDOWN, the base station removes the AMF | All phones of this AMF lose signaling. In production, a second AMF takes over |

**Three lessons that no table of a textbook gives you:**

1. **The text on the phone can be wrong.** For `upfdown` the phone program wrote `OUT_OF_LADN_SERVICE_AREA`. The capture showed the real cause, *Network failure*. The program had translated the number with a wrong table. *Trust the message on the wire.*
2. **A wrong key did not look like a wrong key.** The textbook expects "MAC failure". This simulator answered "Synch failure". So many synch failures **for one SIM, every time** mean: compare the keys.
3. **The same fault can have different cause codes** in different products. Learn the *position* where the conversation stops, not only the code.

# Part E. Troubleshooting

# 13. One method for every protocol

1. **Who is affected?** One customer, one phone model, one area, one partner, all? One customer = data. One area = access or transport. One partner = link or route. All = common element, or the last change.
2. **What works?** Registration but no session: control good, look at SMF, UPF. Data but no voice: IMS.
3. **Since when, and what changed then?** Also certificates, licences, routes of partners.
4. **State of the peers:** association, ASP, Diameter peer, PFCP association. One look, before any capture.
5. **One capture at the right place** with one test customer, time synchronised, both sides if possible.
6. **Draw the ladder.** Mark the last good message. The fault is at the receiver of that message, or between.
7. **Read the cause.** Compare with a good call from before. Differences are faster than theory.
8. **Say it in one sentence with evidence:** "SMF sends PFCP session requests, UPF .22 does not answer since 02:14, change CHG-1042 began at 02:10."

# 14. An element cannot reach its remote peer

The most frequent task. Work from below:

```bash
ip route get 10.70.4.22                     # which interface, which source address?
ping -c 3 10.70.4.22                        # allowed by policy? No answer is not yet a proof
ss -na | grep -E '2905|3868|38412|8805'     # do we listen, is it connected?
tcpdump -ni any host 10.70.4.22 -c 20       # do our packets leave? does something come back?
```

| Capture shows | Meaning |
|---|---|
| SYN or INIT leaves, nothing returns | Firewall or route, or the peer's **way back** |
| Answer is RST or ABORT | Host reached, nobody listens there, or it does not know you |
| Connection, then the peer closes at once | Identity: Diameter host name, certificate, point code, wrong role |
| Connected, regular breaks each few minutes | Timer of a firewall is shorter than the heartbeat |
| Works on path 1, not on path 2 | Multihoming: the second address is missing in a rule. **Test both, before you need the second** |

**Who must act?** Reading states: you. Changing routes, firewall, peer data: change approval, and mostly the partner too.

# 15. Exercises with answers

1. Run `docker run --rm mm-sip dead show` and `notregistered show`. Both callers hear nothing useful. *How do you tell the difference in one second?* **Answer:** the time. 480 comes at once from the server. 408 comes after the timer, and INVITE was repeated.
2. In the 5G lab, run `upfdown`. Which **one** command on the SMF side would show it before a customer complains? **Answer:** the state of the PFCP association, or an alarm on it. In the capture: heartbeat requests without answer.
3. Partner says "your side sends nothing". Your capture shows INIT leaving. *Next step?* **Answer:** a capture at the partner's border at the same minute, with a test at an agreed time. Two captures end the discussion.
4. After a firewall update, data sessions work, but big downloads hang. **Answer:** MTU, or ICMP "fragmentation needed" is blocked. Tested in `labs/network/netlab.sh mtu`.
5. 2,000 calls with G.711 cross a link of 100 Mbit/s. **Answer:** 2,000 × 87 kbit/s = 174 Mbit/s in one direction. Not possible. Use a different codec or a larger link, and count packets: 100,000 per second.

# 16. Interview questions

**Why does the network answer the first REGISTER with 401?** To send a fresh random number. The answer proves the secret, without sending it, and cannot be used twice.

**SIP is good, but there is no voice. What do you do?** SIP and voice take different ways. I read both SDPs, then look for RTP at both ends and at the SBC or gateway in between.

**Why is M3UA "up" but no traffic flows?** Up is not active. I check ASP active, routing context and point codes on both sides, then the route at the STP.

**What does PFCP do, and what if it fails?** SMF programs the UPF. Existing sessions may continue, new ones fail with a session reject, although registration is good.

**How do you prove that the fault is at the partner?** Two captures, same time, same test number: our request leaves, reaches his border, no answer returns. Then I send both, without blame.

# 17. Assessment

| Level | Proof |
|---|---|
| Aware | For each protocol: generation, two neighbours, port |
| Practised | You ran all 9 SIP cases and wrote the last good message of each |
| Independent | A colleague starts one unknown case of the three labs. You name the fault in 10 minutes from the capture |
| Proficient | You add a new fault to a lab and explain it |

**Memory note:** *Count, position, cause.* Count the messages, find where the conversation stops, read the cause.

# References

- SIP RFC 3261, SDP RFC 8866, RTP RFC 3550, SCTP RFC 9260, M3UA RFC 4666, Diameter RFC 6733: <https://www.rfc-editor.org>
- 3GPP TS 23.018 (basic call), TS 24.229 (SIP in IMS), TS 29.272 (S6a), TS 29.281 (GTP-U), TS 29.244 (PFCP), TS 38.413 (NGAP), TS 24.501 (5G NAS and its cause codes): <https://www.3gpp.org/specifications>
- ITU-T Q.850: cause numbers of calls: <https://www.itu.int/rec/T-REC-Q.850>
- Wireshark filters: <https://www.wireshark.org/docs/dfref/>
- Next: Document 54, which Huawei products do these jobs.
