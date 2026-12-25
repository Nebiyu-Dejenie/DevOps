#!/usr/bin/env python3
"""Days until certificates expire, for servers and for files. Read-only.
  python3 cert_check.py [--warn 30] [--crit 7] [--ca CA.pem] host[:port] ... /path/cert.pem ...      exit 0 OK, 1 warning, 2 critical"""
import argparse, concurrent.futures as cf, datetime as dt, os, socket, ssl, sys, tempfile

def end(pem):
    with tempfile.NamedTemporaryFile("w", suffix=".pem") as f: f.write(pem); f.flush(); d = ssl._ssl._test_decode_cert(f.name)      # standard library only
    return dt.datetime.fromtimestamp(ssl.cert_time_to_seconds(d["notAfter"]), dt.timezone.utc)

def one(t, a):
    note, level = "", 0
    try:
        if os.path.exists(t): pem = open(t).read(); pem = pem[pem.index("-----BEGIN CERTIFICATE"):]; until = end(pem[:pem.index("-----END CERTIFICATE-----") + 26])
        else:
            host, _, port = t.partition(":"); ctx = ssl._create_unverified_context()                # reads the date even if the certificate is not valid
            with socket.create_connection((host, int(port or 443)), timeout=8) as s, ctx.wrap_socket(s, server_hostname=host) as x: until = end(ssl.DER_cert_to_PEM_cert(x.getpeercert(True)))
            try:                                                                                    # second connection: is it really trusted?
                with socket.create_connection((host, int(port or 443)), timeout=8) as s, ssl.create_default_context(cafile=a.ca).wrap_socket(s, server_hostname=host): pass
            except ssl.SSLCertVerificationError as e: note, level = f"  NOT TRUSTED: {e.verify_message}", 2
        days = (until - dt.datetime.now(dt.timezone.utc)).days; level = max(level, 2 if days < a.crit else 1 if days < a.warn else 0)
        return level, f"{('OK', 'WARNING', 'CRITICAL')[level]:9}{days:5} days  {until:%Y-%m-%d}  {t}{note}"
    except (OSError, ValueError) as e: return 2, f"CRITICAL     ? days  {t}: {type(e).__name__} {e}"

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("target", nargs="+"); p.add_argument("--warn", type=int, default=30); p.add_argument("--crit", type=int, default=7); p.add_argument("--ca"); a = p.parse_args()
with cf.ThreadPoolExecutor(20) as ex: res = sorted(ex.map(lambda t: one(t, a), a.target), key=lambda r: -r[0])
print("\n".join(t for _, t in res)); sys.exit(max(l for l, _ in res))
