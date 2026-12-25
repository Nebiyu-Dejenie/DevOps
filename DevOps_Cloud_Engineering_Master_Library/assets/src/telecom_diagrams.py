#!/usr/bin/env python3
"""Pictures of folder 20.  Run from the root of the library:  python3 assets/src/telecom_diagrams.py"""
import subprocess, sys; sys.path.insert(0, "tools"); from sequence import seq
C = {"b": "#E8F0FA", "g": "#DDF0DD", "o": "#FFE8C2", "r": "#F9DDDD", "w": "white"}
def dot(name, nodes, edges, rank="LR", groups=""):
    L = ['digraph g { rankdir=%s; graph [fontname="Liberation Sans",fontsize=13,bgcolor=white,nodesep=0.3,ranksep=0.5,pad=0.2]; node [shape=box,style="rounded,filled",color="#1F4E79",fontname="Liberation Sans",fontsize=12,margin="0.13,0.07"]; edge [color="#555555",fontname="Liberation Sans",fontsize=10.5,dir=none];' % rank]
    for n in nodes.strip().split("\n"): i, c, t = [x.strip() for x in n.split("|")]; L.append(f' {i} [label="{t}",fillcolor="{C[c]}"];')
    for e in edges.strip().split("\n"): p = [x.strip() for x in e.split("|")]; L.append(f' {p[0]} [label="{p[1] if len(p) > 1 else ""}"{"," + p[2] if len(p) > 2 else ""}];')
    for i, g in enumerate(x for x in groups.strip().split("\n") if x): t, m = g.split("|"); L.append(f' subgraph cluster_{i} {{ label="{t.strip()}"; style="rounded,dashed"; color="#888888"; {m} }}')
    open(f"assets/src/{name}.dot", "w").write("\n".join(L) + "\n}\n"); subprocess.run(["dot", "-Tsvg", f"assets/src/{name}.dot", "-o", f"assets/{name}.svg"], check=True)
