"""Linux and server tools (13 here, plus linux-cheats in cheats.py)."""
import collections
import os
import platform
import re
import secrets
import shutil
import string
import time

from ..core import ToolError, arg, human_bytes, kv, read_file, read_path, table, tool
from .data import parse_env

PERM = "rwxrwxrwx"


@tool("chmod", "linux", "Convert file permissions between 755 and rwxr-xr-x and explain them",
      arg("mode", help="octal like 644 / 2755, or symbolic like rwxr-x---"),
      example="dtk chmod 640")
def chmod(a):
    m = a.mode.strip()
    special = 0
    if re.fullmatch(r"[0-7]{3,4}", m):
        if len(m) == 4:
            special = int(m[0])
            m = m[1:]
        bits = "".join(f"{int(d):03b}" for d in m)
    elif re.fullmatch(r"[-rwxsStT]{9}", m):
        bits = ""
        for i, ch in enumerate(m):
            expect = PERM[i]
            if ch in "sStT" and i % 3 == 2:
                special |= {2: 4, 5: 2, 8: 1}[i]
                bits += "1" if ch in "st" else "0"
            elif ch == "-":
                bits += "0"
            elif ch == expect:
                bits += "1"
            else:
                raise ToolError(f"'{ch}' cannot be at position {i + 1}")
    else:
        raise ToolError("use an octal mode like 755 or a symbolic one like rwxr-xr-x")
    sym = "".join(PERM[i] if b == "1" else "-" for i, b in enumerate(bits))
    sym = list(sym)
    for pos, flag, on, off in ((2, 4, "s", "S"), (5, 2, "s", "S"), (8, 1, "t", "T")):
        if special & flag:
            sym[pos] = on if bits[pos] == "1" else off
    sym = "".join(sym)
    octal = (str(special) if special else "") + "".join(str(int(bits[i:i + 3], 2)) for i in (0, 3, 6))
    who = []
    for name, chunk in zip(("Owner", "Group", "Others"), (bits[0:3], bits[3:6], bits[6:9])):
        can = [w for w, b in zip(("read", "write", "execute"), chunk) if b == "1"]
        who.append((name, ", ".join(can) or "nothing"))
    notes = []
    if special & 4:
        notes.append("setuid: runs as the file's owner")
    if special & 2:
        notes.append("setgid: runs as the group / new files inherit the folder's group")
    if special & 1:
        notes.append("sticky: only owners can delete their files (like /tmp)")
    if bits[7] == "1":
        notes.append("WARNING: anyone can write to this")
    return kv([("Octal", octal), ("Symbolic", sym), *who, ("Command", f"chmod {octal} FILE"),
               *[("Note", n) for n in notes]])


def _walk_sizes(root):
    for d, dirs, files in os.walk(root, onerror=lambda e: None):
        dirs[:] = [x for x in dirs if not os.path.islink(os.path.join(d, x))]
        for f in files:
            p = os.path.join(d, f)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            yield p, st.st_size, st.st_mtime


@tool("du-top", "linux", "Show which folders under a path use the most space",
      arg("path", nargs="?", default="."), arg("-n", "--top", type=int, default=15),
      arg("-d", "--depth", type=int, default=1, help="folder depth to group by"),
      example="dtk du-top /var -n 10")
def du_top(a):
    if not os.path.isdir(a.path):
        raise ToolError(f"not a folder: {a.path}")
    root = os.path.abspath(a.path)
    sizes = collections.Counter()
    total = 0
    for p, size, _ in _walk_sizes(root):
        rel = os.path.relpath(p, root).split(os.sep)
        key = os.sep.join(rel[:a.depth]) if len(rel) > a.depth else "(files here)"
        sizes[key] += size
        total += size
    rows = [(human_bytes(s), f"{s / total * 100:.1f}%" if total else "-", k) for k, s in sizes.most_common(a.top)]
    return table(rows, ["Size", "Share", "Path"]) + f"\n\nTotal: {human_bytes(total)} in {root}"


