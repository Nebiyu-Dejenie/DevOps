#!/usr/bin/env python3
"""Groups similar log lines, so that 10,000 lines become 10 patterns. Reads files or standard input. Masks numbers.
  journalctl -u wallet-api --since -1h -o cat | python3 log_inspect.py --top 10
  python3 log_inspect.py /var/log/syslog --match 'error|fail|timeout'       exit 1 = something matched"""
import argparse, collections, fileinput, re, sys

MASKS = [(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{22}\b", "<uuid>"), (r"\b\d{1,3}(\.\d{1,3}){3}\b", "<ip>"), (r"\b(?=[0-9a-f]*\d)[0-9a-f]{12,}\b", "<hex>"), (r"\+?\b\d{9,15}\b", "<long number>"), (r"\d+", "<n>")]
STAMP = re.compile(r"^(\S+\d{4}-\d\d-\d\d[T ][\d:.,]+\S*|\d{4}-\d\d-\d\d[T ][\d:.,]+\S*|[A-Z][a-z]{2} +\d+ [\d:]{8}) *(?:[\w.-]+ )?")

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("files", nargs="*"); a.add_argument("--match", default="error|fail|fatal|critical|timeout|denied|refused|panic"); a.add_argument("--top", type=int, default=10); a = a.parse_args()
    rx, n, first, last, total = re.compile(a.match, re.I), collections.Counter(), {}, {}, 0
    for line in fileinput.input(a.files, encoding="utf-8", errors="replace"):
        total += 1
        if not rx.search(line): continue
        m = STAMP.match(line); when = m.group(1) if m else ""; key = line[m.end():] if m else line
        for pat, rep in MASKS: key = re.sub(pat, rep, key)
        key = key.strip()[:150]; n[key] += 1; first.setdefault(key, when); last[key] = when
    print(f"{total} lines read, {sum(n.values())} matched, {len(n)} patterns")
    for k, c in n.most_common(a.top): print(f"{c:7}  {k}" + (f"\n         first {first[k]}, last {last[k]}" if first[k] else ""))
    return bool(n)

if __name__ == "__main__": sys.exit(main())
