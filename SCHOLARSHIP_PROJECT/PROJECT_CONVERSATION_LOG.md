# Project Conversation Log (sanitised)

**Purpose:** a faithful, sanitised record of every project-relevant work session: your instructions and decisions, the work done, the files produced, the findings (with verification status), problems, corrections, outstanding tasks and next actions.

**Not recorded:**

- raw chat transcripts
- passport details
- full date of birth
- contact details
- authentication information
- confidential correspondence

Times are UTC, taken from commit times where available.

---

## Session 1: 5 Nov 2026 (Phases 1–2)

- **Your instructions:** find fully funded master's scholarships for the 2027 intake. Never invent facts. Never create accounts, pay, sign or submit without approval. You gave a self-reported GPA figure that the transcript later corrected (see Session 2).
- **Work done:** Phase 1–2 Scholarship Intelligence Report; 12-sheet tracker; master profile.
- **Files:** Phase 1–2 report, tracker v1, Master Applicant Profile v1.
- **Git:** commit 277ef6c, **pushed 5 Nov 06:28**. It is the only commit that was on GitHub before Phase 8.
- **Problems found later:** that commit contains your name, GPA and course grades, the employer analysis, and one lecturer's name with a critique of his letter (third-party data). It contains no date of birth, passport, phone or ID.

## Session 2: 5 Nov 2026 (Phase 3)

- **Your instructions:** verify every fact and resolve discrepancies (GPA, dates, employers, recommendation letter). Protect personal information. **No pushes without approval.**
- **Work done:** discrepancy resolution report; eligibility v2; tracker v2; CV and essay drafts.
- **Key finding:** the official transcript gives a cumulative GPA of **2.62/4.00** (E0). The earlier self-reported figure is not supported by any document. In Phase 8 you confirmed 2.62 as final.
- **Git:** commit d3255fb (local only).

## Session 3: 7 Nov 2026 (Phase 4)

- **Your instructions:** security first (stop pushes; audit what was published); a Command Center; a document collection kit; a dedicated research environment limited to official domains.
- **Work done:** security audit (repository found **public**); Command Center; HR, registrar and referee request kit; official-source verification (46 snapshots).
- **Git:** commits eb30730 and **a5c7983** (local only). a5c7983 was later found to contain a sentence revealing your birth date.

## Session 4: 7–8 Nov 2026 (Phase 5)

- **Your instructions:**
  - correct AISS, EDISS, CMU-Africa and SI
  - find 15+ new opportunities
  - a CSC deep-dive
  - packages and a portfolio
  - a supervisor system
  - portal guides
  - a document generator
  - an English strategy
  - readiness scoring
  - an action centre and a manifest

  **Do not reproduce your full date of birth; do not decide eligibility on unverified age.**
- **Work done:** all 12 priorities drafted. Birth-date text removed from the working files (commit 2ca1aed).
- **Git:** commits 2ca1aed → 294a00d (local).

## Session 5: 8 Nov 2026 (Phase 6)

- **Your instructions:** move to execution; audit Phase 5 honestly; build the APPLICATION_EXECUTION_CENTER workspace; do not discuss GitHub visibility.
- **Work done:**
  - completion audit
  - priority strategy
  - SMACCs facts
  - CMU-Africa draft
  - China route analysis (DUT first; NPU excluded; HUST on hold)
  - Sweden programme shortlist from the official catalogue
  - AISS portfolio
  - workspace files 00–14
- **Git:** commit ced8e85 (local).

## Session 6: 8 Nov 2026 (Phase 7)

- **Your instructions:**
  - re-verify every scholarship, separating verified from search-indexed facts
  - classify CMU-Africa as Kigali, Rwanda (an African opportunity)
  - prioritise CMU-Africa, SI, SMACCs, AISS, Italy IYT and Germany/USA/Canada/UK
  - assess eligibility honestly
  - employment letters and recommendation drafts
  - CMU-Africa first
  - audit the whole Git history
  - submission-ready packs and a dashboard
- **Work done:**
  - 17 official pages re-verified
  - AISS identity confirmed as SITeS-JM
  - Italy IYT age rule found
  - submission packs; employment requests; recommendation drafts; verification register
- **Privacy:** the history audit found birth-date text **only in local commit a5c7983**. A local push guard was added, and a clean branch created.
- **Git:** commits 59ca281 and ed79693 (local). Clean branch `claude/amazing-pasteur-3yuhhm-clean` = e290619 (local).

## Session 7: 8 Nov 2026 (Phase 8)