@tool("big-files", "linux", "Find the largest files under a path, optionally older than N days",
      arg("path", nargs="?", default="."), arg("-n", "--top", type=int, default=20),
      arg("--older", type=int, help="only files not changed for this many days"),
      example="dtk big-files /var/log --older 30")
def big_files(a):
    if not os.path.isdir(a.path):
        raise ToolError(f"not a folder: {a.path}")
    cutoff = time.time() - a.older * 86400 if a.older else None
    files = [(s, m, p) for p, s, m in _walk_sizes(a.path) if cutoff is None or m < cutoff]
    files.sort(reverse=True)
    rows = [(human_bytes(s), time.strftime("%Y-%m-%d", time.localtime(m)), p) for s, m, p in files[:a.top]]
    if not rows:
        return "No files found."
    return table(rows, ["Size", "Changed", "File"])


def _meminfo():
    info = {}
    try:
        for line in read_file("/proc/meminfo").splitlines():
            k, v = line.split(":", 1)
            info[k] = int(v.split()[0]) * 1024
    except (ToolError, ValueError):
        pass
    return info


@tool("sysinfo", "linux", "One-screen summary of this machine: OS, CPU, load, memory, disk, uptime",
      example="dtk sysinfo")
def sysinfo(a):
    rows = [("Host", platform.node()), ("OS", f"{platform.system()} {platform.release()}"),
            ("Machine", platform.machine()), ("CPUs", os.cpu_count())]
    try:
        osr = dict(line.split("=", 1) for line in read_file("/etc/os-release").splitlines() if "=" in line)
        rows.insert(1, ("Distribution", osr.get("PRETTY_NAME", "").strip('"')))
    except ToolError:
        pass
    if hasattr(os, "getloadavg"):
        l1, l5, l15 = os.getloadavg()
        rows.append(("Load 1/5/15 min", f"{l1:.2f} / {l5:.2f} / {l15:.2f} (per CPU {l1 / (os.cpu_count() or 1):.2f})"))
    mem = _meminfo()
    if mem:
        tot, avail = mem.get("MemTotal", 0), mem.get("MemAvailable", 0)
        rows.append(("Memory", f"{human_bytes(tot - avail)} used of {human_bytes(tot)} ({(tot - avail) / tot * 100:.0f}%)"))
        if mem.get("SwapTotal"):
            st, sf = mem["SwapTotal"], mem.get("SwapFree", 0)
            rows.append(("Swap", f"{human_bytes(st - sf)} used of {human_bytes(st)}"))
    du = shutil.disk_usage("/")
    rows.append(("Disk /", f"{human_bytes(du.used)} used of {human_bytes(du.total)} ({du.used / du.total * 100:.0f}%)"))
    try:
        up = float(read_file("/proc/uptime").split()[0])
        from ..core import human_seconds
        rows.append(("Uptime", human_seconds(int(up))))
    except (ToolError, ValueError, IndexError):
        pass
    return kv(rows)


@tool("proc-top", "linux", "List processes using the most memory (Linux, reads /proc)",
      arg("-n", "--top", type=int, default=15), example="dtk proc-top -n 10")
def proc_top(a):
    if not os.path.isdir("/proc"):
        raise ToolError("needs Linux /proc")
    page = os.sysconf("SC_PAGE_SIZE")
    rows = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/statm") as fh:
                rss = int(fh.read().split()[1]) * page
            with open(f"/proc/{pid}/cmdline", "rb") as fh:
                cmd = fh.read().replace(b"\0", b" ").decode(errors="replace").strip()
            if not cmd:
                with open(f"/proc/{pid}/comm") as fh:
                    cmd = f"[{fh.read().strip()}]"
        except (OSError, ValueError, IndexError):
            continue
        rows.append((rss, pid, cmd[:80]))
    rows.sort(reverse=True)
    total = _meminfo().get("MemTotal") or 1
    return table([(p, human_bytes(r), f"{r / total * 100:.1f}%", c) for r, p, c in rows[:a.top]],
                 ["PID", "Memory", "Share", "Command"])


