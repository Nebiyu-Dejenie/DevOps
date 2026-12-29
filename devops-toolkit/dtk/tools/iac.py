"""Terraform, Ansible, Helm, Kustomize and cloud-init tools (14)."""
import collections
import json
import os
import re

from ..core import ToolError, arg, kv, load_json, load_yaml_docs, read_path, table, to_yaml, tool
from .data import walk

# -------------------------------------------------------------- Terraform


@tool("tf-plan-summary", "iac", "Summarise 'terraform show -json' plan output; exit 1 if anything is deleted or replaced",
      arg("file", nargs="?", help="plan JSON file or '-'"),
      example="terraform show -json tfplan | dtk tf-plan-summary -")
def tf_plan_summary(a):
    plan = load_json(read_path(a.file), "plan")
    changes = plan.get("resource_changes") or []
    groups = collections.defaultdict(list)
    for rc in changes:
        acts = (rc.get("change") or {}).get("actions") or []
        if acts == ["no-op"] or acts == ["read"]:
            continue
        kind = "replace" if set(acts) == {"create", "delete"} else ("+".join(acts) or "?")
        groups[kind].append(rc.get("address", "?"))
    order = ["create", "update", "replace", "delete"]
    out = [f"Plan: {len(groups['create'])} to add, {len(groups['update'])} to change, "
           f"{len(groups['replace'])} to replace, {len(groups['delete'])} to destroy"]
    sign = {"create": "+", "update": "~", "replace": "-/+", "delete": "-"}
    for k in order + [k for k in groups if k not in order]:
        if groups.get(k):
            out += ["", f"{k}:"] + [f"  {sign.get(k, '?')} {x}" for x in sorted(groups[k])]
    risky = bool(groups.get("delete") or groups.get("replace"))
    if risky:
        out.append("\nThis plan destroys resources. Read it before you apply.")
    return ("\n".join(out), 1 if risky else 0)


@tool("tf-state-list", "iac", "List resources in a Terraform state file by type and module",
      arg("file", nargs="?", default="terraform.tfstate", help="state JSON (or 'terraform state pull' output via '-')"),
      arg("-t", "--type", help="only this resource type"),
      example="terraform state pull | dtk tf-state-list -")
def tf_state_list(a):
    st = load_json(read_path(a.file), "state")
    rows, types = [], collections.Counter()
    for r in st.get("resources") or []:
        if r.get("mode") == "data":
            continue
        if a.type and r.get("type") != a.type:
            continue
        mod = r.get("module", "")
        base = f"{mod + '.' if mod else ''}{r.get('type')}.{r.get('name')}"
        for inst in r.get("instances") or [{}]:
            key = inst.get("index_key")
            addr = base + (f"[{json.dumps(key)}]" if key is not None else "")
            attrs = inst.get("attributes") or {}
            rows.append((addr, attrs.get("id", "-")))
            types[r.get("type")] += 1
    if not rows:
        return "No managed resources found."
    summary = ", ".join(f"{n} {t}" for t, n in types.most_common())
    return table(rows, ["Address", "ID"]) + f"\n\n{len(rows)} resources: {summary}"


TF_SECRET = re.compile(r'^\s*(password|secret|access_key|secret_key|token|api_key)\s*=\s*"[^"$]{4,}"', re.I | re.M)


@tool("tf-lint", "iac", "Check .tf files for unpinned versions and modules, missing descriptions, open ingress, secrets",
      arg("path", nargs="?", default="."), example="dtk tf-lint infra/")
