#!/usr/bin/env python3
"""Availability of many services at the same time. Read-only.
  python3 service_check.py services.json          exit = number of failed checks (at most 100)
Kinds: systemd (this server), tcp host:port, http url with expected status, text and maximum time."""
import concurrent.futures as cf, json, socket, ssl, subprocess, sys, time, urllib.error, urllib.request

def check(c):
    t = time.perf_counter()
    try:
        if c["kind"] == "systemd":
            s = subprocess.run(["systemctl", "is-active", c["target"]], capture_output=True, text=True).stdout.strip(); ok, text = s == "active", s or "systemd does not answer"
        elif c["kind"] == "tcp":
            host, port = c["target"].rsplit(":", 1); socket.create_connection((host, int(port)), timeout=5).close(); ok, text = True, "connected"
        elif c["kind"] == "http":
            ctx = ssl.create_default_context(cafile=c.get("ca")); op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
            try:
                with op.open(c["target"], timeout=10) as r: status, body = r.status, r.read(100_000).decode(errors="replace")
            except urllib.error.HTTPError as e: status, body = e.code, ""
            ok = status == c.get("status", 200) and c.get("contains", "") in body; text = f"HTTP {status}" + ("" if c.get("contains", "") in body else ", expected text is missing")
        else: ok, text = False, "unknown kind"
    except (OSError, ValueError) as e: ok, text = False, f"{type(e).__name__}: {getattr(e, 'reason', e)}"
    ms = (time.perf_counter() - t) * 1000
    if ok and ms > c.get("max_ms", 3000): ok, text = False, text + ", too slow"
    return ok, f"{'PASS' if ok else 'FAIL'}  {c['name']:28} {ms:6.0f} ms  {text}"

checks = json.load(open(sys.argv[1]))
with cf.ThreadPoolExecutor(20) as ex: res = list(ex.map(check, checks))
print("\n".join(t for _, t in res)); sys.exit(min(sum(not ok for ok, _ in res), 100))
