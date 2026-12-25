#!/usr/bin/env python3
"""Turns '1. first 2. second 3. third' on one line into a real Markdown list. Usage: split_lists.py FILE..."""
import re, sys
for p in sys.argv[1:]:
    out, code = [], False
    for l in open(p):
        if l.startswith("```"): code = not code
        n = [int(x) for x in re.findall(r"(?:^| )(\d+)\. (?=\S)", l)]
        if not code and re.match(r"1\. ", l) and n == list(range(1, len(n) + 1)) and len(n) > 1: l = re.sub(r" (?=\d+\. \S)", "\n", l)
        out.append(l)
    new = "".join(out)
    if new != open(p).read(): open(p, "w").write(new); print("changed", p)
