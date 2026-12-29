"""Cloud, Terraform and reliability tools (12 here, plus tf-cheats and aws-cheats in cheats.py)."""
import json
import math
import os
import random
import re
import statistics

from ..core import ToolError, arg, human_seconds, kv, read_path, read_src, table, tool

PERIODS = [("Day", 86400), ("Week", 604800), ("Month (30.44 days)", 2629746), ("Quarter", 7889238),
           ("Year", 31556952)]


@tool("sla", "cloud", "Turn an availability percentage into allowed downtime, or downtime into a percentage",
      arg("value", help="availability like 99.95, or downtime like 4h (with --downtime)"),
      arg("--downtime", action="store_true", help="read value as downtime per --per"),
      arg("--per", default="month", choices=["day", "week", "month", "quarter", "year"]),
      arg("--chain", type=int, default=1, help="number of services in series that must all be up"),
      example="dtk sla 99.95 --chain 3")
def sla(a):
    if a.downtime:
        from .timeutil import parse_duration
        secs = parse_duration(a.value)
        period = dict((p[0].split()[0].lower(), p[1]) for p in PERIODS)[a.per]
        avail = (1 - secs / period) * 100
        return kv([("Downtime", f"{human_seconds(secs)} per {a.per}"), ("Availability", f"{avail:.4f}%")])
    try:
        p = float(a.value.rstrip("%"))
    except ValueError:
        raise ToolError("give a percentage like 99.9")
    if not 0 < p <= 100:
        raise ToolError("availability must be between 0 and 100")
    eff = (p / 100) ** a.chain * 100
    rows = []
    if a.chain > 1:
        rows.append(("Combined availability", f"{eff:.4f}% ({a.chain} services of {p}% in series)"))
    for name, secs in PERIODS:
        rows.append((f"Downtime per {name.lower()}", human_seconds(round(secs * (1 - eff / 100)))))
    return kv(rows)


@tool("error-budget", "cloud", "How much of an SLO error budget is used, and how fast it is burning",
      arg("--slo", type=float, required=True, help="target, e.g. 99.9"),
      arg("--total", type=float, required=True, help="requests in the window so far"),
      arg("--failed", type=float, required=True, help="failed requests in the window so far"),
      arg("--elapsed", type=float, default=None, help="days passed in the window (for burn rate)"),
      arg("--window", type=float, default=30, help="window length in days (default 30)"),
      example="dtk error-budget --slo 99.9 --total 4200000 --failed 2900 --elapsed 12")
def error_budget(a):
    if a.total <= 0:
        raise ToolError("--total must be more than 0")
    allowed_ratio = 1 - a.slo / 100
    budget = a.total * allowed_ratio
    used = a.failed / budget * 100 if budget else float("inf")
    rows = [("Success rate", f"{(1 - a.failed / a.total) * 100:.4f}%"),
            ("Budget (failures allowed so far)", f"{budget:,.0f}"),
            ("Budget used", f"{used:.1f}%"), ("Failures left", f"{max(budget - a.failed, 0):,.0f}")]
    if a.elapsed:
        burn = (a.failed / a.total) / allowed_ratio
        rows.append(("Burn rate", f"{burn:.2f}x (1.0 spends the budget exactly over the window)"))
        if burn > 0:
            days_left = (a.window - a.elapsed) if burn <= 1 else a.window / burn - a.elapsed
            rows.append(("At this rate", "budget lasts the window" if burn <= 1
                         else f"budget runs out in {max(days_left, 0):.1f} days"))
    state = 1 if used >= 100 else 0
    return (kv(rows), state)


@tool("cloud-cost", "cloud", "Estimate monthly and yearly cost from hourly prices, storage and data transfer",
      arg("--hourly", type=float, default=0, help="price per instance-hour"),
      arg("--count", type=int, default=1, help="instances"), arg("--hours", type=float, default=730,
                                                                 help="hours per month running (730 = always on)"),
      arg("--storage-gb", type=float, default=0), arg("--storage-price", type=float, default=0.08, help="per GB-month"),
      arg("--egress-gb", type=float, default=0), arg("--egress-price", type=float, default=0.09, help="per GB"),
      arg("--discount", type=float, default=0, help="percent off compute, e.g. 30 for a savings plan"),
      example="dtk cloud-cost --hourly 0.0832 --count 3 --storage-gb 300 --egress-gb 500 --discount 30")