- **Your instructions:**
  - **mandatory continuous GitHub sync** after every meaningful update, through the clean branch (never the original branch while it contains a5c7983)
  - verify every push against the remote
  - keep a sanitised conversation log, changelog, status and START_HERE
  - strict privacy rules
  - GPA **2.62** everywhere
  - employer-by-employer experience calculation (SI 3,000 h; Chevening 2,800 h after graduation; DAAD EPOS 2 years after graduation)
  - resolve DAAD EPOS's upper-third rule
  - register corrections: ASU, UBC and McGill Mastercard Foundation; Chevening as a future target; country of study vs provider
  - finish the CMU-Africa, SI, SMACCs and AISS applications
  - no fabricated achievements
  - no submissions, e-mails, signatures or payments without authorisation
- **Findings:**
  - The repository is **public** (GitHub API, 8 Nov).
  - Third-party names (a former lecturer; another person's CV filename) were present in archived files.
  - a5c7983 is not an ancestor of the clean branch.
  - **Chevening:** ≥ 2,800 h after the undergraduate degree, over ≥ 2 years; internships and voluntary work count (**E1**, chevening.org).
  - **Mastercard Foundation (E1 pages + E2 dates):**
    - ASU: Phase III "Innovation and Technology" includes an MS in IT; 2027/28 closed (27 Sep 2026)
    - UBC: forestry/agriculture/water only; closed 6 Sep 2026
    - McGill: nutrition/public health/policy/agriculture only; closed for Fall 2027
  - **DAAD EPOS (E2/E3):**
    - "far above average (upper third)", and a university ranking letter is required
    - indicative German grade for 2.62 = 3.07
    - degree turns 6 on 14 Jul 2028, so only the Aug–Oct 2027 deadlines are realistic
    - no ICT course confirmed
  - **Experience:** 0 hours documented; your 42-month statement would give about 6,720 h under stated assumptions (not evidence).
- **Corrections made:**
  - third-party names replaced in every archived format
  - the outdated GPA figure removed from active files
  - the v2 employment form superseded by the experience calculator (archived)
  - stale paths to archived Phase 6 files repointed
  - render tools moved into the repository
- **Files produced:**
  - `15_EMPLOYMENT_EVIDENCE/Experience_Calculation` (.xlsx/.md/.docx/.pdf)
  - `12_OTHER_SCHOLARSHIPS/DAAD_EPOS_Upper_Third_Evidence`
  - rewritten `Germany_USA_Canada_UK_Assessment`
  - Command Center with a funder column (57 entries)
  - verification register (42 facts)
  - readiness blocks in four packs
  - evidence-first dashboard
  - `14_ARCHIVE/README.md`
  - `_sync/`, `_tools/`
  - Official_Evidence_2026-11-08 (4 snapshots)
- **Git:** every update was pushed to the clean branch and verified (local SHA = remote SHA). The commits are in the changelog's synchronisation log.
- **Outstanding, and next actions:** see `PROJECT_STATUS.md` ("Your next 5 actions").

## Session 8: 29 Dec 2026 (Phase 9)

- **Your instructions:** read everything in SCHOLARSHIP_PROJECT in depth, including all progress records, find what is not complete, and continue until everything is done; report only when fully done.
- **Where the project is:** SCHOLARSHIP_PROJECT is a folder, not a branch. The complete copy is on the sync branch `claude/amazing-pasteur-3yuhhm-clean` (Phase 8.5, 8 Nov 2026). Work continued there, through `_sync/sync.sh`.
- **What was unfinished on my side:** 51 days had passed, so deadlines, the dashboard and the next actions were out of date; several facts were still E2 because sites could not be opened on 8 Nov; the SI programme list and templates (13 Nov) had not been compared; the EPOS IT-course search was open.
- **Work done:**
  - 20 official pages re-read (`03_SCHOLARSHIP_RESEARCH/Official_Evidence_2026-12-29/INDEX.md`). CMU-Africa, SMACCs and DUT rules moved from E2 to E1.
  - **CMU-Africa:** early deadline passed; final 15 Jan 2027 needs a valid DET/IELTS/TOEFL; recommenders are names only for the MSIT; no fee. Pack, guide, checklist and referee table updated.
  - **Sweden SI:** SI's 22 Dec notice confirms 8–24 Feb (14:59 CET). Karlstad's SI list drops Intelligent Communication Systems; KAU Computer Science added as an alternative. SI's PDF list could not be opened here (your check).
  - **SMACCs:** one-page letter; signed form; certified copies in one .zip; referees upload within 15 days after 1 Feb; portal smaccs-apply.ihu.edu.gr.
  - **AISS:** open; submit by 15 Jan for feedback; no recommendation letters; DreamApply link.
  - **DUT:** agency number 10141; study plan signed by a DUT supervisor; professor letters; medical and police papers.
  - **Italy IYT:** 2027/28 call not published. **EDISS:** dates confirmed. **DAAD EPOS:** no IT course on the 2027/28 list, so parked.
  - English test plan, deadlines, verification register (28 verified, 12 search-indexed, 2 unverified), Command Center, e-mails 2/4/5, HR requests (new dates; SI form attached), missing-documents list, dashboard, status and START_HERE updated; Word and PDF copies rebuilt.
- **Not done, and why:** nothing was booked, sent, signed, paid or submitted. The SI programme PDF and si.se pages could not be opened from this session.
- **Next actions:** see `PROJECT_STATUS.md` ("Your next 5 actions").

## Session 8, continued: 30 Dec 2026 (Phase 9.1)

- **Your instruction:** finish the whole scholarship project and push.
- **Work done:**
  - `00_FACTS_I_NEED_FROM_YOU`: one list of the 21 facts that still block the drafts (HR letters, final-year project, real examples, choices, portal and DUT replies), and where each one goes.
  - DUT study plan, full version (about 1,150 words; DUT requires at least 1,000, signed by DUT supervisors), with data-ethics and risk sections and signature lines.
  - SMACCs motivation letter cut to one page, as SMACCs requires.
  - Registrar, lecturer and manager request letters and the Personal Information form: dates moved to January 2027; SMACCs and DUT referee rules added; IELTS and Italy questions updated.
  - Master profile dates updated and CVs regenerated (CMU-Africa, Europe academic, SI blocks).
  - Second try at SI's eligible-programme PDF: still blocked. Luleå's own pages confirm entry requirements and the 15 Jan deadline, but not SI eligibility.
- **Not done, and why:** every remaining blank is a fact only you, HR or DTU can give, or a step that is yours (booking, signing, sending, submitting).

## Session 8, continued: 30 Dec 2026 (Phase 9.2, full audit)

- **Your instruction:** check everything in depth and make it all correct.
- **Checks run:** every active file for old dates and day counts; GPA and grade figures across essays, CVs, letters and records (all consistent: 2.62, final year 3.20, last two years 2.98); essay lengths (CMU-Africa essays all under 300 words; AISS video script about 180 words, under 1:30; SMACCs one-page letter about 430 words); every file path named inside the documents; Word and PDF copies against their Markdown sources (git history plus a text comparison); doubled words, unbalanced bold marks; spreadsheets recalculated (0 formula errors).
- **Found and fixed:**
  - **Stipendium Hungaricum 2027/28 is open** (news 15 Dec 2026; call PDF read 30 Dec): deadline **15 Jan 2027, 14:00 CET**, Ethiopia listed, 2 programmes, letter of at least 1 page. Package, deadlines, Command Center, register, status, dashboard and e-mail 1 updated.
  - Old November plans replaced in the English test plan (nine-day plan to a test by 8 Jan), EDISS timeline, interview practice plan, portfolio build date and AISS steps.
  - Manitoba (deadline 1 Dec 2026, passed) still showed "open" in the Command Center: now closed; supervisor file marked.
  - EDISS showed "opening soon" though open since 16 Nov: fixed. Old November internal milestones and 1 Dec referee dates removed or re-dated; "verified on" dates updated for re-checked programmes.
  - One broken file path in the supervisor file; the SI motivation length label (400 words, not 520); manifest heading.
- **No mismatch found** between Word/PDF copies and their sources, apart from the files edited today (rebuilt).
- **Still needs you:** see `APPLICATION_EXECUTION_CENTER/00_FACTS_I_NEED_FROM_YOU` and PROJECT_STATUS "Your next 5 actions".

## Session 8, continued: 30 Dec 2026 (Óbuda motivation letter)

- **Your instruction:** write the motivation letter for Óbuda University, MSc Artificial Intelligence Engineering (Stipendium Hungaricum portal: 1,500–4,000 characters; goals; why the university and programme; qualifications, experience and qualities; conclusion).
- **Work done:** `APPLICATION_EXECUTION_CENTER/12_OTHER_SCHOLARSHIPS/SH_Obuda_AI_Engineering_Motivation_Letter` (.txt to paste, .md, .docx): 3,255 characters with spaces, built only from facts in this project and the official programme page (read 30 Dec 2026). Hungary package updated with your programme choice.
- **Still yours:** check the programme's entry requirements in the portal; confirm the duties in the letter match the HR letters; paste and submit.

## Phase 9.3 (30 Dec 2026): continue the open items

- **Your instruction:** continue the project's open items and push everything.
- **Checked:** every branch of the repository. Your merge of pull request #1 brought Phases 9 to 9.2 into the default branch; the other Claude branch holds no newer scholarship work. Nothing was left uncommitted.
- **Finished:** mock-interview kit (Interview Bank section 5: scorecard, CMU video-essay drill, AISS presentation drill, entrance and supervisor interview script, Stipendium Hungaricum questions); Phase 5 audit gained a "Status on 30 Dec 2026" column; Command Center action "Mock interviews" moved to In progress; GitHub notes in START_HERE and PROJECT_STATUS describe the merge.
- **Still yours:** the items in `APPLICATION_EXECUTION_CENTER/00_FACTS_I_NEED_FROM_YOU` and the deadlines in `PROJECT_STATUS.md`.
