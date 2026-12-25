#!/usr/bin/env python3
"""When is it full? Reads CSV (day,used_gb), prints a forecast with a range.
  python3 capacity_forecast.py usage.csv --size 500 [--limit 85] [--lead-days 60]      python3 capacity_forecast.py --demo
Exit code: 0 = enough time, 1 = order now, 2 = wrong input. Straight line with the least-squares method, for the last 90 days."""
import argparse, csv, datetime as dt, math, random, sys
a = argparse.ArgumentParser(); a.add_argument("file", nargs="?"); a.add_argument("--size", type=float, default=500); a.add_argument("--limit", type=float, default=85, help="percent")
a.add_argument("--lead-days", type=int, default=60, help="time from the order until the new storage works"); a.add_argument("--demo", action="store_true"); o = a.parse_args()
if o.demo:
    random.seed(1); rows = [(dt.date(2026, 4, 1) + dt.timedelta(i), 240 + 1.35 * i + random.gauss(0, 4)) for i in range(90)]
elif o.file: rows = [(dt.date.fromisoformat(r["day"]), float(r["used_gb"])) for r in csv.DictReader(open(o.file))][-90:]
else: a.print_help(); sys.exit(2)
if len(rows) < 14: print("less than 14 days of data: no honest forecast possible"); sys.exit(2)
x = [(d - rows[-1][0]).days for d, _ in rows]; y = [v for _, v in rows]; n = len(x); mx, my = sum(x) / n, sum(y) / n
sxx = sum((i - mx) ** 2 for i in x); m = sum((i - mx) * (j - my) for i, j in zip(x, y)) / sxx; now = my - m * mx
err = math.sqrt(sum((j - now - m * i) ** 2 for i, j in zip(x, y)) / (n - 2) / sxx) * 2; limit = o.size * o.limit / 100
print(f"used now {now:.0f} GB of {o.size:.0f} GB ({now / o.size:.0%}), growth {m:.2f} GB per day (range {m - err:.2f} to {m + err:.2f})")
if m - err <= 0: print("no certain growth"); sys.exit(0)
days = [(limit - now) / g for g in (m + err, m, m - err)]; when = [rows[-1][0] + dt.timedelta(max(0, int(d))) for d in days]
order = when[0] - dt.timedelta(o.lead_days); print(f"{o.limit:.0f} % reached about {when[1]} (between {when[0]} and {when[2]})\norder before {order}, because delivery and installation need {o.lead_days} days"); sys.exit(order <= rows[-1][0])
