#!/usr/bin/env python3
"""Runs a list of read-only checks at the same time and writes one report.
  python3 daily_report.py checks.json --out report.md [--webhook-env REPORT_URL]
Exit: 0 all good, 1 something needs attention. A check that hangs is stopped after its time limit and counts as a failure."""
import argparse, concurrent.futures as cf, datetime as dt, json, os, socket, subprocess, sys, urllib.request

def run(c):
    try:
        r = subprocess.run(c["command"], capture_output=True, text=True, timeout=c.get("timeout", 60), cwd=os.path.dirname(os.path.abspath(__file__))); code, out = r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired: code, out = 124, "stopped: time limit reached"
    except OSError as e: code, out = 127, str(e)
    return c["name"], code, out

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("checks"); p.add_argument("--out", required=True); p.add_argument("--webhook-env"); a = p.parse_args()
with cf.ThreadPoolExecutor(6) as ex: res = list(ex.map(run, json.load(open(a.checks))))
bad = [n for n, c, _ in res if c]; head = f"{len(res) - len(bad)} of {len(res)} checks are good" + (f". Attention: {', '.join(bad)}" if bad else "")
text = [f"# Daily report, {socket.gethostname()}, {dt.datetime.now():%Y-%m-%d %H:%M}", "", head, "", "| Check | Result |", "|---|---|"] + [f"| {n} | {'good' if not c else f'**attention** (exit {c})'} |" for n, c, _ in res]
for n, _, out in res: text += ["", f"## {n}", "", "```", out.replace("```", "'''")[-6000:], "```"]
with open(a.out + ".new", "w") as f: f.write("\n".join(text) + "\n")
os.replace(a.out + ".new", a.out); print(head)
if a.webhook_env: urllib.request.urlopen(urllib.request.Request(os.environ[a.webhook_env], json.dumps({"text": head}).encode(), {"Content-Type": "application/json"}), timeout=10).close()
sys.exit(bool(bad))
