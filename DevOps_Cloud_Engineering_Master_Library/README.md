# DevOps and Cloud Engineering Master Library

A study library for mobile money maintenance, enterprise infrastructure and DevOps. It starts at zero, uses simple English, and asks for **practical evidence** before a skill counts as learned.

> **Status: Deliverable 1 of 8.** The foundations are written. 34 of the 51 documents are still planned. [PROGRESS.md](PROGRESS.md) shows exactly what exists.

## Start here

1. Read [the roadmap](00_Master_Roadmap/00_Master_Learning_Roadmap.md) (15 minutes).
2. Open [the competency workbook](00_Master_Roadmap/Competency_Matrix_and_Tracker.xlsx) and look at the sheets *Start* and *To Confirm*.
3. Begin with [Linux](01_Linux_Infrastructure/16_Linux_System_Administration.md), chapter 1.

## Use it every day

Open [the Daily engineer app](10_Daily_Operations_Handbook/daily_app/index.html) in a browser (download the folder first, because GitHub shows only the code). It gives today's topic, a timer, flashcards, 14 incident drills, the shift checks with a report, and your skill record. After a change to a flashcard CSV, run `python3 build_cards.py` in that folder.

## Written documents (each as .md, .docx and .pdf)

| Document | Topic | Labs |
|---|---|---|
| [00](00_Master_Roadmap/00_Master_Learning_Roadmap.md) | Roadmap, study plan, evidence levels | |
| [16](01_Linux_Infrastructure/16_Linux_System_Administration.md) | Linux: install, administer, 11 incident investigations | `service_lab.sh`, `lvm_lab.sh`, `incident_simulator.sh`, `server_healthcheck.sh` |
| [39](19_Networking_SSH/39_SSH_and_Remote_Administration.md) | SSH and remote administration | `ssh_lab.sh` |
| [40–42](19_Networking_SSH/40-42_Enterprise_Networking.md) | Networking, subnetting, troubleshooting | `network_lab.sh`, `subnet_trainer.py` |
| [31–33](18_Huawei_Servers_Storage/31-33_Server_Architecture_and_Lifecycle_Handbook.md) | Server hardware, iBMC, deployment | Checklists |
| [44](18_Huawei_Servers_Storage/44_Storage_RAID_LVM_SAN_NAS.md) | RAID, LVM, NAS, SAN | `raid_lab.sh` |
| [17](16_Database_SQL_DBA/17_Advanced_SQL.md) | SQL from zero to window functions and plans | `training_db/` |
| [18](16_Database_SQL_DBA/18_DBA_Practical_Handbook.md) | DBA: backup, PITR, locks, health checks | `dba/`, `mysql/` |
| [29](10_Daily_Operations_Handbook/29_Daily_Checklist_and_Reports.md) | Daily checks, transaction trace, report templates | |
| [Flashcards](15_Revision_Flashcards_Assessments/flashcards_phase1.csv) | 47 cards. Import the CSV into Anki | |

Empty folders belong to planned documents. Documents 16 to 50 are stored in the folder of their subject, and the document number is in the file name.

## Safety rules

- Run labs in an isolated VM, **never** on company systems. Scripts that need root say so.
- The scripts use temporary files, private ports or namespaces, and clean up after themselves. The training database loader **drops and recreates** the `mm` schema (MySQL: the database `mm_training`), but only in a database whose name contains `training`.
- **This repository is public.** Never commit company data, customer data, passwords, internal addresses or company procedures.

## What "Tested" means

**Tested** output was copied from a real run in December 2026. **Illustrative** examples were not run. [PROGRESS.md](PROGRESS.md) lists where each lab ran.

## Rebuild the DOCX and PDF files

Edit the `.md` file (it is the source), then run `python3 tools/build_docs.py`. It needs pandoc, LibreOffice, Graphviz and python-docx. Diagrams are Graphviz files in `assets/src`.
