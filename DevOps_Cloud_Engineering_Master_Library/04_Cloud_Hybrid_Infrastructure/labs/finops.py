#!/usr/bin/env python3
"""FinOps exercise: read an invented monthly usage list, find waste, compare buying options.   python3 finops.py
ALL PRICES ARE INVENTED round numbers for calculation practice. Take real ones from the price calculator of your provider."""
import collections
HOURS = 730
#        name          owner       environment  price/hour  average CPU  hours used  note
SERVERS = [("wallet-app-1", "payments", "prod", .10, 46, 730, ""), ("wallet-app-2", "payments", "prod", .10, 44, 730, ""), ("wallet-db", "payments", "prod", .40, 38, 730, ""),
           ("report-old", "bi", "prod", .80, 3, 730, ""), ("test-app", "payments", "test", .10, 6, 730, "only used on working days 08-18"), ("test-db", "payments", "test", .40, 4, 730, "only used on working days 08-18"), ("tmp-migration", "", "test", .40, 0, 730, "")]
OTHER = [("free disks, 800 GB not attached", 800 * .10), ("snapshots older than one year, 4 TB", 4000 * .05), ("traffic to the internet, 3 TB", 3000 * .09), ("NAT gateway, 5 TB of traffic to own object storage", 5000 * .045)]
total = sum(p * h for _, _, _, p, _, h, _ in SERVERS) + sum(c for _, c in OTHER); by = collections.Counter()
for n, o, e, p, c, h, _ in SERVERS: by[o or "NO OWNER"] += p * h
print(f"monthly bill: {total:,.0f}\n\nservers by owner"); [print(f"  {k:10} {v:7,.0f}") for k, v in by.most_common()]
save = []
for n, o, e, p, c, h, note in SERVERS:
    if not o: save.append((p * h, f"{n}: no owner, CPU {c} %. Ask, stop for 14 days, then delete"))
    elif e == "test" and note: save.append((p * (h - 218), f"{n}: run only 10 h on working days (218 h)"))
    elif c < 10: save.append((p * h * .75, f"{n}: CPU {c} %. Two sizes smaller costs a quarter (check memory first)"))
save += [(OTHER[0][1], "delete free disks after a snapshot"), (OTHER[1][1], "retention rule for snapshots (ask compliance)"), (OTHER[3][1], "private endpoint for object storage instead of NAT")]
print("\nsavings, largest first"); [print(f"  {s:6,.0f}  {t}") for s, t in sorted(save, reverse=True)]; s = sum(x for x, _ in save)
print(f"  {s:6,.0f}  total = {s / total:.0%} of the bill")
base = sum(p for _, _, e, p, c, _, _ in SERVERS if e == "prod" and c >= 10)
print(f"\ncommitment for the {base:.2f}/h that always run (after cleaning up, never before)")
for name, disc in (("on demand", 0), ("1 year commitment, 30 % discount", .30), ("3 years commitment, 50 % discount", .50)): print(f"  {name:36} {base * HOURS * 12 * (1 - disc):7,.0f} per year")
print("  break-even of the 1 year commitment: the servers must run more than 70 % of the time")