def tf_lint(a):
    files = ([os.path.join(d, f) for d, _, fs in os.walk(a.path) if ".terraform" not in d for f in fs if f.endswith(".tf")]
             if os.path.isdir(a.path) else [a.path])
    if not files:
        raise ToolError("no .tf files found")
    warn, has_required = [], False
    for f in sorted(files):
        text = read_path(f)
        if "required_version" in text:
            has_required = True
        for m in re.finditer(r'module\s+"([^"]+)"\s*\{(.*?)\n\}', text, re.S):
            body = m.group(2)
            src = re.search(r'source\s*=\s*"([^"]+)"', body)
            if src and src[1].startswith(("git::", "github.com")) and "ref=" not in src[1]:
                warn.append(f"{f}: module {m[1]} source has no ?ref= pin")
            elif src and not src[1].startswith((".", "/", "git::", "github.com")) and "version" not in body:
                warn.append(f"{f}: registry module {m[1]} has no version")
        for m in re.finditer(r'variable\s+"([^"]+)"\s*\{(.*?)\n\}', text, re.S):
            if "description" not in m[2]:
                warn.append(f"{f}: variable {m[1]} has no description")
            if "type" not in m[2]:
                warn.append(f"{f}: variable {m[1]} has no type")
        rp = re.search(r"required_providers\s*\{", text)
        if rp:
            depth, i = 1, rp.end()
            while i < len(text) and depth:
                depth += {"{": 1, "}": -1}.get(text[i], 0)
                i += 1
            for m in re.finditer(r'([\w-]+)\s*=\s*\{([^{}]*)\}', text[rp.end():i]):
                if "source" in m[2] and "version" not in m[2]:
                    warn.append(f"{f}: provider {m[1]} has no version constraint")
        if re.search(r'cidr_blocks\s*=\s*\[\s*"0\.0\.0\.0/0"\s*\]', text) and re.search(r"ingress", text):
            warn.append(f"{f}: an ingress rule is open to 0.0.0.0/0; check it is meant to be public")
        for m in TF_SECRET.finditer(text):
            line = text[:m.start()].count("\n") + 1
            warn.append(f"{f}:{line}: {m[1]} is written in plain text; use a variable marked sensitive")
        if re.search(r"\bcount\s*=\s*length\(", text):
            warn.append(f"{f}: count = length(...) re-creates items when the list order changes; prefer for_each")
    if not has_required:
        warn.append("no terraform { required_version = ... } found")
    if not warn:
        return f"No problems found in {len(files)} files."
    return ("\n".join(warn) + f"\n\n{len(warn)} warnings", 1)


@tool("tf-backend-gen", "iac", "Write a remote state backend block (S3, Azure, GCS) and the commands to create its storage",
      arg("kind", choices=["s3", "azurerm", "gcs"]), arg("bucket", help="bucket / storage account name"),
      arg("-k", "--key", default="prod/terraform.tfstate"), arg("-r", "--region", default="eu-west-1"),
      example="dtk tf-backend-gen s3 acme-tf-state -k network/prod.tfstate -r eu-west-1")
def tf_backend_gen(a):
    if a.kind == "s3":
        block = (f'terraform {{\n  backend "s3" {{\n    bucket       = "{a.bucket}"\n    key          = "{a.key}"\n'
                 f'    region       = "{a.region}"\n    encrypt      = true\n    use_lockfile = true\n  }}\n}}')
        setup = [f"aws s3api create-bucket --bucket {a.bucket} --region {a.region} "
                 f"--create-bucket-configuration LocationConstraint={a.region}",
                 f"aws s3api put-bucket-versioning --bucket {a.bucket} --versioning-configuration Status=Enabled",
                 f"aws s3api put-public-access-block --bucket {a.bucket} --public-access-block-configuration "
                 "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"]
        if a.region == "us-east-1":
            setup[0] = f"aws s3api create-bucket --bucket {a.bucket} --region us-east-1"
        note = "# use_lockfile needs Terraform 1.10+; older versions use a DynamoDB table (dynamodb_table = ...)"
    elif a.kind == "azurerm":
        block = (f'terraform {{\n  backend "azurerm" {{\n    resource_group_name  = "tfstate-rg"\n'
                 f'    storage_account_name = "{a.bucket}"\n    container_name       = "tfstate"\n'
                 f'    key                  = "{a.key}"\n  }}\n}}')
        setup = ["az group create -n tfstate-rg -l westeurope",
                 f"az storage account create -n {a.bucket} -g tfstate-rg --sku Standard_LRS --min-tls-version TLS1_2",
                 f"az storage container create -n tfstate --account-name {a.bucket}"]
        note = ""
    else:
        block = (f'terraform {{\n  backend "gcs" {{\n    bucket = "{a.bucket}"\n    prefix = "{a.key.rsplit("/", 1)[0]}"\n'
                 f'  }}\n}}')
        setup = [f"gcloud storage buckets create gs://{a.bucket} --uniform-bucket-level-access",
                 f"gcloud storage buckets update gs://{a.bucket} --versioning"]
        note = ""
    return block + "\n\n# create the storage once:\n" + "\n".join("#   " + s for s in setup) + ("\n" + note if note else "")


@tool("tf-outputs", "iac", "Turn 'terraform output -json' into .env lines, a table or shell exports",
      arg("file", nargs="?"), arg("-f", "--format", choices=["env", "export", "table"], default="table"),
      arg("--show-sensitive", action="store_true"),
      example="terraform output -json | dtk tf-outputs - -f export > out.sh")
