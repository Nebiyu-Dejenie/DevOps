#!/usr/bin/env python3
"""Build Competency_Matrix_and_Tracker.xlsx (needs openpyxl).
WARNING: running this again overwrites the workbook, including your own entries."""
from pathlib import Path
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

OUT = Path(__file__).with_name("Competency_Matrix_and_Tracker.xlsx")
P, N = "Written", "Planned"
# role, responsibility, technical, business, technologies, beginner, intermediate, advanced, lab, daily use, assessment, evidence, doc, material
M = [
("Both","Administer and troubleshoot Linux servers","OS, processes, permissions, systemd, storage","Which service each server supports","RHEL family, Debian family, openEuler/EulerOS","Files, users, services","LVM, logs, scripts","Performance, hardening, recovery","L1-L4, incident_simulator.sh","Morning health check, failed services","6 tasks without notes; 3 random faults in 15 min each","Command log, RCA note","16",P),
("Both","Manage secure remote access (SSH)","Keys, config, bastion, tunnels","Who may access what, and audit","OpenSSH, PAM tools","First login","Bastion, failures","Certificates, rotation","ssh_lab.sh","Access requests, failed logins","Repair 3 SSH faults","sshd -T output, test log","39",P),
("Both","Diagnose network problems","TCP/IP, subnetting, VLAN, routing, DNS","Partner links and their impact","ip, ss, dig, tcpdump, nftables, Huawei VRP","Layers, subnets","Path method","OSPF, BGP, IPsec","network_lab.sh, subnet_trainer.py","Connectivity incidents","9/10 at quiz level 3; diagnose 6 faults","Capture + written cause","40-42",P),
("Both","Provide DNS, DHCP, NTP and LDAP services","Service configuration","Dependency of all systems","BIND/dnsmasq, chrony, LDAP, AD","What each does","Install and test","Redundancy, security","services lab N1 (Doc 43), role dns (Doc 50)","Name and time problems","Build a redundant DNS pair","Config in Git","43",P),
("Infra","Install and maintain physical servers","CPU, RAM, RAID, power, firmware","Warranty, spare parts, SLA","FusionServer, TaiShan, iBMC, Redfish","Components","20-step deployment","Acceptance tests, automation","Mock Redfish; authorised lab server","Hardware health, disk replacement","Acceptance test with an observer","Signed checklist","31-33","Written; verify on your model"),
("Infra","Manage storage, RAID, SAN and NAS","RAID, LVM, filesystems, multipath","Capacity forecast and cost","mdadm, LVM, NFS, iSCSI","Three connection types","LVM growth","Performance, SAN","raid_lab.sh, lvm_lab.sh, network_storage_lab.sh","Capacity, degraded arrays","Build, break and rebuild RAID 10","Before/after report","44",P),
("Infra","Administer virtualization platforms","Hypervisor, virtual network, HA","Consolidation, licence cost","Proxmox VE, KVM, ESXi, Hyper-V, FusionCompute","VM and hypervisor","Snapshots, backup","HA, migration","Doc 38, Lab V2 on Proxmox","VM health and capacity","Migrate and restore a VM","Test record","38",P),
("Infra","Administer Windows Server","AD, DNS, GPO, IIS, PowerShell","User access, office services","Windows Server","Install, users","AD, GPO, IIS","Automation, hardening","Doc 36, own VM","Accounts, patches, events","Build a small AD domain","Scripts, screenshots","36","Written; not tested here"),
("Infra","Support enterprise UNIX","Identify, monitor, support","Legacy risk","AIX, Solaris","Recognise","Daily commands","Vendor escalation","Doc 37 chapter 6 (free labs), no AIX hardware","Health checks","Oral test","Notes","37","Written; not tested here"),
("MM","Query and analyse transaction data","SQL, joins, windows","Definitions: volume, value, active","PostgreSQL, MySQL, Oracle","SELECT, WHERE","Joins, CTE","Windows, plans","training_db, 10 exercises","Business questions","6 new questions, each validated twice","Queries + validation","17",P),
("MM","Support and operate databases","Backup, locks, tuning, replication","RPO, RTO, data protection","PostgreSQL, MySQL, Oracle, Redis","Roles, backup","PITR, locks","HA, upgrades","pitr_lab.sh, deadlock_lab.sh, replication labs, MySQL lab","Database health check","Recover deleted data to the second","Lab output, measured RTO","18",P),
("MM","Understand mobile money products and flows","Transaction lifecycle, ledger, idempotency","Deposits, loans, fees, settlement","API, queue, database","Products, actors","12 flows","Architecture, failure design","Lab P1 (Doc 20), trace_payment.sh","Explain a payment status","Draw 3 flows from memory","Diagrams","19, 20",P),
("MM","Reconcile and settle transactions","File matching, exceptions","Finance cut-off, liability","SQL, CSV/ISO files, Python","Why reconcile","Exception types","Automation, controls","Lab R1 (Doc 24)","Daily exceptions","Classify 35 exceptions","Exception report","24",P),
("MM","Troubleshoot failed, pending and duplicate payments","Trace by reference across layers","Customer communication, refund rules","SQL, logs, API","Statuses","10-minute trace","Prevention","Doc 29 chapter 2","Customer complaints","Trace 5 unknown cases","Incident reports","23, 29",P),
("MM","Maintain mobile applications (Android, iOS)","App life cycle, API, TLS, crash logs","Store release, customer impact","Android Studio, Xcode, adb, crash reporting","How apps work","Client or backend?","Release management","Labs M1, M2 (Doc 21)","Login and crash reports","Classify 10 faults by layer","Test notes","21",P),
("MM","Analyse business performance","Cohorts, trends, pandas","Merchants, agents, KYC, retention","Python, pandas, Matplotlib, BI","Clean data","Trends","Recommendations","Doc 22, 25 with training data","Weekly report","Present 3 findings","Report","22, 25",P),
("Both","Prepare operational and incident reports","Facts, timeline, RCA","Stakeholder language","Templates","Daily report","Incident report","RCA, trends","Doc 29 exercises","Daily report","Report for 24 June, reviewed","Reviewed document","29",P),
("Both","Carry out daily operations checks","Baselines, dashboards","Business hours, cut-off times","server_healthcheck.sh, healthcheck.sql","What to check","Interpret","Automate","Doc 29","Morning and evening checks","5 observed days","Signed checklists","10, 29",P),
("DevOps","Automate with Bash, Python and PowerShell","Safe scripting, APIs, JSON","Time saved, risk","Bash, Python, PowerShell","Read scripts","Write and test","Packages, tests","ops_scripts (Doc 47)","Routine tasks","Write a tested report script","Git repository","02, 47",P),
("DevOps","Infrastructure as Code","State, modules, idempotency","Repeatability, audit","Terraform, Ansible, CloudFormation","Why IaC","First playbook","Modules, testing","terraform, ansible (Doc 02)","Server builds","Rebuild a VM with one command","Git + run log","02, 04",P),
("DevOps","Build and run CI/CD and GitOps","Pipelines, artifacts, rollback","Release risk","Git, Jenkins, GitHub Actions, GitLab, Argo CD","Git basics","Pipeline","Blue-green, canary, GitOps","pipelines, release, gitops","Deployments","Failed deployment rolls back","Pipeline log","03",P),
("DevOps","Operate containers and Kubernetes","Images, pods, services, storage","Availability, cost","Docker, Kubernetes, Helm","Containers","Deployments","Security, operations","container, kubernetes, helm (Doc 05)","Pod failures","Repair 5 broken workloads","Manifests","05",P),
("DevOps","Deploy and operate applications","systemd, proxy, TLS","Release windows","Nginx, HAProxy, Java, Node.js, Python, .NET","Service unit","Reverse proxy, TLS","Zero-downtime release","app_deploy (Doc 46), server_role.sh (Doc 50)","Deployment support","Deploy with rollback","Change record","46",P),
("DevOps","Design cloud and hybrid infrastructure","Networks, compute, IAM","Cost, data location rules","AWS, Azure, GCP, Huawei Cloud","Cloud ideas","Network + VM","HA, FinOps","aws_three_tier, finops.py","Capacity, cost review","45-minute design defence","Design document","04",P),
("DevOps","Monitor services and design alerts","Metrics, logs, traces, SLO","Customer-facing indicators","Prometheus, Grafana, OpenSearch, Splunk","What to measure","Dashboards","SLO, alert design","monitoring, logging labs","Alerts, trends","Alert for the 24 June fault","Alert rule + test","06, 48",P),
("DevOps","Secure infrastructure (DevSecOps)","IAM, secrets, patching, scanning","Risk, ISO 27001, audit","Vault, scanners, WAF, SELinux","Least privilege","Hardening","Automation, compliance","vault, waf, scan, hardening","Alerts, patches","Harden and scan a VM","Before/after scan","07, 45",P),
("Both","Backup, disaster recovery and continuity","RPO, RTO, replication","Business impact analysis","pgBackRest, Proxmox Backup, replication","3-2-1","Restore tests","DR exercise","dr_drill.sh, backup_lab.sh, platform_drill.sh","Backup check","DR test with measured times","DR test report","08, 18, 50",P),
("Both","Handle incidents, changes and suppliers (ITIL)","Severity, RCA, change control","SLA, contracts, escalation","Ticket tool","Terms","Change and incident","Leadership, risk","Templates in Doc 29","Tickets, escalations","Lead a simulated S1","Timeline + RCA","09, 10, 11, 29",P),
("Both","Design an enterprise mobile money architecture","All layers and failure modes","Cost, regulation, growth","All of the above","Components","Connections","Trade-offs","Doc 28 cases, platform_drill.sh","Improvement proposals","Defend a design","Architecture document","26, 28, 50",P),
 ("Core", "Explain and draw mobile networks 2G to 5G and IMS", "Elements, interfaces, identities", "Which generations and products the operator uses", "3GPP architecture, IMS", "4G and 5G picture", "Call and data flows, roaming", "Capacity, resilience, storms", "Document 52 exercises", "Fault scope: access, core, user plane", "Draw 4G, 5G and IMS from memory", "Photo of drawings, 5-minute talk", "52",P),
 ("Core", "Diagnose signaling faults (SIP, SS7, Diameter, 5G)", "SCTP, M3UA, SIP, SDP, Diameter, GTP, NGAP", "Partner links, privacy of traces", "tshark, Kamailio, Osmocom, Open5GS", "Good flow of each protocol", "Named faults in the lab", "Unknown fault in 10 minutes", "labs sip, sigtran, core5g", "Partner tickets, failed calls", "Name an unknown case from the capture", "Capture with your explanation", "53",P),
 ("Core", "Operate the supplier's core products under supervision", "Exact product and release, manuals, alarms", "Access rules, support contract", "Huawei Cloud Core products [CONFIRM]", "Name families and layers", "20 read-only commands from the manual", "Change under approval", "Document 54, chapter 7", "Health checks, alarms", "Explain layers and health of one product to a mentor", "Checked command list (private)", "54",P),
 ("Core", "Build and check telecom cloud and data centre", "NFV, OpenStack, Kubernetes, QoS, power", "Site rules, supplier of each layer", "OpenStack, Kubernetes, DPDK, SR-IOV", "NFV picture", "VRF, QoS, StatefulSet", "Capacity and availability", "labs network, Document 55", "Site visits, platform alarms", "Calculate power and availability of a small site", "Calculation, lab log", "55",P),
 ("Core", "Deliver a core project from survey to handover", "Requirements, HLD, LLD, MOP, test, cutover", "Contract, windows, acceptance rules", "36 templates", "Read a MOP", "Write LLD and MOP", "Lead a cutover", "Document 56, templates 19-36", "Installations, integrations, upgrades", "MOP of the lab core executed by another person", "Complete document set of the lab", "56, 57",P),
 ("Core", "Lead incidents and speak to customers", "Investigation, English, reporting", "Severity rules, contacts", "Templates 14, 15, 33", "First message", "Incident report without questions", "Lead a bridge", "19 cases, Document 58", "Calls, updates, RCA", "Simulated incident with customer role", "Report, recording", "58",P),
]
DOCS = [(0,"Master Learning Roadmap",P),(1,"Linux and Infrastructure Fundamentals",P),(2,"DevOps Engineering and Automation",P),(3,"Git, CI/CD and GitOps",P),(4,"Cloud and Hybrid Infrastructure",P),(5,"Docker and Kubernetes",P),(6,"Observability and Monitoring",P),(7,"DevSecOps and Enterprise Security",P),(8,"Backup, DR and Business Continuity",P),(9,"IT Operations and Leadership",P),(10,"Daily DevOps Operations Handbook",P),(11,"Enterprise Runbooks",P),(12,"Practical Projects Portfolio",P),(13,"Interview Preparation",P),(14,"Glossary and Quick Reference",P),(15,"Flashcards and Assessments",P),(16,"Linux System Administration",P),(17,"Advanced SQL",P),(18,"DBA Practical Handbook",P),(19,"Mobile Money and Digital Financial Services",P),(20,"Payment and Wallet Transaction Architecture",P),(21,"Mobile Application Maintenance",P),(22,"Financial Data Analysis",P),(23,"Mobile Money Production Troubleshooting",P),(24,"Reconciliation and Settlement",P),(25,"Business Operations and Performance Analytics",P),(26,"Integrated Mobile Money and DevOps Handbook",P),(27,"Linux, SQL, DBA Interview and Assessment Guide",P),(28,"Architecture and Case Studies",P),(29,"Daily Checklist and Reporting Templates",P),(30,"Skills Gap and Competency Tracker",P),(31,"Huawei Server Hardware and Architecture",P),(32,"Huawei iBMC and Remote Management","Written; Huawei details to verify on your model"),(33,"Physical Server Deployment Handbook",P),(34,"Enterprise Linux Distributions",P),(35,"EulerOS and openEuler Administration","Written; EulerOS details to verify"),(36,"Windows Server Administration","Written; not tested here"),(37,"Enterprise UNIX Fundamentals","Written; not tested here"),(38,"VMware, Hyper-V, KVM, Proxmox",P),(39,"SSH and Remote Server Management",P),(40,"Enterprise Networking",P),(41,"TCP/IP, Subnetting, VLANs, Routing",P),(42,"Network Troubleshooting Handbook",P),(43,"DNS, DHCP, NTP, LDAP",P),(44,"Storage, RAID, SAN, NAS, LVM",P),(45,"Linux and Windows Hardening",P),(46,"Application Installation and Deployment",P),(47,"Automation with Bash, Python, PowerShell",P),(48,"Infrastructure Monitoring and Maintenance",P),(49,"Huawei Server Operations and Troubleshooting",P),(50,"End-to-End Deployment Projects",P),(51,"Daily Cockpit and Expert Path",P),(52,"Telecom Fundamentals and Architecture",P),(53,"Signaling Protocols and Call Flows",P),(54,"Huawei Cloud Core Products","Written; Huawei details to verify on your release"),(55,"Telecom Cloud and Data Centre","Written; OpenStack part not tested"),(56,"Cloud Core Project Delivery",P),(57,"Six-Month Cloud Core Program",P),(58,"Cloud Core Operations and Communication",P),(59,"Work Desk for Every Day",P),(60,"Plan, Track and Finish",P)]
SKILLS = [("16","Navigate files, find and search"),("16","Permissions, ACL, SELinux/AppArmor diagnosis"),("16","Users, groups, sudo rules"),("16","systemd services and journal"),("16","Packages and safe patching"),("16","Text tools and log analysis"),("16","Bash scripts and scheduling"),("16","LVM and online growth"),("16","Boot rescue"),("16","CPU, memory and disk incidents"),
("39","Key login and SSH hardening"),("39","Bastion and tunnels"),("39","SSH failure diagnosis"),("40-42","Subnetting without a calculator"),("40-42","VLANs and routing"),("40-42","Path method and packet capture"),("40-42","DNS diagnosis"),
("31-33","Server components and architecture"),("31-33","iBMC administration"),("31-33","Physical deployment and acceptance test"),("44","RAID choice and rebuild"),("44","NAS, SAN, multipath"),
("17","SELECT, filters, groups"),("17","Joins without fan-out"),("17","CTE and window functions"),("17","Business questions and validation"),("17","Integrity checks and duplicates"),("17","Execution plans and indexes"),
("18","Roles and least privilege"),("18","Backup with verified restore"),("18","Point-in-time recovery"),("18","Locks and deadlocks"),("18","Replication and failover"),("18","Database health check"),
("19-20","Payment flows and double entry"),("24","Reconciliation and settlement"),("23","Payment incident handling"),("21","Client, backend, database or network fault?"),("22","Python data analysis"),("29","Daily report and handover"),("29","Incident report and RCA"),
("02","Terraform"),("02","Ansible"),("47","Python automation"),("03","Git workflow"),("03","CI/CD pipeline with rollback"),("05","Docker"),("05","Kubernetes operations"),("06","Metrics, dashboards, alerts"),("06","Central logging"),("07","Secrets, scanning, hardening"),("08","DR test"),("04","Cloud network and IAM"),("04","Cost optimisation"),("36","Windows Server and AD"),("38","Hypervisor administration"),("09","Change, problem and supplier management"),("28","Architecture design and defence"),("52","2G to 5G and IMS drawn from memory"),("53","SIP, SS7, Diameter: named faults"),("53","Unknown signaling fault in 10 minutes"),("54","20 read-only product commands from the manual"),("55","NFV, OpenStack, telecom networks"),("56","HLD, LLD, MOP executed by another person"),("56","Test, cutover, acceptance"),("58","Incident lead and customer messages")]
UNKNOWN = [("The exact text of both job descriptions","The matrix uses your written request instead","You"),("Server models, generations, CPU architecture","Drivers, OS support, spare parts","Asset owner"),("Operating systems and versions in use","Which commands and lifecycles apply","Platform team"),("Database product and version (Oracle, GaussDB, MySQL, ...?)","Backup, tuning and SQL dialect","DBA"),("Mobile money platform and its modules","Flows, log locations, status codes","Application owner or vendor"),("Transaction status list and what each means","Correct answers to customers","Application owner"),("Partner list, file formats, cut-off times","Reconciliation","Finance operations"),("Monitoring, logging and ticket tools","Daily checks","Operations lead"),("Your authority: restart, change, escalate","Safe work","Manager"),("Severity levels, SLA and escalation contacts","Incidents","Service manager"),("Approved change windows","Maintenance","Change manager"),("Rules about customer data and data location","Exports, cloud, logs","Security, compliance")]

