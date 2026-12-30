"""00_VERIFICATION_REGISTER.xlsx: every key fact, separated into VERIFIED (official page read directly),
SEARCH-INDEXED (official page found by search, not opened here) and NOT FOUND / UNVERIFIED."""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import FormulaRule

OUT = os.path.join(os.path.dirname(__file__), "..", "00_VERIFICATION_REGISTER.xlsx")
V, S, U = "VERIFIED (E1)", "SEARCH-INDEXED (E2)", "UNVERIFIED / NOT FOUND"
R = [
 # opportunity, fact, value, status, source, checked, what you must confirm
 ("Sweden SI", "Ethiopian work-experience rule", "≥ 3,000 hours before 8 Feb 2027, max 3 employers; internships excluded; otherwise ineligible", V, "si.se scholarship page + FAQ", "8 Nov 2026", "–"),
 ("Sweden SI", "Leadership requirement", "Required; priority to leadership from employment", V, "si.se", "8 Nov 2026", "–"),
 ("Sweden SI", "Scholarship value", "Tuition + SEK 12,000/month + SEK 15,000 travel grant", V, "si.se", "7 Nov 2026", "–"),
 ("Sweden SI", "Dates", "Universities 16 Oct–15 Jan; SI portal 8–24 Feb 2027 (closes 14:59 CET); results 22 Apr; offers 23–25 Apr; accept by 29 Apr", V, "apply-scholarships.si.se news of 22 Dec 2026 (Karlstad University's page shows 9–25 Feb: SI's own notice wins)", "29 Dec 2026", "–"),
 ("Sweden SI", "Templates and eligible programmes", "Published: SI's 2027/28 eligible-programme PDF is indexed on si.se; it could not be opened from this session. Karlstad lists its eligible programmes: Computer Science, Cybersecurity, Information Systems (not Intelligent Communication Systems)", S, "si.se PDF (search); kau.se SI page (read 29 Dec 2026)", "29 Dec 2026", "Open the PDF; tick your 4 programmes; download the 3 templates"),
 ("Sweden (University Admissions)", "Fee and documents", "SEK 900 by 1 Feb; transcript direct from DTU; Ethiopian degree meets English", V, "universityadmissions.se", "8 Nov 2026", "–"),
 ("Sweden (University Admissions)", "Open programmes + tuition", "100 relevant English-taught programmes for Autumn 2027", V, "universityadmissions.se search API", "8 Nov 2026", "–"),
 ("Sweden programmes", "Entry requirements (LTU, SU, KAU, LiU)", "See SI_Programme_Shortlist.xlsx", S, "ltu.se, su.se, kau.se, liu.se", "8 Nov 2026", "Open each programme page"),
 ("AISS (SITeS-JM)", "Identity", "EACEA catalogue: SITeS-JM 'Sustainable Information Technologies for Societies Joint Masters' → aissprogram.eu; site brands the degree 'AISS Master's program' (SITeS project)", V, "eacea.ec.europa.eu catalogue; aissprogram.eu", "8 Nov 2026", "–"),
 ("AISS (SITeS-JM)", "Assessment", "Documents 50% (min 35) + interview 50% (min 35); threshold 70; transcript assessed", V, "aissprogram.eu/application-procedure", "8 Nov 2026", "–"),
 ("AISS (SITeS-JM)", "Scholarship", "10 awards to top-10 ranked; ≤ 10% per nationality; €1,400/month; tuition waived; no other EMJM scholarship", V, "aissprogram.eu/scholarships", "8 Nov 2026", "–"),
 ("AISS (SITeS-JM)", "Window + English + documents", "2 Dec 2026 – 2 Feb 2027 (submit by 15 Jan for feedback); DreamApply (estonia.dreamapply.com); IELTS 6.5 (≥ 5.5 each), PTE 62, Cambridge 169; Duolingo not listed; Ethiopian degree not exempt; CV ≤ 2 pages; video ≤ 1:30; portfolio ≤ 5 works; self-funding plan mandatory; recommendation letters must NOT be attached", V, "aissprogram.eu + application-procedure; tlu.ee/en/dt/aiss", "29 Dec 2026", "–"),
 ("CMU-Africa (Kigali, Rwanda)", "Application components", "Essays in the portal + one video essay; 3 recommenders' names, titles and e-mails (MSIT: no letters needed while applying; CMU contacts them if needed); no GPA cut-off (most admits ≥ 3.0). Word limits not shown on the pages read", V, "africa.engineering.cmu.edu FAQ", "29 Dec 2026", "Open the portal; copy the exact questions and limits"),
 ("CMU-Africa (Kigali, Rwanda)", "Deadlines, fee, English", "Early 15 Dec (passed); FINAL 15 Jan 2027, considered only with a valid DET/IELTS/TOEFL; recommended TOEFL 81 / IELTS 6.5 / DET 120; no application fee", V, "africa.engineering.cmu.edu how-to-apply, step-3, FAQ", "29 Dec 2026", "Book the test now"),
 ("CMU-Africa (Kigali, Rwanda)", "Tuition for Africans", "US$16,000 (2026–27)", S, "africa.engineering.cmu.edu/admissions/tuition", "7 Nov 2026", "Confirm"),
 ("CMU-Africa + Mastercard Foundation", "Target group", "Talented, service-oriented young people facing the highest social and economic barriers", V, "mastercardfdn.org partner page", "8 Nov 2026", "–"),
 ("SMACCs", "Scholarships", "95 EMJM scholarships over 4 intakes (Sep 2024 – Sep 2027); 60 Heading 2 + 35 Heading 6 (31 NDICI, 4 IPA III); ≤ 10% per nationality; €1,400/month (max 24) + tuition waiver; previous EMJM holders excluded", V, "smaccs.eu/practical/scholarships", "29 Dec 2026", "Ethiopia's category is an inference (e-mail 4)"),
 ("SMACCs", "Selection + documents", "Bachelor's in engineering or science (computer science named), ≥ 180 ECTS; merit score from records, 1-page motivation letter, work and R&D experience, 2 references (≥ 1 academic). Signed form, Europass CV recommended, certified copies, one .zip of PDF/JPG; referees upload via your unique link within 15 days after the deadline", V, "smaccs.eu admission-criteria + instructions", "29 Dec 2026", "–"),
 ("SMACCs", "Deadline", "1 Feb 2027 (scholarship); results 9 May 2027 (interview dates not re-confirmed)", V, "smaccs.eu/admissions/deadlines", "29 Dec 2026", "–"),
 ("SMACCs", "English", "Prior English-medium study usually accepted with an official university letter; or IELTS 6.5 (≥ 5.5 each), TOEFL iBT 90, TOEIC 850, Cambridge pass", V, "smaccs.eu/admissions/admission-criteria", "29 Dec 2026", "DTU English-medium letter"),
 ("Italy IYT", "Eligibility (2026/27 call)", "Citizens permanently resident in 23 countries incl. Ethiopia; born on/after 1 Jan 2000; English B2+; CV 1 page; video ≤ 59 s; window was 20 Apr – 11 May 2026. 2027/28 call not published (29 Dec)", V, "investyourtalent.esteri.it current call", "29 Dec 2026", "Private age check; wait for the 2027/28 call"),
 ("Italy IYT", "Value", "€10,800 for 9 months + tuition waived; travel, housing and insurance not covered", V, "investyourtalent.esteri.it current call (Art. 9–11)", "29 Dec 2026", "Confirm in the 2027/28 call"),
 ("China DUT (Type B)", "Rules", "Sep 2027 entry; window 1 Nov 2026 – 15 Feb 2027; agency no. 10141; master's under 35; English-taught: TOEFL 80 / IELTS 5.5 / Duolingo 100 'in principle'; study plan ≥ 1,000 words signed by DUT supervisors; 2 letters from (associate) professors; physical exam and police record (6 months valid; commitment letter allowed); CSC portal + iso.dlut.edu.cn", V, "sie.dlut.edu.cn Chinese University Program page", "29 Dec 2026", "DUT reply (e-mail 2); fee CNY 400 still E2"),
 ("China HUST", "GPA rule", "2024 guide: 3.0/4 or 75%; 2027 unconfirmed; fee CNY 600 vs 800", S, "iso.hust.edu.cn", "8 Nov 2026", "HUST reply (e-mail 3) before paying"),
 ("China NPU", "GPA rule", "CSC applicants need 80% average", S, "studyat.nwpu.edu.cn 2027 guide", "8 Nov 2026", "–"),
 ("China CSC Type A (Ethiopia)", "2027/28 call + agency number", "Not found", U, "et.china-embassy.gov.cn / moe.gov.et (searched)", "8 Nov 2026", "Ask the Ministry of Education (e-mail 1)"),
 ("EDISS", "Rules", "Academic merit 70/100; IELTS 6.5 no band < 6.0 (in-centre); Erasmus Mundus round 16 Nov 2026 – 12 Jan 2027 15:00 Helsinki (only round with EM scholarships)", V, "master-ediss.eu", "29 Dec 2026", "–"),
 ("Stipendium Hungaricum", "2027/28 call", "OPEN: deadline 15 Jan 2027, 14:00 CET (Sending Partner may set earlier); Ethiopia listed; max 2 programmes; motivation letter >= 1 page; tuition, HUF 43,700/month, dorm or HUF 40,000/month, insurance", V, "stipendiumhungaricum.hu 2027/28 call PDF; apply.stipendiumhungaricum.hu news 15 Dec 2026", "30 Dec 2026", "Ask MoE for the local deadline"),
 ("ICCR India", "2026-27 terms", "130 places for Ethiopia; PG stipend INR 20,000/month; tuition; housing allowance; airfare depends on the scheme", S, "eoiaddisababa.gov.in; a2ascholarships.iccr.gov.in", "8 Nov 2026", "Portal about Feb 2027"),
 ("UK Chevening", "2027/28 window", "4 Aug – 6 Oct 2026 (closed); next window about Aug–Oct 2027 (future-cycle target)", V, "gov.uk news page", "7 Nov 2026", "Watch from Aug 2027"),
 ("UK Chevening", "Work-experience rule", "≥ 2,800 hours AFTER the undergraduate degree, gained over ≥ 2 years; full-time, part-time, voluntary, paid or unpaid internships; up to 15 periods; weeks × hours", V, "chevening.org work-experience page (snapshot saved)", "8 Nov 2026", "HR letters: 0 h documented today"),
 ("UK Commonwealth", "Eligibility", "Ethiopia is not a Commonwealth country", S, "commonwealthscholarships.org", "7 Nov 2026", "–"),
 ("USA Fulbright", "Ethiopia call", "Run by the US Embassy Addis (blocked here)", U, "et.usembassy.gov (403)", "8 Nov 2026", "Check the embassy page early 2027"),
 ("Germany DAAD EPOS", "Rules", "Far above average results (upper third); ≥ 2 years' related work after the first degree; degree ≤ 6 years (yours: 14 Jul 2028); deadlines mostly Aug–Oct", S, "EPOS descriptions + university checklists via search (daad.de blocked)", "8 Nov 2026", "Class-rank letter first"),
 ("Germany DAAD EPOS", "Proof of upper third", "University ranking letter; without it DAAD excludes the application (Freiburg EPOS page)", S, "meg.uni-freiburg.de via search", "8 Nov 2026", "DTU Registrar: rank letter"),
 ("Germany DAAD EPOS", "ICT / CS courses", "None: DAAD's 2027/28 deadline list has 25 courses and no computer science, IT, software, data or information-systems course (nearest: HFT Stuttgart Photogrammetry and Geoinformatics)", V, "static.daad.de deadlines_2027_28.pdf", "29 Dec 2026", "Check the next list for an IT course before asking for a rank letter"),
 ("USA Mastercard Foundation at ASU", "Programme + status", "Phase III: Innovation and Technology (MS IT, MS Global Technology and Development); 2027/28 deadline 27 Sep 2026 → CLOSED; the Foundation page still says 'open' (stale)", S, "mastercardfdn.org ASU page (E1: programme exists) + listings via search", "8 Nov 2026", "Monitor mcfscholars.asu.edu from Jun 2027"),
 ("Canada Mastercard Foundation at UBC", "Eligibility + status", "Phase 2 limited to forestry, agriculture, water and land management; financial need; UBC admission. 2027 expression of interest closed 6 Sep 2026", S, "mastercardfdn.org UBC page (E1: field focus) + listings via search", "8 Nov 2026", "No CS route"),
 ("Canada Mastercard Foundation at McGill", "Eligibility + status", "Master's in nutrition, public health, public policy, sustainable agriculture; African citizens/residents; Fall 2027 period closed (deadline 21 Aug 2026)", S, "mastercardfdn.org McGill page (E1: field focus) + mcgill.ca via search", "8 Nov 2026", "No CS route"),
 ("Canada Manitoba", "Funding + supervisor", "Admitted MSc students funded at a minimum of $20,000/yr; supervisor support required before applying; deadline 1 Dec", V, "umanitoba.ca", "8 Nov 2026", "–"),
 ("Canada Calgary", "Supervisor + fee", "At least one professor must agree to supervise; fee CAD 145", V, "science.ucalgary.ca", "8 Nov 2026", "–"),
 ("IELTS (Ethiopia)", "Price + centre + results", "ETB 32,800, computer-delivered, British Council AAU (6 Kilo); most results within 2 days", V, "ielts.org", "8 Nov 2026", "–"),
]
wb = Workbook(); ws = wb.active; ws.title = "Verification register"
H = ["Opportunity", "Fact", "Value", "Status", "Source", "Checked", "What you must confirm"]
Wd = [28, 26, 70, 22, 40, 12, 34]
HDR = PatternFill("solid", fgColor="1F3864"); th = Side(style="thin", color="BFBFBF"); BD = Border(left=th, right=th, top=th, bottom=th)
for j, (h, w) in enumerate(zip(H, Wd), 1):
    c = ws.cell(row=1, column=j, value=h); c.font = Font(name="Arial", bold=True, color="FFFFFF", size=9); c.fill = HDR; c.border = BD
    ws.column_dimensions[c.column_letter].width = w
