"""Monitoring and log tools (14)."""
import collections
import json
import re
from datetime import datetime

from ..core import ToolError, arg, kv, load_yaml_docs, read_path, table, to_yaml, tool

# -------------------------------------------------------------- Prometheus

FS = 'fstype!~"tmpfs|overlay|squashfs"'
ALERTS = {
    "target-down": ("TargetDown", "up == 0", "2m", "critical", None,
                    "{{ $labels.job }} on {{ $labels.instance }} is down"),
    "high-cpu": ("HighCpu", '100 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100 > {t}',
                 "10m", "warning", 85, "CPU on {{ $labels.instance }} is above {t}%"),
    "high-memory": ("HighMemory", "(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100 > {t}",
                    "10m", "warning", 90, "Memory on {{ $labels.instance }} is above {t}%"),
    "disk-full": ("DiskAlmostFull", f"(1 - node_filesystem_avail_bytes{{{FS}}} / node_filesystem_size_bytes{{{FS}}}) * 100 > {{t}}",
                  "5m", "critical", 90, "Disk {{ $labels.mountpoint }} on {{ $labels.instance }} is above {t}% full"),
    "disk-fill-4h": ("DiskFillsIn4h", f"predict_linear(node_filesystem_avail_bytes{{{FS}}}[6h], 4 * 3600) < 0",
                     "30m", "warning", None, "Disk {{ $labels.mountpoint }} on {{ $labels.instance }} fills within 4 hours"),
    "pod-restarts": ("PodRestarting", "increase(kube_pod_container_status_restarts_total[1h]) > {t}", "5m", "warning", 3,
                     "{{ $labels.namespace }}/{{ $labels.pod }} restarted more than {t} times in 1 hour"),
    "pod-not-ready": ("PodNotReady", 'kube_pod_status_ready{condition="false"} == 1', "15m", "warning", None,
                      "{{ $labels.namespace }}/{{ $labels.pod }} has not been ready for 15 minutes"),
    "replicas-missing": ("DeploymentReplicasMissing",
                         "kube_deployment_status_replicas_available < kube_deployment_spec_replicas", "15m", "warning",
                         None, "{{ $labels.namespace }}/{{ $labels.deployment }} has fewer replicas than wanted"),
    "http-5xx": ("High5xxRate", 'sum by (job) (rate(http_requests_total{status=~"5.."}[5m])) / '
                 "sum by (job) (rate(http_requests_total[5m])) * 100 > {t}", "5m", "critical", 5,
                 "{{ $labels.job }} answers more than {t}% of requests with 5xx"),
    "cert-expiry": ("CertificateExpiresSoon", "probe_ssl_earliest_cert_expiry - time() < 86400 * {t}", "1h", "warning",
                    21, "The certificate of {{ $labels.instance }} expires in less than {t} days"),
}


@tool("prom-rule-gen", "obs", "Write Prometheus alert rules for common problems (down, CPU, memory, disk, pods, 5xx, certs)",
      arg("alerts", nargs="*", default=[], metavar="ALERT",
          help="any of: " + ", ".join(ALERTS) + " (default: all)"),
      arg("-g", "--group", default="dtk-alerts"),
      arg("-t", "--threshold", action="append", default=[], metavar="ALERT=VALUE",
          help="change one threshold, e.g. high-cpu=80"),
      example="dtk prom-rule-gen target-down disk-full -t disk-full=85 > alerts.yml")
def prom_rule_gen(a):
    names = a.alerts or list(ALERTS)
    for n in names:
        if n not in ALERTS:
            raise ToolError(f"unknown alert '{n}'; choose from: {', '.join(ALERTS)}")
    over = {}
    for t in a.threshold:
        k, _, v = t.partition("=")
        if k not in ALERTS or not v:
            raise ToolError(f"use ALERT=VALUE with one of: {', '.join(ALERTS)}")
        over[k] = v
    rules = []
    for n in names:
        alert, expr, fr, sev, default, summary = ALERTS[n]
        t = str(over.get(n, default))
        rules.append({"alert": alert, "expr": expr.replace("{t}", t), "for": fr, "labels": {"severity": sev},
                      "annotations": {"summary": summary.replace("{t}", t)}})
    return to_yaml({"groups": [{"name": a.group, "rules": rules}]})


DUR = re.compile(r"^(\d+(ms|s|m|h|d|w|y))+$")


@tool("prom-rules-lint", "obs", "Check Prometheus rule files: for, severity, summary, names, durations, duplicates",
      arg("files", nargs="+"), example="dtk prom-rules-lint rules/*.yml")
