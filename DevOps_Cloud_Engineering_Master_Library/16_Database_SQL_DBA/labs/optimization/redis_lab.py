#!/usr/bin/env python3
"""Document 22, lab O9: three uses of Redis in a payment platform. Speaks the Redis protocol directly, no library needed.
Start a private lab instance first: redis-server --port 6390 --bind 127.0.0.1 --save '' --appendonly no"""
import socket, time


class Redis:
    def __init__(self, port=6390): self.f = socket.create_connection(("127.0.0.1", port), 3).makefile("rwb")
    def __call__(self, *args):
        self.f.write(b"*%d\r\n" % len(args) + b"".join(b"$%d\r\n%s\r\n" % (len(a), a) for a in (str(x).encode() for x in args))); self.f.flush(); return self.read()
    def read(self):
        line = self.f.readline().strip(); kind, rest = line[:1], line[1:]
        if kind == b"-": raise RuntimeError(rest.decode())
        if kind == b":": return int(rest)
        if kind == b"$": return None if rest == b"-1" else self.f.read(int(rest) + 2)[:-2].decode()
        if kind == b"*": return [self.read() for _ in range(int(rest))]
        return rest.decode()


r = Redis()
print("1. cache-aside for a price table")
def price():
    if (v := r("GET", "price:P2P")) is not None: return v, "from cache"
    r("SET", "price:P2P", "0.5%", "EX", 2); return "0.5%", "from database, stored for 2 s"
print("  ", price()); print("  ", price()); time.sleep(2.1); print("  ", price(), "(expired)")
print("2. rate limit: at most 5 login attempts per minute")
def allowed(phone):
    n = r("INCR", k := f"login:{phone}")
    if n == 1: r("EXPIRE", k, 60)
    return n <= 5
print("  ", [allowed("0911") for _ in range(7)])
print("3. one-time code: valid once, for a short time")
r("SET", "otp:0911", "481516", "EX", 60); print("   first use:", r("GETDEL", "otp:0911"), "| second use:", r("GETDEL", "otp:0911"))
print("4. memory limit: what happens when Redis is full?")
r("CONFIG", "SET", "maxmemory", "3mb"); r("CONFIG", "SET", "maxmemory-policy", "noeviction")
try:
    for i in range(100000): r("SET", f"fill:{i}", "x" * 500)
except RuntimeError as e: print(f"   noeviction, after {i} keys: {e}"[:110])
r("CONFIG", "SET", "maxmemory-policy", "allkeys-lru")
for i in range(5000): r("SET", f"more:{i}", "x" * 500)
print("   allkeys-lru: writes work, evicted keys:", [l for l in r("INFO", "stats").splitlines() if l.startswith("evicted_keys")][0])
r("FLUSHALL")   # lab instance only. On a real Redis this deletes every key of every application