def tf_outputs(a):
    data = load_json(read_path(a.file), "outputs")
    rows = []
    for k, o in data.items():
        v = o.get("value") if isinstance(o, dict) and "value" in o else o
        if isinstance(o, dict) and o.get("sensitive") and not a.show_sensitive:
            v = "<sensitive>"
        rows.append((k, v if isinstance(v, str) else json.dumps(v)))
    if a.format == "table":
        return table(rows, ["Output", "Value"])
    pre = "export " if a.format == "export" else ""
    return "\n".join(f"{pre}{k.upper()}={json.dumps(v) if re.search(r'[^A-Za-z0-9_./:-]', v) else v}" for k, v in rows)


# -------------------------------------------------------------- Ansible

@tool("ansible-inventory-gen", "iac", "Write an Ansible inventory (INI or YAML) from group=host lists or a CSV",
      arg("groups", nargs="*", metavar="GROUP=HOST,HOST", help="e.g. web=10.0.1.10,10.0.1.11 db=10.0.2.5"),
      arg("--csv", help="CSV with columns host,group[,user]"), arg("-u", "--user", default="ubuntu"),
      arg("--yaml", action="store_true"),
      example="dtk ansible-inventory-gen web=10.0.1.10,10.0.1.11 db=10.0.2.5 > inventory.ini")
def ansible_inventory_gen(a):
    groups = collections.OrderedDict()
    for g in a.groups:
        name, _, hosts = g.partition("=")
        if not hosts:
            raise ToolError(f"'{g}' should be GROUP=HOST,HOST")
        groups.setdefault(name, []).extend(h for h in hosts.split(",") if h)
    users = {}
    if a.csv:
        import csv
        import io
        for row in csv.DictReader(io.StringIO(read_path(a.csv))):
            groups.setdefault(row.get("group") or "ungrouped", []).append(row["host"])
            if row.get("user"):
                users[row["host"]] = row["user"]
    if not groups:
        raise ToolError("give GROUP=HOSTS or --csv")
    if a.yaml:
        doc = {"all": {"vars": {"ansible_user": a.user}, "children": {
            g: {"hosts": {h: ({"ansible_user": users[h]} if h in users else None) for h in hs}} for g, hs in groups.items()}}}
        return to_yaml(doc).replace(": null", ":")
    out = ["[all:vars]", f"ansible_user={a.user}", "ansible_python_interpreter=/usr/bin/python3"]
    for g, hs in groups.items():
        out += ["", f"[{g}]"] + [h + (f" ansible_user={users[h]}" if h in users else "") for h in hs]
    return "\n".join(out)


@tool("ansible-playbook-gen", "iac", "Write a starter playbook: packages, a service, a user, a config file",
      arg("hosts", help="inventory group"), arg("-p", "--packages", default="curl,vim,htop"),
      arg("-s", "--service", help="service to enable and start"), arg("--user", help="user to create"),
      example="dtk ansible-playbook-gen web -p nginx,certbot -s nginx --user deploy > site.yml")
def ansible_playbook_gen(a):
    tasks = [{"name": "Install packages", "ansible.builtin.package": {"name": a.packages.split(","), "state": "present"}}]
    if a.user:
        tasks.append({"name": f"Create user {a.user}", "ansible.builtin.user": {
            "name": a.user, "shell": "/bin/bash", "groups": "sudo", "append": True}})
        tasks.append({"name": f"Authorize SSH key for {a.user}", "ansible.posix.authorized_key": {
            "user": a.user, "key": "{{ lookup('file', 'files/" + a.user + ".pub') }}"}})
    if a.service:
        tasks.append({"name": f"Template {a.service} config", "ansible.builtin.template": {
            "src": f"templates/{a.service}.conf.j2", "dest": f"/etc/{a.service}/conf.d/app.conf",
            "mode": "0644"}, "notify": f"Restart {a.service}"})
        tasks.append({"name": f"Enable and start {a.service}", "ansible.builtin.service": {
            "name": a.service, "state": "started", "enabled": True}})
    play = {"name": f"Configure {a.hosts}", "hosts": a.hosts, "become": True, "tasks": tasks}
    if a.service:
        play["handlers"] = [{"name": f"Restart {a.service}", "ansible.builtin.service": {
            "name": a.service, "state": "restarted"}}]
    return "---\n" + to_yaml([play])