def prom_rules_lint(a):
    warn = []
    for f in a.files:
        for doc in load_yaml_docs(read_path(f), f):
            groups = doc.get("groups") if isinstance(doc, dict) else None
            if not groups:
                warn.append(f"{f}: no 'groups' list")
                continue
            for g in groups:
                seen = set()
                gname = g.get("name", "?")
                for r in g.get("rules") or []:
                    name = r.get("alert") or r.get("record")
                    where = f"{f} group {gname} {name}"
                    if not r.get("expr"):
                        warn.append(f"{where}: no expr")
                    if "alert" in r:
                        if name in seen:
                            warn.append(f"{where}: alert name used twice in this group")
                        seen.add(name)
                        if "for" not in r:
                            warn.append(f"{where}: no 'for', so one bad scrape fires it")
                        elif not DUR.match(str(r["for"])):
                            warn.append(f"{where}: 'for: {r['for']}' is not a duration like 5m")
                        if not (r.get("labels") or {}).get("severity"):
                            warn.append(f"{where}: no labels.severity")
                        ann = r.get("annotations") or {}
                        if not (ann.get("summary") or ann.get("description")):
                            warn.append(f"{where}: no summary or description annotation")
                        if not re.match(r"^[A-Z][A-Za-z0-9]+$", str(name)):
                            warn.append(f"{where}: alert names are usually CamelCase")
                    elif "record" in r and str(name).count(":") < 2:
                        warn.append(f"{where}: record names usually look like level:metric:operation")
    if not warn:
        return "No problems found."
    return ("\n".join(warn) + f"\n\n{len(warn)} warnings", 1)


@tool("prom-scrape-gen", "obs", "Write a Prometheus scrape job for fixed targets or for annotated Kubernetes pods",
      arg("job"), arg("targets", nargs="*", help="host:port targets"),
      arg("-i", "--interval", default="30s"), arg("--path", default="/metrics"),
      arg("--https", action="store_true"), arg("--k8s", action="store_true",
                                               help="discover pods with prometheus.io/scrape: 'true'"),
      example="dtk prom-scrape-gen node 10.0.1.10:9100 10.0.1.11:9100")
def prom_scrape_gen(a):
    job = {"job_name": a.job, "scrape_interval": a.interval, "metrics_path": a.path,
           "scheme": "https" if a.https else "http"}
    if a.k8s:
        job["kubernetes_sd_configs"] = [{"role": "pod"}]
        job["relabel_configs"] = [
            {"source_labels": ["__meta_kubernetes_pod_annotation_prometheus_io_scrape"], "action": "keep", "regex": "true"},
            {"source_labels": ["__meta_kubernetes_pod_annotation_prometheus_io_path"], "action": "replace",
             "target_label": "__metrics_path__", "regex": "(.+)"},
            {"source_labels": ["__address__", "__meta_kubernetes_pod_annotation_prometheus_io_port"],
             "action": "replace", "regex": "([^:]+)(?::\\d+)?;(\\d+)", "replacement": "$1:$2",
             "target_label": "__address__"},
            {"source_labels": ["__meta_kubernetes_namespace"], "target_label": "namespace"},
            {"source_labels": ["__meta_kubernetes_pod_name"], "target_label": "pod"},
        ]
    else:
        if not a.targets:
            raise ToolError("give host:port targets, or --k8s")
        job["static_configs"] = [{"targets": a.targets}]
    return to_yaml({"scrape_configs": [job]})


@tool("alertmanager-gen", "obs", "Write an Alertmanager config: route by severity to Slack, email or a webhook",
      arg("-r", "--receiver", choices=["slack", "email", "webhook"], default="slack"),
      arg("--channel", default="#alerts"), arg("--email", default="oncall@example.com"),
      arg("--url", default="http://alert-handler:8080/hook"),
      example="dtk alertmanager-gen -r slack --channel '#ops-alerts' > alertmanager.yml")
