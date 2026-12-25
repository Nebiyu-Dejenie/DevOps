#!/usr/bin/env python3
"""A very small SIP phone for the lab: register, call, answer, send RTP. Read it: SIP is only text.
  sip_phone.py NUMBER ADDRESS register [--password X]
  sip_phone.py NUMBER ADDRESS answer [--busy] [--codec 8] [--media ADDRESS]      waits for one call
  sip_phone.py NUMBER ADDRESS call OTHER [--codec 8] [--cancel]"""
import argparse, hashlib, random, re, socket, struct, sys, threading, time
PROXY = ("127.0.0.10", 5060); rnd = lambda n=8: "%0*x" % (n, random.getrandbits(4 * n))
p = argparse.ArgumentParser(); p.add_argument("num"); p.add_argument("ip"); p.add_argument("do"); p.add_argument("other", nargs="?"); p.add_argument("--password"); p.add_argument("--busy", action="store_true"); p.add_argument("--cancel", action="store_true"); p.add_argument("--codec", default="8"); p.add_argument("--media"); p.add_argument("--seconds", type=float, default=2); A = p.parse_args()
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((A.ip, 5060)); s.settimeout(20); RTP = 40000
def send(first, H, body=""): s.sendto((first + "\r\n" + "".join(f"{k}: {v}\r\n" for k, v in H) + f"Content-Length: {len(body)}\r\n\r\n" + body).encode(), PROXY)
def recv():
    t = s.recv(65535).decode(); head, _, body = t.partition("\r\n\r\n"); L = head.split("\r\n"); H = [tuple(x.split(": ", 1)) for x in L[1:]]; return L[0], H, body
def get(H, n): return next((v for k, v in H if k.lower() == n.lower()), "")
def sdp(): NAMES = {"8": "PCMA/8000", "0": "PCMU/8000", "18": "G729/8000"}; return f"v=0\r\no=- 1 1 IN IP4 {A.ip}\r\ns=lab\r\nc=IN IP4 {A.media or A.ip}\r\nt=0 0\r\nm=audio {RTP} RTP/AVP {A.codec}\r\na=rtpmap:{A.codec} {NAMES[A.codec]}\r\na=ptime:20\r\na=sendrecv\r\n"
def talk(body, sec):
    ip = re.search(r"c=IN IP4 (\S+)", body)[1]; port = int(re.search(r"m=audio (\d+)", body)[1]); r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); r.bind((A.ip, RTP)); r.settimeout(.3); ssrc = random.getrandbits(32); got = [0]
    def listen():
        end = time.time() + sec + .5
        while time.time() < end:
            try: r.recv(2000); got[0] += 1
            except OSError: pass
    t = threading.Thread(target=listen); t.start(); n = int(sec * 50)
    for i in range(n): r.sendto(struct.pack("!BBHII", 0x80, int(A.codec), i, i * 160, ssrc) + b"\xd5" * 160, (ip, port)); time.sleep(.02)   # 20 ms of voice = 160 bytes G.711
    t.join(); print(f"{A.num}: sent {n} voice packets to {ip}, heard {got[0]}" + ("   <-- ONE-WAY OR NO VOICE" if not got[0] else "")); r.close()
def via(b): return ("Via", f"SIP/2.0/UDP {A.ip}:5060;branch=z9hG4bK{b}")
ME = f"<sip:{A.num}@ims.lab>"; CONTACT = ("Contact", f"<sip:{A.num}@{A.ip}:5060>")
def register():
    cid, tag, auth = rnd(), rnd(), []
    for cseq in (1, 2):
        send("REGISTER sip:ims.lab SIP/2.0", [via(rnd()), ("Max-Forwards", 70), ("From", f"{ME};tag={tag}"), ("To", ME), ("Call-ID", cid), ("CSeq", f"{cseq} REGISTER"), CONTACT, ("Expires", 600)] + auth)
        first, H, _ = recv(); print(f"{A.num}: REGISTER -> {first[8:]}")
        if " 401 " not in first or cseq == 2: return " 200 " in first
        c = get(H, "WWW-Authenticate"); nonce = re.search('nonce="([^"]+)"', c)[1]; realm = re.search('realm="([^"]+)"', c)[1]; qop = "qop=" in c; md = lambda x: hashlib.md5(x.encode()).hexdigest()
        a1, a2 = md(f"{A.num}:{realm}:{A.password or 'secret-' + A.num}"), md("REGISTER:sip:ims.lab"); cn = rnd(); resp = md(f"{a1}:{nonce}:00000001:{cn}:auth:{a2}") if qop else md(f"{a1}:{nonce}:{a2}")   # the password itself is never sent
        auth = [("Authorization", f'Digest username="{A.num}", realm="{realm}", nonce="{nonce}", uri="sip:ims.lab", response="{resp}"' + (f', qop=auth, nc=00000001, cnonce="{cn}"' if qop else ""))]