def cloud_cost(a):
    compute = a.hourly * a.count * a.hours * (1 - a.discount / 100)
    storage = a.storage_gb * a.storage_price
    egress = a.egress_gb * a.egress_price
    total = compute + storage + egress
    rows = [("Compute / month", f"{compute:,.2f}"), ("Storage / month", f"{storage:,.2f}"),
            ("Data out / month", f"{egress:,.2f}"), ("Total / month", f"{total:,.2f}"),
            ("Total / year", f"{total * 12:,.2f}")]
    if a.hours < 730 and a.hourly:
        rows.append(("Saved by scheduling", f"{a.hourly * a.count * (730 - a.hours) * (1 - a.discount / 100):,.2f} / month"))
    return kv(rows) + "\n\nPrices are what you type; check your provider's price list."


SPEED = {"kbps": 125, "mbps": 125000, "gbps": 1.25e8, "kb/s": 1e3, "mb/s": 1e6, "gb/s": 1e9}


@tool("transfer-time", "cloud", "How long a copy or backup takes for a size and link speed",
      arg("size", help="e.g. 750GB or 2TiB"), arg("speed", help="e.g. 100Mbps, 1Gbps, 50MB/s"),
      arg("--efficiency", type=float, default=80, help="percent of the link you really get (default 80)"),
      example="dtk transfer-time 2TB 1Gbps")
def transfer_time(a):
    from .linux import BYTE_UNITS
    m = re.fullmatch(r"\s*([\d.]+)\s*([a-zA-Z]*)\s*", a.size)
    if not m or (m[2].lower() or "b") not in BYTE_UNITS:
        raise ToolError("size like 500GB or 2TiB")
    size = float(m[1]) * BYTE_UNITS[m[2].lower() or "b"]
    s = re.fullmatch(r"\s*([\d.]+)\s*([a-zA-Z/]+)\s*", a.speed)
    if not s or s[2].lower() not in SPEED:
        raise ToolError("speed like 100Mbps, 1Gbps or 50MB/s")
    bps = float(s[1]) * SPEED[s[2].lower()] * a.efficiency / 100
    secs = size / bps
    return kv([("Size", f"{size / 1e9:,.2f} GB"), ("Usable speed", f"{bps / 1e6:,.1f} MB/s"),
               ("Time", human_seconds(round(secs))), ("Per day at this speed", f"{bps * 86400 / 1e12:,.2f} TB")])


ARN = re.compile(r"^arn:(?P<partition>aws[a-z-]*):(?P<service>[^:]+):(?P<region>[^:]*):(?P<account>[^:]*):(?P<resource>.+)$")


@tool("aws-arn", "cloud", "Split an AWS ARN into partition, service, region, account and resource",
      arg("arn"), example="dtk aws-arn arn:aws:iam::123456789012:role/deploy")
def aws_arn(a):
    m = ARN.match(a.arn.strip())
    if not m:
        raise ToolError("an ARN looks like arn:aws:SERVICE:REGION:ACCOUNT:RESOURCE")
    res = m["resource"]
    rtype, rid = (re.split(r"[:/]", res, 1) + [""])[:2] if re.search(r"[:/]", res) else ("", res)
    return kv([("Partition", m["partition"]), ("Service", m["service"]), ("Region", m["region"] or "(global)"),
               ("Account", m["account"] or "-"), ("Resource type", rtype or "-"), ("Resource", rid or res)])


AWS_REGIONS = [
    ("us-east-1", "US East (N. Virginia)"), ("us-east-2", "US East (Ohio)"), ("us-west-1", "US West (N. California)"),
    ("us-west-2", "US West (Oregon)"), ("af-south-1", "Africa (Cape Town)"), ("ap-east-1", "Asia Pacific (Hong Kong)"),
    ("ap-south-1", "Asia Pacific (Mumbai)"), ("ap-south-2", "Asia Pacific (Hyderabad)"),
    ("ap-northeast-1", "Asia Pacific (Tokyo)"), ("ap-northeast-2", "Asia Pacific (Seoul)"),
    ("ap-northeast-3", "Asia Pacific (Osaka)"), ("ap-southeast-1", "Asia Pacific (Singapore)"),
    ("ap-southeast-2", "Asia Pacific (Sydney)"), ("ap-southeast-3", "Asia Pacific (Jakarta)"),
    ("ca-central-1", "Canada (Central)"), ("eu-central-1", "Europe (Frankfurt)"), ("eu-central-2", "Europe (Zurich)"),
    ("eu-west-1", "Europe (Ireland)"), ("eu-west-2", "Europe (London)"), ("eu-west-3", "Europe (Paris)"),
    ("eu-north-1", "Europe (Stockholm)"), ("eu-south-1", "Europe (Milan)"), ("eu-south-2", "Europe (Spain)"),
    ("il-central-1", "Israel (Tel Aviv)"), ("me-south-1", "Middle East (Bahrain)"), ("me-central-1", "Middle East (UAE)"),
    ("sa-east-1", "South America (Sao Paulo)"),
]