def alertmanager_gen(a):
    def receiver(name, channel=None):
        if a.receiver == "slack":
            return {"name": name, "slack_configs": [{"api_url_file": "/etc/alertmanager/slack_webhook",
                                                    "channel": channel or a.channel, "send_resolved": True,
                                                    "title": "{{ .CommonLabels.alertname }} ({{ .Status }})",
                                                    "text": "{{ range .Alerts }}{{ .Annotations.summary }}\n{{ end }}"}]}
        if a.receiver == "email":
            return {"name": name, "email_configs": [{"to": a.email, "send_resolved": True}]}
        return {"name": name, "webhook_configs": [{"url": a.url, "send_resolved": True}]}
    cfg = {"global": {"resolve_timeout": "5m"},
           "route": {"receiver": "default", "group_by": ["alertname", "namespace", "job"], "group_wait": "30s",
                     "group_interval": "5m", "repeat_interval": "4h",
                     "routes": [{"matchers": ['severity="critical"'], "receiver": "critical", "repeat_interval": "1h"}]},
           "inhibit_rules": [{"source_matchers": ['severity="critical"'], "target_matchers": ['severity="warning"'],
                              "equal": ["alertname", "instance"]}],
           "receivers": [receiver("default"), receiver("critical")]}
    note = ""
    if a.receiver == "email":
        cfg["global"].update({"smtp_smarthost": "smtp.example.com:587", "smtp_from": "alertmanager@example.com",
                              "smtp_auth_username": "alertmanager", "smtp_auth_password_file": "/etc/alertmanager/smtp_pass"})
    if a.receiver == "slack":
        note = "\n# put the Slack webhook URL in /etc/alertmanager/slack_webhook (not in this file)"
    return to_yaml(cfg) + note


BURN = [("1h", "5m", 14.4, "page"), ("6h", "30m", 6, "page"), ("1d", "2h", 3, "ticket"), ("3d", "6h", 1, "ticket")]
HOURS = {"m": 1 / 60, "h": 1, "d": 24}


@tool("burn-rate", "obs", "Multi-window burn-rate alert thresholds for an SLO (the SRE workbook method)",
      arg("--slo", type=float, required=True, help="e.g. 99.9"),
      arg("--window", default="30d", help="SLO window, e.g. 30d or 28d"),
      arg("--ratio", default="slo:error_ratio", help="name of your recorded error-ratio series, without the window"),
      example="dtk burn-rate --slo 99.9")
def burn_rate(a):
    if not 0 < a.slo < 100:
        raise ToolError("--slo must be between 0 and 100")
    m = re.fullmatch(r"(\d+)d", a.window)
    if not m:
        raise ToolError("--window like 30d")
    days = int(m[1])
    budget = 1 - a.slo / 100
    rows, exprs = [], []
    for long_w, short_w, burn, kind in BURN:
        hours = int(long_w[:-1]) * HOURS[long_w[-1]]
        spent = burn * hours / (days * 24) * 100
        thr = burn * budget
        rows.append((kind, long_w, short_w, f"{burn:g}x", f"{thr:.5g}", f"{spent:.1f}%"))
        exprs.append(f"({a.ratio}_rate{long_w} > {thr:.5g} and {a.ratio}_rate{short_w} > {thr:.5g})  # {kind}")
    return (table(rows, ["Action", "Long window", "Short window", "Burn rate", "Error ratio above", "Budget spent"])
            + "\n\nAlert expressions (one per line, join with 'or'):\n" + "\n".join(exprs))


# -------------------------------------------------------------- logs

LEVEL_KEYS = ("level", "lvl", "severity", "log.level", "loglevel")
MSG_KEYS = ("msg", "message", "event", "log")
TIME_KEYS = ("time", "ts", "timestamp", "@timestamp", "t")
RANK = {"trace": 0, "debug": 1, "info": 2, "notice": 2, "warn": 3, "warning": 3, "error": 4, "err": 4,
        "critical": 5, "crit": 5, "fatal": 5, "panic": 5}


def _first(d, keys):
    for k in keys:
        if k in d:
            return d[k]
    return None


@tool("log-json", "obs", "Read JSON-lines logs as readable text, filtered by level, text or field",
      arg("file", nargs="?", help="log file or '-' for stdin"),
      arg("-l", "--level", help="minimum level, e.g. warn"), arg("-g", "--grep", help="text to look for"),
      arg("-w", "--where", action="append", default=[], help="KEY=VALUE filter (repeatable)"),
      arg("-f", "--fields", help="comma list of extra fields to show"),
      arg("--keep-other", action="store_true", help="also print lines that are not JSON"),
      example="kubectl logs deploy/api | dtk log-json -l warn -f trace_id,path")
