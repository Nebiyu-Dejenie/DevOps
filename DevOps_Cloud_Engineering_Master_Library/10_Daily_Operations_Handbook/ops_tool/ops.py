#!/usr/bin/env python3
"""ops: one command for the working day. It only READS from your systems. It writes only into its own data folder.

  ops.py init                    make an example configuration (ops.json)
  ops.py morning                 all checks at once, compared with the last run, each finding with a next step
  ops.py host NAME               a closer look at one server: load, memory, disks, failed units, last errors
  ops.py url https://NAME/PATH   where is the fault: name, connection, TLS, server or answer?
  ops.py trace REFERENCE         one payment in the database and in the logs
  ops.py find WORDS              an error message or a word: what it means and the first command
  ops.py note "TEXT"             a line in today's logbook, with the time (add --open for an open point)
  ops.py done NUMBER             close an open point
  ops.py incident "TITLE"        start an incident file with timeline and messages        (also: change "TITLE")
  ops.py report                  the daily report and handover, built from the day
  ops.py week                    trends of 7 days: what grows, what fails often

Options: --config FILE (default ops.json, or $OPS_CONFIG). Exit code: 0 good, 1 warning, 2 critical, 3 wrong use.
Passwords are never stored here: use SSH keys, ~/.pgpass and environment variables."""
import argparse, concurrent.futures as cf, csv, datetime as dt, glob, json, os, re, shlex, socket, ssl, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

UTC = dt.timezone.utc; now = lambda: dt.datetime.now(UTC); RANK = {"OK": 0, "WARN": 1, "CRIT": 2}
EXAMPLE = {
  "title": "Lab", "data": "~/ops-data",
  "servers": [{"name": "app-01", "ssh": "lab@app-01.bank.lab", "services": ["nginx", "wallet@8085"]}],
  "urls": [{"name": "wallet API", "url": "https://api.bank.lab/health", "contains": "ready", "max_ms": 800, "ca": ""}],
  "ports": [{"name": "database", "target": "db-01.bank.lab:5432"}],
  "files": [{"name": "database backup", "glob": "/backup/daily/*.dump", "max_age_hours": 26, "min_mb": 1}],
  "sql": [{"name": "oldest pending payment (minutes)", "service": "wallet", "query": "select coalesce(round(extract(epoch from now()-min(created_at))/60),0) from transactions where status='PENDING'", "warn": 15, "crit": 60, "next": "Document 23, delayed transactions. Do not repeat payments"}],
  "prometheus": "", "trace": {"service": "wallet", "sql": ["select * from transactions where ref = :'ref'", "select * from ledger where ref = :'ref' order by entry_id"], "logs": [{"server": "app-01", "command": "journalctl --since -24h -o cat --no-pager -u 'wallet@*'"}]}}
NEXT = {"ssh": "Runbook 1 (server unavailable): console by iBMC or hypervisor, network, then power", "disk": "Runbook 3: largest directories, deleted open files. Do not delete unknown files", "inodes": "Runbook 3: many small files, df -i",
  "mem": "Runbook 2: which process? Leak or normal growth?", "load": "Runbook 2: r and wa in vmstat 1 5", "units": "journalctl -u NAME -n 50. Restart only if your runbook allows it", "time": "chronyc tracking. Wrong time breaks logins and reports", "ro": "dmesg: disk error? Tell the storage team, do not simply remount",
  "restart": "Was the restart planned? last -x, journalctl -b -1 -e", "url": "ops.py url ADDRESS shows the layer. Then runbook 10", "cert": "Renew now, test from outside. Document 43", "port": "Runbook 4: refused = no service, timeout = network or firewall", "file": "Runbook 12: log of the job, free space, then start it again", "sql": "Look at the query by hand. Read only", "alert": "Open the alert, read its runbook", "prom": "Runbook 11: we are blind. Check by hand"}