SHELL_HINTS = {"apt-get": "ansible.builtin.apt", "apt ": "ansible.builtin.apt", "yum ": "ansible.builtin.yum",
               "dnf ": "ansible.builtin.dnf", "systemctl": "ansible.builtin.systemd", "service ": "ansible.builtin.service",
               "mkdir": "ansible.builtin.file", "chmod": "ansible.builtin.file", "chown": "ansible.builtin.file",
               "useradd": "ansible.builtin.user", "curl ": "ansible.builtin.get_url", "wget ": "ansible.builtin.get_url",
               "git clone": "ansible.builtin.git", "cp ": "ansible.builtin.copy", "rm ": "ansible.builtin.file"}


def _tasks(play):
    for key in ("pre_tasks", "tasks", "post_tasks", "handlers"):
        for t in play.get(key) or []:
            yield t
            for sub in ("block", "rescue", "always"):
                for s in t.get(sub) or []:
                    yield s


@tool("ansible-lint-lite", "iac", "Quick checks for playbooks: unnamed tasks, shell instead of modules, latest, secrets",
      arg("files", nargs="+"), example="dtk ansible-lint-lite site.yml roles/*/tasks/*.yml")
def ansible_lint_lite(a):
    warn = []
    for f in a.files:
        for doc in load_yaml_docs(read_path(f), f):
            items = doc if isinstance(doc, list) else [doc]
            plays = [p for p in items if isinstance(p, dict) and ("hosts" in p or "tasks" in p)]
            tasks = [t for p in plays for t in _tasks(p)] or [t for t in items if isinstance(t, dict) and "hosts" not in t]
            for t in tasks:
                mod = next((k for k in t if k not in ("name", "when", "register", "become", "tags", "notify", "loop",
                                                     "vars", "with_items", "changed_when", "failed_when", "block",
                                                     "rescue", "always", "ignore_errors", "delegate_to", "environment")), "?")
                name = t.get("name")
                where = f"{f}: task '{name or mod}'"
                if not name and mod not in ("block",):
                    warn.append(f"{f}: a '{mod}' task has no name")
                short = mod.split(".")[-1]
                if short in ("shell", "command", "raw"):
                    cmd = t[mod] if isinstance(t[mod], str) else (t[mod] or {}).get("cmd", "")
                    hint = next((m for k, m in SHELL_HINTS.items() if k in str(cmd)), None)
                    if hint:
                        warn.append(f"{where}: use {hint} instead of {short}")
                    if "changed_when" not in t and "creates" not in str(t[mod]) and "removes" not in str(t[mod]):
                        warn.append(f"{where}: {short} always reports changed; add changed_when or creates")
                args = t.get(mod) if isinstance(t.get(mod), dict) else {}
                if args.get("state") == "latest":
                    warn.append(f"{where}: state: latest makes runs unpredictable; pin or use present")
                for k, v in args.items():
                    if re.search(r"pass(word)?|secret|token", str(k), re.I) and isinstance(v, str) and "{{" not in v:
                        warn.append(f"{where}: {k} is plain text; use ansible-vault or a variable")
                if "ignore_errors" in t and t["ignore_errors"] is True:
                    warn.append(f"{where}: ignore_errors hides failures; prefer failed_when")
                if short in ("copy", "template", "file") and args and "mode" not in args and args.get("state") != "absent":
                    warn.append(f"{where}: set mode on files")
    if not warn:
        return "No problems found."
    return ("\n".join(warn) + f"\n\n{len(warn)} warnings", 1)


@tool("ansible-role-gen", "iac", "Create an Ansible role folder: tasks, handlers, defaults, templates, meta",
      arg("name"), arg("-o", "--out", default="roles"), example="dtk ansible-role-gen nginx -o roles")
def ansible_role_gen(a):
    if not re.fullmatch(r"[a-z][a-z0-9_]*", a.name):
        raise ToolError("role names use lower-case letters, digits and _")
    root = os.path.join(a.out, a.name)
    if os.path.exists(root):
        raise ToolError(f"{root} already exists")
    files = {
        "tasks/main.yml": f"---\n- name: Install {a.name}\n  ansible.builtin.package:\n    name: \"{{{{ {a.name}_packages }}}}\"\n    state: present\n",
        "handlers/main.yml": f"---\n- name: Restart {a.name}\n  ansible.builtin.service:\n    name: {a.name}\n    state: restarted\n",
        "defaults/main.yml": f"---\n{a.name}_packages:\n  - {a.name}\n",
        "vars/main.yml": "---\n",
        "templates/.gitkeep": "",
        "files/.gitkeep": "",
        "meta/main.yml": f"---\ngalaxy_info:\n  role_name: {a.name}\n  author: you\n  description: {a.name} role\n  license: MIT\n  min_ansible_version: \"2.14\"\ndependencies: []\n",
        "README.md": f"# {a.name}\n\nVariables are in defaults/main.yml.\n",
    }
    for rel, body in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(body)
    return "Created:\n" + "\n".join("  " + os.path.join(root, r) for r in files)


