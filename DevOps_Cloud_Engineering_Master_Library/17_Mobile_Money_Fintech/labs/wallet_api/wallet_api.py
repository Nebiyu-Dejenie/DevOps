#!/usr/bin/env python3
"""Demo wallet API for this library. Fictional, for training only: it has no user login, so never expose it.

Shows: idempotency, double-entry booking in one database transaction, fixed lock order,
PENDING after a partner timeout, status callback with a signature, reversal, health checks and metrics.

Settings (environment): DATABASE_URL, PORT (8085), BIND (127.0.0.1), PARTNER_URL (empty = simulated partner),
PARTNER_TIMEOUT (seconds), CALLBACK_SECRET, APP_VERSION.
"""
import hashlib, hmac, json, os, re, signal, sys, threading, time, urllib.request, uuid
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg2
from psycopg2.pool import ThreadedConnectionPool

VERSION = os.getenv("APP_VERSION", "1.0.0")
SUSPENSE = 9
SECRET = os.getenv("CALLBACK_SECRET", "").encode()
pool = None
slots = threading.BoundedSemaphore(8)                 # wait for a connection, do not fail at once
stats, lock = {}, threading.Lock()
stopping = threading.Event()
BUCKETS = (0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5)


class Problem(Exception):
    def __init__(self, status, code, text=""):
        self.status, self.body = status, {"error": code, "message": text or code}


def count(name, value=1, **labels):
    key = name + ("{" + ",".join(f'{k}="{v}"' for k, v in sorted(labels.items())) + "}" if labels else "")
    with lock: stats[key] = stats.get(key, 0) + value


class Db:
    """One connection, one database transaction: commit at the end, roll back on any error."""
    def __enter__(self):
        if not slots.acquire(timeout=5): raise Problem(503, "BUSY")
        try:
            self.c = pool.getconn()
            self.cur = self.c.cursor()
            self.cur.execute("SET LOCAL statement_timeout='5s'; SET LOCAL lock_timeout='3s'")
        except Exception:
            if getattr(self, "c", None): pool.putconn(self.c, close=True)
            slots.release(); raise
        return self.cur

    def __exit__(self, kind, *_):
        broken = False
        try: self.c.rollback() if kind else self.c.commit()
        except psycopg2.Error: broken = True; raise
        finally: pool.putconn(self.c, close=broken or kind is not None and issubclass(kind, psycopg2.OperationalError)); slots.release()


def book(cur, ref, src, dst, amount):
    """Move money: two ledger entries and two balances. The caller holds the row locks."""
    cur.execute("INSERT INTO ledger(ref,wallet_id,direction,amount) VALUES (%s,%s,'D',%s),(%s,%s,'C',%s)", (ref, src, amount, ref, dst, amount))
    cur.execute("UPDATE wallets SET balance=balance-%s WHERE wallet_id=%s", (amount, src))
    cur.execute("UPDATE wallets SET balance=balance+%s WHERE wallet_id=%s", (amount, dst))


def lock_wallets(cur, *ids):
    cur.execute("SELECT wallet_id, balance, status FROM wallets WHERE wallet_id = ANY(%s) ORDER BY wallet_id FOR NO KEY UPDATE", (list(ids),))   # fixed order, and no conflict with the foreign-key locks of the INSERT
    return {w: (b, s) for w, b, s in cur.fetchall()}


def show(cur, ref):
    cur.execute("SELECT ref,kind,src,dst,amount,status,failure_code,created_at,completed_at FROM transactions WHERE ref=%s", (ref,))
    r = cur.fetchone()
    if not r: raise Problem(404, "NOT_FOUND")
    return dict(zip(("ref", "kind", "src", "dst", "amount", "status", "failure_code", "created_at", "completed_at"), r))