dot("tel_big", "p|w|Phone\nr|b|Access network\\n(antennas, base stations)\nt|w|Transport\\n(fibre, routers)\nc|g|Core: control\\nwho, where, what\nu|o|Core: user plane\\ncarries voice and data\ni|w|Internet\no|w|Other operators\nb|w|Billing, provisioning,\\nmonitoring", "p->r|radio\nr->t\nt->c|signaling\nt->u|user data\nc->u|orders\nu->i\nu->o|voice, roaming data\nc->o|signaling\nb->c|management", "TB")
dot("tel_2g3g", "p|w|Phone\nb2|b|2G: BTS + BSC\nb3|b|3G: NodeB + RNC\nm|g|MSC Server + VLR\\ncalls, SMS\ng|o|MGW\\nvoice\ns|g|SGSN\\nlets data users in\ngg|o|GGSN\\ndoor to the internet\nh|r|HLR / AuC\\ncustomer data, keys\nx|w|Other telephone\\nnetworks (by GMSC)\ni|w|Internet", "p->b2\np->b3\nb2->m|A\nb3->m|Iu-CS\nb2->s|Gb\nb3->s|Iu-PS\nm->g|H.248\nm->h|MAP\ns->h|MAP\ns->gg|GTP\ng->x|voice\nm->x|ISUP\ngg->i", "LR", "Circuit part: voice | m; g;\nPacket part: data | s; gg;")
dot("tel_4g", "p|w|Phone\ne|b|eNodeB\nm|g|MME\nh|r|HSS\ns|o|SGW\ng|o|PGW\npc|g|PCRF\ni|w|Internet\nps|b|P-CSCF (SBC)\nss|b|I-CSCF, S-CSCF\nt|b|TAS\nx|w|Other networks\\n(MGCF, SBC)", "p->e|radio\ne->m|S1-MME (SCTP)\ne->s|S1-U (GTP-U)\nm->h|S6a (Diameter)\nm->s|S11 (GTP-C)\ns->g|S5/S8\npc->g|Gx (Diameter)\ng->i|SGi, APN internet\ng->ps|SGi, APN ims\nps->ss|SIP\nss->h|Cx (Diameter)\nss->t|SIP\nss->x|SIP", "TB", "EPC: packet core | m; s; g; pc;\nIMS: voice | ps; ss; t;")
dot("tel_5g", "p|w|Phone\nr|b|gNodeB\na|g|AMF\ns|g|SMF\nu|o|UPF\ni|w|Internet, IMS\nb|w|Common HTTP/2 network between the functions (service-based interface)\nau|g|AUSF\nud|r|UDM + UDR\npc|g|PCF\nn|g|NRF\nns|g|NSSF", "p->r|radio\nr->a|N2 (NGAP, SCTP)\nr->u|N3 (GTP-U)\ns->u|N4 (PFCP)\nu->i|N6\na->b\ns->b\nb->au\nb->ud\nb->pc\nb->n\nb->ns", "TB")
dot("tel_roam", "p|w|Your customer\\nabroad\nm|b|MME\\n(visited)\ns|b|SGW\\n(visited)\nx|w|IPX\\nexchange network\nh|g|HSS (home)\ng|g|PGW (home)\ni|w|Internet", "p->m\np->s\nm->x|S6a, Diameter\ns->x|S8, GTP\nx->h\nx->g\ng->i", "LR", "Foreign operator | m; s;\nHome operator | h; g;")
dot("tel_prov", "s|w|Shop, app\nc|b|CRM, orders\np|o|Provisioning\\nsystem\nh|r|HLR / HSS / UDM\ni|b|IMS, TAS\nb|b|Charging\nq|w|SIM keys file from the\\nSIM producer, encrypted", "s->c|new SIM|dir=forward\nc->p|order|dir=forward\np->h|IMSI, number, services|dir=forward\np->i|voice profile|dir=forward\np->b|tariff, balance|dir=forward\nq->h|loaded once, by few people|dir=forward")
dot("sig_map", "a|w|What do you see?\nn|r|No association\nr|o|Request without\\nany answer\ne|g|Answer with\\nan error code\no|b|Answer good,\\nservice bad\nn1|w|Network, firewall, wrong port,\\npeer process down\nr1|w|Routing, overloaded peer,\\nanswer lost on the way back\ne1|w|Data or configuration.\\nRead the cause\no1|w|User plane: address in SDP,\\nGTP path, MTU, codec", "a->n||dir=forward\na->r||dir=forward\na->e||dir=forward\na->o||dir=forward\nn->n1||dir=forward\nr->r1||dir=forward\ne->e1||dir=forward\no->o1||dir=forward")
dot("hw_family", "t|w|Solution named on Huawei's page\nv|b|Single Voice Core\np|b|Single Packet Core\ns|r|SDM\nc|g|SmartPCC\nu|o|USC\nk|w|Telco Cloud\nv1|w|MSC, MGW, CSCF, TAS\np1|w|SGSN, GGSN, MME, SGW, PGW,\\nAMF, SMF, UPF\ns1|w|HLR, HSS, UDM, AUSF, EIR\nc1|w|PCRF, PCF\nu1|w|STP, DRA, SCP, SEPP\nk1|w|NFVI, VIM (OpenStack),\\nKubernetes\nz|w|Standard elements with this job".replace("t|w|Solution named on Huawei's page\n","").replace("\nz|w|Standard elements with this job",""), "v->v1|voice|dir=forward\np->p1|data|dir=forward\ns->s1|customer data|dir=forward\nc->c1|policy|dir=forward\nu->u1|signaling|dir=forward\nk->k1|platform|dir=forward")
dot("hw_layers", "a|b|Network functions\\n(voice, packet, data)\nb|g|Platform: OpenStack, Kubernetes\nc|o|Servers, storage\nd|o|Network of the data centre\ne|w|Power, cooling, room\nm|w|Management and\\norchestration", "a->b\nb->c\nb->d\nc->e\nd->e\nm->a||constraint=false\nm->b||constraint=false\nm->c", "TB")
dot("nfv", "o|w|OSS / BSS of the operator\ne|b|Element managers\nv|b|Network functions\\nVNF, CNF\ni|g|NFVI: virtual compute, storage, network\nh|o|Hardware: servers, storage, switches\nn|r|NFVO: complete services\nm|r|VNFM: life of one function\nw|r|VIM: OpenStack, Kubernetes", "o->e\ne->v\nv->i\ni->h\no->n||constraint=false\nn->m\nm->w\nm->v||constraint=false\nw->i||constraint=false", "TB", "MANO | n; m; w;")
dot("core_net", "a|w|Administrator\nj|w|Jump server\nm|g|Management plane\ns|b|Signaling plane\\nN2, N4, S6a, SS7\nu|o|User plane\\nN3, N6\nt|w|Storage and cluster\\nplane\nf|r|Core functions\nr|w|Radio sites\np|w|Partners, roaming\ni|w|Internet\nd|w|Storage", "a->j\nj->m\nm->f\nr->s\np->s\ns->f\nr->u\nu->i\nf->u\nf->t\nt->d", "LR")
dot("dl_phases", "a|b|1 Understand\\nstages 1-4\nb|g|2 Design\\nstages 5-14\nc|o|3 Build\\nstages 15-18\nd|r|4 Prove and move\\nstages 19-24\ne|w|5 Hand over\\nstages 25-27", "a->b|signed requirements|dir=forward\nb->c|approved change|dir=forward\nc->d|commissioning report|dir=forward\nd->e|acceptance|dir=forward", "TB")
dot("dl_hld", "r|w|Radio sites\na1|g|Site A: control\\n(AMF, SMF, PCF ...)\na2|r|Subscriber data\\n(master)\na3|o|User plane A\nb1|g|Site B: control\nb2|r|Subscriber data\\n(copy)\nb3|o|User plane B\nv|w|Third room:\\nvoter\ni|w|Internet, companies\nc|w|CRM, billing, monitoring", "r->a1|N2\nr->a3|N3\nr->b1|N2\nr->b3|N3\na1->a2\nb1->b2\na2->b2|copy|constraint=false\na1->a3|N4\nb1->b3|N4\na2->v\nb2->v\na3->i|N6\nb3->i|N6\nc->a1\nc->b1", "TB", "Site A | a1; a2; a3;\nSite B | b1; b2; b3;")
dot("dl_cutover", "g|w|Go / no-go\\n16:00\na|b|1%\\nown staff\nb|b|5%\\none area\nc|o|25%\nd|g|100%\nr|r|Back to the old system\\n17 minutes, tested", "g->a||dir=forward\na->b|numbers good|dir=forward\nb->c|numbers good|dir=forward\nc->d|numbers good|dir=forward\na->r||dir=forward\nb->r||dir=forward\nc->r|before 03:00|dir=forward")
dot("pr_road", "a|b|1 Foundations\\nweeks 1-4\nb|b|2 Infrastructure\\nweeks 5-8\nc|g|3 Telecom\\nweeks 9-12\nd|g|4 Products, platform\\nweeks 13-16\ne|o|5 Delivery\\nweeks 17-20\nf|r|6 Advanced\\nweeks 21-24", "a->b|gate 1|dir=forward\nb->c|gate 2|dir=forward\nc->d|gate 3|dir=forward,constraint=false\na->d||style=invis\nd->e|gate 4|dir=forward\ne->f|gate 5|dir=forward")
dot("pr_lab", "h|w|One used PC with Proxmox\n1|b|VM lab\\n2 CPU, 2 GB\\nLinux, SSH, SQL\n2|g|VM peer + VM mon\\nnetworks, SIP, SS7,\\nmonitoring\n3|o|VM core + VM up\\n5G core, delivery project\nn|r|Own bridge, no way to\\nthe company network", "h->n\nn->1|weeks 1-4\nn->2|weeks 5-12\nn->3|weeks 12-24", "TB")
dot("pr_ssh", "k|w|Your keyboard\ns|b|ssh client\\n(your computer)\nd|g|sshd, port 22\\n(server)\nb|g|bash\\n(shell)\np|o|program, for example\\nuptime", "k->s|text|dir=both\ns->d|encrypted|dir=both\nd->b||dir=both\nb->p|starts, shows answer|dir=both", "TB")
dot("op_alarm", "p|r|02:14:03\\nswitch leaf-3 lost power\ns|o|02:14:04\\n6 servers: link down\nv|o|02:14:09\\nplatform: 3 hosts lost\nf|b|02:14:12\\n31 functions: partner lost\nc|b|02:15:00\\nsession success rate low\nx|w|186 alarms on your screen,\\nnewest on top", "p->s||dir=forward\ns->v||dir=forward\nv->f||dir=forward\nf->c||dir=forward\nc->x||dir=forward,style=dashed", "TB")
seq("flow_cs", "Phone A|MSC of A|HLR of B|MSC of B|Phone B", """Phone A>MSC of A Setup (number of B)
MSC of A>HLR of B MAP: Send Routing Information
HLR of B>MSC of B MAP: Provide Roaming Number
MSC of B>HLR of B temporary number MSRN
HLR of B>MSC of A MSRN
MSC of A>MSC of B ISUP or BICC: IAM (to MSRN)
MSC of B>Phone B Paging, Setup
Phone B>MSC of B it rings
MSC of B>MSC of A ACM: address complete
MSC of A>Phone A ringing tone
Phone B>MSC of B answers
MSC of B>MSC of A ANM: answer, charging starts
= Voice runs over the media gateways, not over these messages
Phone A>MSC of A Disconnect
MSC of A>MSC of B REL, answer RLC""")
seq("flow_imsreg", "Phone|P-CSCF|I-CSCF|S-CSCF|HSS", """= Before: the phone has an IP address on the IMS data network (APN or DNN "ims")
Phone>P-CSCF REGISTER
P-CSCF>I-CSCF REGISTER
I-CSCF>HSS Diameter Cx UAR: which S-CSCF?
HSS>I-CSCF UAA
I-CSCF>S-CSCF REGISTER
S-CSCF>HSS MAR: keys for a challenge
HSS>S-CSCF MAA
S-CSCF>Phone 401 Unauthorized, with a challenge
Phone>S-CSCF REGISTER, with the answer of the SIM (same way)
S-CSCF>HSS SAR: registered, give me the profile
HSS>S-CSCF SAA with the profile
S-CSCF>Phone 200 OK""")
seq("flow_volte", "Phone A|IMS of A|IMS of B|Phone B|PCRF / PCF", """Phone A>IMS of A INVITE with SDP offer
IMS of A>IMS of B INVITE
IMS of B>Phone B INVITE (paging first, if the phone sleeps)
Phone B>IMS of A 183 Session Progress, SDP answer
IMS of A>PCRF / PCF reserve a voice channel for A
IMS of B>PCRF / PCF reserve a voice channel for B
= Dedicated bearer (4G, QCI 1) or QoS flow (5G, 5QI 1) is created on both sides
Phone A>Phone B PRACK and UPDATE: my resources are ready
Phone B>Phone A 180 Ringing
Phone B>Phone A 200 OK (answered)
Phone A>Phone B ACK
= RTP: voice goes over the user plane, not through the CSCF
Phone A>Phone B BYE, answer 200 OK""")
seq("flow_5g", "Phone|gNodeB|AMF|AUSF, UDM|SMF|UPF", """Phone>AMF Registration request (SUCI)
AMF>AUSF, UDM who is this? give me a challenge
AUSF, UDM>AMF challenge
AMF>Phone Authentication request
Phone>AMF Authentication response
AMF>Phone Security mode command, complete
AMF>AUSF, UDM register this AMF, get the rights
AMF>Phone Registration accept
Phone>AMF PDU session request (DNN internet)
AMF>SMF create a session
SMF>AUSF, UDM session data; PCF: policy
SMF>UPF PFCP Session Establishment
SMF>AMF address and tunnel data
AMF>gNodeB resource setup; to the phone: accept
SMF>UPF PFCP Modification: the tunnel end of the gNodeB
= User data: phone, gNodeB, GTP-U tunnel (N3), UPF, internet""")
seq("flow_m3ua", "Exchange A|STP|Exchange B", """Exchange A>STP SCTP: INIT, INIT ACK, COOKIE ECHO, COOKIE ACK
Exchange A>STP ASPUP: I am here
STP>Exchange A ASPUP ACK
Exchange A>STP REG REQ: traffic for point code 1-0-1 is mine
STP>Exchange A REG RSP: routing context 1
Exchange A>STP ASPAC: send traffic now
STP>Exchange A ASPAC ACK, NTFY: active
= The same between Exchange B and STP. Then DAVA: B can be reached
Exchange A>Exchange B IAM
Exchange B>Exchange A ACM, ANM
Exchange A>Exchange B REL
Exchange B>Exchange A RLC
= ! Exchange B loses its association
STP>Exchange A DUNA: destination unavailable""")
seq("flow_sip", "Phone A|Proxy, registrar|Phone B", """Phone A>Proxy, registrar REGISTER
Proxy, registrar>Phone A 401, nonce
Phone A>Proxy, registrar REGISTER with answer
Proxy, registrar>Phone A 200 OK
Phone A>Proxy, registrar INVITE, SDP: my address, my codec
Proxy, registrar>Phone A 100 Trying
Proxy, registrar>Phone B INVITE
Phone B>Phone A 180 Ringing
Phone B>Phone A 200 OK, SDP: address and codec of B
Phone A>Phone B ACK
= RTP directly between A and B, 50 packets per second in each direction
Phone A>Phone B BYE
Phone B>Phone A 200 OK""")