REMOTE = r"""LC_ALL=C; export LC_ALL
echo "load $(cut -d' ' -f2 /proc/loadavg)"; echo "cpus $(nproc)"; awk '/^MemTotal/{t=$2} /^MemAvailable/{a=$2} END{printf "mem %d\n", 100*a/t}' /proc/meminfo; echo "boot $(awk '/^btime/{print $2}' /proc/stat)"
df -P -l -x tmpfs -x devtmpfs -x overlay -x squashfs -x iso9660 2>/dev/null | awk 'NR>1{print "disk", $5+0, $6}'; df -Pi -l -x tmpfs -x devtmpfs -x overlay -x squashfs -x iso9660 2>/dev/null | awk 'NR>1 && $5 ~ /%/{print "inodes", $5+0, $6}'
awk '$3 ~ /^(ext[234]|xfs|btrfs)$/ && $4 ~ /(^|,)ro(,|$)/ {print "ro", $2}' /proc/mounts
[ -d /run/systemd/system ] && { systemctl --failed --no-legend --plain | awk '{print "failed", $1}'; echo "sync $(timedatectl show -p NTPSynchronized --value 2>/dev/null)"; for s in $SERVICES; do echo "service $s $(systemctl is-active "$s")"; done; }
echo "end 1"
"""

def die(text): print(text, file=sys.stderr); sys.exit(3)
def run(cmd, stdin=None, timeout=25, env=None):
    try: r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout, env={**os.environ, **(env or {})}); return r.returncode, r.stdout, r.stderr.strip()
    except subprocess.TimeoutExpired: return 124, "", f"no answer in {timeout} s"
    except OSError as e: return 127, "", str(e)
def ssh(server, script): return run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", *shlex.split(server["ssh"]), "sh -s"], script)
def sql(service, query, ref=None):  # the server itself refuses every change, because the session is read-only
    return run(["psql", "-X", "-v", "ON_ERROR_STOP=1", *(["-v", f"ref={ref}"] if ref else ["-At"])], query + ";\n", 20, {"PGSERVICE": service, "PGOPTIONS": "-c default_transaction_read_only=on -c statement_timeout=10s", "PGCONNECT_TIMEOUT": "5"})
def level(v, warn, crit): return "CRIT" if v >= crit else "WARN" if v >= warn else "OK"
def item(key, lev, text, val=None, nxt=""): return {"key": key, "level": lev, "text": text, "value": val, "next": NEXT.get(nxt, nxt)}

def check_server(s, C):
    n = s["name"]; bad = [x for x in s.get("services", []) if not re.fullmatch(r"[\w@.\-:]+", x)]
    if bad: return [item(n, "WARN", f"service name not allowed: {bad}")]
    code, out, err = ssh(s, f"SERVICES='{' '.join(s.get('services', []))}'\n" + REMOTE); rows = [l.split(None, 2) for l in out.splitlines()]; one = {r[0]: r[1] for r in rows if len(r) == 2}
    if "end" not in one: return [item(f"{n} ssh", "CRIT", f"no complete answer by SSH: {err.splitlines()[-1] if err else code}", None, "ssh")]
    L = C.get("limits", {}); w, c = L.get("disk", [80, 90]); R = []; pct = round(100 * float(one["load"]) / int(one["cpus"]))
    R.append(item(f"{n} load", level(pct, 100, 200), f"load is {pct} % of the CPUs", pct, "load")); m = int(one["mem"]); R.append(item(f"{n} memory", level(100 - m, 85, 95), f"{m} % of the memory is available", 100 - m, "mem"))
    for r in rows:
        if r[0] in ("disk", "inodes"): v = int(r[1]); R.append(item(f"{n} {r[0]} {r[2]}", level(v, w, c), f"{r[0]} {r[2]} is {v} % used", v, r[0]))
        if r[0] == "failed": R.append(item(f"{n} unit {r[1]}", "WARN", f"unit {r[1]} failed", None, "units"))
        if r[0] == "ro": R.append(item(f"{n} read-only {r[1]}", "CRIT", f"{r[1]} is read-only", None, "ro"))
        if r[0] == "service": R.append(item(f"{n} service {r[1]}", "OK" if r[2] == "active" else "CRIT", f"service {r[1]} is {r[2]}", None, "units"))
    if one.get("sync") == "no": R.append(item(f"{n} time", "WARN", "the clock is not synchronised", None, "time"))
    R.append(item(f"{n} boot", "OK", f"running since {dt.datetime.fromtimestamp(int(one['boot']), UTC):%Y-%m-%d %H:%M}", int(one["boot"]))); return R

