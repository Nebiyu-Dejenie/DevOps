#!/usr/bin/env python3
"""Two telephone exchanges in one small program. They speak M3UA over SCTP to a signaling transfer point (STP) and make one ISUP call.
  exchange.py call        A calls B: IAM, ACM, ANM, REL, RLC        exchange.py unknown    A sends to a point code that no route knows
  exchange.py peerdown    B is disconnected, then A calls            Needs Linux with the kernel module sctp."""
import socket, struct, sys, time
A_PC, B_PC, X_PC = 0x0801, 0x1002, 0x1803; SCTP = 132; T0 = time.time()                     # ITU point codes 1-0-1, 2-0-2, 3-0-3
pc = lambda n: f"{n >> 11}-{n >> 3 & 255}-{n & 7}"
def tlv(tag, v): return struct.pack("!HH", tag, 4 + len(v)) + v + b"\0" * (-len(v) % 4)      # tag, length, value, filled up to 4 bytes
def msg(cls, typ, body=b""): return struct.pack("!BBBBI", 1, 0, cls, typ, 8 + len(body)) + body
NAMES = {(3, 1): "ASPUP", (3, 4): "ASPUP ACK", (4, 1): "ASPAC", (4, 3): "ASPAC ACK", (9, 1): "REG REQ", (9, 2): "REG RSP", (1, 1): "DATA", (2, 1): "DUNA (destination unavailable)", (2, 2): "DAVA (destination available)", (0, 1): "NTFY", (0, 0): "ERR"}
ISUP = {1: "IAM  initial address: please set up a call", 6: "ACM  address complete: it rings", 9: "ANM  answer: charging starts", 12: "REL  release", 16: "RLC  release complete: circuit is free"}
class Exchange:
    def __init__(s, name, code):
        s.n, s.pc = name, code; s.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM, SCTP); s.s.settimeout(3); s.s.connect(("127.0.0.1", 2905)); s.buf = b""
        s.send(3, 1); s.wait(3, 4)                                                                   # 1 I exist
        s.send(9, 1, tlv(0x0207, tlv(0x020a, struct.pack("!I", code)) + tlv(0x000b, struct.pack("!I", 1)) + tlv(0x020b, struct.pack("!I", code)))); r = s.wait(9, 2)
        s.rc = struct.unpack("!I", r[r.index(b"\0\x06\0\x08") + 4:][:4])[0]                                 # 2 give me the traffic for my point code; the answer has the routing context
        s.send(4, 1, tlv(0x000b, struct.pack("!I", 1)) + tlv(0x0006, struct.pack("!I", s.rc))); s.wait(4, 3); print(f"{s.n}: point code {pc(code)} is active, routing context {s.rc}")
    def send(s, cls, typ, body=b"", stream=0):
        s.s.sendmsg([msg(cls, typ, body)], [(SCTP, 1, struct.pack("=HHHxxIIIIIi", stream, 0, 0, socket.htonl(3), 0, 0, 0, 0, 0))])     # 3 = payload protocol M3UA
    def recv(s):
        while len(s.buf) < 8 or len(s.buf) < struct.unpack("!I", s.buf[4:8])[0]:
            d = s.s.recv(4096)
            if not d: raise ConnectionError("association closed")
            s.buf += d
        n = struct.unpack("!I", s.buf[4:8])[0]; m, s.buf = s.buf[:n], s.buf[n:]; return m[2], m[3], m[8:]
    def wait(s, cls, typ):
        while True:
            c, t, b = s.recv()
            if (c, t) == (cls, typ): return b
            print(f"{s.n}: received {NAMES.get((c, t), (c, t))}")
    def isup(s, dpc, typ, rest): s.send(1, 1, tlv(6, struct.pack("!I", s.rc)) + tlv(0x0210, struct.pack("!IIBBBB", s.pc, dpc, 5, 2, 0, 1) + struct.pack("<H", 1) + bytes([typ]) + rest), 1); print(f"{time.time() - T0:5.2f}  {s.n} -> {pc(dpc)}  {ISUP[typ]}")
    def expect(s, typ):
        b = s.wait(1, 1); d = b[b.index(b"\x02\x10") + 4:]; assert d[14] == typ, d.hex()
def iam(number):
    dig = [int(x) for x in number]; odd = len(dig) % 2; dig += [0] * odd; num = bytes([odd << 7 | 3, 0x10]) + bytes(dig[i] | dig[i + 1] << 4 for i in range(0, len(dig), 2)); return bytes([0, 0x20, 0, 10, 0, 2, 0, len(num)]) + num
what = sys.argv[1] if len(sys.argv) > 1 else ""
if what not in ("call", "unknown", "peerdown"): sys.exit(__doc__)
a = Exchange("A", A_PC); b = Exchange("B", B_PC); time.sleep(.3)
if what == "call":
    a.isup(B_PC, 1, iam("99900002")); b.expect(1); b.isup(A_PC, 6, b"\x16\x14\0"); a.expect(6); time.sleep(.5); b.isup(A_PC, 9, b"\0"); a.expect(9); time.sleep(1); a.isup(B_PC, 12, b"\x02\0\x02\x80\x90"); b.expect(12); b.isup(A_PC, 16, b"\0"); a.expect(16)
else:
    if what == "peerdown": b.s.close(); print("B: association closed"); time.sleep(.5)
    a.isup(X_PC if what == "unknown" else B_PC, 1, iam("99900002"))
    try: a.wait(1, 1)
    except TimeoutError: print("A: no answer in 3 s. In a real exchange a timer ends the attempt and releases the circuit")
