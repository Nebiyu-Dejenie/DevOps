#!/usr/bin/env python3
"""Invented JSON logs of a wallet platform for one day, with one partner outage and one attack. python3 make_logs.py > logs.ndjson"""
import datetime as dt, json, random
random.seed(7); start = dt.datetime(2026, 6, 24, tzinfo=dt.timezone.utc)
def out(t, **f): print(json.dumps({"@timestamp": t.isoformat(timespec="milliseconds"), **f}))
for i in range(20000):
    t = start + dt.timedelta(seconds=random.triangular(0, 86399, 50000)); ref, bank, m = f"TX{i:06}", random.random() < .3, t.hour * 60 + t.minute
    outage = bank and 11 * 60 + 4 <= m < 11 * 60 + 57 and random.random() < .8; ms = random.lognormvariate(4.3, .5) + (3000 if outage else 0); host = f"app{random.randint(1, 3)}"
    status = "timeout" if outage else "declined" if random.random() < .06 else "success"
    out(t, service="wallet-api", host=host, trace_id=f"{random.getrandbits(64):016x}", ref=ref, kind="BANK_TRANSFER" if bank else "P2P", status=status, duration_ms=round(ms), level="ERROR" if outage else "INFO", message={"timeout": "partner did not answer in time", "declined": "payment declined", "success": "payment booked"}[status])
for i in range(900):
    t = start + dt.timedelta(hours=2, seconds=i * .7); out(t, service="sshd", host="jump1", level="WARNING", source_ip=f"203.0.113.{5 + i % 3}", user=random.choice(["root", "admin", "oracle", "postgres"]), status="failed", message="failed login")