@tool("aws-regions", "cloud", "Look up AWS region codes and names (offline list; check AWS for new regions)",
      arg("query", nargs="?", help="part of a code or name, e.g. africa or eu-"),
      example="dtk aws-regions europe")
def aws_regions(a):
    q = (a.query or "").lower()
    rows = [r for r in AWS_REGIONS if q in r[0] or q in r[1].lower()]
    if not rows:
        return ("No region matches.", 1)
    return table(rows, ["Code", "Location"])


VAR_BLOCK = re.compile(r'variable\s+"([^"]+)"\s*\{', re.M)


def _block(text, start):
    depth, i = 0, start
    while i < len(text):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    return text[start:]


@tool("tf-vars-gen", "cloud", "Read variable blocks in .tf files and write a terraform.tfvars template",
      arg("path", nargs="?", default=".", help="folder with .tf files"),
      example="dtk tf-vars-gen ./infra > terraform.tfvars.example")
def tf_vars_gen(a):
    files = [os.path.join(a.path, f) for f in sorted(os.listdir(a.path))] if os.path.isdir(a.path) else [a.path]
    out = []
    for f in files:
        if not f.endswith(".tf"):
            continue
        text = read_path(f)
        for m in VAR_BLOCK.finditer(text):
            body = _block(text, m.end() - 1)
            desc = re.search(r'description\s*=\s*"([^"]*)"', body)
            typ = re.search(r"\btype\s*=\s*([^\n]+)", body)
            default = re.search(r"\bdefault\s*=\s*([^\n]+)", body)
            sens = re.search(r"\bsensitive\s*=\s*true", body)
            if desc:
                out.append(f"# {desc[1]}")
            if typ:
                out.append(f"# type: {typ[1].strip()}" + ("  (sensitive)" if sens else ""))
            if default:
                out.append(f"# {m[1]} = {default[1].strip()}   # default")
            else:
                t = typ[1].strip() if typ else "string"
                ph = '""' if t.startswith("string") else ("0" if t.startswith("number") else
                                                          ("false" if t.startswith("bool") else
                                                           ("[]" if t.startswith(("list", "set")) else "{}")))
                out.append(f"{m[1]} = {ph}   # required")
            out.append("")
    if not out:
        raise ToolError("no variable blocks found")
    return "\n".join(out).rstrip()


@tool("tf-module-gen", "cloud", "Create a Terraform module skeleton (main, variables, outputs, versions, README)",
      arg("name"), arg("-o", "--out", default=".", help="parent folder"),
      arg("--provider", default="aws", help="provider name, e.g. aws, azurerm, google, huaweicloud"),
      example="dtk tf-module-gen vpc -o modules")
def tf_module_gen(a):
    if not re.fullmatch(r"[a-z0-9_-]+", a.name):
        raise ToolError("use lower-case letters, digits, - or _ for the module name")
    src = {"aws": "hashicorp/aws", "azurerm": "hashicorp/azurerm", "google": "hashicorp/google",
           "huaweicloud": "huaweicloud/huaweicloud"}.get(a.provider, f"hashicorp/{a.provider}")
    root = os.path.join(a.out, a.name)
    if os.path.exists(root):
        raise ToolError(f"{root} already exists")
    files = {
        "versions.tf": f'terraform {{\n  required_version = ">= 1.5"\n  required_providers {{\n    {a.provider} = {{\n'
                       f'      source  = "{src}"\n    }}\n  }}\n}}\n',
        "variables.tf": 'variable "name" {\n  description = "Name prefix for every resource"\n  type        = string\n}\n\n'
                        'variable "tags" {\n  description = "Tags added to every resource"\n  type        = map(string)\n'
                        '  default     = {}\n}\n',
        "main.tf": 'locals {\n  tags = merge(var.tags, { module = "' + a.name + '" })\n}\n\n# resources go here\n',
        "outputs.tf": 'output "name" {\n  description = "Name prefix used"\n  value       = var.name\n}\n',
        "README.md": f"# {a.name}\n\n```hcl\nmodule \"{a.name}\" {{\n  source = \"./modules/{a.name}\"\n  name   = \"demo\"\n}}\n```\n",
    }
    os.makedirs(root)
    for fn, body in files.items():
        with open(os.path.join(root, fn), "w") as fh:
            fh.write(body)
    return "Created:\n" + "\n".join(f"  {os.path.join(root, f)}" for f in files)


@tool("iam-policy-gen", "cloud", "Write a least-privilege AWS IAM policy for one S3 bucket",
      arg("bucket"), arg("-a", "--access", choices=["read", "write", "readwrite"], default="read"),
      arg("--prefix", default="", help="limit to a key prefix, e.g. backups/"),
      example="dtk iam-policy-gen my-backups -a write --prefix db/")
