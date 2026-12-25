#!/usr/bin/env python3
"""Builds the 18 Word templates and one Excel workbook with the four lists.  python3 build_templates.py
Every template: purpose, fields with a short INVENTED example (grey), a table where needed, approval. Replace the examples."""
from pathlib import Path
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
OUT = Path(__file__).parent; BLUE = RGBColor(0x1F, 0x4E, 0x79); GREY = RGBColor(0x66, 0x66, 0x66)
# name: (purpose, [(field, example)], [table headers], [example row], [check list], [who signs])
T = {
"01 Server inventory": ("One line per server. Compare it with reality every quarter.", [("Responsible for this list", "Platform team"), ("Last comparison with the network", "2026-03-31, 2 differences, tickets 501 and 502")],
  ["Name", "Purpose", "Owner", "Model / virtual", "Serial number", "Place (room, rack, unit)", "OS and version", "Addresses", "Criticality", "Backup plan", "Support until", "Last restore test"], ["db-01", "Wallet database", "DBA team", "[CONFIRM model]", "XXXX", "DC1, R4, U12", "Ubuntu 24.04", "10.20.5.10", "1", "B-daily", "2029-05", "2026-02-14"], [], []),
"02 Hardware inspection": ("State of a physical server, read from the management controller and by eye. No change is made.", [("Server, serial number", "app-02, XXXX"), ("Date, person", "2026-03-04, name"), ("Read by", "iBMC / iDRAC / iLO, on site"), ("Overall result", "1 warning")],
  ["Part", "Expected", "Found", "OK / warning / fault", "Ticket"], ["Power supply 2", "Present, OK", "No input", "warning", "5530"], ["Power supplies", "Fans", "Temperature inlet and CPU", "Disks and RAID state", "Memory, corrected errors", "Network cards, link", "Controller battery", "Event log read", "Cables, labels, dust", "Firmware versions noted"], ["Technician"]),
"03 Server deployment": ("From request to handover of one server.", [("Name, purpose, owner", "app-04, wallet API, payments team"), ("Size", "4 CPUs, 16 GB, 100 GB"), ("Architecture", "x86-64 / ARM64"), ("Compatibility checked (OS, driver, firmware)", "Source and date"), ("Network, addresses, DNS", "10.20.1.14, app-04.bank.lab"), ("Change number", "880")],
  ["Step", "Done by", "Date", "Evidence"], ["Operating system installed", "name", "2026-03-05", "ticket, log"], ["Hardened (Document 45)", "Updates installed", "Time correct", "Monitoring shows it", "Logs arrive centrally", "Backup runs, restore tested", "Access by named accounts", "Inventory updated", "Runbook exists"], ["Engineer", "Owner of the service"]),
"04 OS installation": ("Record of one installation, so that it can be repeated.", [("Server", "app-04"), ("System, edition, version", "Ubuntu Server 24.04 LTS"), ("Source of the image, checksum compared", "sha256 yes, by name"), ("Method", "by hand / Kickstart / cloud-init, version in Git"), ("Firmware mode", "UEFI, Secure Boot on"), ("Time zone, language", "UTC, en_US")],
  ["Mount point", "Filesystem", "Size", "LVM volume", "Encrypted"], ["/var", "xfs", "40 GB", "vg0/var", "no"], ["Data on the target disks confirmed as not needed (second person)", "Root login by SSH off", "Updates", "First restart tested"], ["Engineer", "Second person before writing to the disks"]),
"05 IP address allocation": ("One table per network. No address is used without an entry.", [("Network, mask", "10.20.1.0/24"), ("VLAN, name", "120, app"), ("Gateway, DNS", "10.20.1.1, 10.20.0.53"), ("DHCP range", "10.20.1.200 to .250")],
  ["Address", "Name", "Device", "MAC address", "Use", "Owner", "Since", "Status"], ["10.20.1.14", "app-04", "virtual machine", "52:54:00:xx:xx:xx", "wallet API", "payments", "2026-03-05", "used"], [], []),
"06 VLAN documentation": ("Which networks exist, and who may talk to whom.", [("Site", "DC1"), ("Source of truth", "Git, network/vlans.yaml")],
  ["VLAN", "Name", "Network", "Gateway device", "Purpose", "Security zone", "Allowed to", "Switch ports / trunks", "Owner"], ["120", "app", "10.20.1.0/24", "core-1/2 (VRRP)", "Application servers", "internal", "130 on 5432", "trunk 1-4", "network"], [], []),
"07 SSH access management": ("Request, approval and end of access to a server.", [("Person, department", "name, platform"), ("Reason, ticket", "deployment support, 5541"), ("Servers or group", "app servers, test"), ("Rights", "normal user / named sudo commands"), ("From where", "only by the jump server"), ("Key type, fingerprint (never the private key)", "ed25519, SHA256:..."), ("Valid until", "2026-06-30")],
  ["Date", "Action", "By", "Checked by"], ["2026-03-06", "access given", "name", "name"], ["Key has a passphrase", "MFA active", "Access removed on the end date", "Quarterly review done"], ["Manager of the person", "Owner of the system"]),
"08 Firewall change request": ("A rule that a stranger can understand in two years.", [("Reason in business words", "Wallet must reach the new partner bank"), ("Needed from, until", "2026-03-10, no end / date"), ("Risk if refused / if allowed", "...")],
  ["#", "Source", "Destination", "Port, protocol", "Direction", "Action", "Log"], ["1", "10.20.1.0/28 (app)", "203.0.113.10", "443 TCP", "out", "allow", "yes"], ["No \"any\" in source, destination and port", "Existing rule not sufficient (checked)", "Test: allowed way works", "Test: another way is still blocked", "Old configuration saved", "Date for the next review"], ["Requester", "Security", "Network"]),
"09 Database maintenance": ("Planned work on a database. Prepared by the DBA.", [("Database, version", "wallet, PostgreSQL 16"), ("Work", "index on transactions(created_at)"), ("Lock and duration, measured in the test system", "no write lock (CONCURRENTLY), 14 min"), ("Window", "2026-03-12 01:00 to 03:00 UTC"), ("Last good backup, restore test", "..."), ("Time limit for going back", "02:15")],
  ["Step", "Command or script (file in Git)", "Expected result", "Real result, time"], ["1", "v42_index.sql", "CREATE INDEX", ""], ["Free disk space sufficient", "Replication healthy before", "Long transactions checked", "Replication healthy after", "Query plan compared", "Application tested"], ["DBA", "Owner of the application"]),
"10 Backup verification": ("Proof that a backup can be restored.", [("System", "wallet database"), ("Backup from", "2026-03-01 02:00 UTC"), ("Restored to (never over production)", "restore-01, temporary"), ("Time: start, usable", "09:10, 10:02 = 52 min"), ("Wanted RTO / RPO", "60 min / 5 min")],
  ["Check", "Expected", "Found", "OK"], ["Rows in transactions", "18,204,551", "18,204,551", "yes"], ["Checksum good", "Sum of balances compared", "Application starts with the copy", "Newest record plausible", "Copy deleted safely afterwards (personal data)", "Findings have an owner"], ["DBA", "Business owner"]),
"11 Patch management": ("One patch cycle for a group of servers.", [("Group", "application servers, production"), ("Cycle", "March 2026"), ("Source of the list", "scanner report of 2026-03-02"), ("Tested on", "test servers, 2026-03-04, 3 days without error"), ("Way back", "previous kernel, package version, snapshot")],
  ["Server", "Findings critical / high", "Patched on", "Restarted", "Findings after", "Exception until, reason, owner"], ["app-01", "2 / 7", "2026-03-10", "yes", "0 / 1", ""], ["Servers healthy before the start", "One server at a time", "Stop rule written", "Scan repeated"], ["Engineer", "Security"]),
"12 Maintenance schedule": ("Plan for the year. No two risky works in the same night.", [("Year", "2026"), ("No changes in these periods", "25 to 3 of each month, year end")],
  ["Work", "Systems", "Rhythm", "Next date", "Window", "Effect on users", "Responsible", "Last done", "Result"], ["Restore test", "wallet database", "quarterly", "2026-06-02", "day", "none", "DBA", "2026-03-01", "52 min"], [], []),
"13 Change management": ("Request for a normal or emergency change.", [("Title", "Update wallet API 1.0.0 to 1.1.0"), ("Kind", "standard / normal / emergency"), ("Reason, benefit", "..."), ("Systems and customers affected", "..."), ("Risk: probability x damage", "2 x 4"), ("Tested where, result", "..."), ("Window", "..."), ("Way back, tested?", "helm rollback, yes, 40 s"), ("Decision limit for going back", "22:45")],
  ["Time", "Step", "Who", "Result"], ["22:00", "Monitoring normal? Backup good?", "name", ""], ["Support informed", "Customers informed (if needed)", "Alerts silenced with an end time", "Real transaction tested afterwards", "Documents updated"], ["Requester", "Technical review", "Approval"]),
"14 Incident report": ("Facts about one incident. No guilt, no guesses.", [("Number, priority", "INC-1042, P1"), ("Began / noticed / restored (UTC)", "14:05 / 14:12 / 15:01"), ("Effect", "bank transfers failed, about 1,200 customers"), ("Money affected?", "37 open payments, all clarified on ..."), ("Short cause", "..."), ("Repair", "...")],
  ["Time (UTC)", "Fact or action", "Who", "Source"], ["14:12", "Alert WalletPendingTooOld", "monitoring", "link"], ["Customers told that it is over", "Evidence saved", "RCA planned on", "Reports to authorities checked"], ["Incident lead"]),
"15 Root cause analysis": ("Learn from an incident, so that it does not return.", [("Incident", "INC-1042"), ("Technical cause", "..."), ("Why 1", "Payments failed: no database connection"), ("Why 2", "..."), ("Why 3", "..."), ("Why 4", "..."), ("Why 5", "..."), ("Why was it not noticed earlier?", "..."), ("What helped?", "...")],
  ["Action", "Kind: technical, detection, process", "One name", "Date", "Done, checked by"], ["Alert at 70 % connections, with test", "detection", "name", "2026-03-20", ""], ["No person is named as the cause", "Each action has one name and one date", "Effect of the actions checked after 30 days"], ["Problem manager"]),
"16 Daily operational report": ("One page per day. The first sentence contains the state.", [("State in one sentence", "Normal, one open point"), ("Payments today / same day last week", "41,200 / 40,800"), ("Success rate / normal", "97.1 % / 97.3 %"), ("Backup, last restore test", "good, Sunday"), ("Changes done", "880"), ("Security", "nothing unusual")],
  ["Open point", "Since", "Owner", "Next step, time"], ["Partner B slow", "15:20", "night shift", "call at 19:00"], [], []),
"17 Technical handover": ("Give a system or a shift to another person.", [("System or shift", "wallet API, production"), ("From, to, date", "..."), ("What it does, for whom", "..."), ("Where: code, configuration, runbook, dashboard", "links"), ("Contacts: owner, supplier", "..."), ("Secrets: where they are (never the secret)", "vault path")],
  ["Known problem or risk", "Workaround", "Open ticket"], ["Slow start after an update", "wait 60 s", "5120"], ["New person did a deployment alone", "New person did a rollback alone", "New person restored a backup", "Access of the old person removed", "Questions answered"], ["Giver", "Receiver"]),
"18 Disaster recovery test": ("Plan and result of an exercise.", [("Scenario", "Site A without power"), ("Kind", "table / restore / failover / complete"), ("Goal RTO / RPO", "60 min / 1 min"), ("Measured RTO / RPO", "85 min / 2 s"), ("Who decided the failover, at what time", "..."), ("Stop rule for the exercise", "...")],
  ["Time", "Step", "Planned min", "Real min", "Problem"], ["09:00", "Decision", "15", "32", "deputy not reachable"], ["Old primary surely off (no two primaries)", "Differences reconciled", "Failback planned as a change", "Each finding has an owner and a date", "Plan corrected"], ["Exercise lead", "Business owner"]),
}
def shade(cell, color):
    e = OxmlElement("w:shd"); e.set(qn("w:val"), "clear"); e.set(qn("w:fill"), color); cell._tc.get_or_add_tcPr().append(e)
