"""Network and HTTP tools (15 here, plus ports and http-status in cheats.py)."""
import ipaddress
import socket
import ssl
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from ..core import ToolError, arg, kv, read_src, table, tool

PRIVATE_NOTES = [
    ("10.0.0.0/8", "private (RFC 1918)"), ("172.16.0.0/12", "private (RFC 1918)"),
    ("192.168.0.0/16", "private (RFC 1918)"), ("100.64.0.0/10", "carrier-grade NAT"),
    ("127.0.0.0/8", "loopback"), ("169.254.0.0/16", "link-local (cloud metadata lives here)"),
    ("224.0.0.0/4", "multicast"), ("0.0.0.0/8", "this network"),
]


def net(text, strict=False):
    text = text.strip()
    try:
        if " " in text:  # "10.0.0.0 255.255.255.0"
            ip, mask = text.split()
            text = f"{ip}/{mask}"
        return ipaddress.ip_network(text, strict=strict)
    except ValueError as e:
        raise ToolError(f"'{text}' is not a valid network: {e}")


def addr(text):
    text = text.strip()
    try:
        if text.isdigit():
            return ipaddress.ip_address(int(text))
        return ipaddress.ip_address(text)
    except ValueError:
        raise ToolError(f"'{text}' is not a valid IP address")


def kind(ip):
    if ip.version == 4:
        for cidr, note in PRIVATE_NOTES:
            if ip in ipaddress.ip_network(cidr):
                return note
        return "public"
    if ip.is_loopback:
        return "loopback"
    if ip.is_link_local:
        return "link-local"
    if ip.is_private:
        return "private (unique local)"
    return "public"


@tool("cidr", "net", "Subnet calculator: network, mask, broadcast, host range and count",
      arg("cidr", help="e.g. 10.0.12.34/20 or 192.168.1.0 255.255.255.0 (IPv6 works too)"),
      example="dtk cidr 10.0.12.34/20")
def cidr(a):
    n = net(a.cidr)
    hosts = n.num_addresses
    if n.version == 4:
        usable = hosts if n.prefixlen >= 31 else hosts - 2
        first = n.network_address + (0 if n.prefixlen >= 31 else 1)
        last = n.broadcast_address - (0 if n.prefixlen >= 31 else 1)
        rows = [
            ("Network", f"{n.network_address}/{n.prefixlen}"),
            ("Netmask", n.netmask), ("Wildcard", n.hostmask),
            ("Broadcast", n.broadcast_address),
            ("First host", first), ("Last host", last),
            ("Total addresses", f"{hosts:,}"), ("Usable hosts", f"{usable:,}"),
            ("AWS usable (minus 5)", f"{max(hosts - 5, 0):,}"),
            ("Type", kind(n.network_address)),
        ]
    else:
        rows = [("Network", n), ("First", n.network_address), ("Last", n.broadcast_address),
                ("Addresses", f"{hosts:,}" if hosts < 10**12 else f"2^{128 - n.prefixlen}"),
                ("Type", kind(n.network_address))]
    return kv(rows)


@tool("subnet-split", "net", "Split a network into smaller subnets by count or by prefix",
      arg("cidr"), arg("-p", "--prefix", type=int, help="new prefix length, e.g. 24"),
      arg("-n", "--count", type=int, help="number of equal subnets wanted"),
      example="dtk subnet-split 10.0.0.0/16 -n 6")
def subnet_split(a):
    n = net(a.cidr, strict=False)
    if a.prefix is None and a.count is None:
        raise ToolError("give --prefix or --count")
    if a.prefix is None:
        bits = max(0, (a.count - 1).bit_length())
        a.prefix = n.prefixlen + bits
    maxp = 32 if n.version == 4 else 128
    if not n.prefixlen <= a.prefix <= maxp:
        raise ToolError(f"prefix must be between {n.prefixlen} and {maxp}")
    subs = list(_limited(n.subnets(new_prefix=a.prefix), 256))
    total = 2 ** (a.prefix - n.prefixlen)
    rows = [(str(s), s.network_address, s.broadcast_address, f"{s.num_addresses:,}") for s in subs]
    out = table(rows, ["Subnet", "First", "Last", "Addresses"])
    if total > len(subs):
        out += f"\n... {total - len(subs):,} more not shown"
    return f"{total:,} subnets of /{a.prefix}\n\n{out}"


