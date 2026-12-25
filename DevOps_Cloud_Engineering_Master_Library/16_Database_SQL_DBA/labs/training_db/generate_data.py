#!/usr/bin/env python3
"""Generate fictional mobile-money data as CSV files (standard library only).

Every person, merchant and number is invented. Phone numbers start with 999,
a country code that is not assigned to any country.

The output is deterministic: the same seed always gives the same data, so your
answers can be compared with ANSWER_KEY.md.

Usage:  python3 generate_data.py [output_dir]
"""
import csv
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(20260630)
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "csv")
OUT.mkdir(parents=True, exist_ok=True)

AS_OF = date(2026, 6, 30)            # "today" in the training world
DAYS = 90
START = datetime.combine(AS_OF - timedelta(days=DAYS - 1), datetime.min.time())
NOW = datetime.combine(AS_OF, datetime.min.time()) + timedelta(hours=18)
N_CUST, N_MERCH, N_AGENT, N_TXN = 2000, 120, 40, 40000
TZ = "+03:00"


def ts(d):
    return "" if d is None else d.strftime("%Y-%m-%d %H:%M:%S") + TZ


def money(cents):
    return f"{cents // 100}.{cents % 100:02d}" if cents >= 0 else f"-{-cents // 100}.{-cents % 100:02d}"


def write(name, header, rows):
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


REGIONS = ["Central", "North", "South", "East", "West"]
FIRST = ["Abel", "Bela", "Chala", "Dina", "Eden", "Fikir", "Genet", "Hana", "Isak", "Jalene", "Kaleb", "Liya", "Mona", "Nardos", "Omer", "Ruth"]
LAST = ["Alpha", "Bravo", "Cedar", "Delta", "Ember", "Falcon", "Garnet", "Harbor", "Indigo", "Juniper"]
CATS = ["Grocery", "Pharmacy", "Fuel", "Restaurant", "Electronics", "Utility"]

# ---------------------------------------------------------------- people
customers, wallets, accounts = [], [], []
wallet_id = 0


def new_wallet(owner_type, cust, merch, agent, opened, status="ACTIVE"):
    global wallet_id
    wallet_id += 1
    wallets.append([wallet_id, owner_type, cust, merch, agent, "ETB", 0, status, opened])
    return wallet_id


SYS = {n: new_wallet("SYSTEM", "", "", "", START - timedelta(days=400)) for n in ("EQUITY", "FEES", "BANK", "LOANS")}
cust_wallet, cust_open = {}, {}
for c in range(1, N_CUST + 1):
    if c <= N_CUST * 0.7:
        reg = START - timedelta(days=random.randint(1, 365), seconds=random.randint(0, 86399))
    else:
        reg = START + timedelta(seconds=random.randint(0, int((NOW - START).total_seconds()) - 7200))
    st = random.choices(["ACTIVE", "SUSPENDED", "CLOSED"], [94, 4, 2])[0]
    customers.append([c, f"999{c:09d}", f"{random.choice(FIRST)} {random.choice(LAST)}",
                      random.choices([1, 2, 3], [30, 50, 20])[0], random.choice(REGIONS), st, ts(reg)])
    cust_wallet[c] = new_wallet("CUSTOMER", c, "", "", reg, {"ACTIVE": "ACTIVE", "SUSPENDED": "FROZEN", "CLOSED": "CLOSED"}[st])
    cust_open[c] = reg
    if random.random() < 0.35:
        accounts.append([len(accounts) + 1, c, random.choice(["Demo Bank A", "Demo Bank B", "Demo Bank C"]), f"TEST-{c:08d}", ts(reg)])

merchants, merch_wallet = [], {}
for m in range(1, N_MERCH + 1):
    cat = random.choice(CATS)
    on = START - timedelta(days=random.randint(5, 300))
    merchants.append([m, f"{cat} Shop {m:03d}", cat, random.choice(REGIONS), "ACTIVE" if random.random() < .95 else "SUSPENDED", ts(on)])
    merch_wallet[m] = new_wallet("MERCHANT", "", m, "", on)