def cert_days(host, port, ca=None):
    with socket.create_connection((host, port), 8) as k, ssl.create_default_context(cafile=ca or None).wrap_socket(k, server_hostname=host) as t: return (ssl.cert_time_to_seconds(t.getpeercert()["notAfter"]) - time.time()) / 86400
def fetch(url, ca=None, limit=65536):
    ctx = ssl.create_default_context(cafile=ca or None); op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx)); t = time.monotonic()
    try:
        with op.open(urllib.request.Request(url, headers={"User-Agent": "ops-check"}), timeout=10) as r: return r.status, r.read(limit).decode(errors="replace"), (time.monotonic() - t) * 1000
    except urllib.error.HTTPError as e: return e.code, e.read(limit).decode(errors="replace"), (time.monotonic() - t) * 1000
def check_url(u, C):
    R, p = [], urllib.parse.urlsplit(u["url"])
    try:
        st, body, ms = fetch(u["url"], u.get("ca")); good = st == u.get("status", 200) and u.get("contains", "") in body
        R.append(item(u["name"], "CRIT" if not good else "WARN" if ms > u.get("max_ms", 1000) else "OK", f"HTTP {st} in {ms:.0f} ms" + ("" if good else ", not the expected answer"), round(ms), "url"))
        if p.scheme == "https": d = cert_days(p.hostname, p.port or 443, u.get("ca")); R.append(item(f"{u['name']} certificate", "CRIT" if d < 7 else "WARN" if d < 30 else "OK", f"certificate ends in {d:.0f} days", round(d), "cert"))
    except (OSError, ssl.SSLError) as e: R.append(item(u["name"], "CRIT", f"no answer: {getattr(e, 'reason', e)}", None, "url"))
    return R
def check_port(x, C):
    h, _, p = x["target"].rpartition(":")
    try: socket.create_connection((h, int(p)), 5).close(); return [item(x["name"], "OK", f"{x['target']} answers")]
    except OSError as e: return [item(x["name"], "CRIT", f"{x['target']}: {e}", None, "port")]
def check_file(x, C):
    f = sorted(glob.glob(os.path.expanduser(x["glob"])), key=os.path.getmtime)
    if not f: return [item(x["name"], "CRIT", f"no file {x['glob']}", None, "file")]
    age, mb = (time.time() - os.path.getmtime(f[-1])) / 3600, os.path.getsize(f[-1]) / 1e6; before = os.path.getsize(f[-2]) / 1e6 if len(f) > 1 else None; small = before and mb < before * .7
    bad = age > x.get("max_age_hours", 26) or mb < x.get("min_mb", 0); return [item(x["name"], "CRIT" if bad else "WARN" if small else "OK", f"newest is {age:.0f} h old, {mb:.1f} MB" + (f", much smaller than before ({before:.1f} MB)" if small else ""), round(mb, 1), "file" if bad else "Why smaller? Missing tables, broken job? Do a restore test")]
def check_sql(x, C):
    code, out, err = sql(x["service"], x["query"])
    try: v = float(out.strip())
    except ValueError: return [item(x["name"], "WARN", f"no number: {(err or out).splitlines()[0] if err or out else code}", None, "sql")]
    w, c = x.get("warn"), x.get("crit"); lev = "OK" if w is None else level(v, w, c) if c is None or c >= w else level(-v, -w, -c); return [item(x["name"], lev, f"{v:g}", v, x.get("next", "sql"))]
def check_alerts(url, C):
    try: d = json.loads(fetch(url.rstrip("/") + "/api/v1/alerts")[1])["data"]["alerts"]
    except (OSError, ValueError, KeyError) as e: return [item("Prometheus", "CRIT", f"does not answer: {e}", None, "prom")]
    f = [a for a in d if a["state"] == "firing" and a["labels"].get("alertname") != "Watchdog"]; return [item(f"alert {a['labels'].get('alertname')} {a['labels'].get('instance', '')}".strip(), "WARN", a.get("annotations", {}).get("summary", "firing"), None, "alert") for a in f] or [item("alerts", "OK", "no alert is active")]