F, HDR, INP = "Arial", PatternFill("solid", fgColor="1F4E79"), PatternFill("solid", fgColor="FFF8DC")
thin = Side(style="thin", color="D0D0D0"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
wb = Workbook()


def sheet(title, headers, rows, widths, inputs=(), freeze="A2", landscape=True):
    ws = wb.create_sheet(title); ws.append(headers)
    for r in rows: ws.append(list(r))
    for c, w in enumerate(widths, 1): ws.column_dimensions[L(c)].width = w
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=len(headers)):
        for c in row:
            c.font = Font(name=F, size=10, bold=c.row == 1, color="FFFFFF" if c.row == 1 else ("0000FF" if c.column in inputs else "000000"))
            c.alignment = Alignment(wrap_text=True, vertical="top"); c.border = BOX
            if c.row == 1: c.fill = HDR
            elif c.column in inputs: c.fill = INP
    ws.freeze_panes = freeze; ws.auto_filter.ref = f"A1:{L(len(headers))}{ws.max_row}"
    if landscape: ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"
    return ws


lvl = DataValidation(type="whole", operator="between", formula1="0", formula2="5", showErrorMessage=True, error="Use a level from 0 to 5")
ws = wb.active; ws.title = "Start"
n, k, d = len(SKILLS) + 1, len(M) + 1, len(DOCS) + 1
rows = [("Competency Matrix and Study Tracker",), ("Yellow cells with blue text are yours to fill in. Everything else is calculated or reference.",), (),
 ("Your progress", "Value"),
 ("Skills in the tracker", "=COUNTA('Skills Tracker'!B2:B%d)" % n),
 ("Skills at level 3 or higher, with evidence", "=COUNTIFS('Skills Tracker'!C2:C%d,\">=3\",'Skills Tracker'!E2:E%d,\"?*\")" % (n, n)),
 ("Percent independent", "=B6/B5"),
 ("Claims without evidence (must be 0)", "=COUNTIF('Skills Tracker'!G2:G%d,\"EVIDENCE MISSING\")" % n),
 ("Study hours logged", "=SUM('Study Log'!C3:C500)"), (),
 ("Library progress", "Value"),
 ("Documents in the library", "=COUNTA('Coverage'!B2:B%d)" % d),
 ("Still planned", "=COUNTIF('Coverage'!C2:C%d,\"Planned\")" % d),
 ("Responsibilities with full material", "=COUNTIF('Competency Matrix'!O2:O%d,\"Written\")" % k),
 ("Responsibilities in total", "=COUNTA('Competency Matrix'!B2:B%d)" % k), (),
 ("Level", "Evidence that is required"), (0, "Not started"), (1, "Aware: you can explain it simply. Reading alone never gives more than 1"), (2, "Practised: lab completed with the guide"), (3, "Independent: repeated without notes, and a planted fault solved"), (4, "Proficient: within a time limit, automated and documented"), (5, "Can lead: designed, defended and taught to somebody else"), (),
 ("Sheets", "Purpose"), ("Competency Matrix", "Each responsibility: knowledge, lab, assessment, evidence. The status comes from the level you enter"), ("Skills Tracker", "Your level for each skill. From level 2 the sheet asks for evidence"), ("Study Log", "One line per day. Row 2 is an example"), ("Coverage", "Honest status of each document"), ("To Confirm", "Facts about your real environment that must not be guessed")]