# -------------------------------------------------------------- Helm, Kustomize, cloud-init

def _flat(text, name):
    docs = load_yaml_docs(text, name)
    return dict((p, v) for p, _, v in walk(docs[0] if docs else {}))


@tool("helm-values-diff", "iac", "Show which Helm values differ between two values files",
      arg("old"), arg("new"), example="dtk helm-values-diff values-staging.yaml values-prod.yaml")
def helm_values_diff(a):
    old, new = _flat(read_path(a.old), a.old), _flat(read_path(a.new), a.new)
    out = []
    for p in sorted(set(old) | set(new)):
        if p not in new:
            out.append(f"- {p} = {old[p]}")
        elif p not in old:
            out.append(f"+ {p} = {new[p]}")
        elif old[p] != new[p]:
            out.append(f"~ {p}: {old[p]} -> {new[p]}")
    return ("\n".join(out), 1) if out else ("No differences.", 0)


@tool("helm-set-flags", "iac", "Turn a values YAML into --set flags (for one-line installs and CI)",
      arg("file", nargs="?"), example="dtk helm-set-flags overrides.yaml")
def helm_set_flags(a):
    flags = []
    for p, t, v in walk((load_yaml_docs(read_path(a.file), "values") or [{}])[0]):
        if t in ("object", "array"):
            continue
        key = re.sub(r'\.?"([^"]+)"', lambda m: "." + m[1].replace(".", "\\."), p).lstrip(".")
        val = json.loads(v)
        sval = "true" if val is True else "false" if val is False else ("null" if val is None else str(val))
        sval = sval.replace(",", "\\,")
        opt = "--set-string" if t == "string" and re.fullmatch(r"-?\d+(\.\d+)?|true|false", sval) else "--set"
        flags.append(f"{opt} '{key}={sval}'")
    return " \\\n  ".join(flags)


CHART_DEPLOY = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "NAME.fullname" . }}
  labels:
    {{- include "NAME.labels" . | nindent 4 }}
spec:
  replicas: {{ .Values.replicaCount }}
  selector:
    matchLabels:
      {{- include "NAME.selectorLabels" . | nindent 6 }}
  template:
    metadata:
      labels:
        {{- include "NAME.selectorLabels" . | nindent 8 }}
    spec:
      containers:
        - name: {{ .Chart.Name }}
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
          ports:
            - name: http
              containerPort: {{ .Values.service.targetPort }}
          readinessProbe:
            httpGet: {path: {{ .Values.healthPath }}, port: http}
          livenessProbe:
            httpGet: {path: {{ .Values.healthPath }}, port: http}
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
          securityContext:
            runAsNonRoot: true
            allowPrivilegeEscalation: false
"""
CHART_SVC = """apiVersion: v1
kind: Service
metadata:
  name: {{ include "NAME.fullname" . }}
  labels:
    {{- include "NAME.labels" . | nindent 4 }}
spec:
  type: {{ .Values.service.type }}
  selector:
    {{- include "NAME.selectorLabels" . | nindent 4 }}
  ports:
    - name: http
      port: {{ .Values.service.port }}
      targetPort: http
