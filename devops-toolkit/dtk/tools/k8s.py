"""Kubernetes tools (13 here, plus kubectl-cheats in cheats.py)."""
import base64
import re

from ..core import ToolError, arg, human_bytes, kv, load_yaml_docs, read_path, table, to_yaml, tool
from .data import parse_env

MEM = {"": 1, "k": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "P": 1e15, "E": 1e18,
       "Ki": 2**10, "Mi": 2**20, "Gi": 2**30, "Ti": 2**40, "Pi": 2**50, "Ei": 2**60}


def cpu_cores(q):
    q = str(q).strip()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(m|u|n)?", q)
    if not m:
        raise ToolError(f"'{q}' is not a CPU quantity (try 250m or 0.5)")
    return float(m[1]) / {None: 1, "m": 1e3, "u": 1e6, "n": 1e9}[m[2]]


def mem_bytes(q):
    q = str(q).strip()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(e\d+)?\s*([kMGTPE]i?|Ki)?", q)
    if not m:
        raise ToolError(f"'{q}' is not a memory quantity (try 512Mi or 1G)")
    v = float(m[1]) * (10 ** int(m[2][1:]) if m[2] else 1)
    return v * MEM[m[3] or ""]


def fmt_cpu(c):
    if not c:
        return "-"
    return f"{c * 1000:g}m" if c < 1 else f"{c:g}"


def fmt_mem(b):
    if not b:
        return "-"
    for u in ("Gi", "Mi", "Ki"):
        if b >= MEM[u]:
            v = b / MEM[u]
            return f"{v:.0f}{u}" if v == int(v) else f"{v:.2f}{u}"
    return f"{b:.0f}"


@tool("k8s-units", "k8s", "Convert CPU and memory quantities and total them across replicas",
      arg("-c", "--cpu", help="e.g. 250m or 1.5"), arg("-m", "--memory", help="e.g. 512Mi or 2G"),
      arg("-r", "--replicas", type=int, default=1),
      example="dtk k8s-units -c 250m -m 768Mi -r 6")
def k8s_units(a):
    if not a.cpu and not a.memory:
        raise ToolError("give --cpu and/or --memory")
    rows = []
    if a.cpu:
        c = cpu_cores(a.cpu)
        rows += [("CPU per pod", f"{c:g} cores = {c * 1000:g}m"),
                 ("CPU total", f"{c * a.replicas:g} cores = {c * a.replicas * 1000:g}m")]
    if a.memory:
        b = mem_bytes(a.memory)
        rows += [("Memory per pod", f"{b:,.0f} bytes = {b / 2**20:,.1f} Mi = {b / 1e6:,.1f} MB"),
                 ("Memory total", f"{human_bytes(b * a.replicas)} = {b * a.replicas / 1e9:,.2f} GB")]
    return kv(rows)


def _labels(name):
    return {"app.kubernetes.io/name": name}


def _container(a):
    c = {"name": a.name, "image": a.image, "ports": [{"containerPort": a.port, "name": "http"}],
         "resources": {"requests": {"cpu": a.cpu, "memory": a.memory},
                       "limits": {"memory": a.memory}},
         "securityContext": {"runAsNonRoot": True, "allowPrivilegeEscalation": False,
                             "readOnlyRootFilesystem": True, "capabilities": {"drop": ["ALL"]}}}
    if a.health:
        probe = {"httpGet": {"path": a.health, "port": "http"}}
        c["readinessProbe"] = {**probe, "periodSeconds": 10}
        c["livenessProbe"] = {**probe, "initialDelaySeconds": 15, "periodSeconds": 20}
    return c


DEPLOY_ARGS = [
    arg("name"), arg("image"), arg("-p", "--port", type=int, default=8080),
    arg("-r", "--replicas", type=int, default=2), arg("-n", "--namespace", default="default"),
    arg("--cpu", default="100m", help="CPU request"), arg("--memory", default="256Mi", help="memory request and limit"),
    arg("--health", default="/healthz", help="probe path; '' for none"),
]


@tool("k8s-deploy-gen", "k8s", "Write a Deployment and Service with probes, resources and a safe security context",
      *DEPLOY_ARGS, arg("--service-type", default="ClusterIP", choices=["ClusterIP", "NodePort", "LoadBalancer"]),
      example="dtk k8s-deploy-gen api ghcr.io/me/api:1.2.0 -p 8080 -r 3 > api.yaml")