LEVEL = re.compile(r"\b(FATAL|CRITICAL|PANIC|ERROR|ERR|WARN|WARNING|Exception|Traceback|failed)\b", re.I)
NOISE = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b|"
                   r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|0x[0-9a-f]+|\b\d+\b", re.I)


@tool("log-errors", "linux", "Count errors and warnings in a log and group the most common messages",
      arg("file", nargs="?", help="log file, or '-' for stdin"), arg("-n", "--top", type=int, default=10),
      example="journalctl -u nginx --since today | dtk log-errors -")
def log_errors(a):
    text = read_path(a.file)
    levels, msgs = collections.Counter(), collections.Counter()
    first = {}
    lines = text.splitlines()
    for line in lines:
        m = LEVEL.search(line)
        if not m:
            continue
        lv = m[1].upper()
        lv = {"ERR": "ERROR", "WARNING": "WARN", "CRITICAL": "FATAL", "PANIC": "FATAL",
              "EXCEPTION": "ERROR", "TRACEBACK": "ERROR", "FAILED": "ERROR"}.get(lv, lv)
        levels[lv] += 1
        key = NOISE.sub("#", line[m.start():])[:120]
        msgs[key] += 1
        first.setdefault(key, line.strip()[:160])
    if not levels:
        return f"No errors or warnings in {len(lines):,} lines."
    out = [f"{len(lines):,} lines: " + ", ".join(f"{v:,} {k}" for k, v in levels.most_common()), "",
           "Most common (numbers and times replaced by #):"]
    for k, c in msgs.most_common(a.top):
        out.append(f"{c:>6}  {k}")
    return "\n".join(out)


ACCESS = re.compile(r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>[A-Z]+) (?P<path>\S+)[^"]*" '
                    r'(?P<status>\d{3}) (?P<size>\d+|-)(?: "[^"]*" "(?P<ua>[^"]*)")?(?: (?P<rt>[\d.]+))?')


@tool("access-log-stats", "linux", "Summarise an nginx or Apache access log: status codes, top paths, IPs and errors",
      arg("file", nargs="?"), arg("-n", "--top", type=int, default=10),
      example="dtk access-log-stats /var/log/nginx/access.log")
def access_log_stats(a):
    status, paths, ips, errs = (collections.Counter() for _ in range(4))
    total = bad = size = 0
    for line in read_path(a.file).splitlines():
        m = ACCESS.match(line)
        if not m:
            bad += 1
            continue
        total += 1
        st = m["status"]
        status[st[0] + "xx"] += 1
        status[st] += 0
        paths[m["path"].split("?")[0]] += 1
        ips[m["ip"]] += 1
        if st[0] == "5" or st in ("404", "403", "429"):
            errs[f"{st} {m['path'].split('?')[0]}"] += 1
        if m["size"] != "-":
            size += int(m["size"])
    if not total:
        raise ToolError("no lines in combined log format were found")
    s5 = status["5xx"]
    out = [f"{total:,} requests, {human_bytes(size)} sent, {s5 / total * 100:.2f}% server errors"
           + (f", {bad} lines skipped" if bad else ""), "",
           "Status: " + ", ".join(f"{k} {v:,}" for k, v in sorted(status.items()) if k.endswith("xx")), "",
           "Top paths:"]
    out += [f"{c:>8}  {p}" for p, c in paths.most_common(a.top)]
    out += ["", "Top clients:"] + [f"{c:>8}  {p}" for p, c in ips.most_common(a.top)]
    if errs:
        out += ["", "Top errors:"] + [f"{c:>8}  {p}" for p, c in errs.most_common(a.top)]
    return "\n".join(out)


@tool("nginx-gen", "linux", "Write an nginx reverse-proxy server block with TLS, headers and websockets",
      arg("domain"), arg("upstream", help="e.g. 127.0.0.1:8000"),
      arg("--no-tls", action="store_true", help="plain HTTP only"),
      arg("--max-body", default="20m"),
      example="dtk nginx-gen api.example.com 127.0.0.1:8000 > /etc/nginx/sites-available/api")