"""
CHART_HELPERS = """{{- define "NAME.fullname" -}}
{{- printf "%s-%s" .Release.Name .Chart.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "NAME.selectorLabels" -}}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "NAME.labels" -}}
{{ include "NAME.selectorLabels" . }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}
"""


@tool("helm-chart-gen", "iac", "Create a small, clean Helm chart (Deployment, Service, helpers, values)",
      arg("name"), arg("-i", "--image", default="nginx"), arg("-p", "--port", type=int, default=8080),
      arg("-o", "--out", default="."), example="dtk helm-chart-gen api -i ghcr.io/me/api -p 8080 -o charts")
def helm_chart_gen(a):
    if not re.fullmatch(r"[a-z0-9]([-a-z0-9]*[a-z0-9])?", a.name):
        raise ToolError("chart names use lower-case letters, digits and -")
    root = os.path.join(a.out, a.name)
    if os.path.exists(root):
        raise ToolError(f"{root} already exists")
    values = {"replicaCount": 2, "image": {"repository": a.image, "tag": ""},
              "service": {"type": "ClusterIP", "port": 80, "targetPort": a.port}, "healthPath": "/healthz",
              "resources": {"requests": {"cpu": "100m", "memory": "128Mi"}, "limits": {"memory": "256Mi"}}}
    files = {
        "Chart.yaml": f"apiVersion: v2\nname: {a.name}\ndescription: {a.name} chart\ntype: application\nversion: 0.1.0\nappVersion: \"1.0.0\"\n",
        "values.yaml": to_yaml(values) + "\n",
        "templates/_helpers.tpl": CHART_HELPERS.replace("NAME", a.name),
        "templates/deployment.yaml": CHART_DEPLOY.replace("NAME", a.name),
        "templates/service.yaml": CHART_SVC.replace("NAME", a.name),
        ".helmignore": ".git/\n*.swp\n*.bak\n.DS_Store\n",
    }
    for rel, body in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(body)
    return "Created:\n" + "\n".join("  " + os.path.join(root, r) for r in files) + f"\n\nCheck it: helm lint {root} && helm template {root}"


@tool("kustomize-gen", "iac", "Create a Kustomize base and overlays (dev, prod) around your manifests",
      arg("-o", "--out", default="deploy"), arg("--resources", nargs="+", default=["deployment.yaml", "service.yaml"]),
      arg("--overlays", nargs="+", default=["dev", "prod"]), arg("-n", "--name", default="app"),
      example="dtk kustomize-gen -o deploy --overlays staging prod")
def kustomize_gen(a):
    if os.path.exists(os.path.join(a.out, "base", "kustomization.yaml")):
        raise ToolError(f"{a.out}/base/kustomization.yaml already exists")
    made = []

    def write(rel, body):
        p = os.path.join(a.out, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(body)
        made.append(p)
    write("base/kustomization.yaml", to_yaml({"apiVersion": "kustomize.config.k8s.io/v1beta1", "kind": "Kustomization",
                                              "resources": a.resources,
                                              "labels": [{"pairs": {"app.kubernetes.io/name": a.name}}]}) + "\n")
    for ov in a.overlays:
        reps = 3 if ov.startswith("prod") else 1
        write(f"overlays/{ov}/kustomization.yaml", to_yaml({
            "apiVersion": "kustomize.config.k8s.io/v1beta1", "kind": "Kustomization", "namespace": f"{a.name}-{ov}",
            "resources": ["../../base"], "images": [{"name": a.name, "newTag": "1.0.0"}],
            "patches": [{"target": {"kind": "Deployment", "name": a.name},
                         "patch": f"- op: replace\n  path: /spec/replicas\n  value: {reps}\n"}]}) + "\n")
    return ("Created:\n" + "\n".join("  " + m for m in made)
            + f"\n\nPut {', '.join(a.resources)} in {a.out}/base, then: kubectl kustomize {a.out}/overlays/{a.overlays[0]}")


@tool("cloud-init-gen", "iac", "Write cloud-init user-data: a sudo user with your SSH key, packages, updates, commands",
      arg("user"), arg("pubkey", help="public key text or a .pub file"),
      arg("-p", "--packages", default="curl,git,htop,unattended-upgrades"),
      arg("-c", "--runcmd", action="append", default=[], help="command to run on first boot (repeatable)"),
      arg("--hostname"), arg("--tz", default="Etc/UTC"),
      example="dtk cloud-init-gen deploy ~/.ssh/id_ed25519.pub --hostname web-1 -c 'systemctl enable --now nginx'")
def cloud_init_gen(a):
    from .sec import _ssh_key
    from ..core import read_src
    key = read_src(os.path.expanduser(a.pubkey)).strip()
    if not _ssh_key(key):
        raise ToolError("that is not an SSH public key")
    cfg = {"users": [{"name": a.user, "groups": ["sudo"], "shell": "/bin/bash", "sudo": "ALL=(ALL) NOPASSWD:ALL",
                      "lock_passwd": True, "ssh_authorized_keys": [key.splitlines()[0]]}],
           "timezone": a.tz, "package_update": True, "package_upgrade": True,
           "packages": [p for p in a.packages.split(",") if p], "ssh_pwauth": False, "disable_root": True}
    if a.hostname:
        cfg["hostname"] = a.hostname
    if a.runcmd:
        cfg["runcmd"] = a.runcmd
    return "#cloud-config\n" + to_yaml(cfg)
