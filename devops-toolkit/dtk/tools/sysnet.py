"""More Linux (5) and network (7) tools."""
import concurrent.futures
import ipaddress
import json
import re
import shlex
import statistics
import time
from datetime import datetime, timedelta

from ..core import ToolError, arg, human_bytes, kv, read_path, table, tool
from .timeutil import describe_cron, next_runs, parse_cron

# -------------------------------------------------------------- Linux


@tool("logrotate-gen", "linux", "Write a logrotate rule for an app's logs",
      arg("path", help="log path or glob, e.g. /var/log/myapp/*.log"), arg("-k", "--keep", type=int, default=14),
      arg("-f", "--freq", choices=["daily", "weekly", "monthly"], default="daily"),
      arg("--size", help="also rotate when bigger than this, e.g. 100M"),
      arg("--user", default="root"), arg("--group", default="adm"),
      arg("--reload", help="command after rotating, e.g. 'systemctl reload nginx'"),
      arg("--copytruncate", action="store_true", help="for apps that cannot reopen their log file"),
      example="dtk logrotate-gen '/var/log/myapp/*.log' -k 30 --size 200M > /etc/logrotate.d/myapp")
def logrotate_gen(a):
    lines = [f"{a.path} {{", f"    {a.freq}", f"    rotate {a.keep}"]
    if a.size:
        lines.append(f"    maxsize {a.size}")
    lines += ["    missingok", "    notifempty", "    compress", "    delaycompress", "    dateext",
              f"    create 0640 {a.user} {a.group}" if not a.copytruncate else "    copytruncate", "    su " + f"{a.user} {a.group}"]
    if a.reload and not a.copytruncate:
        lines += ["    sharedscripts", "    postrotate", f"        {a.reload} > /dev/null 2>&1 || true", "    endscript"]
    lines.append("}")
    return "\n".join(lines) + "\n# test: logrotate -d /etc/logrotate.d/FILE"


@tool("crontab-lint", "linux", "Check a crontab file line by line and show when each job runs next",
      arg("file", nargs="?", help="crontab file, or '-' (crontab -l | dtk crontab-lint -)"),
      arg("--system", action="store_true", help="/etc/crontab format, with a user column"),
      example="crontab -l | dtk crontab-lint -")
