"""More Kubernetes tools (12)."""
import collections
import json
import os
import re

from ..core import ToolError, arg, kv, load_json, read_path, table, to_yaml, tool
from .data import walk
from .k8s import _docs, cpu_cores, mem_bytes

NS = arg("-n", "--namespace", default="default")


def _meta(name, ns, **extra):
    m = {"name": name, "namespace": ns, "labels": {"app.kubernetes.io/name": name}}
    m.update(extra)
    return m


@tool("k8s-pdb-gen", "k8s", "Write a PodDisruptionBudget so drains and upgrades keep enough pods up",
      arg("app"), NS, arg("--min-available", help="e.g. 2 or 50%%"), arg("--max-unavailable", default="1"),
      example="dtk k8s-pdb-gen api --max-unavailable 1")
def k8s_pdb_gen(a):
    spec = {"selector": {"matchLabels": {"app.kubernetes.io/name": a.app}}}
    if a.min_available:
        spec["minAvailable"] = int(a.min_available) if a.min_available.isdigit() else a.min_available
    else:
        spec["maxUnavailable"] = int(a.max_unavailable) if a.max_unavailable.isdigit() else a.max_unavailable
    return to_yaml({"apiVersion": "policy/v1", "kind": "PodDisruptionBudget", "metadata": _meta(a.app, a.namespace),
                    "spec": spec})


@tool("k8s-rbac-gen", "k8s", "Write a ServiceAccount, Role and RoleBinding with only the access you list",
      arg("name"), NS, arg("-r", "--rule", action="append", required=True, metavar="VERBS:RESOURCES",
                           help="e.g. get,list,watch:pods,services (repeatable; apps/ prefix for deployments)"),
      arg("--cluster", action="store_true", help="ClusterRole and ClusterRoleBinding instead"),
      example="dtk k8s-rbac-gen ci-deployer -n shop -r get,list,watch:pods -r get,patch,update:apps/deployments")
def k8s_rbac_gen(a):
    rules = []
    for r in a.rule:
        if ":" not in r:
            raise ToolError(f"'{r}' should be VERBS:RESOURCES")
        verbs, res = r.split(":", 1)
        groups = collections.OrderedDict()
        for x in res.split(","):
            g, _, rname = x.rpartition("/")
            groups.setdefault(g, []).append(rname)
        for g, names in groups.items():
            rules.append({"apiGroups": [g], "resources": names, "verbs": verbs.split(",")})
        if "*" in verbs:
            rules[-1]["# note"] = "avoid '*' verbs"
    kind = "ClusterRole" if a.cluster else "Role"
    role_meta = {"name": a.name} if a.cluster else {"name": a.name, "namespace": a.namespace}
    docs = [{"apiVersion": "v1", "kind": "ServiceAccount", "metadata": {"name": a.name, "namespace": a.namespace}},
            {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": kind, "metadata": role_meta,
             "rules": [{k: v for k, v in r.items() if not k.startswith("#")} for r in rules]},
            {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": kind + "Binding", "metadata": role_meta,
             "subjects": [{"kind": "ServiceAccount", "name": a.name, "namespace": a.namespace}],
             "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": kind, "name": a.name}}]
    return "\n---\n".join(to_yaml(d) for d in docs) + (
        f"\n# test: kubectl auth can-i --list --as=system:serviceaccount:{a.namespace}:{a.name}")


@tool("k8s-pvc-gen", "k8s", "Write a PersistentVolumeClaim", arg("name"), arg("size", help="e.g. 20Gi"), NS,
      arg("--class", dest="cls", help="storageClassName"), arg("--mode", default="ReadWriteOnce",
                                                                choices=["ReadWriteOnce", "ReadWriteMany", "ReadOnlyMany", "ReadWriteOncePod"]),
      example="dtk k8s-pvc-gen pg-data 50Gi --class gp3")
