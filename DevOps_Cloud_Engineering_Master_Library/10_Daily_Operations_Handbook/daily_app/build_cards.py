#!/usr/bin/env python3
"""Write cards.js from the flashcard CSV files. Run again after you change a CSV."""
import csv, json
from pathlib import Path

here = Path(__file__).resolve().parent
rows = []
for f in sorted((here.parent.parent / "15_Revision_Flashcards_Assessments").glob("*.csv")):
    with open(f, newline="", encoding="utf-8") as h:
        rows += [[r["Question"], r["Answer"], r["Tag"]] for r in csv.DictReader(h)]
body = ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows).replace("<", "\\u003c")
(here / "cards.js").write_text(f"// Built by build_cards.py. Do not edit.\nconst CARDS = [\n{body}\n];\n", encoding="utf-8")
print(len(rows), "cards")