def create(body, key):
    if not key or len(key) > 80: raise Problem(400, "IDEMPOTENCY_KEY_REQUIRED")
    kind = body.get("kind", "P2P")
    try: src, dst, amount = int(body["src"]), int(body.get("dst", SUSPENSE)), Decimal(str(body["amount"]))
    except (KeyError, ValueError, TypeError, InvalidOperation): raise Problem(400, "INVALID_REQUEST", "src, dst and amount are required")
    if kind == "BANK_TRANSFER": dst = SUSPENSE
    if kind not in ("P2P", "BANK_TRANSFER") or not amount.is_finite() or amount <= 0 or amount != round(amount, 2) or src == dst or (kind == "P2P" and SUSPENSE in (src, dst)):
        raise Problem(400, "INVALID_REQUEST")
    digest = hashlib.sha256(f"{kind}|{src}|{dst}|{amount:.2f}".encode()).hexdigest()
    ref = "TX" + time.strftime("%y%m%d") + uuid.uuid4().hex[:10].upper()
    with Db() as cur:
        # The unique key decides: only one of two simultaneous requests can insert. The other one waits, then reads.
        cur.execute("""INSERT INTO transactions(ref,idempotency_key,request_hash,kind,src,dst,amount,status)
                       SELECT %s,%s,%s,%s,%s,%s,%s,'PENDING' WHERE (SELECT count(*) FROM wallets WHERE wallet_id IN (%s,%s)) = 2
                       ON CONFLICT (idempotency_key) DO NOTHING""", (ref, key, digest, kind, src, dst, amount, src, dst))
        if cur.rowcount == 0:
            cur.execute("SELECT ref, request_hash FROM transactions WHERE idempotency_key=%s", (key,))
            old = cur.fetchone()
            if not old: raise Problem(404, "WALLET_NOT_FOUND")
            if old[1] != digest: raise Problem(422, "KEY_REUSED", "This key was used for a different request")
            count("wallet_replays_total")
            return 200, show(cur, old[0])
        w = lock_wallets(cur, src, dst)
        fail = "WALLET_FROZEN" if "FROZEN" in (w[src][1], w[dst][1]) else "INSUFFICIENT_FUNDS" if w[src][0] < amount and src != 1 else None
        if fail:
            cur.execute("UPDATE transactions SET status='FAILED', failure_code=%s, completed_at=now() WHERE ref=%s", (fail, ref))
        else:
            book(cur, ref, src, dst, amount)          # bank transfer: money waits in suspense
            if kind == "P2P": cur.execute("UPDATE transactions SET status='SUCCESS', completed_at=now() WHERE ref=%s", (ref,))
        result = show(cur, ref)
    # Committed. Never call a partner while a database transaction holds locks.
    if result["status"] == "PENDING":
        answer = call_partner(ref, amount)
        if answer: finish(ref, answer)
        with Db() as cur: result = show(cur, ref)
    count("wallet_transactions_total", kind=kind, status=result["status"], reason=result["failure_code"] or "none")
    return 202 if result["status"] == "PENDING" else 201, result


def call_partner(ref, amount):
    """Return SUCCESS, FAILED, or None. None = unknown: a timeout is not a failure."""
    url = os.getenv("PARTNER_URL")
    if not url: return "SUCCESS"
    try:
        req = urllib.request.Request(url, json.dumps({"ref": ref, "amount": str(amount)}).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=float(os.getenv("PARTNER_TIMEOUT", "2"))) as r:
            s = json.load(r).get("status")
            return s if s in ("SUCCESS", "FAILED") else None
    except Exception as e:
        log("partner_unknown", ref=ref, error=type(e).__name__); count("wallet_partner_unknown_total")
        return None


def finish(ref, status):
    """Final status from the partner. A second callback changes nothing."""
    with Db() as cur:
        cur.execute("SELECT status, src, dst, amount FROM transactions WHERE ref=%s FOR UPDATE", (ref,))
        r = cur.fetchone()
        if not r: raise Problem(404, "NOT_FOUND")
        if r[0] == "PENDING":
            if status == "FAILED":                    # give the money back from suspense
                lock_wallets(cur, r[1], r[2]); book(cur, ref, r[2], r[1], r[3])
            cur.execute("UPDATE transactions SET status=%s, failure_code=%s, completed_at=now() WHERE ref=%s", (status, "PARTNER_REJECTED" if status == "FAILED" else None, ref))
        elif r[0] != status:
            log("callback_conflict", ref=ref, ours=r[0], partner=status)       # for reconciliation, never overwrite
            raise Problem(409, "STATUS_CONFLICT")
        return show(cur, ref)


def reverse(ref):
    with Db() as cur:
        cur.execute("SELECT kind,status,src,dst,amount FROM transactions WHERE ref=%s FOR UPDATE", (ref,))
        t = cur.fetchone()
        if not t: raise Problem(404, "NOT_FOUND")
        if t[0] != "P2P" or t[1] != "SUCCESS": raise Problem(409, "NOT_REVERSIBLE")
        w = lock_wallets(cur, t[2], t[3])
        if w[t[3]][0] < t[4]: raise Problem(409, "RECEIVER_HAS_NO_FUNDS")
        new = "RV" + ref
        cur.execute("INSERT INTO transactions(ref,idempotency_key,request_hash,kind,src,dst,amount,status,reverses,completed_at) VALUES (%s,%s,'-','REVERSAL',%s,%s,%s,'SUCCESS',%s,now())", (new, new, t[3], t[2], t[4], ref))
        book(cur, new, t[3], t[2], t[4])
        cur.execute("UPDATE transactions SET status='REVERSED' WHERE ref=%s", (ref,))
        return show(cur, new)


def metrics():
    with lock: lines = [f"{k} {v}" for k, v in sorted(stats.items())]
    try:
        with Db() as cur:
            cur.execute("SELECT count(*), coalesce(extract(epoch FROM now()-min(created_at)),0) FROM transactions WHERE status='PENDING'")
            n, age = cur.fetchone()
        lines += ["wallet_database_up 1", f"wallet_pending_transactions {n}", f"wallet_oldest_pending_seconds {float(age):.0f}"]
    except Exception: lines.append("wallet_database_up 0")
    return "\n".join([f'wallet_build_info{{version="{VERSION}"}} 1'] + lines) + "\n"


def log(event, **f):
    print(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "event": event, **f}), flush=True)