def k8s_pvc_gen(a):
    mem_bytes(a.size)
    spec = {"accessModes": [a.mode], "resources": {"requests": {"storage": a.size}}}
    if a.cls:
        spec["storageClassName"] = a.cls
    return to_yaml({"apiVersion": "v1", "kind": "PersistentVolumeClaim", "metadata": _meta(a.name, a.namespace),
                    "spec": spec})


@tool("k8s-job-gen", "k8s", "Write a one-off Job (migrations, backfills) that cleans itself up",
      arg("name"), arg("image"), arg("--cmd", help="command, quoted"), NS,
      arg("--retries", type=int, default=2), arg("--timeout", type=int, default=1800, help="seconds"),
      example="dtk k8s-job-gen migrate ghcr.io/me/api:1.4.0 --cmd 'python manage.py migrate'")
def k8s_job_gen(a):
    import shlex
    c = {"name": a.name, "image": a.image,
         "resources": {"requests": {"cpu": "100m", "memory": "128Mi"}, "limits": {"memory": "512Mi"}},
         "securityContext": {"runAsNonRoot": True, "allowPrivilegeEscalation": False}}
    if a.cmd:
        c["command"] = shlex.split(a.cmd)
    return to_yaml({"apiVersion": "batch/v1", "kind": "Job", "metadata": _meta(a.name, a.namespace),
                    "spec": {"backoffLimit": a.retries, "activeDeadlineSeconds": a.timeout,
                             "ttlSecondsAfterFinished": 86400,
                             "template": {"spec": {"restartPolicy": "Never", "containers": [c]}}}})


@tool("k8s-statefulset-gen", "k8s", "Write a StatefulSet with a headless Service and per-pod storage",
      arg("name"), arg("image"), arg("-p", "--port", type=int, default=5432), arg("-r", "--replicas", type=int, default=3),
      arg("--size", default="10Gi"), arg("--mount", default="/data"), NS,
      example="dtk k8s-statefulset-gen redis redis:7.4 -p 6379 --size 5Gi")
def k8s_statefulset_gen(a):
    labels = {"app.kubernetes.io/name": a.name}
    svc = {"apiVersion": "v1", "kind": "Service", "metadata": _meta(a.name, a.namespace),
           "spec": {"clusterIP": "None", "selector": labels, "ports": [{"name": "main", "port": a.port}]}}
    sts = {"apiVersion": "apps/v1", "kind": "StatefulSet", "metadata": _meta(a.name, a.namespace),
           "spec": {"serviceName": a.name, "replicas": a.replicas, "selector": {"matchLabels": labels},
                    "template": {"metadata": {"labels": labels}, "spec": {
                        "terminationGracePeriodSeconds": 30,
                        "containers": [{"name": a.name, "image": a.image, "ports": [{"name": "main", "containerPort": a.port}],
                                        "volumeMounts": [{"name": "data", "mountPath": a.mount}],
                                        "readinessProbe": {"tcpSocket": {"port": "main"}, "periodSeconds": 10},
                                        "resources": {"requests": {"cpu": "250m", "memory": "512Mi"},
                                                      "limits": {"memory": "1Gi"}}}]}},
                    "volumeClaimTemplates": [{"metadata": {"name": "data"}, "spec": {
                        "accessModes": ["ReadWriteOnce"], "resources": {"requests": {"storage": a.size}}}}]}}
    return to_yaml(svc) + "\n---\n" + to_yaml(sts)


@tool("k8s-quota-gen", "k8s", "Write a ResourceQuota and LimitRange for a team namespace",
      arg("namespace"), arg("--cpu", default="8", help="total CPU requests"), arg("--memory", default="16Gi"),
      arg("--pods", type=int, default=50), arg("--default-cpu", default="100m"), arg("--default-memory", default="128Mi"),
      example="dtk k8s-quota-gen team-a --cpu 16 --memory 32Gi --pods 100")