def log_json(a):
    minimum = RANK.get(a.level.lower(), None) if a.level else None
    if a.level and minimum is None:
        raise ToolError(f"unknown level '{a.level}'")
    wheres = [w.split("=", 1) for w in a.where]
    out, shown, total = [], 0, 0
    for line in read_path(a.file).splitlines():
        if not line.strip():
            continue
        total += 1
        try:
            d = json.loads(line)
            if not isinstance(d, dict):
                raise ValueError
        except ValueError:
            if a.keep_other and (not a.grep or a.grep in line):
                out.append(line)
            continue
        lv = str(_first(d, LEVEL_KEYS) or "").lower()
        if minimum is not None and RANK.get(lv, 2) < minimum:
            continue
        if any(len(w) != 2 or str(d.get(w[0])) != w[1] for w in wheres):
            continue
        if a.grep and a.grep not in line:
            continue
        shown += 1
        parts = [str(_first(d, TIME_KEYS) or "-"), (lv or "-").upper().ljust(5), str(_first(d, MSG_KEYS) or "")]
        if a.fields:
            parts += [f"{k}={json.dumps(d.get(k)) if not isinstance(d.get(k), str) else d.get(k)}"
                      for k in a.fields.split(",") if k in d]
        out.append("  ".join(parts))
    out.append(f"\n{shown} of {total} lines shown")
    return "\n".join(out)


TS_PATTERNS = [
    (re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}):(\d{2}):(\d{2})"), lambda m: datetime(
        *map(int, m[1].split("-")), int(m[2]), int(m[3]), int(m[4]))),
    (re.compile(r"\[(\d{2})/([A-Z][a-z]{2})/(\d{4}):(\d{2}):(\d{2}):(\d{2})"), lambda m: datetime(
        int(m[3]), MONTHS[m[2]], int(m[1]), int(m[4]), int(m[5]), int(m[6]))),
    (re.compile(r"^([A-Z][a-z]{2}) +(\d{1,2}) (\d{2}):(\d{2}):(\d{2})"), lambda m: datetime(
        datetime.now().year, MONTHS[m[1]], int(m[2]), int(m[3]), int(m[4]), int(m[5]))),
]
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def line_time(line):
    for rx, fn in TS_PATTERNS:
        m = rx.search(line)
        if m:
            try:
                return fn(m)
            except (KeyError, ValueError):
                return None
    return None


@tool("log-time-hist", "obs", "Count log lines per minute or hour and draw bars, to spot spikes",
      arg("file", nargs="?"), arg("-b", "--bucket", choices=["minute", "10min", "hour", "day"], default="minute"),
      arg("-g", "--grep", help="only count lines with this text, e.g. ERROR"),
      example="dtk log-time-hist /var/log/nginx/access.log -b 10min -g ' 502 '")
def log_time_hist(a):
    counts = collections.Counter()
    for line in read_path(a.file).splitlines():
        if a.grep and a.grep not in line:
            continue
        t = line_time(line)
        if not t:
            continue
        if a.bucket == "minute":
            k = t.strftime("%Y-%m-%d %H:%M")
        elif a.bucket == "10min":
            k = t.strftime("%Y-%m-%d %H:") + f"{t.minute // 10}0"
        elif a.bucket == "hour":
            k = t.strftime("%Y-%m-%d %H:00")
        else:
            k = t.strftime("%Y-%m-%d")
        counts[k] += 1
    if not counts:
        raise ToolError("no timestamps found (ISO, nginx or syslog style)")
    top = max(counts.values())
    w = len(str(top))
    return "\n".join(f"{k}  {str(v).rjust(w)}  {'#' * max(1, round(v / top * 50))}" for k, v in sorted(counts.items()))


def _when(text):
    text = text.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%H:%M:%S", "%H:%M"):
        try:
            d = datetime.strptime(text, fmt)
            return d if d.year != 1900 else d.time()
        except ValueError:
            pass
    raise ToolError(f"cannot read '{text}' (use 2026-12-29 10:00 or 10:00)")


@tool("log-between", "obs", "Print only the log lines between two times (stack traces stay with their line)",
      arg("file"), arg("start"), arg("end"),
      example="dtk log-between app.log '2026-12-29 10:00' '2026-12-29 10:15'")
def log_between(a):
    s, e = _when(a.start), _when(a.end)
    out, inside = [], False
    for line in read_path(a.file).splitlines():
        t = line_time(line)
        if t:
            v = t.time() if not isinstance(s, datetime) else t
            inside = s <= v <= e
        if inside:
            out.append(line)
    return ("\n".join(out), 0) if out else ("No lines in that time range.", 1)