def k8s_deploy_gen(a):
    meta = {"name": a.name, "namespace": a.namespace, "labels": _labels(a.name)}
    dep = {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": meta,
           "spec": {"replicas": a.replicas, "selector": {"matchLabels": _labels(a.name)},
                    "strategy": {"type": "RollingUpdate", "rollingUpdate": {"maxSurge": 1, "maxUnavailable": 0}},
                    "template": {"metadata": {"labels": _labels(a.name)},
                                 "spec": {"containers": [_container(a)]}}}}
    svc = {"apiVersion": "v1", "kind": "Service", "metadata": meta,
           "spec": {"type": a.service_type, "selector": _labels(a.name),
                    "ports": [{"name": "http", "port": 80, "targetPort": "http"}]}}
    return to_yaml(dep) + "\n---\n" + to_yaml(svc)


def _pod_specs(doc):
    """Yield (container, pod_spec) for workloads of any common kind."""
    kind = doc.get("kind", "")
    spec = doc.get("spec") or {}
    if kind == "Pod":
        pod = spec
    elif kind == "CronJob":
        pod = (((spec.get("jobTemplate") or {}).get("spec") or {}).get("template") or {}).get("spec") or {}
    else:
        pod = ((spec.get("template") or {}).get("spec")) or {}
    for c in (pod.get("initContainers") or []) + (pod.get("containers") or []):
        yield c, pod


def _docs(files):
    out = []
    for f in files:
        for d in load_yaml_docs(read_path(f), f):
            if isinstance(d, dict) and d.get("kind") == "List":
                out += [(f, x) for x in d.get("items") or []]
            elif isinstance(d, dict):
                out.append((f, d))
    return out


@tool("k8s-lint", "k8s", "Check manifests for missing limits, probes, pinned tags and risky security settings",
      arg("files", nargs="+"), example="dtk k8s-lint k8s/*.yaml")
def k8s_lint(a):
    warn = []
    for f, d in _docs(a.files):
        ref = f"{d.get('kind')}/{(d.get('metadata') or {}).get('name', '?')}"
        for c, pod in _pod_specs(d):
            where = f"{ref} container {c.get('name')}"
            img = c.get("image", "")
            tag = img.rsplit("/", 1)[-1]
            if "@" not in img and (":" not in tag or tag.endswith(":latest")):
                warn.append(f"{where}: pin an image tag (now '{img}')")
            res = c.get("resources") or {}
            if not (res.get("requests") or {}):
                warn.append(f"{where}: no resource requests")
            if not ((res.get("limits") or {}).get("memory")):
                warn.append(f"{where}: no memory limit")
            if d.get("kind") in ("Deployment", "StatefulSet", "DaemonSet") and c in (pod.get("containers") or []):
                if "readinessProbe" not in c:
                    warn.append(f"{where}: no readinessProbe")
                if "livenessProbe" not in c:
                    warn.append(f"{where}: no livenessProbe")
            sc = {**(pod.get("securityContext") or {}), **(c.get("securityContext") or {})}
            if sc.get("privileged"):
                warn.append(f"{where}: privileged container")
            if not sc.get("runAsNonRoot") and not sc.get("runAsUser"):
                warn.append(f"{where}: set runAsNonRoot: true")
            if sc.get("allowPrivilegeEscalation", True):
                warn.append(f"{where}: set allowPrivilegeEscalation: false")
            for e in c.get("env") or []:
                if re.search(r"PASSWORD|SECRET|TOKEN|API_?KEY", e.get("name", ""), re.I) and "value" in e:
                    warn.append(f"{where}: env {e['name']} is plain text; use a Secret")
        for c, pod in list(_pod_specs(d))[:1]:
            if pod.get("hostNetwork"):
                warn.append(f"{ref}: hostNetwork: true")
            if pod.get("hostPID"):
                warn.append(f"{ref}: hostPID: true")
        if d.get("kind") == "Deployment" and (d.get("spec") or {}).get("replicas", 1) == 1:
            warn.append(f"{ref}: one replica means downtime during node drains")
    if not warn:
        return "No problems found."
    return ("\n".join(warn) + f"\n\n{len(warn)} warnings", 1)