def k8s_quota_gen(a):
    cpu_cores(a.cpu)
    mem_bytes(a.memory)
    q = {"apiVersion": "v1", "kind": "ResourceQuota", "metadata": {"name": "quota", "namespace": a.namespace},
         "spec": {"hard": {"requests.cpu": a.cpu, "requests.memory": a.memory, "limits.memory": a.memory,
                           "pods": a.pods, "persistentvolumeclaims": 20, "services.loadbalancers": 2}}}
    lr = {"apiVersion": "v1", "kind": "LimitRange", "metadata": {"name": "defaults", "namespace": a.namespace},
          "spec": {"limits": [{"type": "Container", "defaultRequest": {"cpu": a.default_cpu, "memory": a.default_memory},
                               "default": {"memory": a.default_memory}}]}}
    return to_yaml(q) + "\n---\n" + to_yaml(lr)


@tool("k8s-split", "k8s", "Split a multi-document YAML into one file per object (kind-name.yaml)",
      arg("file"), arg("-o", "--out", default="split"), example="helm template api ./chart | dtk k8s-split - -o rendered/")
def k8s_split(a):
    text = read_path(a.file)
    chunks = re.split(r"(?m)^---\s*$", text)
    from ..core import load_yaml_docs
    os.makedirs(a.out, exist_ok=True)
    made = []
    for ch in chunks:
        docs = load_yaml_docs(ch, a.file)
        if not docs or not isinstance(docs[0], dict):
            continue
        d = docs[0]
        name = f"{d.get('kind', 'object').lower()}-{(d.get('metadata') or {}).get('name', 'unnamed')}"
        name = re.sub(r"[^a-z0-9.-]", "-", name.lower())
        p = os.path.join(a.out, name + ".yaml")
        n = 2
        while p in made:
            p = os.path.join(a.out, f"{name}-{n}.yaml")
            n += 1
        with open(p, "w") as fh:
            fh.write(ch.strip("\n") + "\n")
        made.append(p)
    if not made:
        raise ToolError("no Kubernetes objects found")
    return f"Wrote {len(made)} files:\n" + "\n".join("  " + m for m in made)


def _index(files):
    out = {}
    for _, d in _docs(files):
        m = d.get("metadata") or {}
        out[f"{d.get('kind')}/{m.get('namespace', '-')}/{m.get('name')}"] = d
    return out


@tool("k8s-diff", "k8s", "Compare two sets of manifests: objects added, removed, and fields changed",
      arg("old", nargs="+", help="old files, then --new and the new files"),
      arg("--new", nargs="+", required=True), example="dtk k8s-diff old/*.yaml --new new/*.yaml")
def k8s_diff(a):
    old, new = _index(a.old), _index(a.new)
    out = []
    for k in sorted(set(old) | set(new)):
        if k not in new:
            out.append(f"- {k}")
        elif k not in old:
            out.append(f"+ {k}")
        else:
            o = dict((p, v) for p, _, v in walk(old[k]))
            n = dict((p, v) for p, _, v in walk(new[k]))
            ch = [p for p in sorted(set(o) | set(n)) if o.get(p) != n.get(p) and not p.startswith("metadata.annotations")]
            if ch:
                out.append(f"~ {k}")
                out += [f"    {p}: {o.get(p, '(none)')} -> {n.get(p, '(none)')}" for p in ch[:30]]
    return ("\n".join(out), 1) if out else ("No differences.", 0)


@tool("k8s-label-check", "k8s", "Check every object has the labels your team requires",
      arg("files", nargs="+"),
      arg("-l", "--labels", default="app.kubernetes.io/name,app.kubernetes.io/part-of,team",
          help="comma list of required labels"),
      example="dtk k8s-label-check k8s/*.yaml -l app.kubernetes.io/name,team,env")