def write(cell, text, bold=False, grey=False, size=9.5):
    r = cell.paragraphs[0].add_run(text); r.bold = bold; r.font.size = Pt(size); r.italic = grey
    if grey: r.font.color.rgb = GREY
def heading(d, text): p = d.add_heading(text, 2); p.paragraph_format.space_before = Pt(10); [setattr(r.font.color, "rgb", BLUE) for r in p.runs]
def build(name, purpose, fields, head, row, checks, signs):
    d = Document(); s = d.sections[0]; wide = len(head) > 6; w, h = (29.7, 21) if wide else (21, 29.7); s.page_width, s.page_height = Cm(w), Cm(h)
    if wide: s.orientation = WD_ORIENT.LANDSCAPE
    s.left_margin = s.right_margin = Cm(1.8); s.top_margin = s.bottom_margin = Cm(1.6); W = w - 3.6; st = d.styles
    for x in ("Normal", "Heading 1", "Heading 2"): st[x].font.name = "Arial"; f = st[x].element.get_or_add_rPr().get_or_add_rFonts(); [f.attrib.pop(qn(f"w:{a}"), None) for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme")]
    st["Normal"].font.size = Pt(10); st["Heading 2"].font.size = Pt(12); t = d.add_heading(name[3:], 1); [setattr(r.font.color, "rgb", BLUE) for r in t.runs]
    d.add_paragraph(purpose + " Grey text is an invented example: replace it. No passwords, no customer data.")
    def table(rows, cols, widths):
        t = d.add_table(rows, cols); t.style = "Table Grid"; t.autofit = False
        for r in t.rows:
            r.height = Cm(.72)
            for c, x in zip(r.cells, widths): c.width = Cm(x); c.vertical_alignment = 1
        return t
    if fields:
        t = table(len(fields), 2, (W * .38, W * .62))
        for r, (a, b) in zip(t.rows, fields): write(r.cells[0], a, bold=True); shade(r.cells[0], "E8F0FA"); write(r.cells[1], b, grey=True)
    if head:
        heading(d, "Details"); need = [max(max(len(x) for x in (a + " " + b).split()) , (len(a) + len(b)) * .55, 5) for a, b in zip(head, row)]; t = table(12 if not checks else 6, len(head), [W * n / sum(need) for n in need])
        size = 7.5 if len(head) > 9 else 8.5 if wide else 9.5
        for c, a, b in zip(range(len(head)), head, row): write(t.rows[0].cells[c], a, bold=True, size=size); shade(t.rows[0].cells[c], "E8F0FA"); write(t.rows[1].cells[c], b, grey=True, size=size)
        e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(e)
    if checks:
        heading(d, "Checks"); [d.add_paragraph("☐  " + c).paragraph_format.__setattr__("space_after", Pt(2)) for c in checks]
    if signs:
        heading(d, "Approval"); t = table(len(signs) + 1, 4, (W * .3, W * .3, W * .2, W * .2)); [(write(c, x, bold=True), shade(c, "E8F0FA")) for c, x in zip(t.rows[0].cells, ("Role", "Name", "Date", "Signature"))]; [write(r.cells[0], x) for r, x in zip(t.rows[1:], signs)]
    d.core_properties.title = name[3:]; d.core_properties.author = ""; d.save(OUT / (name.replace(" ", "_") + ".docx"))
for n, v in T.items(): build(n, *v)
wb = Workbook(); wb.remove(wb.active)
for n in ("01 Server inventory", "05 IP address allocation", "06 VLAN documentation", "12 Maintenance schedule"):
    _, _, head, row, _, _ = T[n]; ws = wb.create_sheet(n[3:]); ws.append(head); ws.append(row); ws.freeze_panes = "B2"; ws.auto_filter.ref = f"A1:{ws.cell(1, len(head)).column_letter}200"
    for i, h in enumerate(head, 1):
        c = ws.cell(1, i); c.font = Font(name="Arial", bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E79"); c.alignment = Alignment(wrap_text=True, vertical="center"); ws.cell(2, i).font = Font(name="Arial", italic=True, color="666666"); ws.column_dimensions[c.column_letter].width = max(13, min(30, max(len(h), len(str(row[i - 1]))) + 3))
    ws.row_dimensions[1].height = 32
    for col, items in (("Criticality", "1,2,3"), ("Status", "used,reserved,free")):
        if col in head: v = DataValidation(type="list", formula1=f'"{items}"', allow_blank=True); ws.add_data_validation(v); L = ws.cell(1, head.index(col) + 1).column_letter; v.add(f"{L}2:{L}200")
wb.save(OUT / "Lists_Server_IP_VLAN_Maintenance.xlsx"); print(len(T), "templates")