def iam_policy_gen(a):
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", a.bucket):
        raise ToolError("not a valid S3 bucket name")
    objs = f"arn:aws:s3:::{a.bucket}/{a.prefix}*"
    stmts = [{"Sid": "ListBucket", "Effect": "Allow", "Action": ["s3:ListBucket"],
              "Resource": f"arn:aws:s3:::{a.bucket}"}]
    if a.prefix:
        stmts[0]["Condition"] = {"StringLike": {"s3:prefix": [f"{a.prefix}*"]}}
    if a.access in ("read", "readwrite"):
        stmts.append({"Sid": "ReadObjects", "Effect": "Allow", "Action": ["s3:GetObject"], "Resource": objs})
    if a.access in ("write", "readwrite"):
        stmts.append({"Sid": "WriteObjects", "Effect": "Allow",
                      "Action": ["s3:PutObject", "s3:AbortMultipartUpload"], "Resource": objs})
    return json.dumps({"Version": "2012-10-17", "Statement": stmts}, indent=2)


@tool("backoff", "cloud", "Show a retry schedule with exponential backoff and jitter",
      arg("-b", "--base", type=float, default=0.5, help="first delay in seconds"),
      arg("-f", "--factor", type=float, default=2), arg("-m", "--max", type=float, default=30, help="cap per delay"),
      arg("-n", "--retries", type=int, default=6), arg("--jitter", choices=["none", "full", "equal"], default="full"),
      arg("--seed", type=int, help="fixed seed for repeatable output"),
      example="dtk backoff -b 1 -n 8 --jitter equal")
def backoff(a):
    rnd = random.Random(a.seed)
    rows, total = [], 0.0
    for i in range(1, max(1, min(a.retries, 50)) + 1):
        d = min(a.max, a.base * a.factor ** (i - 1))
        if a.jitter == "full":
            w = rnd.uniform(0, d)
        elif a.jitter == "equal":
            w = d / 2 + rnd.uniform(0, d / 2)
        else:
            w = d
        total += w
        rows.append((i, f"{d:.2f}s", f"{w:.2f}s", f"{total:.2f}s"))
    return table(rows, ["Retry", "Backoff", "Wait", "Total"])


@tool("capacity", "cloud", "Size a service with Little's law: requests per second and latency to concurrency and instances",
      arg("--rps", type=float, required=True, help="peak requests per second"),
      arg("--latency", type=float, required=True, help="average latency in ms"),
      arg("--per-instance", type=float, help="concurrent requests one instance handles"),
      arg("--headroom", type=float, default=30, help="spare capacity percent (default 30)"),
      example="dtk capacity --rps 1200 --latency 85 --per-instance 40")
def capacity(a):
    conc = a.rps * a.latency / 1000
    need = conc * (1 + a.headroom / 100)
    rows = [("In flight at once", f"{conc:,.1f} requests"), (f"With {a.headroom:g}% headroom", f"{need:,.1f}")]
    if a.per_instance:
        n = math.ceil(need / a.per_instance)
        rows += [("Instances needed", n), ("Instances for N+1", n + 1)]
    return kv(rows)


def _pct(sorted_vals, p):
    if not sorted_vals:
        return float("nan")
    k = (len(sorted_vals) - 1) * p / 100
    f, c = math.floor(k), math.ceil(k)
    return sorted_vals[f] if f == c else sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


@tool("percentile", "cloud", "p50/p90/p95/p99 and more from a list of numbers (latencies, sizes)",
      arg("src", nargs="?", help="file or '-' with numbers anywhere in the text"),
      arg("-c", "--column", type=int, help="only use this column (1-based, split on spaces or commas)"),
      example="awk '{print $NF}' access.log | dtk percentile -")
def percentile(a):
    text = read_src(a.src)
    vals = []
    for line in text.splitlines():
        if a.column:
            cols = re.split(r"[,\s]+", line.strip())
            if len(cols) >= a.column:
                try:
                    vals.append(float(cols[a.column - 1]))
                except ValueError:
                    pass
        else:
            vals += [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", line)]
    if not vals:
        raise ToolError("no numbers found")
    vals.sort()
    rows = [("Count", f"{len(vals):,}"), ("Min", f"{vals[0]:g}"), ("Mean", f"{statistics.mean(vals):.4g}")]
    rows += [(f"p{p}", f"{_pct(vals, p):.4g}") for p in (50, 75, 90, 95, 99, 99.9)]
    rows += [("Max", f"{vals[-1]:g}"), ("Std dev", f"{statistics.pstdev(vals):.4g}")]
    return kv(rows)