def answer():
    print(f"{A.num}: waiting", flush=True); tag = rnd()
    while True:
        first, H, body = recv(); m = first.split()[0]; base = [(k, v) for k, v in H if k in ("Via", "Record-Route", "From", "Call-ID", "CSeq")]; to = ("To", get(H, "To") + ("" if "tag=" in get(H, "To") else f";tag={tag}")); R = lambda code, extra=(), b="": send(f"SIP/2.0 {code}", base + [to, CONTACT, *extra], b)
        if m == "INVITE":
            R("100 Trying")
            if A.busy: R("486 Busy Here"); continue
            if f"RTP/AVP {A.codec}" not in body: R("488 Not Acceptable Here"); continue
            offer = body; R("180 Ringing"); time.sleep(.6)
            s.settimeout(.05)
            try: f2 = recv()
            except OSError: f2 = None
            s.settimeout(20)
            if f2 and f2[0].startswith("CANCEL"): h2 = f2[1]; send("SIP/2.0 200 OK", [(k, v) for k, v in h2 if k in ("Via", "From", "To", "Call-ID", "CSeq")]); R("487 Request Terminated"); continue
            R("200 OK", [("Content-Type", "application/sdp")], sdp())
        elif m == "ACK":
            if A.busy or "offer" not in locals(): return
            talk(offer, A.seconds)
        elif m == "BYE": R("200 OK"); return
        elif m == "CANCEL": pass
def call():
    cid, tag, b = rnd(), rnd(), rnd(); to = f"<sip:{A.other}@ims.lab>"; common = [("Max-Forwards", 70), ("From", f"{ME};tag={tag}"), ("Call-ID", cid)]; uri = f"sip:{A.other}@ims.lab"
    send(f"INVITE {uri} SIP/2.0", [via(b), *common, ("To", to), ("CSeq", "1 INVITE"), CONTACT, ("Content-Type", "application/sdp")], sdp()); t0 = time.time(); cancelled = False
    while True:
        first, H, body = recv(); code = int(first.split()[1])
        if "CANCEL" in get(H, "CSeq"): continue
        print(f"{A.num}: INVITE -> {first[8:]}   ({time.time() - t0:.1f} s)")
        if code == 180 and A.cancel and not cancelled: cancelled = True; send(f"CANCEL {uri} SIP/2.0", [via(b), *common, ("To", to), ("CSeq", "1 CANCEL")])
        if code >= 200: break
    if code >= 300: send(f"ACK {uri} SIP/2.0", [via(b), *common, ("To", get(H, "To")), ("CSeq", "1 ACK")]); return False
    contact = re.search("<(.+?)>", get(H, "Contact"))[1]; route = [("Route", v) for k, v in reversed(H) if k == "Record-Route"]
    send(f"ACK {contact} SIP/2.0", [via(rnd()), *common, *route, ("To", get(H, "To")), ("CSeq", "1 ACK")]); talk(body, A.seconds)
    send(f"BYE {contact} SIP/2.0", [via(rnd()), *common, *route, ("To", get(H, "To")), ("CSeq", "2 BYE")]); print(f"{A.num}: BYE -> {recv()[0][8:]}"); return True
try: sys.exit(0 if {"register": register, "answer": answer, "call": call}[A.do]() in (True, None) else 1)
except TimeoutError: print(f"{A.num}: no answer at all"); sys.exit(1)
