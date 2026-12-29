"""Security tools (14)."""
import base64
import getpass
import hashlib
import hmac
import math
import os
import re
import secrets
import shutil
import ssl
import stat
import struct
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

from ..core import ToolError, arg, kv, read_path, read_src, table, tool

PEM = re.compile(r"-----BEGIN ([A-Z0-9 ]+)-----\s.*?-----END \1-----", re.S)


def _decode_cert(pem):
    """Decode one PEM certificate with the standard library (CPython), or openssl as a fallback."""
    fd, path = tempfile.mkstemp(suffix=".pem")
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(pem)
        dec = getattr(ssl._ssl, "_test_decode_cert", None)
        if dec:
            try:
                return dec(path)
            except ssl.SSLError as e:
                raise ToolError(f"could not read the certificate: {e}")
        if not shutil.which("openssl"):
            raise ToolError("this Python cannot decode certificates and openssl is not installed")
        r = subprocess.run(["openssl", "x509", "-in", path, "-noout", "-subject", "-issuer", "-dates", "-serial",
                            "-ext", "subjectAltName"], capture_output=True, text=True)
        if r.returncode:
            raise ToolError(r.stderr.strip())
        return {"raw": r.stdout.strip()}
    finally:
        os.unlink(path)


def _name(seq):
    return ", ".join(f"{k}={v}" for rdn in seq for k, v in rdn)


@tool("cert-decode", "sec", "Read PEM certificates offline: subject, issuer, names, dates, days left",
      arg("file", nargs="?", help="PEM file (a bundle works too) or '-'"),
      example="dtk cert-decode /etc/nginx/certs/fullchain.pem")