agents, agent_wallet = [], {}
for a in range(1, N_AGENT + 1):
    agents.append([a, f"Agent Point {a:02d}", random.choice(REGIONS), "ACTIVE"])
    agent_wallet[a] = new_wallet("AGENT", "", "", a, START - timedelta(days=200))

# ---------------------------------------------------------- transactions
FEE = {"DEPOSIT": 0, "WITHDRAWAL": 100, "P2P": 50, "MERCHANT_PAYMENT": 0, "BILL_PAYMENT": 30, "BANK_TRANSFER": 80, "LOAN_REPAYMENT": 0, "LOAN_DISBURSEMENT": 0}  # basis points
FAILS = ["INSUFFICIENT_FUNDS", "WRONG_PIN", "LIMIT_EXCEEDED", "PARTNER_TIMEOUT", "SYSTEM_ERROR"]
active = [c[0] for c in customers if c[5] == "ACTIVE"]
raw = []   # dicts, sorted by time later
merch_ids = list(range(1, N_MERCH + 1))
merch_w = [1 / (i ** 0.8) for i in merch_ids]


def when():
    d = random.randrange(DAYS)
    hour = random.choices(range(24), [1, 1, 1, 1, 1, 2, 5, 9, 12, 13, 13, 12, 12, 12, 12, 12, 14, 16, 15, 11, 8, 5, 3, 2])[0]
    return START + timedelta(days=d, hours=hour, seconds=random.randrange(3600))


def make(kind, t, c, amt, **kw):
    r = dict(kind=kind, t=t, c=c, amt=amt, merchant=None, agent=None, loan=None, note=None, status=None, code="", bill="")
    w = cust_wallet[c]
    if kind == "DEPOSIT":
        r["agent"] = random.randint(1, N_AGENT); r["src"], r["dst"] = agent_wallet[r["agent"]], w
    elif kind == "WITHDRAWAL":
        r["agent"] = random.randint(1, N_AGENT); r["src"], r["dst"] = w, agent_wallet[r["agent"]]
    elif kind == "P2P":
        d = random.choice(active)
        while d == c or cust_open[d] > t:
            d = random.choice(active)
        r["src"], r["dst"] = w, cust_wallet[d]
    elif kind in ("MERCHANT_PAYMENT", "BILL_PAYMENT"):
        r["merchant"] = random.choices(merch_ids, merch_w)[0]; r["src"], r["dst"] = w, merch_wallet[r["merchant"]]
        if kind == "BILL_PAYMENT":
            r["bill"] = f"BILL-{random.randrange(10**6):06d}"
    elif kind == "BANK_TRANSFER":
        r["src"], r["dst"] = w, SYS["BANK"]
    elif kind == "LOAN_DISBURSEMENT":
        r["src"], r["dst"] = SYS["LOANS"], w
    elif kind == "LOAN_REPAYMENT":
        r["src"], r["dst"] = w, SYS["LOANS"]
    r.update(kw)
    raw.append(r)
    return r


KINDS = ["DEPOSIT", "WITHDRAWAL", "P2P", "MERCHANT_PAYMENT", "BILL_PAYMENT", "BANK_TRANSFER"]
n = 0
while n < N_TXN:
    t, c = when(), random.choice(active)
    if t > NOW - timedelta(hours=1) or cust_open[c] > t:
        continue
    kind = random.choices(KINDS, [22, 14, 24, 25, 9, 6])[0]
    amt = min(max(int(random.lognormvariate(10.4, 1.0)), 500), 5_000_000) // 100 * 100
    make(kind, t, c, amt)
    n += 1