for i, r in enumerate(R, 2):
    for j, v in enumerate(r, 1):
        c = ws.cell(row=i, column=j, value=v); c.font = Font(name="Arial", size=9, bold=(j == 4)); c.border = BD; c.alignment = Alignment(wrap_text=True, vertical="top")
n = len(R) + 1
for txt, col in ((V, "C6EFCE"), (S, "FFEB9C"), (U, "FFC7CE")):
    ws.conditional_formatting.add(f"D2:D{n}", FormulaRule(formula=[f'D2="{txt}"'], fill=PatternFill("solid", fgColor=col)))
ws.freeze_panes = "C2"; ws.auto_filter.ref = f"A1:G{n}"
nt = wb.create_sheet("How to read")
for i, t in enumerate(["VERIFIED (E1): the official page was downloaded and read from this session on the date shown (copies kept as evidence).",
                       "SEARCH-INDEXED (E2): an official page was found and summarised by web search, but this session cannot open the site (network allowlist or bot protection). Treat as likely, and confirm in your browser before paying or submitting.",
                       "UNVERIFIED / NOT FOUND: no official source was found; do not rely on it.",
                       "29 Dec 2026 (Phase 9): pages marked 29 Dec were read through a web-fetch tool that returns the page as processed text; the key wording is recorded in 03_SCHOLARSHIP_RESEARCH/Official_Evidence_2026-12-29/INDEX.md (no full-text copies). si.se pages and the SI programme PDF could not be opened; SI dates come from SI's own application portal news (22 Dec 2026).",
                       "Sites that could not be opened on 8 Nov 2026 (several opened on 29 Dec, see above): smaccs.eu, africa.engineering.cmu.edu, investyourtalentapplication.esteri.it, Chinese university sites, daad.de and static.daad.de, et.usembassy.gov, asu.edu, ubc.ca, mcgill.ca, tu-dresden.de. chevening.org opened on 8 Nov 2026 (HTTP/1.1)."], 1):
    c = nt.cell(row=i, column=1, value=t); c.font = Font(name="Arial", size=10); c.alignment = Alignment(wrap_text=True)
nt.column_dimensions["A"].width = 140
wb.save(OUT); print("rows", len(R), "| verified", sum(r[3] == V for r in R), "| search-indexed", sum(r[3] == S for r in R), "| unverified", sum(r[3] == U for r in R))
