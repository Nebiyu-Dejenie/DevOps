#!/usr/bin/env python3
"""Safe webhook receiver for the lab: signature, age, no double execution, fixed list of actions.
  WEBHOOK_SECRET=... python3 webhook_receiver.py            listens on 127.0.0.1:8090
  python3 webhook_receiver.py --selftest                    tests all rules
The sender signs "<timestamp>.<body>" with HMAC-SHA256 and sends X-Timestamp, X-Signature and X-Delivery."""
import hashlib, hmac, json, os, queue, re, subprocess, sys, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_AGE, MAX_BODY = 300, 64_000
# The request chooses a NAME from this list, never a command. Parameters must match a strict pattern.
ACTIONS = {"create-test-environment": (["echo", "terraform apply for environment"], r"[a-z][a-z0-9-]{2,20}"),
           "restart-test-service": (["echo", "ansible-playbook restart.yml -l"], r"[a-z][a-z0-9-]{2,20}")}
jobs, seen, lock = queue.Queue(maxsize=100), {}, threading.Lock()


def sign(secret, stamp, body): return hmac.new(secret, stamp.encode() + b"." + body, hashlib.sha256).hexdigest()


def check(secret, headers, body, now=None):
    """Returns (status, text, job)."""
    now, stamp, sig, delivery = now or time.time(), headers.get("X-Timestamp", ""), headers.get("X-Signature", ""), headers.get("X-Delivery", "")
    if not re.fullmatch(r"\d{10}", stamp) or not hmac.compare_digest(sig.encode(), sign(secret, stamp, body).encode()): return 401, "bad signature", None
    if abs(now - int(stamp)) > MAX_AGE: return 401, "too old", None
    if not re.fullmatch(r"[\w-]{8,64}", delivery): return 400, "X-Delivery missing", None
    try: d = json.loads(body); action, target = d["action"], d["target"]; cmd, pattern = ACTIONS[action]
    except (ValueError, KeyError, TypeError): return 400, "unknown action", None
    if not isinstance(target, str) or not re.fullmatch(pattern, target): return 400, "target not allowed", None
    with lock:
        for k in [k for k, t in seen.items() if now - t > 2 * MAX_AGE]: del seen[k]
        if delivery in seen: return 200, "already received", None
        seen[delivery] = now
    return 202, "accepted", (delivery, cmd + [target])


class Hook(BaseHTTPRequestHandler):
    timeout = 10
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0) if (self.headers.get("Content-Length") or "0").isdigit() else MAX_BODY + 1
        if n > MAX_BODY: status, text = 413, "too large"; self.close_connection = True
        else:
            status, text, job = check(self.server.secret, self.headers, self.rfile.read(n))
            if job: jobs.put_nowait(job)                         # answer quickly, work later
        out = json.dumps({"result": text}).encode()
        self.send_response(status); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass


def worker():
    while True:
        delivery, cmd = jobs.get()
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)      # a list and no shell: nothing can be injected
        print(json.dumps({"delivery": delivery, "exit": r.returncode, "output": r.stdout.strip()}), flush=True); jobs.task_done()


def start(secret, port):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Hook); srv.secret = secret
    threading.Thread(target=worker, daemon=True).start(); return srv


def selftest():
    secret = b"lab"; srv = start(secret, 0); threading.Thread(target=srv.serve_forever, daemon=True).start(); bad = 0
    def send(name, want, body, stamp=None, sig=None, delivery="delivery-0001"):
        nonlocal bad
        body, stamp = json.dumps(body).encode(), str(int(stamp or time.time()))
        q = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/", body, {"X-Timestamp": stamp, "X-Signature": sig or sign(secret, stamp, body), "X-Delivery": delivery})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=5) as r: code, text = r.status, json.load(r)["result"]
        except urllib.error.HTTPError as e: code, text = e.code, json.load(e)["result"]
        bad += code != want; print(f"{'PASS' if code == want else 'FAIL'}  {name:34} {code} {text}")
    good = {"action": "create-test-environment", "target": "team-blue"}
    send("valid request", 202, good); send("same delivery again", 200, good)
    send("wrong signature", 401, good, sig="0" * 64); send("ten minutes old (replay)", 401, good, stamp=time.time() - 600)
    send("unknown action", 400, {"action": "rm", "target": "x"}, delivery="delivery-0002")
    send("command injection in the target", 400, {"action": "create-test-environment", "target": "a; rm -rf /"}, delivery="delivery-0003")
    jobs.join(); return bad


if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(selftest())
    if not os.environ.get("WEBHOOK_SECRET"): sys.exit("WEBHOOK_SECRET is missing")
    start(os.environ["WEBHOOK_SECRET"].encode(), int(os.getenv("PORT", "8090"))).serve_forever()
