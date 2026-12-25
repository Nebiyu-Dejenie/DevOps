#!/usr/bin/env python3
"""Subnetting trainer (standard library only).

  subnet_trainer.py show 10.20.35.77/20    explain one address step by step
  subnet_trainer.py plan 10.50.0.0/22 app=100 db=25 mgmt=12 p2p=2
  subnet_trainer.py quiz [--level 1|2|3] [--count 10]
"""
import argparse
import ipaddress as ip
import math
import random


def facts(cidr):
    i = ip.ip_interface(cidr)
    n = i.network
    if n.version != 4:
        raise SystemExit("IPv4 only")
    if n.prefixlen >= 31:                         # /31 = point-to-point (RFC 3021), /32 = one host
        first, last, usable = n[0], n[-1], n.num_addresses
    else:
        first, last, usable = n[1], n[-2], n.num_addresses - 2
    return {"network": str(n.network_address), "broadcast": str(n.broadcast_address) if n.prefixlen < 31 else "none", "mask": str(n.netmask),
            "first": str(first), "last": str(last), "usable": str(usable)}


def show(cidr):
    i, f = ip.ip_interface(cidr), facts(cidr)
    p = i.network.prefixlen
    octet = max(0, (p - 1) // 8)
    mask_octet = int(f["mask"].split(".")[octet])
    block = 256 - mask_octet
    value = int(str(i.ip).split(".")[octet])
    start = value // block * block
    print(f"Address {i.ip}  prefix /{p}  mask {f['mask']}")
    print(f"1. The interesting octet is number {octet + 1} (mask value {mask_octet}).")
    print(f"2. Block size = 256 - {mask_octet} = {block}.")
    print(f"3. {value} falls in the block {start} to {start + block - 1}.")
    print(f"4. Network {f['network']}   broadcast {f['broadcast']}")
    print(f"5. Hosts {f['first']} to {f['last']}   usable {f['usable']}")
    print(f"   Private range: {'yes' if i.ip.is_private else 'no'}")


def plan(cidr, needs):
    """VLSM: give the largest network its space first, so blocks stay aligned."""
    free = [ip.ip_network(cidr)]
    items = sorted(((n, int(h)) for n, h in (x.split("=") for x in needs)), key=lambda x: -x[1])
    print(f"{'name':10} {'needs':>5}  {'subnet':18} {'hosts':31} usable")
    for name, hosts in items:
        prefix = 32 - math.ceil(math.log2(hosts + 2))
        free.sort(key=lambda n: (-n.prefixlen, int(n.network_address)))
        block = next((n for n in free if n.prefixlen <= prefix), None)
        if block is None:
            raise SystemExit(f"No room left for {name} ({hosts} hosts)")
        sub = next(block.subnets(new_prefix=prefix))
        free.remove(block)
        if sub != block:
            free.extend(block.address_exclude(sub))
        f = facts(str(sub))
        print(f"{name:10} {hosts:5}  {str(sub):18} {f['first'] + ' - ' + f['last']:31} {f['usable']}")
    print("free:", ", ".join(map(str, sorted(free))) or "nothing")


def quiz(level, count):
    lo, hi = {1: (24, 24), 2: (25, 30), 3: (12, 30)}[level]
    ok = 0
    for q in range(1, count + 1):
        base = random.choice([(10 << 24, 24), (172 << 24 | 16 << 16, 20), (192 << 24 | 168 << 16, 16)])
        addr = ip.ip_address(base[0] | random.getrandbits(base[1]))
        cidr = f"{addr}/{random.randint(lo, hi)}"
        key = random.choice(["network", "broadcast", "mask", "first", "last", "usable"])
        try:
            a = input(f"{q}. {cidr}  {key}? ").strip()
        except EOFError:
            print()
            return
        if a == facts(cidr)[key]:
            ok += 1
            print("   correct")
        else:
            print(f"   wrong. The answer is {facts(cidr)[key]}. Steps:")
            show(cidr)
    print(f"Score {ok}/{count}. Move up a level after 9/10 twice in a row, without a calculator.")


a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
s = a.add_subparsers(dest="cmd", required=True)
s.add_parser("show").add_argument("cidr")
x = s.add_parser("plan"); x.add_argument("cidr"); x.add_argument("needs", nargs="+")
x = s.add_parser("quiz"); x.add_argument("--level", type=int, choices=[1, 2, 3], default=1); x.add_argument("--count", type=int, default=10)
o = a.parse_args()
if o.cmd == "show":
    show(o.cidr)
elif o.cmd == "plan":
    plan(o.cidr, o.needs)
else:
    quiz(o.level, o.count)