class Day:
    def __init__(s, C): s.dir = Path(os.path.expanduser(C["data"])); s.dir.mkdir(parents=True, exist_ok=True, mode=0o700); s.runs, s.log = s.dir / "runs.jsonl", s.dir / "logbook.jsonl"
    def read(s, f): return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
    def add(s, f, row):
        with open(f, "a", encoding="utf-8") as h: h.write(json.dumps(row, ensure_ascii=False) + "\n")
    def points(s):
        P = {}
        for r in s.read(s.log):
            if r["kind"] == "open": P[r["n"]] = r
            if r["kind"] == "done": P.pop(r["n"], None)
        return P

def morning(C, day):
    jobs = [(f, x) for f, k in ((check_server, "servers"), (check_url, "urls"), (check_port, "ports"), (check_file, "files"), (check_sql, "sql")) for x in C.get(k, [])] + ([(check_alerts, C["prometheus"])] if C.get("prometheus") else [])
    def safe(j):
        try: return j[0](j[1], C)
        except Exception as e: return [item(str(j[1].get("name", j[1]) if isinstance(j[1], dict) else j[1]), "WARN", f"the check itself failed: {type(e).__name__}: {e}")]
    with cf.ThreadPoolExecutor(12) as ex: R = [i for l in ex.map(safe, jobs) for i in l]
    if not R: die("The configuration contains no check")
    last = day.read(day.runs)[-1:]; old = {i["key"]: i for i in last[0]["items"]} if last else {}
    for i in R:
        o = old.get(i["key"])
        if not o: i["change"] = "new" if old and i["level"] != "OK" else ""; continue
        i["change"] = "new today" if RANK[i["level"]] > RANK[o["level"]] else "better" if RANK[i["level"]] < RANK[o["level"]] else "known" if i["level"] != "OK" else ""
        if None not in (i["value"], o["value"]):
            d = i["value"] - o["value"]
            if i["key"].endswith(" boot"):
                if d > 60: i.update(level="WARN", change="new today", text=i["text"] + ", restarted since the last check", next=NEXT["restart"])
            elif d: i["change"] = (i["change"] + ", " if i["change"] else "") + f"{d:+g}"
    gone = [k for k, o in old.items() if k not in {i["key"] for i in R} and o["level"] == "OK" and " alert" not in k and not k.startswith("alert")]
    R += [item(k, "WARN", "was checked last time, gives no result now", None, "Is the check, the disk or the server missing?") for k in gone if not any(i["key"].endswith(" ssh") and k.startswith(i["key"][:-4] + " ") for i in R)]
    day.add(day.runs, {"at": now().isoformat(timespec="seconds"), "items": R}); show(R, last[0]["at"] if last else None); return max(RANK[i["level"]] for i in R)
def show(R, before):
    bad = sorted((i for i in R if i["level"] != "OK"), key=lambda i: -RANK[i["level"]]); print(f"{len(R) - len(bad)} of {len(R)} checks are good, {now():%Y-%m-%d %H:%M} UTC" + (f", compared with {before[:16].replace('T', ' ')}" if before else ", first run"))
    for i in bad: print(f"\n{i['level']:4}  {i['key']}: {i['text']}" + (f"  [{i['change']}]" if i.get("change") else "") + (f"\n      next: {i['next']}" if i["next"] else ""))
    moved = [i for i in R if i["level"] == "OK" and isinstance(i["value"], (int, float)) and re.search(r"disk|inodes|memory", i["key"]) and re.search(r"\+([5-9]|\d\d)", i.get("change", ""))]
    if moved: print("\nGood, but growing fast:"); [print(f"      {i['key']}: {i['text']} [{i['change']}]") for i in moved]
def host(C, name):
    s = next((x for x in C.get("servers", []) if x["name"] == name), None) or die("Unknown server. Known: " + ", ".join(x["name"] for x in C.get("servers", [])))
    code, out, err = ssh(s, "LC_ALL=C; p() { echo; echo \"== $1\"; }; p 'time, load'; date -u; uptime; p memory; free -m; p 'waiting (r = CPU, b = disk)'; vmstat 1 3; p 'largest processes'; ps -eo pid,user,%cpu,%mem,etime,args --sort=-%cpu | head -6 | cut -c1-140; p disks; df -hT -x tmpfs -x devtmpfs -x overlay -x squashfs; p 'failed units'; systemctl --failed --no-pager --no-legend; p 'open ports'; ss -tlnH | awk '{print $4}' | sort -u | head -30; p 'last errors'; journalctl -p err -n 12 --no-pager -o short 2>/dev/null | cut -c1-180; p 'last logins'; last -n 4 2>/dev/null"); print(out or err); return 0 if code == 0 else 2