def _limited(it, n):
    for i, x in enumerate(it):
        if i >= n:
            return
        yield x


@tool("ip-info", "net", "Show an IP as integer, hex and binary, its type and reverse-DNS name",
      arg("ip", help="dotted IP, IPv6, or an integer"), example="dtk ip-info 169.254.169.254")
def ip_info(a):
    ip = addr(a.ip)
    rows = [("Address", ip), ("Version", f"IPv{ip.version}"), ("Integer", int(ip)),
            ("Hex", hex(int(ip)))]
    if ip.version == 4:
        rows.append(("Binary", ".".join(f"{int(o):08b}" for o in str(ip).split("."))))
    rows += [("Reverse DNS name", ip.reverse_pointer), ("Type", kind(ip))]
    return kv(rows)


@tool("cidr-contains", "net", "Check which networks contain an IP (exit 1 if none)",
      arg("ip"), arg("cidrs", nargs="+", help="networks to test"),
      example="dtk cidr-contains 10.1.4.20 10.0.0.0/16 10.1.0.0/16")
def cidr_contains(a):
    ip = addr(a.ip)
    hits = []
    out = []
    for c in a.cidrs:
        n = net(c)
        inside = n.version == ip.version and ip in n
        out.append(f"{'yes' if inside else 'no '}  {n}")
        if inside:
            hits.append(n)
    return ("\n".join(out), 0 if hits else 1)


@tool("cidr-overlap", "net", "Find overlapping networks in a list (VPC and subnet planning)",
      arg("cidrs", nargs="+", help="networks, or one file with one per line"),
      example="dtk cidr-overlap 10.0.0.0/16 10.0.128.0/20 172.16.0.0/12")
def cidr_overlap(a):
    items = a.cidrs
    if len(items) == 1:
        items = [x.split("#")[0].strip() for x in read_src(items[0]).splitlines()]
        items = [x for x in items if x]
    nets = [net(x) for x in items]
    clashes = []
    for i in range(len(nets)):
        for j in range(i + 1, len(nets)):
            x, y = nets[i], nets[j]
            if x.version == y.version and x.overlaps(y):
                how = "contains" if y.subnet_of(x) else ("is inside" if x.subnet_of(y) else "overlaps")
                clashes.append(f"{x} {how} {y}")
    if not clashes:
        return f"No overlaps among {len(nets)} networks."
    return ("\n".join(clashes), 1)


def _ports(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            x, y = part.split("-", 1)
            out.extend(range(int(x), int(y) + 1))
        else:
            out.append(int(part))
    if len(out) > 1024:
        raise ToolError("at most 1024 ports at a time")
    return out


def _connect(host, port, timeout):
    start = time.perf_counter()
    with socket.create_connection((host, port), timeout=timeout):
        return (time.perf_counter() - start) * 1000


@tool("port-check", "net", "Check if TCP ports are open on a host you run (exit 1 if any are closed)",
      arg("host"), arg("ports", help="e.g. 22 or 80,443 or 8000-8010"),
      arg("-t", "--timeout", type=float, default=2.0),
      example="dtk port-check db.internal 5432,6379")
def port_check(a):
    rows, closed = [], 0
    for p in _ports(a.ports):
        try:
            ms = _connect(a.host, p, a.timeout)
            rows.append((p, "open", f"{ms:.1f} ms"))
        except OSError as e:
            closed += 1
            rows.append((p, "closed", type(e).__name__ if not str(e) else str(e)[:40]))
    return (table(rows, ["Port", "State", "Detail"]), 1 if closed else 0)


@tool("dns", "net", "Resolve a name to addresses, or an IP back to a name",
      arg("name", help="hostname or IP address"), example="dtk dns github.com")
def dns(a):
    try:
        ipaddress.ip_address(a.name)
        try:
            host, aliases, _ = socket.gethostbyaddr(a.name)
        except OSError as e:
            raise ToolError(f"no reverse record for {a.name}: {e}")
        return kv([("Name", host)] + [("Alias", x) for x in aliases])
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(a.name, None)
    except socket.gaierror as e:
        raise ToolError(f"cannot resolve {a.name}: {e}")
    seen, rows = set(), []
    for fam, _, _, _, sa in infos:
        ip = sa[0]
        if ip not in seen:
            seen.add(ip)
            rows.append(("AAAA" if fam == socket.AF_INET6 else "A", ip))
    return kv(rows)


def _request(url, method="GET", timeout=10, insecure=False, headers=None):
    if "://" not in url:
        url = "https://" + url
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "dtk/1.0", **(headers or {})})
    ctx = ssl._create_unverified_context() if insecure else None
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            status, hdrs, final = resp.status, resp.headers, resp.geturl()
            body = resp.read(1024 * 1024)
    except urllib.error.HTTPError as e:
        status, hdrs, final = e.code, e.headers, e.geturl()
        body = e.read(1024 * 1024) if e.fp else b""
        e.close()
    except (urllib.error.URLError, OSError) as e:
        raise ToolError(f"request failed: {getattr(e, 'reason', e)}")
    return status, hdrs, final, body, (time.perf_counter() - start) * 1000


