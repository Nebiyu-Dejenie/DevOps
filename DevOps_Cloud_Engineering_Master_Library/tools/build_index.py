#!/usr/bin/env python3
"""Rewrites the table of documents in README.md between the two markers. Run it after you add a document."""
import re
from pathlib import Path
R = Path(__file__).resolve().parent.parent; rows = []
for p in R.glob("[0-9]*/[0-9]*.md"):
    h = p.read_text(encoding="utf-8").split("---")[1]; t = re.search(r'title: "(.*)"', h)[1]; n = re.match(r"[\d\-A]+", p.name)[0].replace("-", "–")
    rows.append((int(re.match(r"\d+", n)[0]), n, t, p, p.with_suffix(".pdf")))
rows.sort(key=lambda r: (r[0], r[1])); q = lambda p: p.relative_to(R).as_posix()
tab = "| No. | Document | Read | Folder of the labs |\n|---|---|---|---|\n" + "\n".join(f"| {n} | [{t}]({q(p)}) | [PDF]({q(d)}) | " + (f"[labs]({q(p.parent)}/labs)" if (p.parent / "labs").is_dir() else "") + " |" for _, n, t, p, d in rows)
f = R / "README.md"; s = f.read_text(encoding="utf-8"); a, b = "<!-- index -->", "<!-- /index -->"
f.write_text(s[: s.index(a) + len(a)] + "\n" + tab + "\n" + s[s.index(b):], encoding="utf-8"); print(len(rows), "documents")