def url(C, u):
    p = urllib.parse.urlsplit(u if "//" in u else "https://" + u); port = p.port or (443 if p.scheme == "https" else 80); ca = next((x.get("ca") for x in C.get("urls", []) if urllib.parse.urlsplit(x["url"]).hostname == p.hostname), None)
    if not p.hostname: die("This is not an address")
    def step(n, name, f, idea):
        t = time.monotonic()
        try: r = f(); print(f"{n} {name:11} good  {(time.monotonic() - t) * 1000:6.0f} ms  {r}"); return True
        except Exception as e: print(f"{n} {name:11} FAULT {(time.monotonic() - t) * 1000:6.0f} ms  {getattr(e, 'reason', e)}\n  -> {idea}"); return False
    def answer():
        st, b, ms = fetch(p.geturl(), ca)
        if st >= 500: raise OSError(f"HTTP {st}: {b[:80]!r}")
        return f"HTTP {st}, {len(b)} characters"
    def date():
        d = cert_days(p.hostname, port, ca)
        return f"name correct, {d:.0f} days left"
    S = [("name", lambda: ", ".join(sorted({a[4][0] for a in socket.getaddrinfo(p.hostname, port, type=socket.SOCK_STREAM)})), "DNS: runbook 5. Compare dig and getent"), ("connection", lambda: (socket.create_connection((p.hostname, port), 6).close(), f"port {port} is open")[1], "refused = nobody listens. Timeout = route or firewall: runbook 4")] + ([("TLS", date, "Certificate: date, name or chain. openssl s_client -connect HOST:443 -servername HOST")] if p.scheme == "https" else []) + [("answer", answer, "The way is good, the application is not: its log, its database. 502/503/504: Document 14")]
    return 0 if all(step(i, *s) for i, s in enumerate(S, 1)) else 2   # all() stops at the first fault: the layers above it cannot work
def trace(C, ref):
    if not re.fullmatch(r"[\w.\-]{4,64}", ref): die("A reference has 4 to 64 letters, digits, dots or dashes")
    T, worst = C.get("trace") or die("No part 'trace' in the configuration"), 0
    for q in T.get("sql", []):
        code, out, err = sql(T["service"], q, ref); print(f"== database: {q[:70]}\n{out.rstrip() or err}\n"); worst = max(worst, 2 if code else 0)
    for l in T.get("logs", []):
        s = next((x for x in C.get("servers", []) if x["name"] == l["server"]), None) or die(f"Unknown server {l['server']}"); code, out, err = ssh(s, f"{l['command']} | grep -F -- {shlex.quote(ref)} | tail -20"); print(f"== log on {s['name']}\n{out.rstrip() or err or 'nothing found'}\n"); worst = max(worst, 2 if code == 255 else 0)
    print("Status PENDING: ask the partner for the state. Never repeat it blindly (Document 23)."); return worst
def find(text):
    f = Path(__file__).resolve().parents[2] / "14_Glossary_Quick_Reference/quick_find.csv"
    if not f.exists(): f = Path(__file__).with_name("quick_find.csv")
    if not f.exists(): die("quick_find.csv is missing. Copy it beside ops.py")
    words = re.findall(r"\w+", text.lower()); hits = []
    for r in csv.DictReader(open(f, encoding="utf-8")):
        a, b = (r["Area"] + " " + r["What you see"]).lower(), " ".join(r.values()).lower(); n = sum(3 if w in a else 1 if w in b else 0 for w in words)
        if n: hits.append((n, r))
    hits.sort(key=lambda h: -h[0])
    if not hits: print("Nothing found. Try one word of the message, or write a new line into quick_find.csv when you know the answer."); return 1
    for _, r in hits[:5]: print(f"{r['Area']}: {r['What you see']}\n   means:   {r['What it means']}\n   first:   {r['First command']}\n{'' if r['Type'] == 'reads only' else '   CAREFUL: this changes something. In production only with an approved change' + chr(10)}   read:    Document {r['Document']}\n")
    return 0
