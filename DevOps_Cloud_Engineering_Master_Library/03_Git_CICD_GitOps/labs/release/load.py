#!/usr/bin/env python3
"""Constant load, then a summary per version.  python3 load.py SECONDS   (exit 1 if any request failed)"""
import collections, http.client, sys, threading, time
end, n, errors, lock = time.time() + float(sys.argv[1]), collections.Counter(), collections.Counter(), threading.Lock()
def run():
    while time.time() < end:
        v, ok = "no answer", False
        try:
            c = http.client.HTTPConnection("127.0.0.1", 9100, timeout=5); c.request("GET", "/"); r = c.getresponse(); r.read(); v, ok = r.getheader("X-Version", f"proxy {r.status}"), r.status == 200; c.close()
        except OSError: pass
        with lock: n[v] += 1; errors[v] += not ok
        time.sleep(0.01)
t = [threading.Thread(target=run) for _ in range(8)]; [x.start() for x in t]; [x.join() for x in t]
print("   " + " | ".join(f"{v}: {n[v]} requests ({100 * n[v] / sum(n.values()):.0f}%), {errors[v]} errors" for v in sorted(n))); sys.exit(any(errors.values()))