@tool("http-check", "net", "Check a URL: status, time, size, and optional expected status or text",
      arg("url"), arg("-e", "--expect", type=int, help="expected status (exit 1 if different)"),
      arg("-c", "--contains", help="text the body must contain"),
      arg("-t", "--timeout", type=float, default=10), arg("-k", "--insecure", action="store_true",
                                                            help="skip TLS verification"),
      example="dtk http-check https://example.com/health -e 200 -c ok")
def http_check(a):
    status, hdrs, final, body, ms = _request(a.url, timeout=a.timeout, insecure=a.insecure)
    ok = True
    rows = [("Status", status), ("Time", f"{ms:.0f} ms"), ("Size", f"{len(body):,} bytes"),
            ("Type", hdrs.get("Content-Type", "-")), ("Final URL", final)]
    if a.expect is not None:
        good = status == a.expect
        ok &= good
        rows.append(("Expected status", f"{a.expect} {'ok' if good else 'FAIL'}"))
    elif status >= 400:
        ok = False
    if a.contains is not None:
        good = a.contains.encode() in body
        ok &= good
        rows.append(("Contains text", "ok" if good else "FAIL"))
    return (kv(rows), 0 if ok else 1)


SECURITY_HEADERS = ["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options",
                    "X-Frame-Options", "Referrer-Policy", "Permissions-Policy"]


@tool("http-headers", "net", "Show response headers and which security headers are missing",
      arg("url"), arg("-m", "--method", default="GET", choices=["GET", "HEAD"]),
      arg("-k", "--insecure", action="store_true"),
      example="dtk http-headers https://example.com")
def http_headers(a):
    status, hdrs, final, _, ms = _request(a.url, method=a.method, insecure=a.insecure)
    lines = [f"HTTP {status}  ({ms:.0f} ms)  {final}", ""]
    lines += [f"{k}: {v}" for k, v in hdrs.items()]
    missing = [h for h in SECURITY_HEADERS if h not in hdrs]
    lines += ["", "Missing security headers: " + (", ".join(missing) if missing else "none")]
    return "\n".join(lines)


def get_cert(host, port, timeout=8):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as s:
            return s.getpeercert(), s.version()


def _cert_days(cert):
    exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    return exp, (exp - datetime.now(timezone.utc)).days


def _hostport(text):
    text = text.replace("https://", "").split("/")[0]
    if ":" in text and not text.startswith("["):
        h, p = text.rsplit(":", 1)
        return h, int(p)
    return text, 443


@tool("tls-cert", "net", "Show a server's TLS certificate: subject, issuer, names and expiry",
      arg("host", help="host or host:port"), example="dtk tls-cert github.com")
def tls_cert(a):
    host, port = _hostport(a.host)
    try:
        cert, ver = get_cert(host, port)
    except ssl.SSLCertVerificationError as e:
        raise ToolError(f"certificate did not verify: {e.verify_message}")
    except OSError as e:
        raise ToolError(f"could not connect to {host}:{port}: {e}")
    name = lambda seq: ", ".join(f"{k}={v}" for rdn in seq for k, v in rdn)  # noqa: E731
    exp, days = _cert_days(cert)
    sans = [v for k, v in cert.get("subjectAltName", []) if k == "DNS"]
    return kv([("Subject", name(cert["subject"])), ("Issuer", name(cert["issuer"])),
               ("Valid from", cert["notBefore"]), ("Expires", f"{cert['notAfter']} ({days} days left)"),
               ("Names", ", ".join(sans[:20]) + (" ..." if len(sans) > 20 else "")),
               ("Protocol", ver)])


