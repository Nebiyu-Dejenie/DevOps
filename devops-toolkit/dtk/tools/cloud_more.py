"""More cloud tools (12)."""
import collections
import csv
import io
import ipaddress
import json
import math
import re
import urllib.parse

from ..core import ToolError, arg, kv, load_json, read_path, table, tool

RISKY_PORTS = {22: "SSH", 3389: "RDP", 3306: "MySQL", 5432: "PostgreSQL", 6379: "Redis", 27017: "MongoDB",
               9200: "Elasticsearch", 2375: "Docker API", 6443: "Kubernetes API", 11211: "Memcached", 1433: "SQL Server",
               5601: "Kibana", 8080: "HTTP alt", 9090: "Prometheus"}


@tool("aws-sg-audit", "cloud", "Find security group rules open to the whole internet on sensitive ports",
      arg("file", nargs="?", help="output of: aws ec2 describe-security-groups"),
      example="aws ec2 describe-security-groups | dtk aws-sg-audit -")
def aws_sg_audit(a):
    data = load_json(read_path(a.file), "security groups")
    groups = data.get("SecurityGroups", data if isinstance(data, list) else [])
    rows = []
    for g in groups:
        for p in g.get("IpPermissions") or []:
            proto = p.get("IpProtocol")
            lo, hi = p.get("FromPort", 0), p.get("ToPort", 65535)
            if proto == "-1":
                lo, hi = 0, 65535
            opens = [r.get("CidrIp") for r in p.get("IpRanges") or [] if r.get("CidrIp") == "0.0.0.0/0"]
            opens += [r.get("CidrIpv6") for r in p.get("Ipv6Ranges") or [] if r.get("CidrIpv6") == "::/0"]
            if not opens:
                continue
            hits = [f"{n} {port}" for port, n in RISKY_PORTS.items() if lo <= port <= hi]
            if proto == "-1" or (hi - lo) > 100:
                sev = "HIGH (all or many ports)"
            elif hits:
                sev = "HIGH (" + ", ".join(hits) + ")"
            elif lo in (80, 443) and hi in (80, 443):
                continue  # public web is normal
            else:
                sev = "check"
            rows.append((g.get("GroupId"), g.get("GroupName", "")[:25], f"{proto} {lo}-{hi}", ",".join(opens), sev))
    if not rows:
        return f"No risky open rules in {len(groups)} groups."
    return (table(rows, ["Group", "Name", "Ports", "Open to", "Risk"]), 1 if any("HIGH" in r[4] for r in rows) else 0)