class Api(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 5                                        # idle connections (monitoring, proxies) must not block a clean stop

    def send(self, status, body, kind="application/json"):
        raw = body.encode() if isinstance(body, str) else json.dumps(body, default=str).encode()
        self.send_response(status)
        if stopping.is_set(): self.send_header("Connection", "close"); self.close_connection = True
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(raw))), ("X-Request-ID", self.rid)): self.send_header(k, v)
        self.end_headers(); self.wfile.write(raw); self.code = status

    def handle_request(self, method):
        t0, path = time.time(), self.path.split("?")[0]
        given = self.headers.get("X-Request-ID", ""); self.rid = given if re.fullmatch(r"[\w.-]{1,64}", given) else uuid.uuid4().hex[:12]
        route, self.code = "other", 500
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if size > 10_000: self.close_connection = True; raise Problem(413, "TOO_LARGE")
            raw = self.rfile.read(size)
            if method == "GET" and path == "/health/live": route = path; return self.send(200, {"status": "alive", "version": VERSION})
            if method == "GET" and path == "/health/ready":
                route = path
                with Db() as cur: cur.execute("SELECT 1 FROM wallets LIMIT 1")
                return self.send(200, {"status": "ready", "version": VERSION})
            if method == "GET" and path == "/metrics": route = path; return self.send(200, metrics(), "text/plain; version=0.0.4")
            m = re.fullmatch(r"/v1/wallets/(\d{1,18})", path)
            if method == "GET" and m:
                route = "/v1/wallets/{id}"
                with Db() as cur:
                    cur.execute("SELECT wallet_id, balance, status FROM wallets WHERE wallet_id=%s", (m[1],)); r = cur.fetchone()
                if not r: raise Problem(404, "NOT_FOUND")
                return self.send(200, dict(zip(("wallet_id", "balance", "status"), r)))
            m = re.fullmatch(r"/v1/transactions(?:/([\w-]{1,60}))?(/reverse)?", path)
            if m:
                route = "/v1/transactions"
                if method == "GET" and m[1] and not m[2]:
                    with Db() as cur: return self.send(200, show(cur, m[1]))
                if method == "POST" and m[2]: return self.send(201, reverse(m[1]))
                if method == "POST" and not m[1]: return self.send(*create(self.body(raw), self.headers.get("Idempotency-Key")))
            if method == "POST" and path == "/v1/partner/callback":
                route = path
                sign = hmac.new(SECRET, raw, hashlib.sha256).hexdigest()
                if not SECRET or not hmac.compare_digest(sign, self.headers.get("X-Signature", "")): raise Problem(401, "BAD_SIGNATURE")
                b = self.body(raw)
                if b.get("status") not in ("SUCCESS", "FAILED"): raise Problem(400, "INVALID_REQUEST")
                return self.send(200, finish(str(b.get("ref")), b["status"]))
            raise Problem(404, "NO_SUCH_ROUTE")
        except Problem as p: self.send(p.status, p.body)
        except psycopg2.Error as e:
            log("database_error", rid=self.rid, error=type(e).__name__, code=e.pgcode); self.send(503, {"error": "DATABASE_UNAVAILABLE", "request_id": self.rid})
        except Exception as e:
            log("bug", rid=self.rid, error=repr(e)); self.send(500, {"error": "INTERNAL", "request_id": self.rid})   # details only in the log
        finally:
            sec = time.time() - t0
            count("http_requests_total", route=route, method=method, code=self.code)
            count("http_request_duration_seconds_sum", round(sec, 6), route=route); count("http_request_duration_seconds_count", route=route)
            for b in BUCKETS: count("http_request_duration_seconds_bucket", int(sec <= b), route=route, le=b)
            count("http_request_duration_seconds_bucket", route=route, le="+Inf")
            if not path.startswith(("/health", "/metrics")): log("request", rid=self.rid, method=method, path=path, status=self.code, ms=round(sec * 1000))

    @staticmethod
    def body(raw):
        try: b = json.loads(raw)
        except ValueError: raise Problem(400, "INVALID_JSON")
        if not isinstance(b, dict): raise Problem(400, "INVALID_JSON")
        return b

    def do_GET(self): self.handle_request("GET")
    def do_POST(self): self.handle_request("POST")
    def log_message(self, *_): pass


def main():
    global pool
    port = int(os.getenv("PORT", "8085"))
    for i in range(10):                                # the database may start a little later
        try: pool = ThreadedConnectionPool(1, 8, os.environ["DATABASE_URL"], connect_timeout=3, application_name="wallet-api"); break
        except psycopg2.OperationalError as e:
            log("waiting_for_database", attempt=i + 1)
            if i == 9: sys.exit(f"No database: {type(e).__name__}")
            time.sleep(2)
    srv = ThreadingHTTPServer((os.getenv("BIND", "127.0.0.1"), port), Api); srv.daemon_threads = False
    signal.signal(signal.SIGTERM, lambda *_: (stopping.set(), threading.Thread(target=srv.shutdown).start()))      # finish running requests, then stop
    log("started", port=port, version=VERSION); srv.serve_forever(); srv.server_close(); log("stopped")


if __name__ == "__main__": main()
