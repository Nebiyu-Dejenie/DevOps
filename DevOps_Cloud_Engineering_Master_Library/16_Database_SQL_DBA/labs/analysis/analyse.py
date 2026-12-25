#!/usr/bin/env python3
"""Document 22: a complete small analysis: load, check, clean, explore, chart, report.
Usage: python3 analyse.py transactions.csv output_directory"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

src, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(exist_ok=True)
INK, GREY, GRID, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230"
plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 10, "text.color": INK, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": GREY,
    "xtick.color": GREY, "ytick.color": GREY, "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "axes.titleweight": "bold"})

# 1. Load with explicit types. 2. Check BEFORE any calculation.
df = pd.read_csv(src, parse_dates=["created_at", "completed_at"], dtype={"txn_type": "category", "channel": "category", "status": "category"})
checks = {"rows": len(df), "duplicate txn_id": df.txn_id.duplicated().sum(), "amount missing": df.amount.isna().sum(), "amount <= 0": (df.amount <= 0).sum(),
          "completed before created": (df.completed_at < df.created_at).sum(), "failed without a code": ((df.status == "FAILED") & df.failure_code.isna()).sum(),
          "days without data": len(pd.date_range(df.created_at.min().normalize(), df.created_at.max().normalize()).difference(df.created_at.dt.normalize()))}
print("== data quality"); print(pd.Series(checks).to_string())

# 3. Prepare
df["day"], df["hour"] = df.created_at.dt.normalize(), df.created_at.dt.hour
ok = df[df.status == "SUCCESS"]
daily = df.groupby("day").agg(n=("txn_id", "size"), failed=("status", lambda s: (s == "FAILED").sum())).assign(value=ok.groupby("day").amount.sum())
daily = daily.iloc[:-1]                                   # the last day is not complete: never compare it
daily["fail_pct"] = 100 * daily.failed / daily.n

# 4. Unusual days: compare each day with the median of the same weekday (robust z-score)
def unusual(s, limit=3.5):
    d = s - s.groupby(s.index.dayofweek).transform("median")
    mad = np.median(np.abs(d - np.median(d)))
    return s[(0.6745 * (d - np.median(d)) / mad).abs() > limit]
for name in ("n", "fail_pct"):
    print(f"\n== unusual days by {name}"); print(unusual(daily[name]).round(1).to_string())

# 5. Where do the failures come from? Difference between the suspicious days and the time before
bad = unusual(daily.fail_pct).index; tech = df.failure_code.eq("PARTNER_TIMEOUT")
if len(bad):
    a, b = df[df.day.isin(bad)], df[(df.day < bad.min()) & (df.day >= bad.min() - pd.Timedelta(days=14))]
    t = pd.DataFrame({"before_%": 100 * b.groupby("txn_type", observed=True).status.apply(lambda s: (s == "FAILED").mean()), "suspicious_%": 100 * a.groupby("txn_type", observed=True).status.apply(lambda s: (s == "FAILED").mean()), "failed_suspicious": a[a.status == "FAILED"].groupby("txn_type", observed=True).size()})
    print("\n== failure rate by type"); print(t.round(1).sort_values("suspicious_%", ascending=False).to_string())
    print("\n== main codes on suspicious days"); print(a.failure_code.value_counts().head(4).to_string())
    if tech[df.day.isin(bad)].any(): x = df[tech & df.day.isin(bad)]; lo, hi = x.created_at.quantile([.05, .95]); print(f"PARTNER_TIMEOUT: 90% of them between {lo:%d %b %H:%M} and {hi:%H:%M} | value not paid {x.amount.sum():,.0f}")

# 6. Customers: Pareto and a simple activity segmentation (RFM idea: recency, frequency, money)
c = ok[~ok.txn_type.isin(["DEPOSIT", "LOAN_DISBURSEMENT"])].groupby("src_wallet_id").agg(last=("day", "max"), n=("txn_id", "size"), money=("amount", "sum")).sort_values("money", ascending=False)
share = c.money.cumsum() / c.money.sum(); print(f"\n== customers\nactive wallets {len(c)}; the top 20% bring {100*share.iloc[int(len(c)*.2)]:.0f}% of the value")
rec = (df.day.max() - c["last"]).dt.days
print(pd.cut(rec, [-1, 7, 30, 400], labels=["active, last 7 days", "slowing, 8-30 days", "lost, more than 30 days"]).value_counts(sort=False).to_string())

# 7. Merchants: last 30 complete days against the 30 days before
end = daily.index.max(); m = ok[ok.merchant_id.notna()]
now, prev = (m[(m.day > end - pd.Timedelta(days=k)) & (m.day <= end - pd.Timedelta(days=k - 30))].groupby("merchant_id").amount.sum() for k in (30, 60))
g = pd.DataFrame({"previous": prev, "current": now}).fillna(0); g = g[g.previous >= 20000]; g["change_%"] = 100 * (g.current / g.previous - 1)
print("\n== merchants with the strongest decline (previous period at least 20,000)"); print(g.sort_values("change_%").head(5).round(0).to_string())

# 8. Charts: one message in each title
fig, ax = plt.subplots(2, 1, figsize=(8, 5.4), sharex=True, layout="constrained")
ax[0].plot(daily.index, daily.n, color=BLUE, lw=1.6); ax[0].set_title("Transactions per day", fontsize=10); ax[0].set_ylim(0)
ax[1].plot(daily.index, daily.fail_pct, color=BLUE, lw=1.6); ax[1].set_title("Failed transactions, % of all", fontsize=10); ax[1].set_ylim(0)
for d in bad: ax[1].plot(d, daily.fail_pct[d], "o", ms=8, color=ORANGE, mec="white", mew=2); ax[1].annotate(f"{d:%d %b}: {daily.fail_pct[d]:.0f}%", (d, daily.fail_pct[d]), xytext=(-10, 0), textcoords="offset points", ha="right", va="center")
ax[1].xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b")); fig.savefig(out / "daily.png", dpi=170); plt.close(fig)
h = df.groupby("hour").size() / df.day.nunique()
fig, a1 = plt.subplots(figsize=(8, 2.8), layout="constrained"); a1.bar(h.index, h.values, width=.8, color=BLUE); a1.set_title("Average transactions per hour of the day", fontsize=10); a1.set_xticks(range(0, 24, 2)); a1.set_xlabel("Hour"); fig.savefig(out / "hours.png", dpi=170)
daily.round(2).to_excel(out / "daily.xlsx")
print("\nfiles:", sorted(p.name for p in out.iterdir()))