def k8s_label_check(a):
    need = [x for x in a.labels.split(",") if x]
    warn = []
    for f, d in _docs(a.files):
        labels = (d.get("metadata") or {}).get("labels") or {}
        missing = [x for x in need if x not in labels]
        tmpl = ((d.get("spec") or {}).get("template") or {}).get("metadata", {}).get("labels")
        ref = f"{d.get('kind')}/{(d.get('metadata') or {}).get('name')}"
        if missing:
            warn.append(f"{ref}: missing {', '.join(missing)}")
        if tmpl is not None:
            tm = [x for x in need if x not in tmpl]
            if tm:
                warn.append(f"{ref}: pod template missing {', '.join(tm)}")
    return ("\n".join(warn), 1) if warn else ("Every object has the required labels.", 0)


DEPRECATED = {
    ("extensions/v1beta1", "Deployment"): ("apps/v1", "1.16"), ("extensions/v1beta1", "DaemonSet"): ("apps/v1", "1.16"),
    ("extensions/v1beta1", "ReplicaSet"): ("apps/v1", "1.16"), ("apps/v1beta1", "*"): ("apps/v1", "1.16"),
    ("apps/v1beta2", "*"): ("apps/v1", "1.16"), ("extensions/v1beta1", "NetworkPolicy"): ("networking.k8s.io/v1", "1.16"),
    ("extensions/v1beta1", "Ingress"): ("networking.k8s.io/v1", "1.22"), ("networking.k8s.io/v1beta1", "*"): ("networking.k8s.io/v1", "1.22"),
    ("rbac.authorization.k8s.io/v1beta1", "*"): ("rbac.authorization.k8s.io/v1", "1.22"),
    ("apiextensions.k8s.io/v1beta1", "*"): ("apiextensions.k8s.io/v1", "1.22"),
    ("admissionregistration.k8s.io/v1beta1", "*"): ("admissionregistration.k8s.io/v1", "1.22"),
    ("certificates.k8s.io/v1beta1", "*"): ("certificates.k8s.io/v1", "1.22"),
    ("storage.k8s.io/v1beta1", "CSIDriver"): ("storage.k8s.io/v1", "1.22"),
    ("scheduling.k8s.io/v1beta1", "*"): ("scheduling.k8s.io/v1", "1.22"),
    ("batch/v1beta1", "CronJob"): ("batch/v1", "1.25"), ("discovery.k8s.io/v1beta1", "*"): ("discovery.k8s.io/v1", "1.25"),
    ("events.k8s.io/v1beta1", "*"): ("events.k8s.io/v1", "1.25"), ("policy/v1beta1", "PodDisruptionBudget"): ("policy/v1", "1.25"),
    ("policy/v1beta1", "PodSecurityPolicy"): ("Pod Security Admission (no replacement object)", "1.25"),
    ("autoscaling/v2beta1", "*"): ("autoscaling/v2", "1.25"), ("node.k8s.io/v1beta1", "*"): ("node.k8s.io/v1", "1.25"),
    ("autoscaling/v2beta2", "*"): ("autoscaling/v2", "1.26"), ("flowcontrol.apiserver.k8s.io/v1beta1", "*"): ("flowcontrol.apiserver.k8s.io/v1", "1.26"),
    ("storage.k8s.io/v1beta1", "CSIStorageCapacity"): ("storage.k8s.io/v1", "1.27"),
    ("flowcontrol.apiserver.k8s.io/v1beta2", "*"): ("flowcontrol.apiserver.k8s.io/v1", "1.29"),
    ("flowcontrol.apiserver.k8s.io/v1beta3", "*"): ("flowcontrol.apiserver.k8s.io/v1", "1.32"),
}


@tool("k8s-deprecations", "k8s", "Find manifests that use API versions removed in newer Kubernetes releases",
      arg("files", nargs="+"), arg("--target", default="1.32", help="Kubernetes version you upgrade to"),
      example="dtk k8s-deprecations k8s/*.yaml --target 1.31")
