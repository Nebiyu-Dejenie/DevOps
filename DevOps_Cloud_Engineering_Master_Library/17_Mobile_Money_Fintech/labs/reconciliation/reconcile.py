#!/usr/bin/env python3
"""Three-step reconciliation of our transactions with a partner file. Read-only: it never changes data.

Usage: reconcile.py ours.csv partner.csv [exceptions.csv]
Both files need the columns: external_ref, amount, status, business_date.
Exit code: 0 = everything matched, 2 = exceptions exist, 1 = a file is not usable.
"""
import csv
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation

# (our status, partner status) -> (exception, what it can mean, next action). None = not in that file.
RULES = {
    ("SUCCESS", "SUCCESS"): None, ("FAILED", None): None, ("FAILED", "FAILED"): None,
    ("SUCCESS", None): ("MISSING_AT_PARTNER", "We took the money, the partner does not know the payment", "Ask the partner. No money at the partner: approved reversal"),
    ("SUCCESS", "FAILED"): ("STATUS_DIFFERS", "We say paid, the partner refused", "Confirm with the partner, then approved reversal"),
    ("FAILED", "SUCCESS"): ("PAID_BUT_FAILED_HERE", "The receiver has the money, our customer was not charged", "Finance decides: book the payment or recover it"),
    ("PENDING", "SUCCESS"): ("COMPLETE_PENDING", "The answer of the partner was lost", "Complete through the approved function, not by UPDATE"),
    ("PENDING", "FAILED"): ("FAIL_PENDING", "The partner refused, the answer was lost", "Release the money through the approved function"),
    ("PENDING", None): ("UNKNOWN_PENDING", "The request may never have arrived", "Ask the partner for a written status first"),
    (None, "SUCCESS"): ("MISSING_HERE", "The partner paid something we do not know", "Priority: possible lost record or fraud. Finance and security"),
    (None, "FAILED"): ("INFO_ONLY", "The partner refused something we do not know", "Record it"),
}


def load(path):
    rows, bad = defaultdict(list), []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {"external_ref", "amount", "status", "business_date"} - set(reader.fieldnames or [])
        if missing: raise SystemExit(f"{path}: missing columns {sorted(missing)}")
        for n, r in enumerate(reader, 2):
            try:
                ref, amount = r["external_ref"].strip(), Decimal(r["amount"])
                if not ref or not amount.is_finite() or amount <= 0: raise ValueError
                rows[ref].append((amount, r["status"].strip().upper(), r["business_date"]))
            except (InvalidOperation, ValueError, AttributeError): bad.append(n)
    if bad: raise SystemExit(f"{path}: unreadable lines {bad[:10]}. Do not reconcile a damaged file.")
    if not rows: raise SystemExit(f"{path}: no data. An empty file is an incident, not a match.")
    return rows


def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    ours, partner = load(sys.argv[1]), load(sys.argv[2]); found = []
    for name, side in (("ours", ours), ("partner", partner)):          # step 1: control totals
        ok = [a for v in side.values() for a, s, _ in v if s == "SUCCESS"]
        print(f"{name:8} records {sum(map(len, side.values())):5}   success {len(ok):5}   value {sum(ok, Decimal(0)):>12,.2f}")
    for ref in sorted(ours.keys() | partner.keys()):                   # step 2: match by reference
        for name, side in (("OURS", ours), ("PARTNER", partner)):
            if len(side.get(ref, [])) > 1: found.append((ref, f"DUPLICATE_{name}", side[ref][0][0], "", "", "One reference, several records", "Check for a double payment"))
        a, b = (side[ref][0] if ref in side else None for side in (ours, partner))
        rule = RULES.get((a and a[1], b and b[1]), ("UNKNOWN_STATUS", "Not in the agreed list of statuses", "Ask the owner of the file format"))
        amounts = (a[0] if a else "", b[0] if b else "")
        if rule: found.append((ref, rule[0], *amounts, (a or b)[2], *rule[1:]))
        elif a and b and a[1] == "SUCCESS" and a[0] != b[0]:
            found.append((ref, "AMOUNT_DIFFERS", *amounts, a[2], "Fee, currency, rounding or manipulation", "Compare the original request with both records"))
    print("\nexception               items        value")                # step 3: classify
    total = Counter(f[1] for f in found)
    for kind, n in total.most_common():
        print(f"{kind:22} {n:6} {sum((Decimal(f[2] or f[3]) for f in found if f[1] == kind), Decimal(0)):>12,.2f}")
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", newline="") as f:
            w = csv.writer(f); w.writerow("external_ref exception our_amount partner_amount business_date meaning next_action owner closed_on evidence".split()); w.writerows(f + ("", "", "") for f in found)
        print(f"\n{len(found)} exceptions written to {sys.argv[3]}")
    return 2 if found else 0


if __name__ == "__main__": sys.exit(main())