def cert_decode(a):
    blocks = [m.group(0) for m in PEM.finditer(read_path(a.file)) if m.group(1) == "CERTIFICATE"]
    if not blocks:
        raise ToolError("no '-----BEGIN CERTIFICATE-----' block found")
    out, worst = [], 10**9
    now = datetime.now(timezone.utc)
    for i, b in enumerate(blocks, 1):
        c = _decode_cert(b)
        if "raw" in c:
            out += [f"# certificate {i}", c["raw"], ""]
            continue
        exp = datetime.strptime(c["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days = (exp - now).days
        worst = min(worst, days)
        sans = [v for k, v in c.get("subjectAltName", ())]
        rows = [("Subject", _name(c["subject"])), ("Issuer", _name(c["issuer"])),
                ("Valid from", c["notBefore"]), ("Expires", f"{c['notAfter']} ({days} days left)"),
                ("Serial", c.get("serialNumber", "-")),
                ("Names", ", ".join(sans[:15]) + (" ..." if len(sans) > 15 else "") or "-"),
                ("Self-signed", "yes" if c["subject"] == c["issuer"] else "no")]
        out += [f"# certificate {i} of {len(blocks)}", kv(rows), ""]
    return ("\n".join(out).rstrip(), 1 if worst < 0 else 0)


@tool("csr-gen", "sec", "Write an OpenSSL config and the commands to make a key and CSR with SAN names",
      arg("cn", help="main domain name"), arg("--san", nargs="*", default=[], help="more names or IPs"),
      arg("--key", choices=["ec", "rsa"], default="ec"), arg("--org", default=""), arg("--country", default=""),
      example="dtk csr-gen api.example.com --san www.example.com 10.0.0.5 > csr.cnf")
def csr_gen(a):
    names = [a.cn] + [s for s in a.san if s != a.cn]
    alt = []
    dn, ip = 1, 1
    for n in names:
        if re.fullmatch(r"[\d.]+|[0-9a-fA-F:]+:[0-9a-fA-F:]*", n):
            alt.append(f"IP.{ip} = {n}")
            ip += 1
        else:
            alt.append(f"DNS.{dn} = {n}")
            dn += 1
    subj = [f"CN = {a.cn}"] + ([f"O = {a.org}"] if a.org else []) + ([f"C = {a.country}"] if a.country else [])
    base = re.sub(r"[^a-zA-Z0-9.-]", "_", a.cn)
    keycmd = (f"openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out {base}.key" if a.key == "ec"
              else f"openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out {base}.key")
    return "\n".join([
        "# save as csr.cnf, then run:", f"#   {keycmd}", f"#   openssl req -new -key {base}.key -out {base}.csr -config csr.cnf",
        f"#   openssl req -in {base}.csr -noout -text    # check it", "",
        "[req]", "prompt = no", "distinguished_name = dn", "req_extensions = ext", "",
        "[dn]", *subj, "", "[ext]", "subjectAltName = @alt", "keyUsage = critical, digitalSignature, keyEncipherment",
        "extendedKeyUsage = serverAuth", "", "[alt]", *alt])


@tool("pem-split", "sec", "List the blocks in a PEM bundle, and optionally save each to its own file",
      arg("file", nargs="?"), arg("-o", "--out", help="folder to write cert-1.pem, key-1.pem ..."),
      example="dtk pem-split fullchain.pem -o parts/")
def pem_split(a):
    blocks = list(PEM.finditer(read_path(a.file)))
    if not blocks:
        raise ToolError("no PEM blocks found")
    rows, counter = [], {}
    for m in blocks:
        kind = m.group(1)
        short = "key" if "KEY" in kind else ("csr" if "REQUEST" in kind else "cert")
        counter[short] = counter.get(short, 0) + 1
        name = f"{short}-{counter[short]}.pem"
        info = ""
        if kind == "CERTIFICATE":
            try:
                c = _decode_cert(m.group(0))
                info = _name(c["subject"]) if "subject" in c else ""
            except ToolError:
                info = "(could not decode)"
        rows.append((name, kind, info[:60]))
        if a.out:
            os.makedirs(a.out, exist_ok=True)
            p = os.path.join(a.out, name)
            with open(p, "w") as fh:
                fh.write(m.group(0) + "\n")
            if short == "key":
                os.chmod(p, 0o600)
    out = table(rows, ["File", "Type", "Subject"])
    if a.out:
        out += f"\n\nWritten to {a.out}"
    return out


def _ssh_key(line):
    parts = line.strip().split()
    for i, p in enumerate(parts):
        if re.match(r"^(ssh-(rsa|dss|ed25519)|ecdsa-sha2-nistp\d+|sk-[a-z0-9@.-]+)$", p) and i + 1 < len(parts):
            try:
                blob = base64.b64decode(parts[i + 1], validate=True)
            except Exception:
                continue
            return p, blob, " ".join(parts[i + 2:]), " ".join(parts[:i])
    return None


def _bits(kind, blob):
    if kind == "ssh-ed25519" or kind.startswith("sk-ssh-ed25519"):
        return 256
    if kind.startswith("ecdsa") or kind.startswith("sk-ecdsa"):
        return int(re.search(r"(\d+)", kind)[1])
    fields, pos = [], 0
    while pos + 4 <= len(blob) and len(fields) < 5:
        n = struct.unpack(">I", blob[pos:pos + 4])[0]
        fields.append(blob[pos + 4:pos + 4 + n])
        pos += 4 + n
    if kind == "ssh-rsa" and len(fields) >= 3:
        return len(fields[2].lstrip(b"\0")) * 8
    if kind == "ssh-dss" and len(fields) >= 2:
        return len(fields[1].lstrip(b"\0")) * 8
    return 0


def _fp(blob):
    sha = base64.b64encode(hashlib.sha256(blob).digest()).decode().rstrip("=")
    md5 = ":".join(f"{b:02x}" for b in hashlib.md5(blob).digest())
    return f"SHA256:{sha}", f"MD5:{md5}"


@tool("ssh-key-info", "sec", "Show type, size and fingerprints of SSH public keys (as ssh-keygen -lf does)",
      arg("src", nargs="?", help="public key file, the key text, or '-'"),
      example="dtk ssh-key-info ~/.ssh/id_ed25519.pub")
def ssh_key_info(a):
    src = os.path.expanduser(a.src) if a.src else a.src
    out = []
    for line in read_src(src).splitlines():
        k = _ssh_key(line)
        if not k:
            continue
        kind, blob, comment, _ = k
        sha, md5 = _fp(blob)
        out.append(kv([("Type", kind), ("Bits", _bits(kind, blob)), ("Fingerprint", sha), ("MD5", md5),
                       ("Comment", comment or "-")]))
    if not out:
        raise ToolError("no SSH public key found (a private key is not read on purpose)")
    return "\n\n".join(out)


@tool("authorized-keys-audit", "sec", "Check an authorized_keys file: weak or old key types, duplicates, missing comments",
      arg("file", nargs="?", default="~/.ssh/authorized_keys"), example="dtk authorized-keys-audit /home/deploy/.ssh/authorized_keys")
def authorized_keys_audit(a):
    text = read_path(os.path.expanduser(a.file))
    rows, warn, seen = [], 0, {}
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        k = _ssh_key(line)
        if not k:
            rows.append((n, "?", "-", "-", "cannot read this line"))
            warn += 1
            continue
        kind, blob, comment, opts = k
        bits = _bits(kind, blob)
        sha, _ = _fp(blob)
        notes = []
        if kind == "ssh-dss":
            notes.append("DSA is broken: remove")
        elif kind == "ssh-rsa" and bits < 3072:
            notes.append(f"RSA {bits} is weak: use ed25519")
        if sha in seen:
            notes.append(f"same key as line {seen[sha]}")
        seen.setdefault(sha, n)
        if not comment:
            notes.append("no comment: who owns it?")
        if opts:
            notes.append(f"options: {opts[:30]}")
        warn += any(x for x in notes if not x.startswith("options"))
        rows.append((n, kind, bits, comment[:30] or "-", "; ".join(notes) or "ok"))
    if not rows:
        return "No keys found."
    return (table(rows, ["Line", "Type", "Bits", "Comment", "Notes"]), 1 if warn else 0)


SSHD_RULES = [
    ("permitrootlogin", lambda v: v not in ("no", "prohibit-password", "without-password"), "set PermitRootLogin no"),
    ("passwordauthentication", lambda v: v != "no", "set PasswordAuthentication no (keys only)"),
    ("permitemptypasswords", lambda v: v == "yes", "PermitEmptyPasswords must be no"),
    ("kbdinteractiveauthentication", lambda v: v == "yes", "KbdInteractiveAuthentication yes allows passwords"),
    ("challengeresponseauthentication", lambda v: v == "yes", "ChallengeResponseAuthentication yes allows passwords"),
    ("x11forwarding", lambda v: v == "yes", "X11Forwarding yes is rarely needed on servers"),
    ("maxauthtries", lambda v: v.isdigit() and int(v) > 4, "MaxAuthTries above 4 helps password guessing"),
    ("pubkeyauthentication", lambda v: v == "no", "PubkeyAuthentication no turns keys off"),
    ("protocol", lambda v: "1" in v.split(","), "Protocol 1 is broken"),
    ("ciphers", lambda v: re.search(r"cbc|3des|arcfour|blowfish", v) is not None, "weak ciphers listed"),
    ("macs", lambda v: re.search(r"md5|sha1-96|umac-64(?!-etm)", v) is not None, "weak MACs listed"),
    ("kexalgorithms", lambda v: re.search(r"group1-sha1|group-exchange-sha1|group14-sha1", v) is not None,
     "SHA-1 key exchange listed"),
]
SSHD_DEFAULTS = {"passwordauthentication": "yes", "permitrootlogin": "prohibit-password"}


@tool("sshd-audit", "sec", "Check an sshd_config for risky settings (root login, passwords, weak crypto)",
      arg("file", nargs="?", default="/etc/ssh/sshd_config"), example="dtk sshd-audit /etc/ssh/sshd_config")
def sshd_audit(a):
    text = read_path(a.file)
    base = os.path.dirname(os.path.abspath(a.file)) if a.file not in (None, "-") else "."
    conf = {}

    def load(t, depth=0):
        for line in t.splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            key, _, val = line.partition(" ")
            key, val = key.lower(), val.strip().lower()
            if key == "match":
                return
            if key == "include" and depth < 3:
                import glob
                for pat in val.split():
                    pat = pat if os.path.isabs(pat) else os.path.join(base, pat)
                    for f in sorted(glob.glob(pat)):
                        load(open(f, errors="replace").read(), depth + 1)
                continue
            conf.setdefault(key, val)  # sshd uses the first value it sees
    load(text)
    warn = []
    for key, bad, msg in SSHD_RULES:
        v = conf.get(key, SSHD_DEFAULTS.get(key))
        if v is not None and bad(v):
            warn.append(f"{msg} (now: {v}{'' if key in conf else ', the default'})")
    if "clientaliveinterval" not in conf:
        warn.append("no ClientAliveInterval: dead sessions stay open (try 300)")
    if not warn:
        return "No risky settings found."
    return ("\n".join("- " + w for w in warn) + "\n\nAfter changes: sshd -t && systemctl reload sshd", 1)


COMMON = {"password", "123456", "12345678", "qwerty", "letmein", "welcome", "admin", "iloveyou", "monkey",
          "dragon", "football", "baseball", "abc123", "111111", "sunshine", "master", "passw0rd", "changeme",
          "secret", "root", "toor", "test", "guest", "p@ssw0rd", "qwerty123", "123456789", "1234567890"}


def _secret_input(src):
    if src is None or src == "-":
        if sys.stdin is not None and sys.stdin.isatty():
            return getpass.getpass("Password (not shown): ")
        return sys.stdin.readline().rstrip("\n")
    return src


@tool("pass-strength", "sec", "Estimate how strong a password is, without printing it (reads stdin)",
      arg("password", nargs="?", help="better: leave empty and type it at the prompt"),
      example="dtk pass-strength      # then type the password")
def pass_strength(a):
    pw = _secret_input(a.password)
    if not pw:
        raise ToolError("empty password")
    pool = 0
    pool += 26 if re.search(r"[a-z]", pw) else 0
    pool += 26 if re.search(r"[A-Z]", pw) else 0
    pool += 10 if re.search(r"\d", pw) else 0
    pool += 33 if re.search(r"[^A-Za-z0-9]", pw) else 0
    bits = len(pw) * math.log2(pool or 1)
    issues = []
    low = pw.lower()
    if low in COMMON or re.sub(r"\d+$", "", low) in COMMON:
        issues.append("it is (or starts with) a very common password")
        bits = min(bits, 10)
    if re.search(r"(.)\1{2,}", pw):
        issues.append("a character repeats 3 or more times")
        bits *= 0.8
    if any(s in low for s in ("abcd", "1234", "qwer", "asdf", "zxcv", "4321")):
        issues.append("has a keyboard or alphabet run")
        bits *= 0.8
    if re.search(r"(19|20)\d\d", pw):
        issues.append("has a year in it")
    if len(pw) < 12:
        issues.append(f"only {len(pw)} characters; use 14 or more")
    verdict = "very weak" if bits < 36 else "weak" if bits < 60 else "fair" if bits < 80 else "strong" if bits < 110 else "very strong"
    return (kv([("Length", len(pw)), ("Estimated entropy", f"{bits:.0f} bits"), ("Verdict", verdict)]
               + [("Issue", i) for i in issues]), 0 if bits >= 60 else 1)


ITOA64 = "./0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def apr1(password, salt):
    pw, salt = password.encode(), salt.encode()[:8]
    magic = b"$apr1$"
    final = hashlib.md5(pw + salt + pw).digest()
    ctx = pw + magic + salt
    for pl in range(len(pw), 0, -16):
        ctx += final[:min(16, pl)]
    i = len(pw)
    while i:
        ctx += b"\0" if i & 1 else pw[:1]
        i >>= 1
    final = hashlib.md5(ctx).digest()
    for i in range(1000):
        c = pw if i & 1 else final
        if i % 3:
            c += salt
        if i % 7:
            c += pw
        c += final if i & 1 else pw
        final = hashlib.md5(c).digest()

    def to64(v, n):
        s = ""
        for _ in range(n):
            s += ITOA64[v & 0x3F]
            v >>= 6
        return s
    f = final
    out = "".join(to64((f[a] << 16) | (f[b] << 8) | f[c], 4)
                  for a, b, c in ((0, 6, 12), (1, 7, 13), (2, 8, 14), (3, 9, 15), (4, 10, 5)))
    out += to64(f[11], 2)
    return f"$apr1${salt.decode()}${out}"


@tool("htpasswd", "sec", "Make an htpasswd line for nginx or Apache basic auth (apr1, reads the password from stdin)",
      arg("user"), arg("--salt", help="8 characters (random if not given)"),
      arg("--sha", action="store_true", help="use the older {SHA} format"),
      example="dtk htpasswd admin >> /etc/nginx/.htpasswd     # then type the password")
def htpasswd(a):
    pw = _secret_input(None)
    if not pw:
        raise ToolError("empty password")
    if ":" in a.user:
        raise ToolError("the user name cannot contain ':'")
    if a.sha:
        return f"{a.user}:{{SHA}}" + base64.b64encode(hashlib.sha1(pw.encode()).digest()).decode()
    salt = a.salt or "".join(secrets.choice(ITOA64) for _ in range(8))
    return f"{a.user}:{apr1(pw, salt)}"


@tool("totp", "sec", "Show the current 6-digit TOTP code for a base32 secret (test your 2FA setup)",
      arg("--digits", type=int, default=6), arg("--period", type=int, default=30),
      arg("--algo", choices=["sha1", "sha256", "sha512"], default="sha1"),
      arg("--at", type=float, help="Unix time to use instead of now (for testing)"),
      example="dtk totp        # then paste the base32 secret")
def totp(a):
    secret = _secret_input(None).replace(" ", "").upper()
    secret += "=" * (-len(secret) % 8)
    try:
        key = base64.b32decode(secret)
    except Exception:
        raise ToolError("the secret is not valid base32")
    now = a.at if a.at is not None else time.time()
    counter = int(now // a.period)
    h = hmac.new(key, struct.pack(">Q", counter), a.algo).digest()
    o = h[-1] & 0x0F
    code = (struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 10 ** a.digits
    left = a.period - int(now % a.period)
    return kv([("Code", str(code).zfill(a.digits)), ("Valid for", f"{left}s")])


@tool("csp-gen", "sec", "Build a Content-Security-Policy header, strict by default",
      arg("--script", nargs="*", default=[], help="extra script sources, e.g. https://cdn.example.com"),
      arg("--style", nargs="*", default=[]), arg("--img", nargs="*", default=[]),
      arg("--connect", nargs="*", default=[]), arg("--font", nargs="*", default=[]),
      arg("--frame-ancestors", nargs="*", default=[], help="who may frame this site (default: nobody)"),
      arg("--report", help="report-uri endpoint"), arg("--report-only", action="store_true"),
      example="dtk csp-gen --script https://cdn.jsdelivr.net --img data: --connect https://api.example.com")
def csp_gen(a):
    d = [("default-src", ["'self'"]), ("script-src", ["'self'"] + a.script), ("style-src", ["'self'"] + a.style),
         ("img-src", ["'self'"] + a.img), ("font-src", ["'self'"] + a.font), ("connect-src", ["'self'"] + a.connect),
         ("object-src", ["'none'"]), ("base-uri", ["'self'"]), ("form-action", ["'self'"]),
         ("frame-ancestors", a.frame_ancestors or ["'none'"])]
    policy = "; ".join(f"{k} {' '.join(v)}" for k, v in d)
    if a.report:
        policy += f"; report-uri {a.report}"
    name = "Content-Security-Policy-Report-Only" if a.report_only else "Content-Security-Policy"
    return "\n".join([f"{name}: {policy}", "", "# nginx", f"add_header {name} \"{policy}\" always;", "",
                      "# Apache", f"Header always set {name} \"{policy}\""])


HEADERS = [("Strict-Transport-Security", "max-age=31536000; includeSubDomains"),
           ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
           ("Referrer-Policy", "strict-origin-when-cross-origin"),
           ("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()"),
           ("Cross-Origin-Opener-Policy", "same-origin")]


@tool("sec-headers-gen", "sec", "Write security response headers for nginx, Apache or Caddy",
      arg("server", choices=["nginx", "apache", "caddy"]), arg("--no-hsts", action="store_true",
                                                             help="leave out HSTS (sites without HTTPS)"),
      example="dtk sec-headers-gen nginx > /etc/nginx/snippets/security-headers.conf")
def sec_headers_gen(a):
    hs = [h for h in HEADERS if not (a.no_hsts and h[0].startswith("Strict"))]
    if a.server == "nginx":
        lines = [f'add_header {k} "{v}" always;' for k, v in hs] + ["server_tokens off;"]
    elif a.server == "apache":
        lines = [f'Header always set {k} "{v}"' for k, v in hs] + ["ServerTokens Prod", "ServerSignature Off"]
    else:
        lines = ["header {"] + [f'    {k} "{v}"' for k, v in hs] + ["    -Server", "}"]
    return "\n".join(lines)


@tool("perm-audit", "sec", "Find setuid/setgid files, world-writable files and folders, and files with no owner",
      arg("path", nargs="?", default="."), arg("-n", "--top", type=int, default=50),
      example="sudo dtk perm-audit /opt")
def perm_audit(a):
    if not os.path.isdir(a.path):
        raise ToolError(f"not a folder: {a.path}")
    try:
        import pwd
        known = {p.pw_uid for p in pwd.getpwall()}
    except ImportError:
        known = None
    rows = []
    for d, dirs, files in os.walk(a.path, onerror=lambda e: None):
        dirs[:] = [x for x in dirs if x not in ("proc", "sys") or d != "/"]
        for name in dirs + files:
            p = os.path.join(d, name)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if stat.S_ISLNK(st.st_mode):
                continue
            mode = st.st_mode
            what = []
            if mode & stat.S_ISUID:
                what.append("setuid")
            if mode & stat.S_ISGID and not stat.S_ISDIR(mode):
                what.append("setgid")
            if mode & stat.S_IWOTH and not (stat.S_ISDIR(mode) and mode & stat.S_ISVTX):
                what.append("world-writable")
            if known is not None and st.st_uid not in known:
                what.append(f"no owner (uid {st.st_uid})")
            if what:
                rows.append((oct(mode & 0o7777)[2:], ", ".join(what), p))
    if not rows:
        return "Nothing risky found."
    bad = any("world-writable" in r[1] for r in rows)
    return (table(rows[:a.top], ["Mode", "Finding", "Path"]) + (f"\n... {len(rows) - a.top} more" if len(rows) > a.top else ""),
            1 if bad else 0)


@tool("firewall-gen", "sec", "Write a default-deny firewall for ufw, iptables or nftables that keeps SSH open",
      arg("kind", choices=["ufw", "iptables", "nftables"]),
      arg("--allow", default="22,80,443", help="TCP ports open to everyone"),
      arg("--allow-from", action="append", default=[], metavar="PORT=CIDR",
          help="TCP port open to one network only, e.g. 5432=10.0.0.0/16"),
      example="dtk firewall-gen ufw --allow 22,443 --allow-from 9100=10.0.0.0/8 > fw.sh")
def firewall_gen(a):
    ports = [p.strip() for p in a.allow.split(",") if p.strip()]
    for p in ports:
        if not re.fullmatch(r"\d{1,5}(:\d{1,5})?", p):
            raise ToolError(f"bad port '{p}'")
    limited = []
    for item in a.allow_from:
        p, _, c = item.partition("=")
        if not p.isdigit() or not c:
            raise ToolError(f"--allow-from {item} should be PORT=CIDR")
        limited.append((p, c))
    head = ["#!/usr/bin/env bash", "# made with dtk firewall-gen. Read it first; keep a console open in case SSH is cut.",
            "set -euo pipefail"]
    if "22" not in ports and not any(p == "22" for p, _ in limited):
        head.append("# WARNING: port 22 is not allowed, so SSH will be blocked")
    if a.kind == "ufw":
        body = ["ufw default deny incoming", "ufw default allow outgoing"]
        body += [f"ufw allow {p}/tcp" for p in ports]
        body += [f"ufw allow from {c} to any port {p} proto tcp" for p, c in limited]
        body += ["ufw --force enable", "ufw status verbose"]
    elif a.kind == "iptables":
        body = ["iptables -P INPUT ACCEPT", "iptables -F INPUT", "iptables -A INPUT -i lo -j ACCEPT",
                "iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
                "iptables -A INPUT -p icmp -j ACCEPT"]
        body += [f"iptables -A INPUT -p tcp --dport {p} -j ACCEPT" for p in ports]
        body += [f"iptables -A INPUT -p tcp -s {c} --dport {p} -j ACCEPT" for p, c in limited]
        body += ["iptables -P INPUT DROP", "# save: iptables-save > /etc/iptables/rules.v4"]
    else:
        rules = [f"    tcp dport {{ {', '.join(ports)} }} accept"] if ports else []
        rules += [f"    ip saddr {c} tcp dport {p} accept" for p, c in limited]
        body = ["cat > /etc/nftables.conf <<'EOF'", "flush ruleset", "table inet filter {", "  chain input {",
                "    type filter hook input priority 0; policy drop;", "    iif lo accept",
                "    ct state established,related accept", "    meta l4proto { icmp, ipv6-icmp } accept", *rules,
                "  }", "  chain forward { type filter hook forward priority 0; policy drop; }",
                "  chain output { type filter hook output priority 0; policy accept; }", "}", "EOF",
                "nft -c -f /etc/nftables.conf && nft -f /etc/nftables.conf"]
    return "\n".join(head + [""] + body)


TOKEN = re.compile(r"[A-Za-z0-9+/=_\-]{20,}")


def entropy(s):
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


@tool("secret-entropy", "sec", "Find random-looking strings (likely keys or tokens) that pattern scanners miss",
      arg("paths", nargs="+"), arg("-t", "--threshold", type=float, default=4.3,
                                   help="entropy in bits per character (default 4.3)"),
      example="dtk secret-entropy config/ .env.example")
def secret_entropy(a):
    hits = []
    for root in a.paths:
        files = [root] if os.path.isfile(root) else [os.path.join(d, f) for d, ds, fs in os.walk(root)
                                                       for f in fs if ".git" not in d.split(os.sep)]
        if not files:
            raise ToolError(f"not found: {root}")
        for p in files:
            try:
                with open(p, "rb") as fh:
                    raw = fh.read(1024 * 1024)
            except OSError:
                continue
            if b"\0" in raw[:4096]:
                continue
            for n, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
                for tok in TOKEN.findall(line):
                    if "/" in tok and tok.count("/") > 2:
                        continue  # paths
                    is_hex = re.fullmatch(r"[0-9a-fA-F]+", tok) is not None
                    e = entropy(tok)
                    if (is_hex and len(tok) >= 32 and e > 3.0) or (not is_hex and e >= a.threshold):
                        hits.append((f"{p}:{n}", f"{e:.2f}", tok[:4] + "..." + tok[-2:]))
    if not hits:
        return "No random-looking strings found."
    return (table(hits, ["Where", "Entropy", "Masked"]) + f"\n\n{len(hits)} found; check each one", 1)