def _as_list(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


@tool("aws-iam-audit", "cloud", "Flag wide IAM policy statements: '*' actions or resources, NotAction, PassRole",
      arg("file", nargs="?", help="policy document JSON"), example="dtk aws-iam-audit policy.json")
def aws_iam_audit(a):
    doc = load_json(read_path(a.file), "policy")
    doc = doc.get("PolicyVersion", {}).get("Document", doc) if isinstance(doc, dict) else doc
    if isinstance(doc, str):
        doc = load_json(urllib.parse.unquote(doc), "policy")
    warn = []
    for i, st in enumerate(_as_list(doc.get("Statement")), 1):
        if st.get("Effect") != "Allow":
            continue
        sid = st.get("Sid") or f"#{i}"
        acts = _as_list(st.get("Action"))
        res = _as_list(st.get("Resource"))
        if "NotAction" in st:
            warn.append(f"{sid}: Allow with NotAction grants everything else")
        if "*" in acts:
            warn.append(f"{sid}: Action '*' (full admin)")
        for act in acts:
            if act.endswith(":*") and act != "*":
                warn.append(f"{sid}: {act} allows every {act.split(':')[0]} action")
        if "*" in res and any(not x.startswith(("ec2:Describe", "cloudwatch:Get", "logs:Describe")) for x in acts):
            warn.append(f"{sid}: Resource '*'; name the ARNs")
        if any(x.lower() in ("iam:passrole", "iam:*") for x in acts) and "*" in res:
            warn.append(f"{sid}: iam:PassRole on any role allows privilege escalation")
        if any(x.lower().startswith(("iam:create", "iam:attach", "iam:put")) for x in acts):
            warn.append(f"{sid}: can change IAM itself")
        if "Condition" not in st and any(x.startswith("s3:") for x in acts) and "*" in res:
            warn.append(f"{sid}: S3 access to all buckets")
    if not warn:
        return "No wide statements found."
    return ("\n".join(warn), 1)


@tool("cost-report", "cloud", "Summarise a cost CSV (from a billing export): total, top items and their share",
      arg("file", nargs="?"), arg("--by", default="service", help="column to group by"),
      arg("--cost", default="cost", help="column with the amount"), arg("-n", "--top", type=int, default=10),
      example="dtk cost-report billing.csv --by service --cost amount")
def cost_report(a):
    rows = list(csv.DictReader(io.StringIO(read_path(a.file))))
    if not rows:
        raise ToolError("no rows")
    cols = {c.lower().strip(): c for c in rows[0]}
    by, cost = cols.get(a.by.lower()), cols.get(a.cost.lower())
    if not by or not cost:
        raise ToolError(f"columns found: {', '.join(rows[0])}; use --by and --cost")
    sums = collections.Counter()
    for r in rows:
        try:
            sums[r[by] or "(none)"] += float(re.sub(r"[^\d.-]", "", r[cost]) or 0)
        except ValueError:
            pass
    total = sum(sums.values())
    top = sums.most_common(a.top)
    out = [(k, f"{v:,.2f}", f"{v / total * 100:.1f}%" if total else "-", "#" * round(v / total * 30) if total else "")
           for k, v in top]
    rest = total - sum(v for _, v in top)
    if rest > 0.005:
        out.append(("(others)", f"{rest:,.2f}", f"{rest / total * 100:.1f}%", ""))
    return table(out, [a.by, "Cost", "Share", ""]) + f"\n\nTotal {total:,.2f} over {len(rows)} lines"


SIZES = [("large", 2), ("xlarge", 4), ("2xlarge", 8), ("4xlarge", 16), ("8xlarge", 32), ("12xlarge", 48), ("16xlarge", 64)]
FAMILIES = {"c7i": 2, "m7i": 4, "r7i": 8, "c7g": 2, "m7g": 4, "r7g": 8}
T3 = [("t3.nano", 2, 0.5), ("t3.micro", 2, 1), ("t3.small", 2, 2), ("t3.medium", 2, 4), ("t3.large", 2, 8),
      ("t3.xlarge", 4, 16), ("t3.2xlarge", 8, 32)]


def _instances():
    out = list(T3)
    for fam, ratio in FAMILIES.items():
        for size, cpu in SIZES:
            out.append((f"{fam}.{size}", cpu, cpu * ratio))
    return out


@tool("instance-picker", "cloud", "Pick the smallest EC2 instance types that fit a CPU and memory need (offline list)",
      arg("--cpu", type=float, required=True, help="vCPUs needed"), arg("--memory", type=float, required=True, help="GiB needed"),
      arg("--arm", action="store_true", help="include Graviton (g) types"), arg("-n", "--top", type=int, default=5),
      example="dtk instance-picker --cpu 6 --memory 20")
def instance_picker(a):
    fits = [(n, c, m) for n, c, m in _instances() if c >= a.cpu and m >= a.memory
            and (a.arm or not re.search(r"\d+g\.", n))]
    if not fits:
        return ("Nothing in the list is that big; look at larger sizes in the AWS console.", 1)
    fits.sort(key=lambda x: (x[1] * 2 + x[2] / 4, x[1], x[2]))
    rows = [(n, c, f"{m:g}", f"{(c - a.cpu) / c * 100:.0f}% / {(m - a.memory) / m * 100:.0f}%") for n, c, m in fits[:a.top]]
    return (table(rows, ["Type", "vCPU", "GiB", "Spare CPU / memory"])
            + "\n\nt3 types are burstable: fine for spiky loads, not for steady CPU. Check prices in your region.")


@tool("s3-uri", "cloud", "Read an S3 URL in any form (s3://, virtual-hosted, path-style) into bucket, key and region",
      arg("url"), example="dtk s3-uri https://my-bucket.s3.eu-west-1.amazonaws.com/logs/2026/12/app.log.gz")
def s3_uri(a):
    u = a.url.strip()
    region = "-"
    if u.startswith("s3://"):
        bucket, _, key = u[5:].partition("/")
    else:
        p = urllib.parse.urlsplit(u if "://" in u else "https://" + u)
        host = p.hostname or ""
        m = re.match(r"^(?P<b>.+)\.s3[.-](?:(?P<r>[a-z0-9-]+)\.)?amazonaws\.com$", host)
        m2 = re.match(r"^s3[.-](?:(?P<r>[a-z0-9-]+)\.)?amazonaws\.com$", host)
        if m:
            bucket, key, region = m["b"], p.path.lstrip("/"), m["r"] or "us-east-1"
        elif m2:
            bucket, _, key = p.path.lstrip("/").partition("/")
            region = m2["r"] or "us-east-1"
        else:
            raise ToolError("not an S3 URL")
        key = urllib.parse.unquote(key)
    if not bucket:
        raise ToolError("no bucket in the URL")
    return kv([("Bucket", bucket), ("Key", key or "(bucket root)"), ("Region", region),
               ("s3 URI", f"s3://{bucket}/{key}"), ("Console", f"https://s3.console.aws.amazon.com/s3/object/{bucket}?prefix={urllib.parse.quote(key)}"),
               ("CLI", f"aws s3 ls s3://{bucket}/{key}")])


@tool("azure-id", "cloud", "Split an Azure resource ID into subscription, resource group, provider, type and name",
      arg("id"), example="dtk azure-id /subscriptions/0000-1111/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-web-1")
def azure_id(a):
    parts = [p for p in a.id.strip().split("/") if p]
    low = [p.lower() for p in parts]
    if not low or low[0] != "subscriptions" or len(parts) < 2:
        raise ToolError("an Azure ID starts with /subscriptions/<id>")
    rows = [("Subscription", parts[1])]
    if "resourcegroups" in low:
        i = low.index("resourcegroups")
        rows.append(("Resource group", parts[i + 1] if i + 1 < len(parts) else "-"))
    if "providers" in low:
        i = low.index("providers")
        prov = parts[i + 1]
        rest = parts[i + 2:]
        types = rest[0::2]
        names = rest[1::2]
        rows += [("Provider", prov), ("Type", prov + "/" + "/".join(types)), ("Name", "/".join(names))]
        rows.append(("CLI", f"az resource show --ids {a.id.strip()}"))
    return kv(rows)


GCP = [("gcloud auth login / gcloud auth application-default login", "sign in (yourself / for SDKs and Terraform)"),
       ("gcloud config configurations list / activate NAME", "switch between accounts and projects"),
       ("gcloud config set project PROJECT_ID", "default project"),
       ("gcloud compute instances list --format='table(name,zone,status,networkInterfaces[0].networkIP)'", "VMs"),
       ("gcloud compute ssh VM --zone ZONE --tunnel-through-iap", "SSH without a public IP"),
       ("gcloud container clusters get-credentials CLUSTER --region REGION", "kubectl access to GKE"),
       ("gcloud storage ls gs://BUCKET/prefix --recursive --long", "list objects"),
       ("gcloud storage rsync ./dist gs://BUCKET --recursive --delete-unmatched-destination-objects --dry-run", "preview a sync"),
       ("gcloud logging read 'severity>=ERROR' --freshness=1h --limit 50", "recent errors"),
       ("gcloud run deploy SERVICE --image IMAGE --region REGION", "deploy to Cloud Run"),
       ("gcloud projects get-iam-policy PROJECT_ID --format=json", "who has access"),
       ("gcloud services list --enabled", "enabled APIs"),
       ("gcloud secrets versions access latest --secret NAME", "read a secret"),
       ("gcloud sql instances list / gcloud sql connect INSTANCE --user USER", "Cloud SQL")]
AZ = [("az login / az account set --subscription NAME", "sign in and pick a subscription"),
      ("az account show -o table", "where am I"),
      ("az group list -o table", "resource groups"),
      ("az vm list -d -o table", "VMs with power state and IPs"),
      ("az vm run-command invoke -g RG -n VM --command-id RunShellScript --scripts 'uptime'", "run a command without SSH"),
      ("az aks get-credentials -g RG -n CLUSTER", "kubectl access to AKS"),
      ("az storage blob list --account-name ACC -c CONTAINER --auth-mode login -o table", "list blobs"),
      ("az monitor activity-log list --offset 2h -o table", "who changed what in the last 2 hours"),
      ("az keyvault secret show --vault-name KV -n NAME --query value -o tsv", "read a secret"),
      ("az acr login -n REGISTRY", "log Docker in to ACR"),
      ("az role assignment list --assignee USER_OR_APP -o table", "someone's roles"),
      ("az deployment group what-if -g RG -f main.bicep", "preview a Bicep or ARM change"),
      ("az costmanagement query --type ActualCost --timeframe MonthToDate --scope /subscriptions/ID", "month-to-date cost")]


def _cheat(rows, q):
    q = " ".join(q).lower()
    hits = [r for r in rows if not q or q in r[0].lower() or q in r[1].lower()]
    if not hits:
        return ("Nothing matches.", 1)
    return "\n\n".join(f"{d}\n  {c}" for c, d in hits)


@tool("gcp-cheats", "cloud", "Searchable Google Cloud (gcloud) commands", arg("query", nargs="*"),
      example="dtk gcp-cheats ssh")
def gcp_cheats(a):
    return _cheat(GCP, a.query)


@tool("az-cheats", "cloud", "Searchable Azure CLI (az) commands", arg("query", nargs="*"), example="dtk az-cheats aks")
def az_cheats(a):
    return _cheat(AZ, a.query)


def _tags(obj):
    t = obj.get("Tags") or obj.get("tags") or obj.get("labels") or {}
    if isinstance(t, list):
        return {x.get("Key"): x.get("Value") for x in t if isinstance(x, dict)}
    return t if isinstance(t, dict) else {}


def _find_resources(o, out):
    if isinstance(o, dict):
        if any(k in o for k in ("Tags", "tags", "labels")) and any(
                k in o for k in ("InstanceId", "VolumeId", "BucketName", "Name", "name", "id", "Arn", "ResourceARN", "DBInstanceIdentifier")):
            out.append(o)
        else:
            for v in o.values():
                _find_resources(v, out)
    elif isinstance(o, list):
        for v in o:
            _find_resources(v, out)


@tool("tag-audit", "cloud", "Check cloud resources in JSON output for required tags (owner, env, cost centre)",
      arg("file", nargs="?", help="JSON from aws/az/gcloud describe/list commands"),
      arg("-t", "--tags", default="owner,env", help="comma list of required tag keys (case-insensitive)"),
      example="aws ec2 describe-instances | dtk tag-audit - -t owner,env,cost-center")
def tag_audit(a):
    need = [t.lower() for t in a.tags.split(",") if t]
    res = []
    _find_resources(load_json(read_path(a.file), "resources"), res)
    if not res:
        raise ToolError("no tagged resources found in the JSON")
    rows = []
    for r in res:
        tags = {str(k).lower(): v for k, v in _tags(r).items()}
        missing = [t for t in need if not tags.get(t)]
        if missing:
            rid = next((r[k] for k in ("InstanceId", "VolumeId", "DBInstanceIdentifier", "Arn", "ResourceARN", "id", "Name", "name") if k in r), "?")
            rows.append((str(rid)[:60], tags.get("name", "-"), ", ".join(missing)))
    if not rows:
        return f"All {len(res)} resources have {', '.join(need)}."
    return (table(rows, ["Resource", "Name", "Missing"]) + f"\n\n{len(rows)} of {len(res)} missing tags", 1)


@tool("vpc-plan", "cloud", "Plan subnets for a VPC: public, private and database tiers across availability zones",
      arg("cidr", help="VPC range, e.g. 10.20.0.0/16"), arg("-z", "--zones", type=int, default=3),
      arg("-t", "--tiers", default="public,private,db"),
      arg("--sizes", default="24,20,24", help="prefix per tier, same order as --tiers"),
      example="dtk vpc-plan 10.20.0.0/16 -z 3 --tiers public,private,db --sizes 24,20,24")
def vpc_plan(a):
    try:
        vpc = ipaddress.ip_network(a.cidr, strict=True)
    except ValueError as e:
        raise ToolError(f"bad VPC range: {e}")
    tiers = a.tiers.split(",")
    sizes = [int(x) for x in a.sizes.split(",")]
    if len(sizes) != len(tiers):
        raise ToolError("give one size per tier")
    bits = vpc.max_prefixlen
    wanted = sorted(((s, t, z) for t, s in zip(tiers, sizes) for z in range(a.zones)), key=lambda x: x[0])
    cur, end = int(vpc.network_address), int(vpc.broadcast_address) + 1
    rows = []
    for prefix, tier, z in wanted:  # biggest blocks first, so nothing is wasted on alignment
        if not vpc.prefixlen <= prefix <= bits:
            raise ToolError(f"/{prefix} does not fit inside {vpc}")
        size = 2 ** (bits - prefix)
        cur = (cur + size - 1) // size * size
        if cur + size > end:
            raise ToolError(f"the VPC is full before {tier} zone {chr(97 + z)}; use a bigger VPC or smaller subnets")
        got = ipaddress.ip_network((cur, prefix))
        cur += size
        rows.append((tier, f"zone {chr(97 + z)}", str(got), f"{got.num_addresses - 5:,}"))
    order = {t: i for i, t in enumerate(tiers)}
    rows.sort(key=lambda r: (order[r[0]], r[1]))
    left = end - cur
    return table(rows, ["Tier", "Zone", "Subnet", "Usable (AWS)"]) + f"\n\n{left:,} addresses left for later"


@tool("commit-savings", "cloud", "Is a 1- or 3-year commitment worth it? Break-even and savings against on-demand",
      arg("--on-demand", type=float, required=True, help="hourly on-demand price"),
      arg("--committed", type=float, required=True, help="effective hourly price with the commitment"),
      arg("--upfront", type=float, default=0, help="upfront payment"), arg("--years", type=int, choices=[1, 3], default=1),
      arg("--usage", type=float, default=100, help="percent of hours the server really runs"),
      example="dtk commit-savings --on-demand 0.192 --committed 0.121 --years 1 --usage 80")
def commit_savings(a):
    hours = 8766 * a.years
    od = a.on_demand * hours * a.usage / 100
    cm = a.committed * hours + a.upfront
    save = od - cm
    monthly_od = a.on_demand * 730.5 * a.usage / 100
    monthly_cm = a.committed * 730.5
    be = (a.upfront / (monthly_od - monthly_cm)) if monthly_od > monthly_cm else math.inf
    rows = [("On-demand cost", f"{od:,.2f}"), ("Committed cost", f"{cm:,.2f}"),
            ("Saving", f"{save:,.2f} ({save / od * 100:.1f}%)" if od else "-"),
            ("Break-even usage", f"{(a.committed * hours + a.upfront) / (a.on_demand * hours) * 100:.0f}% of hours")]
    if a.upfront:
        rows.append(("Upfront paid back after", f"{be:.1f} months" if be != math.inf else "never at this usage"))
    verdict = "worth it" if save > 0 else "NOT worth it at this usage"
    return kv(rows + [("Verdict", verdict)])


@tool("lambda-cost", "cloud", "Estimate AWS Lambda cost from requests, duration and memory (type your region's prices)",
      arg("--requests", type=float, required=True, help="per month"), arg("--duration", type=float, required=True, help="average ms"),
      arg("--memory", type=int, default=512, help="MB"), arg("--gbs-price", type=float, default=0.0000166667,
                                                              help="price per GB-second (x86 list price)"),
      arg("--req-price", type=float, default=0.20, help="price per 1M requests"),
      arg("--free-tier", action="store_true", help="subtract the monthly free tier"),
      example="dtk lambda-cost --requests 30e6 --duration 120 --memory 1024")
def lambda_cost(a):
    gbs = a.requests * a.duration / 1000 * a.memory / 1024
    req = a.requests
    if a.free_tier:
        gbs, req = max(0, gbs - 400000), max(0, req - 1e6)
    compute = gbs * a.gbs_price
    reqc = req / 1e6 * a.req_price
    return kv([("GB-seconds", f"{gbs:,.0f}"), ("Compute", f"{compute:,.2f}"), ("Requests", f"{reqc:,.2f}"),
               ("Total / month", f"{compute + reqc:,.2f}"),
               ("If memory doubled and time halved", f"{compute:,.2f} compute (same), check if it is really faster")]) + \
        "\n\nDefault prices are the x86 list prices at the time of writing; check your region."
