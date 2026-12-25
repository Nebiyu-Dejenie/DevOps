#!/usr/bin/env python3
"""Disk report with forecast. Read-only, except for its own history file.
  python3 disk_report.py [--history FILE.csv] [--warn 80] [--crit 90]      exit 0 OK, 1 warning, 2 critical"""
import argparse, csv, os, sys, time

def mounts():
    seen = set()
    for l in open("/proc/mounts"):
        dev, path, kind, opts = l.split()[:4]
        if "rw" in opts.split(",") and kind in ("ext4", "ext3", "xfs", "btrfs", "zfs", "vfat", "nfs", "nfs4") and dev not in seen: seen.add(dev); yield path.replace("\\040", " ")

def forecast(rows, now_pct):
    """Straight line through the last points: days until 100 %. Needs at least 3 points over 1 day."""
    if len(rows) < 3 or rows[-1][0] - rows[0][0] < 86400: return None
    n, mx, my = len(rows), sum(t for t, _ in rows) / len(rows), sum(p for _, p in rows) / len(rows)
    slope = sum((t - mx) * (p - my) for t, p in rows) / sum((t - mx) ** 2 for t, _ in rows) * 86400
    return (100 - now_pct) / slope if slope > 0.01 else None

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--history"); a.add_argument("--warn", type=float, default=80); a.add_argument("--crit", type=float, default=90); a = a.parse_args()
    old, now, worst = {}, int(time.time()), 0
    if a.history and os.path.exists(a.history):
        for t, path, pct in csv.reader(open(a.history)):
            if int(t) > now - 30 * 86400: old.setdefault(path, []).append((int(t), float(pct)))
    print(f"{'STATE':9}{'SPACE':>7}{'INODES':>8}{'FREE GB':>9}  {'FULL IN':10} MOUNT")
    for path in mounts():
        s = os.statvfs(path)
        if not s.f_blocks: continue
        pct = 100 * (1 - s.f_bavail / (s.f_blocks - s.f_bfree + s.f_bavail)); ino = 100 * (1 - s.f_favail / s.f_files) if s.f_files else 0
        days = forecast(old.get(path, []) + [(now, pct)], pct); top = max(pct, ino)
        level = 2 if top >= a.crit or (days or 99) < 3 else 1 if top >= a.warn or (days or 99) < 14 else 0; worst = max(worst, level)
        print(f"{('OK', 'WARNING', 'CRITICAL')[level]:9}{pct:6.1f}%{ino:7.1f}%{s.f_bavail * s.f_frsize / 1e9:9.1f}  {f'{days:.0f} days' if days else '-':10} {path}")
        if a.history:
            with open(a.history, "a", newline="") as f: csv.writer(f).writerow([now, path, f"{pct:.2f}"])
    return worst

if __name__ == "__main__": sys.exit(main())