def note(C, day, text, opened):
    if not text.strip(): die("The note is empty")
    if re.search(r"(?i)(passw\w*|secret|token|\bpin)\s*[:=]\s*\S+|-----BEGIN", text): die("This looks like a password. It was NOT saved")
    n = max([r.get("n", 0) for r in day.read(day.log)] + [0]) + 1; day.add(day.log, {"at": now().isoformat(timespec="seconds"), "kind": "open" if opened else "note", "n": n, "text": text}); print(f"{now():%H:%M} saved" + (f" as open point {n}" if opened else "")); return 0
def done(C, day, n):
    p = day.points().get(n) or die(f"Open points: {sorted(day.points()) or 'none'}"); day.add(day.log, {"at": now().isoformat(timespec="seconds"), "kind": "done", "n": n, "text": p["text"]}); print("Closed:", p["text"]); return 0
def paper(C, day, kind, title):
    if not title.strip(): die("A title is needed")
    t = now(); f = day.dir / f"{t:%Y%m%d-%H%M%S}-{kind}-{re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:40]}.md"
    body = f"# Incident: {title}\n\nBegan: ?   Noticed: {t:%Y-%m-%d %H:%M} UTC   Restored: ?\nPriority: ?   Lead: ?   Communication: ?\n\n**Effect on customers (number, function):** ?\n**Is money affected?** ?\n\n## Now\n\n- [ ] Second person called\n- [ ] What changed in the last 24 hours?\n- [ ] Evidence saved before any restart\n- [ ] First message sent within 10 minutes\n\n## Timeline (UTC, facts only)\n\n| Time | Fact or action | Who |\n|---|---|---|\n| {t:%H:%M} | Noticed | |\n\n## Messages\n\n**First:** Since ... UTC, [function] is disturbed for [who]. We are working on it. Please do not repeat payments. Next message at ...\n\n**End:** [Function] works again since ... UTC. Cause: ... All open payments will be checked by ...\n\n## Before closing\n\n- [ ] Real transaction tested\n- [ ] Every PENDING payment clarified\n- [ ] RCA date: ?\n" if kind == "incident" else f"# Change: {title}\n\nNumber: ?   Window: ? to ? UTC   Decision limit for going back: ?\n\n**Reason and benefit:** ?\n**Systems and customers affected:** ?\n**Risk (probability x damage):** ?\n**Tested where, with which result:** ?\n**Way back, tested, takes:** ?\n**Approved by:** ?\n\n## Before\n\n- [ ] `ops.py morning` is good\n- [ ] Backup is good and not older than 24 hours\n- [ ] Old configuration saved\n- [ ] Support informed, alerts silenced with an end time\n\n## Steps\n\n| Planned | Real | Step or command | Expected | Result |\n|---|---|---|---|---|\n| | | | | |\n\n## After\n\n- [ ] Real transaction tested\n- [ ] Error rate and response time compared for 15 minutes\n- [ ] `ops.py morning` again\n- [ ] Documents updated\n"
    f.write_text(body, encoding="utf-8"); day.add(day.log, {"at": t.isoformat(timespec="seconds"), "kind": "note", "n": 0, "text": f"{kind.capitalize()} opened: {title}"}); print(f); return 0