@tool("k8s-secret", "k8s", "Write a Secret manifest from KEY=value pairs or a .env file",
      arg("name"), arg("pairs", nargs="*", help="KEY=value pairs"),
      arg("--from-env", help=".env file to read"), arg("-n", "--namespace", default="default"),
      example="dtk k8s-secret db-creds --from-env .env.prod -n api | kubectl apply -f -")
def k8s_secret(a):
    data = {}
    if a.from_env:
        data.update(parse_env(read_path(a.from_env)))
    for p in a.pairs:
        if "=" not in p:
            raise ToolError(f"'{p}' should be KEY=value")
        k, v = p.split("=", 1)
        data[k] = v
    if not data:
        raise ToolError("give KEY=value pairs or --from-env")
    enc = {k: base64.b64encode(v.encode()).decode() for k, v in data.items()}
    return to_yaml({"apiVersion": "v1", "kind": "Secret", "type": "Opaque",
                    "metadata": {"name": a.name, "namespace": a.namespace}, "data": enc})


@tool("k8s-secret-decode", "k8s", "Decode the data of a Secret (YAML or JSON, e.g. from kubectl get secret -o yaml)",
      arg("src", nargs="?"), example="kubectl get secret db-creds -o yaml | dtk k8s-secret-decode")
def k8s_secret_decode(a):
    out = []
    for _, d in _docs([a.src or "-"]):
        if d.get("kind") != "Secret":
            continue
        out.append(f"# {(d.get('metadata') or {}).get('name', '?')}")
        for k, v in (d.get("data") or {}).items():
            try:
                val = base64.b64decode(str(v)).decode("utf-8")
            except Exception:
                val = "<binary>"
            out.append(f"{k}={val}")
        for k, v in (d.get("stringData") or {}).items():
            out.append(f"{k}={v}")
    if not out:
        raise ToolError("no Secret found in the input")
    return "\n".join(out)


@tool("k8s-cronjob-gen", "k8s", "Write a CronJob manifest", arg("name"), arg("image"),
      arg("schedule", help="cron expression, quoted"), arg("--cmd", help="command to run, quoted"),
      arg("-n", "--namespace", default="default"), arg("--tz", default="Etc/UTC", help="time zone for the schedule"),
      example="dtk k8s-cronjob-gen backup alpine:3.20 '0 2 * * *' --cmd \"sh -c 'echo backup'\"")
def k8s_cronjob_gen(a):
    from .timeutil import parse_cron
    parse_cron(a.schedule)
    c = {"name": a.name, "image": a.image,
         "resources": {"requests": {"cpu": "50m", "memory": "64Mi"}, "limits": {"memory": "256Mi"}},
         "securityContext": {"runAsNonRoot": True, "allowPrivilegeEscalation": False}}
    if a.cmd:
        import shlex
        c["command"] = shlex.split(a.cmd)
    return to_yaml({"apiVersion": "batch/v1", "kind": "CronJob",
                    "metadata": {"name": a.name, "namespace": a.namespace},
                    "spec": {"schedule": a.schedule, "timeZone": a.tz, "concurrencyPolicy": "Forbid",
                             "successfulJobsHistoryLimit": 3, "failedJobsHistoryLimit": 3,
                             "jobTemplate": {"spec": {"backoffLimit": 2, "activeDeadlineSeconds": 3600,
                                                      "template": {"spec": {"restartPolicy": "OnFailure",
                                                                            "containers": [c]}}}}}})


@tool("k8s-ingress-gen", "k8s", "Write an Ingress with TLS for a host and service",
      arg("name"), arg("host"), arg("service"), arg("-p", "--port", type=int, default=80),
      arg("--class", dest="cls", default="nginx"), arg("--issuer", default="letsencrypt",
                                                       help="cert-manager ClusterIssuer; '' for none"),
      arg("-n", "--namespace", default="default"),
      example="dtk k8s-ingress-gen api api.example.com api-svc")