def k8s_deprecations(a):
    tv = tuple(int(x) for x in a.target.split(".")[:2])
    hits = []
    for f, d in _docs(a.files):
        av, kind = d.get("apiVersion"), d.get("kind")
        rule = DEPRECATED.get((av, kind)) or DEPRECATED.get((av, "*"))
        if rule:
            new, removed = rule
            gone = tuple(int(x) for x in removed.split(".")) <= tv
            hits.append((f"{kind}/{(d.get('metadata') or {}).get('name')}", av, new, removed,
                         "BREAKS" if gone else "warn"))
    if not hits:
        return f"No removed API versions found for Kubernetes {a.target}."
    bad = any(h[4] == "BREAKS" for h in hits)
    return (table(hits, ["Object", "Uses", "Use instead", "Removed in", f"On {a.target}"]), 1 if bad else 0)


@tool("k8s-events-summary", "k8s", "Group 'kubectl get events -o json' by reason and object, warnings first",
      arg("file", nargs="?"), arg("-n", "--top", type=int, default=20),
      example="kubectl get events -A -o json | dtk k8s-events-summary -")
def k8s_events_summary(a):
    data = load_json(read_path(a.file), "events")
    items = data.get("items", data if isinstance(data, list) else [])
    groups = collections.Counter()
    sample = {}
    for e in items:
        obj = e.get("involvedObject") or e.get("regarding") or {}
        key = (e.get("type", "Normal"), e.get("reason", "?"), f"{obj.get('kind')}/{obj.get('namespace', '')}/{obj.get('name')}")
        groups[key] += e.get("count") or (e.get("series") or {}).get("count") or 1
        sample.setdefault(key, (e.get("message") or e.get("note") or "")[:70])
    if not groups:
        return "No events."
    rows = sorted(groups.items(), key=lambda kv_: (kv_[0][0] != "Warning", -kv_[1]))[:a.top]
    return table([(t, r, o, c, sample[(t, r, o)]) for (t, r, o), c in rows], ["Type", "Reason", "Object", "Count", "Message"])


@tool("k8s-pods-summary", "k8s", "From 'kubectl get pods -o json': phases, not-ready pods, restarts and why",
      arg("file", nargs="?"), example="kubectl get pods -A -o json | dtk k8s-pods-summary -")
def k8s_pods_summary(a):
    data = load_json(read_path(a.file), "pods")
    pods = data.get("items", [])
    if not pods:
        return "No pods."
    phases = collections.Counter(p.get("status", {}).get("phase", "?") for p in pods)
    problems = []
    for p in pods:
        md, st = p.get("metadata", {}), p.get("status", {})
        ref = f"{md.get('namespace', '')}/{md.get('name')}"
        for cs in st.get("containerStatuses") or []:
            restarts = cs.get("restartCount", 0)
            waiting = (cs.get("state") or {}).get("waiting") or {}
            last = ((cs.get("lastState") or {}).get("terminated") or {}).get("reason", "")
            if not cs.get("ready") or restarts >= 3 or waiting:
                problems.append((ref, cs.get("name"), "yes" if cs.get("ready") else "no", restarts,
                                 waiting.get("reason") or last or ("not ready" if not cs.get("ready") else "")))
        if st.get("phase") == "Pending" and not st.get("containerStatuses"):
            cond = next((c for c in st.get("conditions") or [] if c.get("type") == "PodScheduled" and c.get("status") == "False"), {})
            problems.append((ref, "-", "no", 0, cond.get("reason", "Pending") + (": " + cond.get("message", "")[:40] if cond else "")))
    out = [f"{len(pods)} pods: " + ", ".join(f"{v} {k}" for k, v in phases.most_common())]
    if problems:
        problems.sort(key=lambda r: -r[3])
        out += ["", table(problems, ["Pod", "Container", "Ready", "Restarts", "Reason"])]
        return ("\n".join(out), 1)
    out.append("All containers are ready.")
    return "\n".join(out)