def report(C, day):
    t = now(); d = t.date().isoformat(); runs = [r for r in day.read(day.runs) if r["at"][:10] == d]; log = [r for r in day.read(day.log) if r["at"][:10] == d]; P = day.points()
    if not runs: die("No check today. Run: ops.py morning")
    R = runs[-1]["items"]; bad = [i for i in R if i["level"] != "OK"]; crit = [i for i in bad if i["level"] == "CRIT"]; seen = {i["key"]: i for r in runs for i in r["items"] if i["level"] != "OK"}; fixed = [k for k in seen if k not in {i["key"] for i in bad} and not k.endswith(" boot")]; boots = [i for k, i in seen.items() if k.endswith(" boot")]
    state = f"Critical: {len(crit)} fault(s) open." if crit else f"Working, {len(bad)} warning(s) open." if bad else "Normal."
    out = [f"# Daily report {C.get('title', '')}, {d}", "", f"**{state}** {len(R) - len(bad)} of {len(R)} checks were good at {runs[-1]['at'][11:16]} UTC. {len(runs)} check run(s) today.", "", "## Needs attention", ""] + ([f"- **{i['level']}** {i['key']}: {i['text']}. Next: {i['next'] or 'to be clarified'}" for i in bad if not i["key"].endswith(" boot")] or ["No open fault."]) + [f"- Restart to explain: {i['key'][:-5]}, {i['text']}" for i in boots]
    out += ["", "## Repaired today", ""] + ([f"- {k}: was \"{seen[k]['text']}\"" for k in fixed] or ["Nothing."]) + ["", "## Logbook (UTC)", ""] + ([f"- {r['at'][11:16]} {'closed: ' if r['kind'] == 'done' else ''}{r['text']}" for r in log if r["kind"] != "open"] or ["No entry."]) + ["", "## Handover: open points", ""] + ([f"- [{n}] since {r['at'][:16].replace('T', ' ')}: {r['text']}" for n, r in sorted(P.items())] or ["None."]) + ["", "*Read it once before you send it. The machine does not know the context.*", ""]
    f = day.dir / f"report-{d}.md"; f.write_text("\n".join(out), encoding="utf-8"); print("\n".join(out)); print(f"Saved: {f}"); return 0
def week(C, day):
    since = (now() - dt.timedelta(days=7)).isoformat(); runs = [r for r in day.read(day.runs) if r["at"] >= since]
    if len(runs) < 2: die("At least two runs are needed")
    S = {}
    for r in runs:
        for i in r["items"]: S.setdefault(i["key"], []).append((r["at"], i))
    often = sorted(((sum(i["level"] != "OK" for _, i in v), k) for k, v in S.items()), reverse=True); print(f"{len(runs)} runs in 7 days\n\nMost often not good:"); [print(f"  {n:3} times  {k}") for n, k in often[:5] if n] or print("  nothing"); print("\nDisks that grow:"); any_ = False
    for k, v in sorted(S.items()):
        v = [(a, i) for a, i in v if i["value"] is not None]
        if " disk " not in k or len(v) < 2: continue
        h = (dt.datetime.fromisoformat(v[-1][0]) - dt.datetime.fromisoformat(v[0][0])).total_seconds() / 86400; g = v[-1][1]["value"] - v[0][1]["value"]
        if g > 0 and h >= 1: any_ = True; print(f"  {k}: {v[0][1]['value']} -> {v[-1][1]['value']} %, full in about {(100 - v[-1][1]['value']) / (g / h):.0f} days if it continues")
    if not any_: print("  none, or less than one day of data")
    print(f"\nOpen points: {len(day.points())}"); return 0

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("command", choices="init morning host url trace find note done incident change report week".split()); a.add_argument("text", nargs="*"); a.add_argument("--config", default=os.getenv("OPS_CONFIG", "ops.json")); a.add_argument("--open", action="store_true"); o = a.parse_args(); text = " ".join(o.text); f = Path(o.config)
    if o.command == "init":
        if f.exists(): die(f"{f} exists already")
        f.write_text(json.dumps(EXAMPLE, indent=2) + "\n"); os.chmod(f, 0o600); print(f"{f} written. Replace the example names. No passwords inside.\nAt work: ask for permission before you connect a tool to company systems."); return 0
    if o.command == "find": return find(text) if text else die("What are you looking for?")
    try: C = json.loads(f.read_text(encoding="utf-8")); C.setdefault("data", "~/ops-data")
    except FileNotFoundError: die(f"{f} not found. Start with: ops.py init")
    except ValueError as e: die(f"{f} is not correct JSON: {e}")
    day = Day(C); need = {"host": "a server name", "url": "an address", "trace": "a reference", "done": "a number"}
    if o.command in need and not text: die(f"This command needs {need[o.command]}")
    if o.command == "done" and not text.isdigit(): die("This command needs a number")
    return {"morning": lambda: morning(C, day), "host": lambda: host(C, text), "url": lambda: url(C, text), "trace": lambda: trace(C, text), "note": lambda: note(C, day, text, o.open), "done": lambda: done(C, day, int(text)), "incident": lambda: paper(C, day, "incident", text), "change": lambda: paper(C, day, "change", text), "report": lambda: report(C, day), "week": lambda: week(C, day)}[o.command]()
if __name__ == "__main__": sys.exit(main())