# Loans: principal split over 4 instalments, 15 days apart
loans, sched = [], []
for lid in range(1, 301):
    c = random.choice(active)
    lo = max(START, cust_open[c]) + timedelta(hours=1)
    if lo > NOW - timedelta(days=2):
        continue
    d = lo + timedelta(seconds=random.randrange(int((NOW - timedelta(days=1) - lo).total_seconds())))
    p = random.choice([1000, 2000, 3000, 5000, 10000]) * 100
    total = p * 108 // 100
    loan_id = len(loans) + 1
    r = make("LOAN_DISBURSEMENT", d, c, p, status="SUCCESS", loan=loan_id)
    done = True
    for i in range(1, 5):
        due, amt = d.date() + timedelta(days=15 * i), total // 4
        paid, link = "", None
        if due < AS_OF and random.random() < 0.82:
            pt = datetime.combine(due, datetime.min.time()) + timedelta(hours=random.randint(-30, 20))
            if d < pt < NOW:
                link = make("LOAN_REPAYMENT", pt, c, amt, status="SUCCESS", loan=loan_id)
        done = done and link is not None
        sched.append([loan_id, i, due, amt, link])
    loans.append([loan_id, c, p, total, d, "CLOSED" if done else "ACTIVE"])

# ------------------------------------------------------ statuses + planted faults
SPIKE_A, SPIKE_B = datetime(2026, 6, 24, 14), datetime(2026, 6, 24, 15)
ordinary = [r for r in raw if r["status"] is None]
for r in ordinary:
    x = random.random()
    if x < 0.045:
        r["status"], r["code"] = "FAILED", random.choices(FAILS, [45, 20, 15, 12, 8])[0]
    else:
        r["status"] = "SUCCESS"
# Fault 1: one-hour partner outage. Extra traffic (customers retry), most of it failing.
for _ in range(180):
    t = SPIKE_A + timedelta(seconds=random.randrange(3600))
    c = random.choice(active)
    if cust_open[c] > t:
        continue
    r = make("BANK_TRANSFER", t, c, random.randint(50, 900) * 100)
    bad = random.random() < 0.9
    r["status"], r["code"] = ("FAILED", "PARTNER_TIMEOUT") if bad else ("SUCCESS", "")
# Fault 2: stuck transactions
for r in random.sample([r for r in ordinary if r["status"] == "SUCCESS" and r["kind"] == "BANK_TRANSFER" and r["t"] > NOW - timedelta(days=5)], 18):
    r["status"] = "PENDING"
for _ in range(6):     # normal in-flight transactions, not a fault
    make("P2P", NOW - timedelta(seconds=random.randint(5, 240)), random.choice(active[:1000]), 20000, status="PENDING")
# Fault 3: double-charged merchant payments (different idempotency keys, seconds apart)
for r in random.sample([r for r in ordinary if r["status"] == "SUCCESS" and r["kind"] == "MERCHANT_PAYMENT"], 12):
    d = dict(r); d["t"] = r["t"] + timedelta(seconds=random.randint(3, 50)); raw.append(d)
# Reversed transactions
rev_src = random.sample([r for r in ordinary if r["status"] == "SUCCESS" and r["kind"] in ("P2P", "MERCHANT_PAYMENT") and r["t"] < NOW - timedelta(days=3)], 60)
for r in rev_src:
    r["status"] = "REVERSED"

raw.sort(key=lambda r: r["t"])
txns, fees, ledger, reversals = [], [], [], []
payments, transfers, deposits, withdrawals = [], [], [], []
tid = 0


def post(txn, wid, side, amt, t):
    ledger.append([len(ledger) + 1, txn, wid, side, amt, t])


def add(kind, ch, src, dst, amt, fee, status, code, t0, t1):
    global tid
    tid += 1
    txns.append([tid, f"MM{t0:%y%m%d}{tid:07d}", f"idem-{random.getrandbits(64):016x}", kind, ch, src, dst, amt, fee, status, code, t0, t1])
    return tid