for r in rows: ws.append(list(r))
ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 48, 82
for row in ws.iter_rows():
    for c in row: c.font = Font(name=F, size=10); c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
ws["A1"].font = Font(name=F, size=16, bold=True, color="1F4E79")
for r in (4, 11, 17, 25):
    for c in "AB": ws[f"{c}{r}"].font = Font(name=F, size=10, bold=True, color="FFFFFF"); ws[f"{c}{r}"].fill = HDR
ws["B7"].number_format = "0%"

hdr = ["Role","Job responsibility","Required technical knowledge","Required business knowledge","Relevant technologies","Beginner concepts","Intermediate concepts","Advanced concepts","Practical laboratory","Daily workplace application","Assessment method","Evidence of competence","Your level (0-5)","Completion status","Study material","Document"]
rows = []
for i, m in enumerate(M, 2):
    rows.append(m[:12] + (0, f'=IF(M{i}>=4,"Competent",IF(M{i}>=3,"Independent, keep practising",IF(M{i}>=1,"In progress","Not started")))', m[13], m[12]))
ws = sheet("Competency Matrix", hdr, rows, [9,28,27,25,27,18,18,20,25,22,28,22,9,16,14,11], inputs=(13,), freeze="C2")
ws.add_data_validation(lvl); lvl.add(f"M2:M{k}")
lv2 = DataValidation(type="whole", operator="between", formula1="0", formula2="5", showErrorMessage=True, error="Use a level from 0 to 5")
rows = [(a, b, 0, None, None, None, f'=IF(AND(C{i}>=2,LEN(TRIM(E{i}))=0),"EVIDENCE MISSING",IF(C{i}>=3,"Independent",IF(C{i}>=1,"In progress","Not started")))') for i, (a, b) in enumerate(SKILLS, 2)]
ws = sheet("Skills Tracker", ["Document","Skill","Level (0-5)","Date tested","Evidence (link or file)","What I still cannot do","Status"], rows, [11,46,11,13,40,40,20], inputs=(3,4,5,6), freeze="C2")
ws.add_data_validation(lv2); lv2.add(f"C2:C{n}")
for r in range(2, n + 1): ws[f"D{r}"].number_format = "yyyy-mm-dd"
ws.conditional_formatting.add(f"G2:G{n}", FormulaRule(formula=['$G2="EVIDENCE MISSING"'], fill=PatternFill("solid", bgColor="F8D7D7")))
ws.conditional_formatting.add(f"G2:G{n}", FormulaRule(formula=['$G2="Independent"'], fill=PatternFill("solid", bgColor="DDF2DD")))
ex = ("2027-01-04 (example)", "16 chapter 1", 3, "Lab VM created", "Load average with disk waiters", "Repeat chapter 1 questions", "18/20")
ws = sheet("Study Log", ["Date","Topic","Hours","Lab and result","I could not explain","Tomorrow","Recall score"], [ex] + [(None,) * 7 for _ in range(120)], [20,28,9,36,36,32,13], inputs=range(1, 8))
for c in ws[2]: c.font = Font(name=F, size=10, italic=True, color="808080")
sheet("Coverage", ["No.","Document","Status"], DOCS, [7,52,36], landscape=False)
sheet("To Confirm", ["What we do not know","Why it matters","Who probably knows","Answer","Source and date"], [u + (None, None) for u in UNKNOWN], [44,38,26,36,24], inputs=(4, 5))
wb.save(OUT); print(OUT.name, len(M), "responsibilities,", len(SKILLS), "skills,", len(DOCS), "documents")
