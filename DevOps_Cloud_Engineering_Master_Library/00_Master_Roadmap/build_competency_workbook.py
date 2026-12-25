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
("Both","Diagnose network problems","TCP/IP, subnetting, VLAN, routing, DNS","Partner links and their impact","ip, ss, dig, tcpdump, nftables, Huawei VRP","Layers, subnets","Path method","OSPF, BGP, IPsec","network_lab.sh, subnet_trainer.py","Connectivity incidents","9/10 at quiz level 3; diagnose 6 faults","Capture + written cause","40-42","Foundation written"),
("Both","Provide DNS, DHCP, NTP and LDAP services","Service configuration","Dependency of all systems","BIND/dnsmasq, chrony, LDAP, AD","What each does","Install and test","Redundancy, security","Planned","Name and time problems","Build a redundant DNS pair","Config in Git","43",N),
("Infra","Install and maintain physical servers","CPU, RAM, RAID, power, firmware","Warranty, spare parts, SLA","FusionServer, TaiShan, iBMC, Redfish","Components","20-step deployment","Acceptance tests, automation","Mock Redfish; authorised lab server","Hardware health, disk replacement","Acceptance test with an observer","Signed checklist","31-33",P),
("Infra","Manage storage, RAID, SAN and NAS","RAID, LVM, filesystems, multipath","Capacity forecast and cost","mdadm, LVM, NFS, iSCSI","Three connection types","LVM growth","Performance, SAN","raid_lab.sh, lvm_lab.sh","Capacity, degraded arrays","Build, break and rebuild RAID 10","Before/after report","44","Foundation written"),
("Infra","Administer virtualization platforms","Hypervisor, virtual network, HA","Consolidation, licence cost","Proxmox VE, KVM, ESXi, Hyper-V, FusionCompute","VM and hypervisor","Snapshots, backup","HA, migration","Planned","VM health and capacity","Migrate and restore a VM","Test record","38",N),
("Infra","Administer Windows Server","AD, DNS, GPO, IIS, PowerShell","User access, office services","Windows Server","Install, users","AD, GPO, IIS","Automation, hardening","Planned","Accounts, patches, events","Build a small AD domain","Scripts, screenshots","36",N),
("Infra","Support enterprise UNIX","Identify, monitor, support","Legacy risk","AIX, Solaris","Recognise","Daily commands","Vendor escalation","Planned (no hardware)","Health checks","Oral test","Notes","37",N),
("MM","Query and analyse transaction data","SQL, joins, windows","Definitions: volume, value, active","PostgreSQL, MySQL, Oracle","SELECT, WHERE","Joins, CTE","Windows, plans","training_db, 10 exercises","Business questions","6 new questions, each validated twice","Queries + validation","17",P),
("MM","Support and operate databases","Backup, locks, tuning, replication","RPO, RTO, data protection","PostgreSQL, MySQL, Oracle, Redis","Roles, backup","PITR, locks","HA, upgrades","pitr_lab.sh, deadlock_lab.sh, tuning_lab.sql","Database health check","Recover deleted data to the second","Lab output, measured RTO","18",P),
("MM","Understand mobile money products and flows","Transaction lifecycle, ledger, idempotency","Deposits, loans, fees, settlement","API, queue, database","Products, actors","12 flows","Architecture, failure design","training_db (data ready)","Explain a payment status","Draw 3 flows from memory","Diagrams","19, 20",N),
("MM","Reconcile and settle transactions","File matching, exceptions","Finance cut-off, liability","SQL, CSV/ISO files, Python","Why reconcile","Exception types","Automation, controls","Q11, C1-C4 (ready)","Daily exceptions","Classify 35 exceptions","Exception report","24",N),
("MM","Troubleshoot failed, pending and duplicate payments","Trace by reference across layers","Customer communication, refund rules","SQL, logs, API","Statuses","10-minute trace","Prevention","Doc 29 chapter 2","Customer complaints","Trace 5 unknown cases","Incident reports","23, 29","Partly written"),
("MM","Maintain mobile applications (Android, iOS)","App life cycle, API, TLS, crash logs","Store release, customer impact","Android Studio, Xcode, adb, crash reporting","How apps work","Client or backend?","Release management","Planned","Login and crash reports","Classify 10 faults by layer","Test notes","21",N),
("MM","Analyse business performance","Cohorts, trends, pandas","Merchants, agents, KYC, retention","Python, pandas, Matplotlib, BI","Clean data","Trends","Recommendations","Planned (data ready)","Weekly report","Present 3 findings","Report","22, 25",N),
("Both","Prepare operational and incident reports","Facts, timeline, RCA","Stakeholder language","Templates","Daily report","Incident report","RCA, trends","Doc 29 exercises","Daily report","Report for 24 June, reviewed","Reviewed document","29",P),
("Both","Carry out daily operations checks","Baselines, dashboards","Business hours, cut-off times","server_healthcheck.sh, healthcheck.sql","What to check","Interpret","Automate","Doc 29","Morning and evening checks","5 observed days","Signed checklists","10, 29","Partly written"),
("DevOps","Automate with Bash, Python and PowerShell","Safe scripting, APIs, JSON","Time saved, risk","Bash, Python, PowerShell","Read scripts","Write and test","Packages, tests","7 scripts to study","Routine tasks","Write a tested report script","Git repository","02, 47",N),
("DevOps","Infrastructure as Code","State, modules, idempotency","Repeatability, audit","Terraform, Ansible, CloudFormation","Why IaC","First playbook","Modules, testing","Planned","Server builds","Rebuild a VM with one command","Git + run log","02",N),
("DevOps","Build and run CI/CD and GitOps","Pipelines, artifacts, rollback","Release risk","Git, Jenkins, GitHub Actions, GitLab, Argo CD","Git basics","Pipeline","Blue-green, canary, GitOps","Planned","Deployments","Failed deployment rolls back","Pipeline log","03",N),
("DevOps","Operate containers and Kubernetes","Images, pods, services, storage","Availability, cost","Docker, Kubernetes, Helm","Containers","Deployments","Security, operations","Planned","Pod failures","Repair 5 broken workloads","Manifests","05",N),
("DevOps","Deploy and operate applications","systemd, proxy, TLS","Release windows","Nginx, HAProxy, Java, Node.js, Python, .NET","Service unit","Reverse proxy, TLS","Zero-downtime release","service_lab.sh","Deployment support","Deploy with rollback","Change record","46","Partly written"),
("DevOps","Design cloud and hybrid infrastructure","Networks, compute, IAM","Cost, data location rules","AWS, Azure, GCP, Huawei Cloud","Cloud ideas","Network + VM","HA, FinOps","Planned","Capacity, cost review","45-minute design defence","Design document","04",N),
("DevOps","Monitor services and design alerts","Metrics, logs, traces, SLO","Customer-facing indicators","Prometheus, Grafana, OpenSearch, Splunk","What to measure","Dashboards","SLO, alert design","Planned","Alerts, trends","Alert for the 24 June fault","Alert rule + test","06, 48",N),
("DevOps","Secure infrastructure (DevSecOps)","IAM, secrets, patching, scanning","Risk, ISO 27001, audit","Vault, scanners, WAF, SELinux","Least privilege","Hardening","Automation, compliance","SSH and Linux hardening (Docs 16, 39)","Alerts, patches","Harden and scan a VM","Before/after scan","07, 45","Partly written"),
("Both","Backup, disaster recovery and continuity","RPO, RTO, replication","Business impact analysis","pgBackRest, Proxmox Backup, replication","3-2-1","Restore tests","DR exercise","backup_verify.sh, pitr_lab.sh","Backup check","DR test with measured times","DR test report","08, 18","Partly written"),
("Both","Handle incidents, changes and suppliers (ITIL)","Severity, RCA, change control","SLA, contracts, escalation","Ticket tool","Terms","Change and incident","Leadership, risk","Templates in Doc 29","Tickets, escalations","Lead a simulated S1","Timeline + RCA","09, 11","Partly written"),
("Both","Design an enterprise mobile money architecture","All layers and failure modes","Cost, regulation, growth","All of the above","Components","Connections","Trade-offs","Planned","Improvement proposals","Defend a design","Architecture document","26, 28, 50",N),
]
DOCS = [(0,"Master Learning Roadmap",P),(1,"Linux and Infrastructure Fundamentals","Covered by 16, 39, 40-42"),(2,"DevOps Engineering and Automation",N),(3,"Git, CI/CD and GitOps",N),(4,"Cloud and Hybrid Infrastructure",N),(5,"Docker and Kubernetes",N),(6,"Observability and Monitoring",N),(7,"DevSecOps and Enterprise Security",N),(8,"Backup, DR and Business Continuity",N),(9,"IT Operations and Leadership",N),(10,"Daily DevOps Operations Handbook","Partly written (29)"),(11,"Enterprise Runbooks",N),(12,"Practical Projects Portfolio",N),(13,"Interview Preparation",N),(14,"Glossary and Quick Reference",N),(15,"Flashcards and Assessments","Partly written"),
(16,"Linux System Administration",P),(17,"Advanced SQL",P),(18,"DBA Practical Handbook","Written; more labs planned"),(19,"Mobile Money and Digital Financial Services",N),(20,"Payment and Wallet Transaction Architecture",N),(21,"Mobile Application Maintenance",N),(22,"Financial Data Analysis",N),(23,"Mobile Money Production Troubleshooting",N),(24,"Reconciliation and Settlement",N),(25,"Business Operations and Performance Analytics",N),(26,"Integrated Mobile Money and DevOps Handbook",N),(27,"Linux, SQL, DBA Interview and Assessment Guide",N),(28,"Architecture and Case Studies",N),(29,"Daily Checklist and Reporting Templates",P),(30,"Skills Gap and Competency Tracker",P),
(31,"Huawei Server Hardware and Architecture",P),(32,"Huawei iBMC and Remote Management","Written; Huawei details to verify"),(33,"Physical Server Deployment Handbook",P),(34,"Enterprise Linux Distributions",N),(35,"EulerOS and openEuler Administration",N),(36,"Windows Server Administration",N),(37,"Enterprise UNIX Fundamentals",N),(38,"VMware, Hyper-V, KVM, Proxmox",N),(39,"SSH and Remote Server Management",P),(40,"Enterprise Networking","Foundation written"),(41,"TCP/IP, Subnetting, VLANs, Routing","Foundation written"),(42,"Network Troubleshooting Handbook","Foundation written"),(43,"DNS, DHCP, NTP, LDAP",N),(44,"Storage, RAID, SAN, NAS, LVM","Foundation written"),(45,"Linux and Windows Hardening",N),(46,"Application Installation and Deployment",N),(47,"Automation with Bash, Python, PowerShell",N),(48,"Infrastructure Monitoring and Maintenance",N),(49,"Huawei Server Operations and Troubleshooting",N),(50,"End-to-End Deployment Projects",N)]
SKILLS = [("16","Navigate files, find and search"),("16","Permissions, ACL, SELinux/AppArmor diagnosis"),("16","Users, groups, sudo rules"),("16","systemd services and journal"),("16","Packages and safe patching"),("16","Text tools and log analysis"),("16","Bash scripts and scheduling"),("16","LVM and online growth"),("16","Boot rescue"),("16","CPU, memory and disk incidents"),
("39","Key login and SSH hardening"),("39","Bastion and tunnels"),("39","SSH failure diagnosis"),("40-42","Subnetting without a calculator"),("40-42","VLANs and routing"),("40-42","Path method and packet capture"),("40-42","DNS diagnosis"),
("31-33","Server components and architecture"),("31-33","iBMC administration"),("31-33","Physical deployment and acceptance test"),("44","RAID choice and rebuild"),("44","NAS, SAN, multipath"),
("17","SELECT, filters, groups"),("17","Joins without fan-out"),("17","CTE and window functions"),("17","Business questions and validation"),("17","Integrity checks and duplicates"),("17","Execution plans and indexes"),
("18","Roles and least privilege"),("18","Backup with verified restore"),("18","Point-in-time recovery"),("18","Locks and deadlocks"),("18","Replication and failover"),("18","Database health check"),
("19-20","Payment flows and double entry"),("24","Reconciliation and settlement"),("23","Payment incident handling"),("21","Client, backend, database or network fault?"),("22","Python data analysis"),("29","Daily report and handover"),("29","Incident report and RCA"),
("02","Terraform"),("02","Ansible"),("47","Python automation"),("03","Git workflow"),("03","CI/CD pipeline with rollback"),("05","Docker"),("05","Kubernetes operations"),("06","Metrics, dashboards, alerts"),("06","Central logging"),("07","Secrets, scanning, hardening"),("08","DR test"),("04","Cloud network and IAM"),("04","Cost optimisation"),("36","Windows Server and AD"),("38","Hypervisor administration"),("09","Change, problem and supplier management"),("28","Architecture design and defence")]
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