# Opening balances are added afterwards, once we know what each wallet needs.
for r in raw:
    fee = r["amt"] * FEE[r["kind"]] // 10000
    st, t = r["status"], r["t"]
    lat = random.uniform(1, 6) if r["code"] != "PARTNER_TIMEOUT" else 30
    done = None if st == "PENDING" else t + timedelta(seconds=lat)
    ch = "AGENT_APP" if r["agent"] else random.choices(["ANDROID", "IOS", "USSD"], [60, 12, 28])[0]
    i = add(r["kind"], ch, r["src"], r["dst"], r["amt"], fee, st, r["code"], t, done)
    r["id"] = i
    k = r["kind"]
    if k in ("MERCHANT_PAYMENT", "BILL_PAYMENT"):
        payments.append([len(payments) + 1, i, r["merchant"], r["bill"]])
    elif k in ("P2P", "BANK_TRANSFER"):
        transfers.append([len(transfers) + 1, i, "INTERNAL" if k == "P2P" else "BANK"])
    elif k == "DEPOSIT":
        deposits.append([len(deposits) + 1, i, r["agent"]])
    elif k == "WITHDRAWAL":
        withdrawals.append([len(withdrawals) + 1, i, r["agent"]])
    if st in ("SUCCESS", "REVERSED"):
        post(i, r["src"], "D", r["amt"], done); post(i, r["dst"], "C", r["amt"], done)
        if fee:
            fees.append([len(fees) + 1, i, "SERVICE_FEE", fee])
            post(i, r["src"], "D", fee, done); post(i, SYS["FEES"], "C", fee, done)
for r in rev_src:
    t = r["t"] + timedelta(hours=random.randint(1, 48))
    fee = r["amt"] * FEE[r["kind"]] // 10000
    i = add("REVERSAL", "BACKOFFICE", r["dst"], r["src"], r["amt"], 0, "SUCCESS", "", t, t + timedelta(seconds=2))
    post(i, r["dst"], "D", r["amt"], t); post(i, r["src"], "C", r["amt"], t)
    if fee:
        post(i, SYS["FEES"], "D", fee, t); post(i, r["src"], "C", fee, t)
    reversals.append([len(reversals) + 1, r["id"], i, random.choice(["WRONG_RECIPIENT", "CUSTOMER_DISPUTE", "MERCHANT_REFUND"]), ts(t)])

# Opening balances: enough that no customer/merchant/agent wallet ever goes negative
low, run = defaultdict(int), defaultdict(int)
for e in sorted(ledger, key=lambda e: (e[5], e[0])):
    run[e[2]] += e[4] if e[3] == "C" else -e[4]
    low[e[2]] = min(low[e[2]], run[e[2]])
for w in wallets:
    if w[1] == "SYSTEM":
        continue
    amt = -low[w[0]] + random.randint(0, 500) * 100
    if not amt:
        continue
    t = max(w[8], START - timedelta(days=30)) + timedelta(seconds=1)
    i = add("OPENING_BALANCE", "BACKOFFICE", SYS["EQUITY"], w[0], amt, 0, "SUCCESS", "", t, t)
    post(i, SYS["EQUITY"], "D", amt, t); post(i, w[0], "C", amt, t)
    run[w[0]] += amt; run[SYS["EQUITY"]] -= amt
for w in wallets:
    w[6] = run[w[0]]
# Fault 4: three wallets whose stored balance no longer equals their ledger
faulty = random.sample([w for w in wallets if w[1] == "CUSTOMER" and w[7] == "ACTIVE" and w[6] > 100000], 3)
for w, delta in zip(faulty, (15000, -5000, 250000)):
    w[6] += delta

# Settlements: one row per merchant per completed day
gross = defaultdict(int)
info = {t[0]: t for t in txns}
for p in payments:
    t = info[p[1]]
    if t[9] == "SUCCESS" and t[11].date() < AS_OF:
        gross[(t[11].date(), p[2])] += t[7]
settlements = []
for (d, m), g in sorted(gross.items()):
    f = g * 150 // 10000
    settlements.append([len(settlements) + 1, m, d, g, f, g - f, "PENDING" if d >= AS_OF - timedelta(days=1) else "SETTLED"])
# Fault 5: two settlement rows with the wrong gross
for s in random.sample([s for s in settlements if s[6] == "SETTLED"], 2):
    s[3] -= 10000; s[5] -= 10000