def crontab_lint(a):
    out, bad = [], 0
    for n, line in enumerate(read_path(a.file).splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or re.match(r"^[A-Z_][A-Z0-9_]*\s*=", s):
            continue
        parts = s.split(None, 5 + (1 if a.system else 0)) if not s.startswith("@") else s.split(None, 1 + (1 if a.system else 0))
        try:
            if s.startswith("@"):
                if s.split()[0] == "@reboot":
                    out.append(f"ok   line {n}: at boot -> {parts[-1][:50]}")
                    continue
                expr, cmd = parts[0], parts[-1]
            else:
                if len(parts) < 6 + (1 if a.system else 0):
                    raise ToolError("needs 5 time fields and a command")
                expr, cmd = " ".join(parts[:5]), parts[-1]
            p, sets = parse_cron(expr)
            nxt = next_runs(p, sets, datetime.now(), 1)
            tips = []
            if "%" in cmd and "\\%" not in cmd:
                tips.append("unescaped % ends the command in cron; write \\%")
            if ">" not in cmd and "logger" not in cmd:
                tips.append("output goes to mail; add >> /var/log/job.log 2>&1")
            if not cmd.startswith(("/", "cd ", "[", "test ", "flock ", "timeout ")) and "/" not in cmd.split()[0]:
                tips.append("use full paths; cron has a short PATH")
            out.append(f"ok   line {n}: {describe_cron(p, sets)}; next {nxt[0].strftime('%a %Y-%m-%d %H:%M') if nxt else '-'}")
            out += [f"     tip: {t}" for t in tips]
        except ToolError as e:
            bad += 1
            out.append(f"FAIL line {n}: {e}: {s[:60]}")
    if not out:
        return "No jobs found."
    return ("\n".join(out), 1 if bad else 0)


FS_TYPES = {"ext2", "ext3", "ext4", "xfs", "btrfs", "vfat", "ntfs", "swap", "nfs", "nfs4", "cifs", "tmpfs", "zfs",
            "none", "auto", "iso9660", "bind", "fuse", "overlay", "proc", "sysfs", "devpts", "efivarfs", "exfat"}


@tool("fstab-check", "linux", "Check /etc/fstab lines for mistakes before a reboot finds them",
      arg("file", nargs="?", default="/etc/fstab"), example="dtk fstab-check /etc/fstab")
def fstab_check(a):
    out, bad, mounts = [], 0, {}
    for n, line in enumerate(read_path(a.file).splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        f = s.split()
        probs = []
        if len(f) not in (4, 5, 6):
            probs.append(f"has {len(f)} fields, needs 6")
        else:
            dev, mnt, fs, opts = f[:4]
            dump, pas = (f + ["0", "0"])[4:6]
            m = re.match(r"^(UUID|PARTUUID|LABEL)=(.+)$", dev)
            if m and m[1] == "UUID" and not re.fullmatch(r"[0-9a-fA-F-]{8,36}", m[2]):
                probs.append("UUID looks wrong")
            if fs != "swap" and mnt != "none" and not mnt.startswith("/"):
                probs.append("mount point must start with /")
            if fs.split(".")[0] not in FS_TYPES:
                probs.append(f"unknown filesystem '{fs}'")
            if mnt in mounts and mnt != "none":
                probs.append(f"mount point also used on line {mounts[mnt]}")
            mounts[mnt] = n
            if fs.startswith(("nfs", "cifs")) and "_netdev" not in opts and "x-systemd.automount" not in opts:
                probs.append("network mount without _netdev can hang the boot")
            if mnt not in ("/", "none") and fs not in ("swap", "tmpfs", "proc", "sysfs") and "nofail" not in opts:
                probs.append("add nofail so a missing disk does not stop the boot")
            if pas not in ("0", "1", "2"):
                probs.append("last field (fsck pass) must be 0, 1 or 2")
            elif mnt == "/" and pas != "1" and fs not in ("xfs", "btrfs"):
                probs.append("root should have fsck pass 1")
        if probs:
            bad += any(not p.startswith("add nofail") for p in probs)
            out.append(f"line {n}: {s[:60]}")
            out += [f"  - {p}" for p in probs]
    if not out:
        return "No problems found. Test anyway with: sudo mount -a && findmnt --verify"
    return ("\n".join(out) + "\n\nTest with: sudo findmnt --verify && sudo mount -a", 1 if bad else 0)


SYSCTL = {
    "web": [("net.core.somaxconn", "4096", "longer queue of new connections"),
            ("net.ipv4.tcp_max_syn_backlog", "8192", "more half-open connections during bursts"),
            ("net.ipv4.ip_local_port_range", "1024 65000", "more ports for outgoing connections (proxies)"),
            ("net.ipv4.tcp_fin_timeout", "15", "free closed connections sooner"),
            ("net.ipv4.tcp_tw_reuse", "1", "reuse TIME_WAIT ports for new outgoing connections"),
            ("fs.file-max", "2097152", "more open files system-wide"),
            ("vm.swappiness", "10", "prefer RAM over swap")],
    "k8s-node": [("net.ipv4.ip_forward", "1", "needed for pod networking"),
                 ("net.bridge.bridge-nf-call-iptables", "1", "let iptables see bridged traffic (needs br_netfilter)"),
                 ("net.bridge.bridge-nf-call-ip6tables", "1", "same for IPv6"),
                 ("fs.inotify.max_user_watches", "524288", "many pods watch many files"),
                 ("fs.inotify.max_user_instances", "8192", "same"),
                 ("vm.max_map_count", "262144", "needed by Elasticsearch/OpenSearch pods"),
                 ("kernel.pid_max", "4194304", "many containers mean many processes")],
    "database": [("vm.swappiness", "1", "keep the database in RAM"),
                 ("vm.dirty_background_ratio", "5", "write dirty pages earlier, in smaller bursts"),
                 ("vm.dirty_ratio", "15", "cap dirty pages"),
                 ("vm.overcommit_memory", "2", "PostgreSQL: avoid the OOM killer (set vm.overcommit_ratio too)"),
                 ("kernel.sched_autogroup_enabled", "0", "better for server workloads"),
                 ("net.core.somaxconn", "1024", "more queued connections")],
}


@tool("sysctl-tune", "linux", "Suggested kernel settings for a web server, Kubernetes node or database, with reasons",
      arg("role", choices=list(SYSCTL)), example="dtk sysctl-tune k8s-node > /etc/sysctl.d/90-dtk.conf")
def sysctl_tune(a):
    lines = [f"# /etc/sysctl.d/90-dtk.conf for a {a.role}; apply with: sysctl --system",
             "# check each value against your own load first"]
    for k, v, why in SYSCTL[a.role]:
        lines += [f"# {why}", f"{k} = {v}"]
    return "\n".join(lines)


def _size_gb(s):
    m = re.fullmatch(r"([\d.]+)\s*([KMGT]?)i?B?", s.strip(), re.I)
    if not m:
        raise ToolError(f"cannot read size '{s}'")
    return float(m[1]) * {"": 1, "K": 1 / 1024**2, "M": 1 / 1024, "G": 1, "T": 1024}[m[2].upper()]


@tool("disk-forecast", "linux", "Predict when a disk fills up from dated usage samples (straight-line trend)",
      arg("file", nargs="?", help="lines of: date used_GB (e.g. 2026-12-01 410)"),
      arg("--size", required=True, help="disk size, e.g. 500G or 2T"),
      example="dtk disk-forecast usage.txt --size 500G")
def disk_forecast(a):
    pts = []
    for line in read_path(a.file).splitlines():
        m = re.match(r"\s*(\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?)[,;\s]+([\d.]+\s*[KMGT]?i?B?)", line, re.I)
        if m:
            pts.append((datetime.fromisoformat(m[1].replace(" ", "T")), _size_gb(m[2])))
    if len(pts) < 2:
        raise ToolError("need at least two lines of: date used_GB")
    pts.sort()
    t0 = pts[0][0]
    xs = [(p[0] - t0).total_seconds() / 86400 for p in pts]
    ys = [p[1] for p in pts]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ToolError("all samples have the same date")
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    size = _size_gb(a.size)
    last = ys[-1]
    rows = [("Latest use", f"{last:,.1f} GB of {size:,.0f} GB ({last / size * 100:.0f}%)"),
            ("Growth", f"{slope:,.2f} GB per day ({slope * 30:,.1f} GB per month)")]
    if slope <= 0:
        rows.append(("Full on", "not growing"))
    else:
        days = (size - (my + slope * (xs[-1] - mx))) / slope
        full = pts[-1][0] + timedelta(days=days)
        rows += [("Full in", f"{days:,.0f} days"), ("Full on", full.strftime("%Y-%m-%d")),
                 ("80% reached", (pts[-1][0] + timedelta(days=max(0, (size * 0.8 - last) / slope))).strftime("%Y-%m-%d"))]
    return (kv(rows), 1 if slope > 0 and days < 30 else 0)


# -------------------------------------------------------------- network

OVERHEAD = {"vxlan": 50, "geneve": 58, "gre": 24, "ipip": 20, "wireguard": 60, "ipsec": 73, "pppoe": 8,
            "vlan": 4, "ipv6": 20, "gtp-u": 36}


@tool("mtu-calc", "net", "Inner MTU and TCP MSS after tunnel overheads (VXLAN, WireGuard, IPsec, GTP-U ...)",
      arg("encaps", nargs="*", default=[], help="any of: " + ", ".join(OVERHEAD)),
      arg("--mtu", type=int, default=1500), example="dtk mtu-calc vxlan --mtu 1500")
def mtu_calc(a):
    rows, mtu = [("Outer MTU", a.mtu)], a.mtu
    for e in a.encaps:
        if e not in OVERHEAD:
            raise ToolError(f"unknown '{e}'; choose from {', '.join(OVERHEAD)}")
        mtu -= OVERHEAD[e]
        rows.append((f"- {e}", f"{OVERHEAD[e]} bytes"))
    rows += [("Inner MTU", mtu), ("TCP MSS (IPv4)", mtu - 40), ("TCP MSS (IPv6)", mtu - 60),
             ("Test path MTU", f"ping -M do -s {mtu - 28} HOST")]
    return kv(rows)


@tool("mac-info", "net", "Normalise a MAC address and show its formats and flags (unicast, local, OUI)",
      arg("mac"), example="dtk mac-info 00-1A-2B-3C-4D-5E")
def mac_info(a):
    h = re.sub(r"[^0-9a-fA-F]", "", a.mac)
    if len(h) != 12:
        raise ToolError("a MAC address has 12 hex digits")
    h = h.lower()
    b0 = int(h[:2], 16)
    pairs = [h[i:i + 2] for i in range(0, 12, 2)]
    return kv([("Colon", ":".join(pairs)), ("Dash", "-".join(pairs).upper()), ("Cisco", ".".join(h[i:i + 4] for i in (0, 4, 8))),
               ("Bare", h), ("OUI (vendor part)", ":".join(pairs[:3]).upper()),
               ("Unicast / multicast", "multicast" if b0 & 1 else "unicast"),
               ("Global / local", "locally administered (often a VM or random MAC)" if b0 & 2 else "globally unique (vendor)"),
               ("IPv6 link-local (EUI-64)", str(_eui64(h)))])


def _eui64(h):
    b = bytearray.fromhex(h[:6] + "fffe" + h[6:])
    b[0] ^= 0x02
    return ipaddress.IPv6Address(bytes.fromhex("fe80000000000000") + bytes(b))


@tool("ipv6-tool", "net", "Expand or shorten an IPv6 address or network and show its type",
      arg("addr"), example="dtk ipv6-tool 2001:db8::1/64")
def ipv6_tool(a):
    try:
        if "/" in a.addr:
            n = ipaddress.IPv6Network(a.addr, strict=False)
            ip = ipaddress.IPv6Address(a.addr.split("/")[0])
        else:
            n, ip = None, ipaddress.IPv6Address(a.addr)
    except ValueError as e:
        raise ToolError(f"not an IPv6 address: {e}")
    t = ("loopback" if ip.is_loopback else "link-local" if ip.is_link_local else "multicast" if ip.is_multicast
         else "unique local (private)" if ip.is_private and str(ip).startswith(("fc", "fd")) else
         "documentation" if ip in ipaddress.IPv6Network("2001:db8::/32") else "global unicast" if ip.is_global else "special")
    rows = [("Short", ip.compressed), ("Full", ip.exploded), ("Type", t), ("Reverse DNS", ip.reverse_pointer)]
    if ip.ipv4_mapped:
        rows.append(("IPv4 inside", ip.ipv4_mapped))
    if n:
        rows += [("Network", n.compressed), ("Prefix", f"/{n.prefixlen}"),
                 ("Size", f"2^{128 - n.prefixlen} addresses"), ("/64 subnets inside", f"{2 ** max(0, 64 - n.prefixlen):,}" if n.prefixlen <= 64 else "0")]
    return kv(rows)


@tool("netmask", "net", "Convert between /prefix and netmask, or print the whole IPv4 prefix table",
      arg("value", nargs="?", help="e.g. /22, 22 or 255.255.252.0 (empty for the table)"),
      example="dtk netmask 255.255.252.0")
def netmask(a):
    if not a.value:
        rows = []
        for p in range(8, 33):
            n = ipaddress.IPv4Network(f"0.0.0.0/{p}")
            rows.append((f"/{p}", n.netmask, n.hostmask, f"{n.num_addresses:,}",
                         f"{n.num_addresses - 2:,}" if p < 31 else f"{n.num_addresses}"))
        return table(rows, ["Prefix", "Netmask", "Wildcard", "Addresses", "Hosts"])
    v = a.value.strip().lstrip("/")
    try:
        n = ipaddress.IPv4Network(f"0.0.0.0/{v}")
    except ValueError:
        raise ToolError("use a prefix like 24 or a mask like 255.255.255.0 (masks must be contiguous)")
    return kv([("Prefix", f"/{n.prefixlen}"), ("Netmask", n.netmask), ("Wildcard", n.hostmask),
               ("Addresses", f"{n.num_addresses:,}"), ("Hosts", f"{max(n.num_addresses - 2, 0) if n.prefixlen < 31 else n.num_addresses:,}")])


LOOKUP_MECH = ("include", "a", "mx", "ptr", "exists", "redirect")


@tool("spf-check", "net", "Check an SPF record you paste: syntax, the 10-lookup limit, and the ending",
      arg("record", help="the TXT value, e.g. 'v=spf1 include:_spf.google.com ~all'"),
      example="dtk spf-check 'v=spf1 ip4:203.0.113.0/24 include:_spf.google.com include:mailgun.org ~all'")
def spf_check(a):
    r = a.record.strip().strip('"')
    if not r.startswith("v=spf1"):
        raise ToolError("an SPF record starts with v=spf1")
    terms = r.split()[1:]
    rows, lookups, warn = [], 0, []
    for t in terms:
        q = t[0] if t[0] in "+-~?" else ""
        body = t[1:] if q else t
        mech = re.split(r"[:=/]", body, 1)[0].lower()
        if mech in LOOKUP_MECH:
            lookups += 1
        if mech == "ip4":
            try:
                ipaddress.IPv4Network(body[4:], strict=False)
            except ValueError:
                warn.append(f"bad ip4 value: {t}")
        elif mech == "ip6":
            try:
                ipaddress.IPv6Network(body[4:], strict=False)
            except ValueError:
                warn.append(f"bad ip6 value: {t}")
        elif mech not in LOOKUP_MECH + ("all", "exp", "ip4", "ip6"):
            warn.append(f"unknown term: {t}")
        if mech == "ptr":
            warn.append("ptr is slow and discouraged")
        rows.append((t, {"": "pass", "+": "pass", "-": "fail", "~": "softfail", "?": "neutral"}[q] if mech not in ("redirect", "exp") else "-"))
    last = terms[-1].lower() if terms else ""
    if not re.match(r"^[-~?+]?all$", last) and not any(x.startswith("redirect=") for x in terms):
        warn.append("no 'all' at the end")
    if last == "+all" or last == "all":
        warn.append("+all lets anyone send as you")
    if lookups > 10:
        warn.append(f"{lookups} DNS lookups here; the limit is 10 including nested includes")
    if len(r) > 255:
        warn.append("over 255 characters: split it into strings in the TXT record")
    out = table(rows, ["Term", "Result"]) + f"\n\nDNS lookups at this level: {lookups} of 10 (includes may add more)"
    if warn:
        return (out + "\n" + "\n".join("- " + w for w in warn), 1)
    return out


@tool("http-bench", "net", "Small load test of a URL you own: requests per second and latency percentiles",
      arg("url"), arg("-n", "--requests", type=int, default=100), arg("-c", "--concurrency", type=int, default=10),
      arg("-t", "--timeout", type=float, default=10),
      example="dtk http-bench https://staging.example.com/health -n 500 -c 20")
def http_bench(a):
    from .net import _request
    n = max(1, min(a.requests, 10000))
    c = max(1, min(a.concurrency, 200))

    def one(_):
        try:
            status, _, _, _, ms = _request(a.url, timeout=a.timeout)
            return status, ms
        except ToolError:
            return 0, None
    start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(c) as ex:
        res = list(ex.map(one, range(n)))
    took = time.perf_counter() - start
    times = sorted(ms for st, ms in res if ms is not None)
    codes = {}
    for st, _ in res:
        codes[st or "error"] = codes.get(st or "error", 0) + 1
    if not times:
        return (f"All {n} requests failed.", 1)

    def pct(p):
        return times[min(len(times) - 1, int(len(times) * p / 100))]
    rows = [("Requests", f"{n} with {c} at a time in {took:.2f}s"), ("Throughput", f"{n / took:,.1f} req/s"),
            ("Status codes", ", ".join(f"{k}: {v}" for k, v in sorted(codes.items(), key=str))),
            ("p50 / p90 / p99", f"{pct(50):.0f} / {pct(90):.0f} / {pct(99):.0f} ms"), ("Max", f"{times[-1]:.0f} ms")]
    bad = sum(v for k, v in codes.items() if k == "error" or (isinstance(k, int) and k >= 500))
    return (kv(rows), 1 if bad else 0)


@tool("curl-parse", "net", "Explain a curl command and rewrite it for Python requests or HTTPie",
      arg("command", nargs="+", help="the curl command (quote it)"),
      arg("-f", "--format", choices=["explain", "python", "httpie"], default="explain"),
      example="dtk curl-parse \"curl -X POST https://api.example.com/v1/items -H 'Content-Type: application/json' -d '{\\\"name\\\":\\\"a\\\"}'\" -f python")
def curl_parse(a):
    args = shlex.split(" ".join(a.command))
    if args and args[0] == "curl":
        args = args[1:]
    method, url, headers, data, user, flags = None, None, [], None, None, []
    i = 0
    while i < len(args):
        t = args[i]
        nxt = args[i + 1] if i + 1 < len(args) else None
        if t in ("-X", "--request"):
            method, i = nxt, i + 2
        elif t in ("-H", "--header"):
            headers.append(nxt)
            i += 2
        elif t in ("-d", "--data", "--data-raw", "--data-binary", "--json"):
            data = nxt
            if t == "--json":
                headers.append("Content-Type: application/json")
            i += 2
        elif t in ("-u", "--user"):
            user, i = nxt, i + 2
        elif t in ("-k", "--insecure", "-L", "--location", "-s", "--silent", "-v", "-i", "--compressed", "-S", "-f"):
            flags.append(t)
            i += 1
        elif t.startswith("-"):
            flags.append(t)
            i += 2 if t in ("-o", "--output", "-w", "--max-time", "-m", "--connect-timeout", "-A", "-e", "-b") else 1
        else:
            url, i = t, i + 1
    if not url:
        raise ToolError("no URL found")
    method = method or ("POST" if data else "GET")
    hdr = dict((h.split(":", 1)[0].strip(), h.split(":", 1)[1].strip()) for h in headers if ":" in h)
    if a.format == "explain":
        rows = [("Method", method), ("URL", url)] + [("Header", f"{k}: {'***' if k.lower() in ('authorization', 'x-api-key', 'cookie') else v}") for k, v in hdr.items()]
        if data:
            rows.append(("Body", data[:200]))
        if user:
            rows.append(("Basic auth user", user.split(":")[0]))
        if flags:
            rows.append(("Flags", " ".join(flags)))
        if "-k" in flags or "--insecure" in flags:
            rows.append(("Warning", "-k turns off TLS checks"))
        return kv(rows)
    if a.format == "python":
        lines = ["import requests", "", f"resp = requests.request({method!r}, {url!r},"]
        if hdr:
            lines.append(f"    headers={json.dumps(hdr)},")
        if data:
            try:
                lines.append(f"    json={json.dumps(json.loads(data))},")
            except ValueError:
                lines.append(f"    data={data!r},")
        if user:
            u, _, p = user.partition(":")
            lines.append(f"    auth=({u!r}, {p!r}),")
        if "-k" in flags or "--insecure" in flags:
            lines.append("    verify=False,")
        lines += ["    timeout=30,", ")", "print(resp.status_code, resp.text[:500])"]
        return "\n".join(lines)
    parts = ["http", method, shlex.quote(url)] + [shlex.quote(f"{k}:{v}") for k, v in hdr.items()]
    if user:
        parts += ["-a", shlex.quote(user)]
    if data:
        parts.insert(0, f"echo {shlex.quote(data)} |")
    if "-k" in flags or "--insecure" in flags:
        parts.append("--verify=no")
    return " ".join(parts)
