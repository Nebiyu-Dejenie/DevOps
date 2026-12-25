"""Tests for the demo wallet API. They need an empty database whose name contains 'training':
   DATABASE_URL=postgresql:///wallet_training python3 -m unittest -v test_wallet_api
"""
import hashlib, hmac, json, os, subprocess, sys, threading, time, unittest, urllib.error, urllib.request, uuid
from pathlib import Path

import psycopg2

HERE = Path(__file__).parent; DSN = os.environ["DATABASE_URL"]; BASE = "http://127.0.0.1:18085"


def call(method, path, body=None, key=None, headers=None):
    h = {"Content-Type": "application/json", **(headers or {})}
    if key: h["Idempotency-Key"] = key
    raw = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, raw, h, method=method), timeout=15) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())


def sql(q, *a):
    c = psycopg2.connect(DSN)
    try:
        with c, c.cursor() as cur: cur.execute(q, a or None); return cur.fetchall() if cur.description else None
    finally: c.close()


class WalletTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert "training" in sql("SELECT current_database()")[0][0], "use a training database"
        sql("DROP TABLE IF EXISTS ledger, transactions, wallets"); sql((HERE / "schema.sql").read_text())
        sql((HERE / "seed.sql").read_text()); sql((HERE / "seed.sql").read_text())          # twice: must be safe
        cls.partner = None; cls.p = []
        env = {**os.environ, "PORT": "18085", "CALLBACK_SECRET": "test-only", "PARTNER_URL": "http://127.0.0.1:18086", "PARTNER_TIMEOUT": "1"}
        cls.p.append(subprocess.Popen([sys.executable, HERE / "wallet_api.py"], env=env, stdout=subprocess.DEVNULL))
        for _ in range(50):
            try: call("GET", "/health/ready"); break
            except OSError: time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        for p in cls.p + ([cls.partner] if cls.partner else []): p.terminate(); p.wait(10)

    def set_partner(self, mode):
        if WalletTest.partner: WalletTest.partner.terminate(); WalletTest.partner.wait()
        WalletTest.partner = subprocess.Popen([sys.executable, HERE / "partner_simulator.py"], env={**os.environ, "MODE": mode, "PORT": "18086"}); time.sleep(0.4)

    def tearDown(self):                                  # after EVERY test the books must balance
        self.assertEqual(sql("SELECT ref FROM ledger GROUP BY ref HAVING sum(CASE direction WHEN 'D' THEN amount ELSE -amount END) <> 0"), [])
        self.assertEqual(sql("""SELECT w.wallet_id FROM wallets w LEFT JOIN ledger l USING (wallet_id) GROUP BY w.wallet_id, w.balance
                                HAVING w.balance <> coalesce(sum(CASE l.direction WHEN 'C' THEN l.amount ELSE -l.amount END),0)"""), [])

    def bal(self, w): return float(call("GET", f"/v1/wallets/{w}")[1]["balance"])

    def test_transfer_and_retry_with_same_key(self):
        k, b, before = uuid.uuid4().hex, {"src": 100, "dst": 200, "amount": "25.50"}, self.bal(100)
        s1, r1 = call("POST", "/v1/transactions", b, k); s2, r2 = call("POST", "/v1/transactions", b, k)
        self.assertEqual((s1, s2, r1["status"]), (201, 200, "SUCCESS")); self.assertEqual(r1["ref"], r2["ref"]); self.assertEqual(self.bal(100), before - 25.5)

    def test_ten_simultaneous_retries_pay_once(self):
        k, before, out = uuid.uuid4().hex, self.bal(100), []
        ts = [threading.Thread(target=lambda: out.append(call("POST", "/v1/transactions", {"src": 100, "dst": 101, "amount": 10}, k))) for _ in range(10)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sorted(s for s, _ in out), [200] * 9 + [201]); self.assertEqual(self.bal(100), before - 10)

    def test_crossing_transfers_do_not_deadlock(self):
        out = []
        ts = [threading.Thread(target=lambda i=i: out.append(call("POST", "/v1/transactions", {"src": 100 + i % 2, "dst": 101 - i % 2, "amount": 1}, uuid.uuid4().hex))) for i in range(30)]
        [t.start() for t in ts]; [t.join() for t in ts]; self.assertEqual({s for s, _ in out}, {201})

    def test_same_key_other_amount_is_refused(self):
        k = uuid.uuid4().hex; call("POST", "/v1/transactions", {"src": 100, "dst": 101, "amount": 1}, k)
        self.assertEqual(call("POST", "/v1/transactions", {"src": 100, "dst": 101, "amount": 2}, k)[0], 422)

    def test_bad_requests(self):
        for b in ({"src": 100, "dst": 101, "amount": -5}, {"src": 100, "dst": 101, "amount": "0.001"}, {"src": 100, "dst": 100, "amount": 1}, {"src": 100, "dst": 101, "amount": "NaN"}, {}, {"src": 100, "dst": 9, "amount": 1}):
            self.assertEqual(call("POST", "/v1/transactions", b, uuid.uuid4().hex)[0], 400, b)
        self.assertEqual(call("POST", "/v1/transactions", {"src": 100, "dst": 101, "amount": 1})[0], 400)
        self.assertEqual(call("POST", "/v1/transactions", b"{", "k1")[0], 400); self.assertEqual(call("POST", "/v1/transactions", {"src": 100, "dst": 999, "amount": 1}, "k2")[0], 404)

    def test_no_money_no_transfer(self):
        s, r = call("POST", "/v1/transactions", {"src": 101, "dst": 100, "amount": 999999}, uuid.uuid4().hex)
        self.assertEqual((s, r["status"], r["failure_code"]), (201, "FAILED", "INSUFFICIENT_FUNDS")); self.assertEqual(sql("SELECT count(*) FROM ledger WHERE ref=%s", r["ref"])[0][0], 0)

    def bank(self): return call("POST", "/v1/transactions", {"kind": "BANK_TRANSFER", "src": 100, "amount": 20}, uuid.uuid4().hex)

    def callback(self, ref, status, secret=b"test-only"):
        raw = json.dumps({"ref": ref, "status": status}).encode()
        return call("POST", "/v1/partner/callback", raw, headers={"X-Signature": hmac.new(secret, raw, hashlib.sha256).hexdigest()})

    def test_partner_ok_and_reject(self):
        self.set_partner("ok"); self.assertEqual(self.bank()[1]["status"], "SUCCESS")
        self.set_partner("reject"); before = self.bal(100); self.assertEqual(self.bank()[1]["status"], "FAILED"); self.assertEqual(self.bal(100), before)

    def test_timeout_is_pending_then_callback_decides_once(self):
        self.set_partner("timeout"); before = self.bal(100); s, r = self.bank()
        self.assertEqual((s, r["status"]), (202, "PENDING")); self.assertEqual(self.bal(100), before - 20)
        self.assertEqual(self.callback(r["ref"], "FAILED", b"wrong")[0], 401)
        self.assertEqual(self.callback(r["ref"], "FAILED")[1]["status"], "FAILED"); self.callback(r["ref"], "FAILED")
        self.assertEqual(self.bal(100), before); self.assertEqual(self.callback(r["ref"], "SUCCESS")[0], 409)

    def test_reverse_only_once(self):
        b1, b2 = self.bal(100), self.bal(101); r = call("POST", "/v1/transactions", {"src": 100, "dst": 101, "amount": 5}, uuid.uuid4().hex)[1]
        self.assertEqual(call("POST", f"/v1/transactions/{r['ref']}/reverse")[0], 201); self.assertEqual(call("POST", f"/v1/transactions/{r['ref']}/reverse")[0], 409)
        self.assertEqual((self.bal(100), self.bal(101)), (b1, b2))

    def test_metrics(self):
        with urllib.request.urlopen(BASE + "/metrics") as r: self.assertIn("wallet_database_up 1", r.read().decode())


if __name__ == "__main__": unittest.main()