def nginx_gen(a):
    proxy = f"""    client_max_body_size {a.max_body};

    location / {{
        proxy_pass http://{a.upstream};
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_read_timeout 60s;
    }}"""
    head = """map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}
"""
    if a.no_tls:
        return head + f"""
server {{
    listen 80;
    server_name {a.domain};
{proxy}
}}"""
    return head + f"""
server {{
    listen 80;
    server_name {a.domain};
    location /.well-known/acme-challenge/ {{ root /var/www/certbot; }}
    location / {{ return 301 https://$host$request_uri; }}
}}

server {{
    listen 443 ssl;
    http2 on;
    server_name {a.domain};

    ssl_certificate     /etc/letsencrypt/live/{a.domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/{a.domain}/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-Frame-Options DENY always;
    add_header Referrer-Policy strict-origin-when-cross-origin always;

{proxy}
}}"""


@tool("systemd-gen", "linux", "Write a hardened systemd service unit for a long-running program",
      arg("name"), arg("exec", help="full command, e.g. '/opt/app/bin/server --port 8000'"),
      arg("-u", "--user", default="app"), arg("-w", "--workdir", default="/opt/app"),
      arg("--env-file", help="optional EnvironmentFile path"),
      example="dtk systemd-gen api '/opt/api/venv/bin/gunicorn app:app' -u api -w /opt/api")
def systemd_gen(a):
    env = f"EnvironmentFile={a.env_file}\n" if a.env_file else ""
    return f"""# /etc/systemd/system/{a.name}.service
# then: sudo systemctl daemon-reload && sudo systemctl enable --now {a.name}
[Unit]
Description={a.name}
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={a.user}
Group={a.user}
WorkingDirectory={a.workdir}
{env}ExecStart={a.exec}
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
LimitNOFILE=65536

# hardening
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths={a.workdir}
ProtectKernelTunables=true
ProtectControlGroups=true
RestrictSUIDSGID=true

[Install]
WantedBy=multi-user.target"""


@tool("ssh-config-gen", "linux", "Write an ~/.ssh/config entry, with an optional jump host",
      arg("alias"), arg("host"), arg("-u", "--user", default="ubuntu"), arg("-p", "--port", type=int, default=22),
      arg("-i", "--identity", default="~/.ssh/id_ed25519"), arg("-j", "--jump", help="bastion alias or user@host"),
      example="dtk ssh-config-gen prod-db 10.0.3.15 -u admin -j bastion >> ~/.ssh/config")
def ssh_config_gen(a):
    lines = [f"Host {a.alias}", f"    HostName {a.host}", f"    User {a.user}"]
    if a.port != 22:
        lines.append(f"    Port {a.port}")
    lines += [f"    IdentityFile {a.identity}", "    IdentitiesOnly yes", "    ServerAliveInterval 30",
              "    ServerAliveCountMax 4"]
    if a.jump:
        lines.append(f"    ProxyJump {a.jump}")
    return "\n".join(lines) + f"\n\n# connect with: ssh {a.alias}"


@tool("password", "linux", "Generate strong random passwords, tokens or passphrases",
      arg("-l", "--length", type=int, default=24), arg("-n", "--count", type=int, default=1),
      arg("-k", "--kind", choices=["password", "alnum", "hex", "urlsafe", "words"], default="password"),
      example="dtk password -k hex -l 64")