def k8s_ingress_gen(a):
    meta = {"name": a.name, "namespace": a.namespace}
    if a.issuer:
        meta["annotations"] = {"cert-manager.io/cluster-issuer": a.issuer}
    return to_yaml({"apiVersion": "networking.k8s.io/v1", "kind": "Ingress", "metadata": meta,
                    "spec": {"ingressClassName": a.cls,
                             "tls": [{"hosts": [a.host], "secretName": f"{a.name}-tls"}],
                             "rules": [{"host": a.host, "http": {"paths": [
                                 {"path": "/", "pathType": "Prefix",
                                  "backend": {"service": {"name": a.service, "port": {"number": a.port}}}}]}}]}})


@tool("k8s-hpa-gen", "k8s", "Write a HorizontalPodAutoscaler for a Deployment",
      arg("deployment"), arg("--min", type=int, default=2), arg("--max", type=int, default=10),
      arg("--cpu", type=int, default=70, help="target CPU %%"), arg("--memory", type=int, help="target memory %%"),
      arg("-n", "--namespace", default="default"), example="dtk k8s-hpa-gen api --min 3 --max 20 --cpu 60")
def k8s_hpa_gen(a):
    if a.min > a.max:
        raise ToolError("--min is larger than --max")
    metrics = [{"type": "Resource", "resource": {"name": "cpu", "target": {"type": "Utilization", "averageUtilization": a.cpu}}}]
    if a.memory:
        metrics.append({"type": "Resource", "resource": {"name": "memory", "target": {"type": "Utilization", "averageUtilization": a.memory}}})
    return to_yaml({"apiVersion": "autoscaling/v2", "kind": "HorizontalPodAutoscaler",
                    "metadata": {"name": a.deployment, "namespace": a.namespace},
                    "spec": {"scaleTargetRef": {"apiVersion": "apps/v1", "kind": "Deployment", "name": a.deployment},
                             "minReplicas": a.min, "maxReplicas": a.max, "metrics": metrics,
                             "behavior": {"scaleDown": {"stabilizationWindowSeconds": 300}}}})


@tool("k8s-configmap", "k8s", "Write a ConfigMap from a .env file or KEY=value pairs",
      arg("name"), arg("pairs", nargs="*"), arg("--from-env"), arg("-n", "--namespace", default="default"),
      example="dtk k8s-configmap app-config --from-env config.env")
def k8s_configmap(a):
    data = parse_env(read_path(a.from_env)) if a.from_env else {}
    for p in a.pairs:
        if "=" not in p:
            raise ToolError(f"'{p}' should be KEY=value")
        k, v = p.split("=", 1)
        data[k] = v
    if not data:
        raise ToolError("give KEY=value pairs or --from-env")
    return to_yaml({"apiVersion": "v1", "kind": "ConfigMap",
                    "metadata": {"name": a.name, "namespace": a.namespace}, "data": data})


@tool("k8s-capacity", "k8s", "How many pods fit on a node, given its allocatable CPU and memory",
      arg("--node-cpu", required=True, help="allocatable CPU, e.g. 3.92 or 3920m"),
      arg("--node-memory", required=True, help="allocatable memory, e.g. 14Gi"),
      arg("--pod-cpu", required=True), arg("--pod-memory", required=True),
      arg("--max-pods", type=int, default=110), arg("--nodes", type=int, default=1),
      arg("--reserve", type=float, default=10, help="percent kept free for system pods (default 10)"),
      example="dtk k8s-capacity --node-cpu 4 --node-memory 16Gi --pod-cpu 250m --pod-memory 512Mi --nodes 3")