@tool("tls-expiry", "net", "Check certificate expiry for many hosts; exit 1 if any expire soon",
      arg("hosts", nargs="+", help="hosts, host:port, or one file with one per line"),
      arg("-d", "--days", type=int, default=21, help="warn when fewer days are left (default 21)"),
      example="dtk tls-expiry example.com api.example.com:8443 -d 30")
def tls_expiry(a):
    hosts = a.hosts
    if len(hosts) == 1 and "\n" in read_src(hosts[0]):
        hosts = [x.strip() for x in read_src(hosts[0]).splitlines() if x.strip() and not x.startswith("#")]
    rows, bad = [], 0
    for h in hosts:
        host, port = _hostport(h)
        try:
            cert, _ = get_cert(host, port)
            exp, days = _cert_days(cert)
            state = "OK" if days >= a.days else "SOON"
            bad += state != "OK"
            rows.append((f"{host}:{port}", exp.strftime("%Y-%m-%d"), days, state))
        except Exception as e:
            bad += 1
            rows.append((f"{host}:{port}", "-", "-", f"ERROR {str(e)[:50]}"))
    return (table(rows, ["Host", "Expires", "Days", "State"]), 1 if bad else 0)


@tool("latency", "net", "Measure TCP connect time to host:port several times (ping without ICMP)",
      arg("host"), arg("port", type=int, nargs="?", default=443),
      arg("-n", "--count", type=int, default=5), arg("-t", "--timeout", type=float, default=3),
      example="dtk latency api.example.com 443 -n 10")
def latency(a):
    times, fails = [], 0
    for i in range(max(1, min(a.count, 100))):
        try:
            times.append(_connect(a.host, a.port, a.timeout))
        except OSError:
            fails += 1
        if i < a.count - 1:
            time.sleep(0.2)
    if not times:
        return (f"All {fails} attempts to {a.host}:{a.port} failed.", 1)
    times.sort()
    return kv([("Target", f"{a.host}:{a.port}"), ("Sent / failed", f"{len(times) + fails} / {fails}"),
               ("Min", f"{times[0]:.1f} ms"), ("Avg", f"{statistics.mean(times):.1f} ms"),
               ("Median", f"{statistics.median(times):.1f} ms"), ("Max", f"{times[-1]:.1f} ms"),
               ("Jitter (stdev)", f"{statistics.pstdev(times):.1f} ms")])


@tool("wait-for", "net", "Wait until host:port accepts connections (for scripts and containers)",
      arg("target", help="host:port"), arg("-t", "--timeout", type=float, default=60),
      arg("-i", "--interval", type=float, default=1),
      example="dtk wait-for db:5432 -t 120 && ./migrate.sh")
def wait_for(a):
    if ":" not in a.target:
        raise ToolError("use host:port")
    host, port = a.target.rsplit(":", 1)
    deadline = time.monotonic() + a.timeout
    tries = 0
    while True:
        tries += 1
        try:
            _connect(host, int(port), min(a.interval * 2, 5))
            return f"{a.target} is up after {tries} tries."
        except OSError:
            if time.monotonic() >= deadline:
                return (f"{a.target} did not come up within {a.timeout:g}s.", 1)
            time.sleep(a.interval)


@tool("local-ip", "net", "Show this machine's hostname and local IP addresses",
      example="dtk local-ip")
def local_ip(a):
    rows = [("Hostname", socket.gethostname())]
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # no packet is sent for UDP connect
            rows.append(("Primary IPv4", s.getsockname()[0]))
    except OSError:
        rows.append(("Primary IPv4", "no route"))
    try:
        ips = sorted({i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None)})
        rows += [("Address", ip) for ip in ips]
    except socket.gaierror:
        pass
    return kv(rows)


@tool("url-parse", "net", "Split a URL into scheme, host, port, path and query parameters",
      arg("url"), example="dtk url-parse 'https://user@api.example.com:8443/v1/items?limit=10&tag=a&tag=b#top'")
def url_parse(a):
    u = urllib.parse.urlsplit(a.url if "://" in a.url else "https://" + a.url)
    try:
        port = u.port
    except ValueError:
        raise ToolError("the port is not valid")
    rows = [("Scheme", u.scheme), ("User", u.username or "-"), ("Host", u.hostname or "-"),
            ("Port", port or {"http": 80, "https": 443}.get(u.scheme, "-")),
            ("Path", u.path or "/"), ("Fragment", u.fragment or "-")]
    for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True):
        rows.append((f"?{k}", v))
    return kv(rows)