def password(a):
    words = ("acid able acorn actor adapt adult agent alarm album alert alien alpha amber angle ankle apple apron "
             "arena armor arrow atlas audio badge baker basin batch beach beard bench berry birch bison blade "
             "blank blaze bloom board boost bound brain brave bread brick brook brush cabin cable camel canal "
             "candy cargo carol cedar chalk charm chess chief cider civic clamp cliff cloud coach coral crane "
             "crisp crown curve daisy delta depot diner dodge dough draft dream drift eagle earth ember empty "
             "epoch equal fable fancy ferry fiber field flame fleet flint flora focus forge frost fruit gamma "
             "giant glade globe grain grape grove habit harbor hazel honey hotel humor index ivory jelly jewel "
             "joint judge karma kayak lemon level light linen lotus lunar magic maple marsh medal melon metal "
             "mocha model moose motor noble north novel oasis ocean olive opera orbit otter panda paper pearl "
             "pilot pixel plaza polar prism quartz radar raven relay ridge river robin rocket royal ruby saddle "
             "salad scout shell sigma solar spark spice stone storm sugar swift table tango tiger topaz tower "
             "trail tulip ultra union urban valid vapor vault vigor viola vivid wagon whale wheat willow yacht zebra").split()
    out = []
    for _ in range(max(1, min(a.count, 100))):
        if a.kind == "hex":
            out.append(secrets.token_hex((a.length + 1) // 2)[:a.length])
        elif a.kind == "urlsafe":
            out.append(secrets.token_urlsafe(a.length)[:a.length])
        elif a.kind == "words":
            n = a.length if 4 <= a.length <= 20 else 6  # for words, --length is the word count
            out.append("-".join(secrets.choice(words) for _ in range(n)) + "-" + str(secrets.randbelow(100)))
        else:
            pool = string.ascii_letters + string.digits + ("" if a.kind == "alnum" else "!@#%^*-_=+")
            while True:
                pw = "".join(secrets.choice(pool) for _ in range(max(8, a.length)))
                if (any(c.islower() for c in pw) and any(c.isupper() for c in pw) and any(c.isdigit() for c in pw)):
                    break
            out.append(pw)
    return "\n".join(out)


BYTE_UNITS = {"b": 1, "kb": 1e3, "mb": 1e6, "gb": 1e9, "tb": 1e12, "pb": 1e15, "kib": 2**10, "mib": 2**20,
              "gib": 2**30, "tib": 2**40, "pib": 2**50, "k": 2**10, "m": 2**20, "g": 2**30, "t": 2**40,
              "bit": 1 / 8, "kbit": 125, "mbit": 125000, "gbit": 1.25e8}


@tool("bytes", "linux", "Convert data sizes between bytes, KB/MB/GB (1000) and KiB/MiB/GiB (1024)",
      arg("size", help="e.g. 1.5GB, 750MiB, 4096, 10G"), example="dtk bytes 500GiB")
def bytes_(a):
    m = re.fullmatch(r"\s*([\d.]+)\s*([a-zA-Z]*)\s*", a.size)
    if not m:
        raise ToolError("write a number with an optional unit, like 1.5GB")
    unit = m[2].lower() or "b"
    if unit not in BYTE_UNITS:
        raise ToolError(f"unknown unit '{m[2]}'")
    b = float(m[1]) * BYTE_UNITS[unit]
    rows = [("Bytes", f"{b:,.0f}")]
    for u in ("KB", "MB", "GB", "TB"):
        rows.append((u, f"{b / BYTE_UNITS[u.lower()]:,.4g}"))
    for u in ("KiB", "MiB", "GiB", "TiB"):
        rows.append((u, f"{b / BYTE_UNITS[u.lower()]:,.4g}"))
    rows.append(("Bits", f"{b * 8:,.0f}"))
    return kv(rows)


@tool("env-check", "linux", "Check that required environment variables are set (exit 1 if any are missing)",
      arg("names", nargs="*", help="variable names"),
      arg("-f", "--from", dest="src", help="take names from a file like .env.example"),
      arg("--env-file", help="check this .env file instead of the live environment"),
      example="dtk env-check -f .env.example && ./start.sh")
def env_check(a):
    names = list(a.names)
    if a.src:
        names += list(parse_env(read_path(a.src)).keys())
    if not names:
        raise ToolError("give variable names or --from FILE")
    env = parse_env(read_file(a.env_file)) if a.env_file else os.environ
    missing, empty = [], []
    for n in names:
        if n not in env:
            missing.append(n)
        elif not str(env[n]).strip():
            empty.append(n)
    out = [f"{len(names) - len(missing) - len(empty)} of {len(names)} set"]
    out += [f"missing: {n}" for n in missing] + [f"empty:   {n}" for n in empty]
    return ("\n".join(out), 1 if missing or empty else 0)