def k8s_capacity(a):
    keep = 1 - a.reserve / 100
    nc, nm = cpu_cores(a.node_cpu) * keep, mem_bytes(a.node_memory) * keep
    pc, pm = cpu_cores(a.pod_cpu), mem_bytes(a.pod_memory)
    by_cpu, by_mem = int(nc // pc) if pc else 10**9, int(nm // pm) if pm else 10**9
    per = min(by_cpu, by_mem, a.max_pods)
    limit = "CPU" if per == by_cpu else ("memory" if per == by_mem else "max pods")
    return kv([("Fit by CPU", by_cpu), ("Fit by memory", by_mem), ("Pods per node", f"{per} (limited by {limit})"),
               (f"Pods on {a.nodes} nodes", per * a.nodes),
               ("Left per node", f"{fmt_cpu(nc - per * pc)} CPU, {fmt_mem(nm - per * pm)} memory")])


@tool("k8s-resources", "k8s", "Total CPU and memory requests and limits across manifests (replicas counted)",
      arg("files", nargs="+"), example="dtk k8s-resources k8s/*.yaml")
def k8s_resources(a):
    rows, tot = [], [0.0, 0.0, 0.0, 0.0]
    for _, d in _docs(a.files):
        reps = (d.get("spec") or {}).get("replicas", 1) if d.get("kind") in ("Deployment", "StatefulSet", "ReplicaSet") else 1
        for c, pod in _pod_specs(d):
            if c in (pod.get("initContainers") or []):
                continue
            res = c.get("resources") or {}
            rq, lm = res.get("requests") or {}, res.get("limits") or {}
            vals = [cpu_cores(rq["cpu"]) if "cpu" in rq else 0, mem_bytes(rq["memory"]) if "memory" in rq else 0,
                    cpu_cores(lm["cpu"]) if "cpu" in lm else 0, mem_bytes(lm["memory"]) if "memory" in lm else 0]
            for i in range(4):
                tot[i] += vals[i] * reps
            rows.append((f"{d.get('kind')}/{(d.get('metadata') or {}).get('name')}", c.get("name"), reps,
                         fmt_cpu(vals[0]), fmt_mem(vals[1]), fmt_cpu(vals[2]) if vals[2] else "-",
                         fmt_mem(vals[3]) if vals[3] else "-"))
    if not rows:
        raise ToolError("no workloads found")
    rows.append(("TOTAL", "", "", fmt_cpu(tot[0]), fmt_mem(tot[1]), fmt_cpu(tot[2]), fmt_mem(tot[3])))
    return table(rows, ["Workload", "Container", "Replicas", "CPU req", "Mem req", "CPU lim", "Mem lim"])


@tool("k8s-images", "k8s", "List every container image used in manifests",
      arg("files", nargs="+"), example="dtk k8s-images k8s/*.yaml")
def k8s_images(a):
    seen = {}
    for _, d in _docs(a.files):
        for c, _ in _pod_specs(d):
            if c.get("image"):
                seen.setdefault(c["image"], []).append(f"{d.get('kind')}/{(d.get('metadata') or {}).get('name')}")
    if not seen:
        raise ToolError("no images found")
    return table(sorted((img, ", ".join(sorted(set(w)))) for img, w in seen.items()), ["Image", "Used by"])


@tool("k8s-netpol-gen", "k8s", "Write NetworkPolicies: deny all by default, then allow one app to reach another",
      arg("-n", "--namespace", default="default"),
      arg("--allow", nargs=3, metavar=("FROM_APP", "TO_APP", "PORT"), action="append", default=[],
          help="allow traffic from pods labelled app=FROM_APP to app=TO_APP on PORT (repeatable)"),
      arg("--allow-dns", action="store_true", default=True),
      example="dtk k8s-netpol-gen -n shop --allow web api 8080 --allow api db 5432")
def k8s_netpol_gen(a):
    docs = [{"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
             "metadata": {"name": "default-deny-all", "namespace": a.namespace},
             "spec": {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]}}]
    if a.allow_dns:
        docs.append({"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
                     "metadata": {"name": "allow-dns", "namespace": a.namespace},
                     "spec": {"podSelector": {}, "policyTypes": ["Egress"],
                              "egress": [{"ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53}]}]}})
    for src, dst, port in a.allow:
        p = {"protocol": "TCP", "port": int(port)}
        docs.append({"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
                     "metadata": {"name": f"allow-{src}-to-{dst}", "namespace": a.namespace},
                     "spec": {"podSelector": {"matchLabels": {"app": dst}}, "policyTypes": ["Ingress"],
                              "ingress": [{"from": [{"podSelector": {"matchLabels": {"app": src}}}], "ports": [p]}]}})
        docs.append({"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
                     "metadata": {"name": f"allow-{src}-egress-{dst}", "namespace": a.namespace},
                     "spec": {"podSelector": {"matchLabels": {"app": src}}, "policyTypes": ["Egress"],
                              "egress": [{"to": [{"podSelector": {"matchLabels": {"app": dst}}}], "ports": [p]}]}})
    return "\n---\n".join(to_yaml(d) for d in docs)