# Partner (bank) file for the last 7 completed days, with planted mismatches
recon = []
bank = [t for t in txns if t[3] == "BANK_TRANSFER" and AS_OF - timedelta(days=7) <= t[11].date() < AS_OF]
ok = [t for t in bank if t[9] == "SUCCESS"]
pick = random.sample(ok, 9)
miss, diff = {t[0] for t in pick[:5]}, {t[0] for t in pick[5:]}
timeouts = {t[0] for t in random.sample([t for t in bank if t[10] == "PARTNER_TIMEOUT"], 7)}
for t in bank:
    if t[0] in miss or (t[9] == "FAILED" and t[0] not in timeouts):
        continue
    if t[9] == "PENDING" and random.random() < 0.4:
        continue
    recon.append([len(recon) + 1, "DEMO_BANK", t[1], money(t[7] + (100 if t[0] in diff else 0)), "SUCCESS", t[11].date()])
for k in range(3):
    recon.append([len(recon) + 1, "DEMO_BANK", f"UNKNOWN{k:06d}", "500.00", "SUCCESS", AS_OF - timedelta(days=2)])

audit = []
for w in faulty:
    audit.append([len(audit) + 1, "ops_user_7", "MANUAL_BALANCE_UPDATE", "wallet", w[0], ts(NOW - timedelta(days=random.randint(1, 9), hours=5))])
for _ in range(500):
    audit.append([len(audit) + 1, f"ops_user_{random.randint(1, 9)}", random.choice(["LOGIN", "VIEW_CUSTOMER", "FREEZE_WALLET", "EXPORT_REPORT"]), "session", random.randint(1, 9999), ts(START + timedelta(seconds=random.randrange(DAYS * 86400 - 30000)))])

# ----------------------------------------------------------------- write
write("customers", "customer_id msisdn full_name kyc_level region status registered_at".split(), customers)
write("customer_accounts", "account_id customer_id bank_name account_ref linked_at".split(), accounts)
write("merchants", "merchant_id name category region status onboarded_at".split(), merchants)
write("agents", "agent_id name region status".split(), agents)
write("wallets", "wallet_id owner_type customer_id merchant_id agent_id currency balance status opened_at".split(), [w[:6] + [money(w[6]), w[7], ts(w[8])] for w in wallets])
write("transactions", "txn_id external_ref idempotency_key txn_type channel src_wallet_id dst_wallet_id amount fee status failure_code created_at completed_at".split(),
      [t[:7] + [money(t[7]), money(t[8]), t[9], t[10], ts(t[11]), ts(t[12])] for t in txns])
write("payments", "payment_id txn_id merchant_id bill_ref".split(), payments)
write("transfers", "transfer_id txn_id transfer_kind".split(), transfers)
write("deposits", "deposit_id txn_id agent_id".split(), deposits)
write("withdrawals", "withdrawal_id txn_id agent_id".split(), withdrawals)
write("loan_accounts", "loan_id customer_id principal total_repayable disbursed_at status".split(), [[l[0], l[1], money(l[2]), money(l[3]), ts(l[4]), l[5]] for l in loans])
write("loan_repayments", "repayment_id loan_id instalment_no due_date amount_due amount_paid txn_id".split(),
      [[i, s[0], s[1], s[2], money(s[3]), money(s[3] if s[4] else 0), s[4]["id"] if s[4] else ""] for i, s in enumerate(sched, 1)])
write("transaction_fees", "fee_id txn_id fee_type amount".split(), [f[:3] + [money(f[3])] for f in fees])
write("reversals", "reversal_id original_txn_id reversal_txn_id reason created_at".split(), reversals)
write("settlements", "settlement_id merchant_id business_date gross_amount commission net_amount status".split(), [s[:3] + [money(x) for x in s[3:6]] + [s[6]] for s in settlements])
write("reconciliation_records", "recon_id partner external_ref partner_amount partner_status business_date".split(), recon)
write("audit_logs", "audit_id actor action object_type object_id created_at".split(), audit)
write("ledger_entries", "entry_id txn_id wallet_id direction amount created_at".split(), [e[:4] + [money(e[4]), ts(e[5])] for e in ledger])
print(f"wrote {len(txns)} transactions and {len(ledger)} ledger entries to {OUT}/")