@tool("grafana-dashboard-gen", "obs", "Write a Grafana dashboard JSON from titles and PromQL queries",
      arg("title"), arg("-p", "--panel", action="append", required=True, metavar="TITLE=PROMQL",
                        help="one panel (repeatable)"),
      arg("--uid", help="dashboard uid (default from the title)"),
      example="dtk grafana-dashboard-gen API -p 'Requests=sum(rate(http_requests_total[5m]))' -p 'p95=histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))'")
def grafana_dashboard_gen(a):
    panels = []
    for i, p in enumerate(a.panel):
        if "=" not in p:
            raise ToolError(f"'{p}' should be TITLE=PROMQL")
        title, expr = p.split("=", 1)
        panels.append({"id": i + 1, "type": "timeseries", "title": title.strip(),
                       "gridPos": {"h": 8, "w": 12, "x": (i % 2) * 12, "y": (i // 2) * 8},
                       "datasource": {"type": "prometheus", "uid": "${datasource}"},
                       "targets": [{"refId": "A", "expr": expr.strip(), "legendFormat": "__auto"}],
                       "fieldConfig": {"defaults": {}, "overrides": []}, "options": {}})
    uid = a.uid or re.sub(r"[^a-z0-9-]", "-", a.title.lower())[:40]
    dash = {"uid": uid, "title": a.title, "schemaVersion": 39, "version": 1, "time": {"from": "now-6h", "to": "now"},
            "refresh": "30s", "tags": ["dtk"], "panels": panels,
            "templating": {"list": [{"name": "datasource", "type": "datasource", "query": "prometheus"}]}}
    return json.dumps(dash, indent=2)


SAMPLE = re.compile(r"^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{[^}]*\})?\s+(\S+)")


@tool("metrics-parse", "obs", "Read Prometheus /metrics output: metric names, types and series counts (cardinality)",
      arg("file", nargs="?", help="saved output, or '-' (e.g. curl -s host:9100/metrics | dtk metrics-parse -)"),
      arg("-g", "--grep"), arg("-n", "--top", type=int, default=25),
      example="curl -s localhost:9100/metrics | dtk metrics-parse - -g node_disk")
def metrics_parse(a):
    types, helps, series = {}, {}, collections.Counter()
    for line in read_path(a.file).splitlines():
        if line.startswith("# TYPE "):
            p = line.split()
            if len(p) >= 4:
                types[p[2]] = p[3]
        elif line.startswith("# HELP "):
            p = line.split(None, 3)
            if len(p) >= 4:
                helps[p[2]] = p[3]
        elif line and not line.startswith("#"):
            m = SAMPLE.match(line)
            if m:
                name = m[1]
                base = re.sub(r"_(bucket|sum|count|total|created)$", "", name)
                series[base if base in types else name] += 1
    if not series:
        raise ToolError("no metrics found")
    items = [(n, c) for n, c in series.most_common() if not a.grep or a.grep in n]
    rows = [(n, types.get(n, "untyped"), c, (helps.get(n, "")[:50])) for n, c in items[:a.top]]
    return (table(rows, ["Metric", "Type", "Series", "Help"])
            + f"\n\n{len(series)} metrics, {sum(series.values()):,} series in total")


LOGFMT = re.compile(r'([\w.\-/@]+)=("(?:[^"\\]|\\.)*"|\S*)')


@tool("logfmt2json", "obs", "Convert logfmt lines (key=value key2=\"two words\") to JSON lines",
      arg("file", nargs="?"), example="dtk logfmt2json app.log | dtk log-json - -l error")
def logfmt2json(a):
    out = []
    for line in read_path(a.file).splitlines():
        if not line.strip():
            continue
        d = {}
        for k, v in LOGFMT.findall(line):
            d[k] = json.loads(v) if v.startswith('"') else v
        out.append(json.dumps(d if d else {"msg": line}, ensure_ascii=False))
    return "\n".join(out)


SYSLOG = re.compile(r"^(?P<time>[A-Z][a-z]{2} +\d{1,2} \d{2}:\d{2}:\d{2}|\d{4}-\d{2}-\d{2}T\S+) (?P<host>\S+) "
                    r"(?P<prog>[^:\[\s]+)(?:\[(?P<pid>\d+)\])?: (?P<msg>.*)$")


@tool("syslog-parse", "obs", "Split syslog lines into time, host, program and message; count by program",
      arg("file", nargs="?"), arg("--json", action="store_true", help="print each line as JSON instead"),
      arg("-n", "--top", type=int, default=15),
      example="dtk syslog-parse /var/log/syslog")
def syslog_parse(a):
    progs, hosts = collections.Counter(), collections.Counter()
    out, n, skipped = [], 0, 0
    for line in read_path(a.file).splitlines():
        m = SYSLOG.match(line)
        if not m:
            skipped += 1
            continue
        n += 1
        progs[m["prog"]] += 1
        hosts[m["host"]] += 1
        if a.json:
            out.append(json.dumps({k: v for k, v in m.groupdict().items() if v is not None}))
    if not n:
        raise ToolError("no syslog lines found")
    if a.json:
        return "\n".join(out)
    res = [f"{n:,} lines from {len(hosts)} hosts" + (f" ({skipped} not syslog)" if skipped else ""), "",
           table(progs.most_common(a.top), ["Program", "Lines"])]
    return "\n".join(res)


@tool("blackbox-gen", "obs", "Write blackbox-exporter checks for URLs plus the Prometheus job that runs them",
      arg("urls", nargs="+"), arg("--exporter", default="blackbox-exporter:9115"),
      example="dtk blackbox-gen https://example.com https://api.example.com/health")
def blackbox_gen(a):
    module = {"modules": {"http_2xx": {"prober": "http", "timeout": "10s",
                                       "http": {"preferred_ip_protocol": "ip4", "follow_redirects": True,
                                                "valid_status_codes": []}}}}
    job = {"scrape_configs": [{"job_name": "blackbox-http", "metrics_path": "/probe",
                               "params": {"module": ["http_2xx"]},
                               "static_configs": [{"targets": a.urls}],
                               "relabel_configs": [
                                   {"source_labels": ["__address__"], "target_label": "__param_target"},
                                   {"source_labels": ["__param_target"], "target_label": "instance"},
                                   {"target_label": "__address__", "replacement": a.exporter}]}]}
    return ("# blackbox.yml\n" + to_yaml(module) + "\n\n# prometheus.yml (add to scrape_configs)\n" + to_yaml(job)
            + "\n\n# alert on: probe_success == 0, and see 'dtk prom-rule-gen cert-expiry'")


@tool("healthcheck-script", "obs", "Write a bash health-check script for URLs, ports, disks and services (cron friendly)",
      arg("--url", action="append", default=[]), arg("--port", action="append", default=[], metavar="HOST:PORT"),
      arg("--disk", action="append", default=[], metavar="PATH:MAX_PERCENT"),
      arg("--service", action="append", default=[], help="systemd unit that must be active"),
      example="dtk healthcheck-script --url https://example.com/health --port db:5432 --disk /:85 --service nginx > check.sh")
def healthcheck_script(a):
    if not (a.url or a.port or a.disk or a.service):
        raise ToolError("give at least one --url, --port, --disk or --service")
    q = lambda s: "'" + s.replace("'", "'\\''") + "'"  # noqa: E731
    lines = ["#!/usr/bin/env bash", "# made with dtk healthcheck-script; exits 1 if any check fails",
             "set -u", "fail=0", 'ok()  { printf "OK    %s\\n" "$1"; }', 'bad() { printf "FAIL  %s\\n" "$1"; fail=1; }', ""]
    for u in a.url:
        lines.append(f'code=$(curl -s -o /dev/null -w "%{{http_code}}" --max-time 10 {q(u)}); '
                     f'[[ "$code" =~ ^2|^3 ]] && ok {q("url " + u)}" $code" || bad {q("url " + u)}" $code"')
    for p in a.port:
        if ":" not in p:
            raise ToolError(f"--port {p} should be HOST:PORT")
        h, pt = p.rsplit(":", 1)
        lines.append(f"timeout 5 bash -c {q(f'</dev/tcp/{h}/{pt}')} 2>/dev/null && ok {q('port ' + p)} || bad {q('port ' + p)}")
    for d in a.disk:
        path, _, mx = d.rpartition(":")
        if not path or not mx.isdigit():
            raise ToolError(f"--disk {d} should be PATH:MAX_PERCENT")
        lines.append(f"use=$(df -P {q(path)} | awk 'NR==2 {{gsub(\"%\",\"\",$5); print $5}}'); "
                     f"[ \"${{use:-100}}\" -lt {mx} ] && ok {q('disk ' + path)}\" ${{use}}%\" || bad {q('disk ' + path)}\" ${{use}}%\"")
    for s in a.service:
        lines.append(f"systemctl is-active --quiet {q(s)} && ok {q('service ' + s)} || bad {q('service ' + s)}")
    lines += ["", "exit $fail"]
    return "\n".join(lines)
