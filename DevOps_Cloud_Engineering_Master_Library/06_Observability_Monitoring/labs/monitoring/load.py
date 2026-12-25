"""Payments for the lab: transfers, 10 % without enough money (declined, not an error), 15 % to the partner bank."""
import json, random, time, urllib.request, uuid
while True:
    b = {"src": 100, "dst": 101, "amount": 1} if random.random() < .5 else {"src": 101, "dst": 100, "amount": 1}
    if random.random() < .1: b = {"src": 101, "dst": 100, "amount": 999999}
    if random.random() < .15: b = {"kind": "BANK_TRANSFER", "src": 100, "amount": 1}
    try: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:9385/v1/transactions", json.dumps(b).encode(), {"Content-Type": "application/json", "Idempotency-Key": uuid.uuid4().hex}), timeout=5).read()
    except Exception: pass
    time.sleep(.03)
