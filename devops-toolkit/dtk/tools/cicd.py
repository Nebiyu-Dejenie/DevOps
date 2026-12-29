"""CI/CD and release tools (10)."""
import csv
import io
import itertools
import json
import os
import re
import statistics
from datetime import datetime, timedelta

from ..core import ToolError, arg, kv, load_yaml_docs, read_path, table, to_yaml, tool
from .gitci import parse_semver


@tool("gitlab-ci-gen", "cicd", "Write a .gitlab-ci.yml with test, image build and manual deploy stages",
      arg("lang", choices=["python", "node", "go"]), arg("--registry-image", default="$CI_REGISTRY_IMAGE"),
      example="dtk gitlab-ci-gen python > .gitlab-ci.yml")
def gitlab_ci_gen(a):
    test = {"python": {"image": "python:3.12-slim", "script": ["pip install -r requirements.txt", "python -m pytest -q"],
                       "cache": {"paths": [".cache/pip"]}, "variables": {"PIP_CACHE_DIR": "$CI_PROJECT_DIR/.cache/pip"}},
            "node": {"image": "node:22-alpine", "script": ["npm ci", "npm test"], "cache": {"paths": ["node_modules/"]}},
            "go": {"image": "golang:1.23", "script": ["go vet ./...", "go test ./..."]}}[a.lang]
    cfg = {"stages": ["test", "build", "deploy"],
           "test": {"stage": "test", **test},
           "build-image": {"stage": "build", "image": "docker:27", "services": ["docker:27-dind"],
                           "variables": {"DOCKER_TLS_CERTDIR": "/certs"},
                           "script": ["docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY",
                                      f"docker build -t {a.registry_image}:$CI_COMMIT_SHORT_SHA .",
                                      f"docker push {a.registry_image}:$CI_COMMIT_SHORT_SHA"],
                           "rules": [{"if": "$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH"}]},
           "deploy-prod": {"stage": "deploy", "image": "bitnami/kubectl:1.31", "environment": {"name": "production"},
                           "script": [f"kubectl set image deploy/app app={a.registry_image}:$CI_COMMIT_SHORT_SHA",
                                      "kubectl rollout status deploy/app --timeout=5m"],
                           "rules": [{"if": "$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH", "when": "manual"}]}}
    return to_yaml(cfg)


@tool("jenkinsfile-gen", "cicd", "Write a declarative Jenkinsfile: checkout, test, build image, approve, deploy",
      arg("--image", default="registry.example.com/app"), arg("--test", default="make test"),
      example="dtk jenkinsfile-gen --image registry.example.com/shop/api > Jenkinsfile")
def jenkinsfile_gen(a):
    return f"""pipeline {{
  agent any
  options {{
    timeout(time: 30, unit: 'MINUTES')
    disableConcurrentBuilds()
    buildDiscarder(logRotator(numToKeepStr: '30'))
  }}
  environment {{
    IMAGE = '{a.image}'
    TAG = "${{env.GIT_COMMIT.take(7)}}"
  }}
  stages {{
    stage('Test') {{
      steps {{ sh '{a.test}' }}
    }}
    stage('Build image') {{
      steps {{
        sh 'docker build -t $IMAGE:$TAG .'
        withCredentials([usernamePassword(credentialsId: 'registry', usernameVariable: 'U', passwordVariable: 'P')]) {{
          sh 'echo "$P" | docker login -u "$U" --password-stdin ${{IMAGE%%/*}} && docker push $IMAGE:$TAG'
        }}
      }}
    }}
    stage('Approve') {{
      when {{ branch 'main' }}
      steps {{ input message: "Deploy $TAG to production?" }}
    }}
    stage('Deploy') {{
      when {{ branch 'main' }}
      steps {{
        sh 'kubectl set image deploy/app app=$IMAGE:$TAG && kubectl rollout status deploy/app --timeout=5m'
      }}
    }}
  }}
  post {{
    failure {{ echo "Build failed: ${{env.BUILD_URL}}" }}
  }}
}}"""


@tool("gha-lint", "cicd", "Check GitHub Actions workflows for unpinned actions, wide permissions and script injection",
      arg("files", nargs="+"), example="dtk gha-lint .github/workflows/*.yml")
def gha_lint(a):
    warn = []
    for f in a.files:
        docs = load_yaml_docs(read_path(f), f)
        if not docs or not isinstance(docs[0], dict):
            warn.append(f"{f}: not a workflow")
            continue
        w = docs[0]
        on = w.get("on", w.get(True))  # YAML 1.1 reads 'on' as True
        triggers = on if isinstance(on, (list, dict)) else [on]
        if "pull_request_target" in triggers:
            warn.append(f"{f}: pull_request_target runs with secrets on code from forks; be very careful")
        if "permissions" not in w:
            warn.append(f"{f}: no top-level 'permissions'; set contents: read and add only what jobs need")
        elif w.get("permissions") == "write-all":
            warn.append(f"{f}: permissions: write-all")
        for jn, job in (w.get("jobs") or {}).items():
            if "timeout-minutes" not in job:
                warn.append(f"{f} job {jn}: no timeout-minutes (default is 6 hours)")
            for i, st in enumerate(job.get("steps") or [], 1):
                where = f"{f} job {jn} step {st.get('name') or i}"
                uses = st.get("uses", "")
                if uses and not uses.startswith(("./", "docker://")):
                    ref = uses.split("@", 1)[1] if "@" in uses else ""
                    if not ref:
                        warn.append(f"{where}: {uses} has no version")
                    elif ref in ("main", "master", "latest", "HEAD"):
                        warn.append(f"{where}: {uses} follows a branch; pin a tag or commit SHA")
                    elif not re.fullmatch(r"[0-9a-f]{40}", ref) and not uses.startswith(("actions/", "github/")):
                        warn.append(f"{where}: third-party {uses} is pinned to a tag; a commit SHA is safer")
                run = st.get("run", "")
                if re.search(r"\$\{\{\s*github\.(event\.(issue|pull_request|comment|review|head_commit|commits)|head_ref)", run):
                    warn.append(f"{where}: untrusted github.event text inside run: pass it through env instead")
                if re.search(r"echo .*\$\{\{\s*secrets\.", run):
                    warn.append(f"{where}: echoes a secret")
                if re.search(r"curl[^|]*\|\s*(ba)?sh", run):
                    warn.append(f"{where}: pipes curl into a shell")
    return ("\n".join(warn) + f"\n\n{len(warn)} warnings", 1) if warn else ("No problems found.", 0)


@tool("gha-matrix", "cicd", "Expand a GitHub Actions matrix (with include and exclude) to see every job it makes",
      arg("file", nargs="?", help="a workflow file, or just the matrix YAML"), arg("-j", "--job", help="job name"),
      example="dtk gha-matrix .github/workflows/ci.yml -j test")
def gha_matrix(a):
    doc = (load_yaml_docs(read_path(a.file), "matrix") or [{}])[0]
    if "jobs" in doc:
        jobs = doc["jobs"]
        name = a.job or next((n for n, j in jobs.items() if (j.get("strategy") or {}).get("matrix")), None)
        if not name or name not in jobs:
            raise ToolError("no job with a matrix found (use -j)")
        m = ((jobs[name].get("strategy") or {}).get("matrix")) or {}
    else:
        m = doc.get("matrix", doc)
    if isinstance(m, str):
        raise ToolError("this matrix is built at run time (fromJSON); it cannot be expanded offline")
    include, exclude = m.get("include") or [], m.get("exclude") or []
    axes = {k: v for k, v in m.items() if k not in ("include", "exclude")}
    keys = list(axes)
    combos = [dict(zip(keys, vals)) for vals in itertools.product(*(axes[k] for k in keys))] if keys else []
    combos = [c for c in combos if not any(all(c.get(k) == v for k, v in e.items()) for e in exclude)]
    for inc in include:
        matched = False
        for c in combos:
            if all(c.get(k) == v for k, v in inc.items() if k in keys):
                if not any(k in keys and c.get(k) != v for k, v in inc.items()):
                    for k, v in inc.items():
                        if k not in keys:
                            c[k] = v
                    matched = True
        if not matched:
            combos.append(dict(inc))
    if not combos:
        return "The matrix makes no jobs."
    cols = list(dict.fromkeys(k for c in combos for k in c))
    return table([[json.dumps(c.get(k)) if not isinstance(c.get(k), str) else c.get(k) for k in cols] for c in combos],
                 cols) + f"\n\n{len(combos)} jobs"


@tool("docker-tags", "cicd", "Work out image tags from a git ref and commit (like docker/metadata-action)",
      arg("image"), arg("--ref", required=True, help="e.g. refs/tags/v1.4.2 or refs/heads/main"),
      arg("--sha", required=True), arg("--default-branch", default="main"),
      example="dtk docker-tags ghcr.io/me/api --ref refs/tags/v1.4.2 --sha 3f9c2a1d")
def docker_tags(a):
    sha = a.sha[:7]
    tags = []
    if a.ref.startswith("refs/tags/"):
        tag = a.ref[10:]
        try:
            ma, mi, pa, pre = parse_semver(tag)
            v = f"{ma}.{mi}.{pa}" + (f"-{pre}" if pre else "")
            tags.append(v)
            if not pre:
                tags += [f"{ma}.{mi}", f"{ma}"] if ma > 0 else [f"{ma}.{mi}"]
                tags.append("latest")
        except ToolError:
            tags.append(re.sub(r"[^A-Za-z0-9_.-]", "-", tag))
    elif a.ref.startswith("refs/heads/"):
        br = re.sub(r"[^A-Za-z0-9_.-]", "-", a.ref[11:])[:100]
        tags.append(br)
        if a.ref[11:] == a.default_branch:
            tags.append("edge")
    elif a.ref.startswith("refs/pull/"):
        tags.append(f"pr-{a.ref.split('/')[2]}")
    else:
        raise ToolError("ref should start with refs/tags/, refs/heads/ or refs/pull/")
    tags.append(f"sha-{sha}")
    return "\n".join(f"{a.image}:{t}" for t in tags)


VERSION_FILES = [("package.json", r'("version"\s*:\s*")([^"]+)(")'),
                 ("pyproject.toml", r'(?m)(^version\s*=\s*")([^"]+)(")'),
                 ("Chart.yaml", r'(?m)(^version:\s*)(\S+)()'),
                 ("VERSION", r"^()(\S+)()"),
                 ("setup.cfg", r"(?m)(^version\s*=\s*)(\S+)()")]


@tool("version-bump", "cicd", "Bump the version in package.json, pyproject.toml, Chart.yaml or VERSION (dry run unless --write)",
      arg("part", choices=["major", "minor", "patch"]), arg("-C", "--dir", default="."),
      arg("--write", action="store_true", help="really change the files"),
      example="dtk version-bump minor --write && git commit -am 'chore: release'")
def version_bump(a):
    found = []
    for name, rx in VERSION_FILES:
        p = os.path.join(a.dir, name)
        if not os.path.isfile(p):
            continue
        text = open(p).read()
        m = re.search(rx, text)
        if not m:
            continue
        ma, mi, pa, _ = parse_semver(m[2])
        new = {"major": f"{ma + 1}.0.0", "minor": f"{ma}.{mi + 1}.0", "patch": f"{ma}.{mi}.{pa + 1}"}[a.part]
        found.append((p, m[2], new))
        if a.write:
            with open(p, "w") as fh:
                fh.write(text[:m.start()] + m[1] + new + m[3] + text[m.end():])
    if not found:
        raise ToolError("no version file found (package.json, pyproject.toml, Chart.yaml, VERSION, setup.cfg)")
    note = "Changed." if a.write else "Dry run: add --write to change the files."
    return table(found, ["File", "Old", "New"]) + "\n\n" + note


DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


@tool("deploy-window", "cicd", "Exit 1 outside the allowed deploy days and hours, or on a freeze date (for CI gates)",
      arg("--days", default="mon-thu", help="e.g. mon-thu or mon,tue,wed"), arg("--hours", default="09-16",
                                                                             help="start-end hour, end not included"),
      arg("-z", "--zone", default="Africa/Nairobi"), arg("--freeze", action="append", default=[],
                                                        help="YYYY-MM-DD or YYYY-MM-DD:YYYY-MM-DD (repeatable)"),
      arg("--at", help="check this local time instead of now, e.g. 2026-12-31T10:00"),
      example="dtk deploy-window --days mon-thu --hours 09-16 --freeze 2026-12-20:2027-01-05 || exit 1")
def deploy_window(a):
    from .timeutil import zone
    z = zone(a.zone)
    now = datetime.fromisoformat(a.at).replace(tzinfo=z) if a.at else datetime.now(z)
    days = set()
    for part in a.days.lower().split(","):
        if "-" in part:
            s, e = part.split("-")
            i, j = DAYS.index(s[:3]), DAYS.index(e[:3])
            days.update(DAYS[i:j + 1] if i <= j else DAYS[i:] + DAYS[:j + 1])
        else:
            days.add(part[:3])
    h1, h2 = (int(x) for x in a.hours.split("-"))
    reasons = []
    if DAYS[now.weekday()] not in days:
        reasons.append(f"{now.strftime('%A')} is not a deploy day")
    if not h1 <= now.hour < h2:
        reasons.append(f"{now.strftime('%H:%M')} is outside {h1:02d}:00-{h2:02d}:00")
    for fz in a.freeze:
        s, _, e = fz.partition(":")
        if s <= now.strftime("%Y-%m-%d") <= (e or s):
            reasons.append(f"change freeze {fz}")
    when = now.strftime("%a %Y-%m-%d %H:%M %Z")
    if reasons:
        return (f"NO deploy now ({when}): " + "; ".join(reasons), 1)
    return f"OK to deploy ({when})."


@tool("dora", "cicd", "DORA metrics from a CSV of deployments: frequency, lead time, change failure rate, time to restore",
      arg("file", nargs="?", help="CSV: date,lead_time_hours,failed,restore_minutes"),
      example="dtk dora deployments.csv")
def dora(a):
    rows = list(csv.DictReader(io.StringIO(read_path(a.file))))
    if not rows:
        raise ToolError("no rows")
    try:
        dates = sorted(datetime.fromisoformat(r["date"].strip()[:10]) for r in rows)
        leads = [float(r["lead_time_hours"]) for r in rows if r.get("lead_time_hours")]
        failed = [r for r in rows if str(r.get("failed", "")).strip().lower() in ("1", "true", "yes", "y")]
        restore = [float(r["restore_minutes"]) for r in failed if r.get("restore_minutes")]
    except (KeyError, ValueError) as e:
        raise ToolError(f"expected columns date,lead_time_hours,failed,restore_minutes ({e})")
    span = max((dates[-1] - dates[0]).days + 1, 1)
    per_week = len(rows) / span * 7
    cfr = len(failed) / len(rows) * 100
    lead = statistics.median(leads) if leads else float("nan")
    mttr = statistics.median(restore) if restore else 0

    def band(v, cuts, names):
        for c, n in zip(cuts, names):
            if v <= c:
                return n
        return names[-1]
    return kv([("Deployments", f"{len(rows)} in {span} days ({per_week:.1f} per week)"),
               ("Deploy frequency", "elite" if per_week >= 7 else "high" if per_week >= 1 else "medium" if per_week >= 0.25 else "low"),
               ("Lead time (median)", f"{lead:.1f} h, " + band(lead, [24, 168, 720], ["elite", "high", "medium", "low"])),
               ("Change failure rate", f"{cfr:.1f}%, " + band(cfr, [5, 10, 15], ["elite", "high", "medium", "low"])),
               ("Time to restore (median)", f"{mttr:.0f} min, " + band(mttr / 60, [1, 24, 168], ["elite", "high", "medium", "low"]))])


PRECOMMIT = {
    "common": [{"repo": "https://github.com/pre-commit/pre-commit-hooks", "rev": "v5.0.0",
                "hooks": [{"id": i} for i in ("trailing-whitespace", "end-of-file-fixer", "check-yaml",
                                              "check-added-large-files", "check-merge-conflict", "detect-private-key")]},
               {"repo": "https://github.com/gitleaks/gitleaks", "rev": "v8.21.2", "hooks": [{"id": "gitleaks"}]}],
    "python": [{"repo": "https://github.com/astral-sh/ruff-pre-commit", "rev": "v0.8.4",
                "hooks": [{"id": "ruff", "args": ["--fix"]}, {"id": "ruff-format"}]}],
    "terraform": [{"repo": "https://github.com/antonbabenko/pre-commit-terraform", "rev": "v1.96.2",
                   "hooks": [{"id": "terraform_fmt"}, {"id": "terraform_validate"}, {"id": "terraform_tflint"}]}],
    "shell": [{"repo": "https://github.com/shellcheck-py/shellcheck-py", "rev": "v0.10.0.1", "hooks": [{"id": "shellcheck"}]}],
    "docker": [{"repo": "https://github.com/hadolint/hadolint", "rev": "v2.12.0", "hooks": [{"id": "hadolint-docker"}]}],
    "yaml": [{"repo": "https://github.com/adrienverge/yamllint", "rev": "v1.35.1", "hooks": [{"id": "yamllint"}]}],
}


@tool("pre-commit-gen", "cicd", "Write a .pre-commit-config.yaml for your stacks (with a leaked-secret check)",
      arg("stacks", nargs="*", default=[], metavar="STACK",
          help="any of: " + ", ".join(k for k in PRECOMMIT if k != "common")),
      example="dtk pre-commit-gen python terraform shell > .pre-commit-config.yaml && pre-commit install")
def pre_commit_gen(a):
    repos = list(PRECOMMIT["common"])
    for s in a.stacks:
        if s not in PRECOMMIT or s == "common":
            raise ToolError(f"unknown stack '{s}'")
        repos += PRECOMMIT[s]
    return to_yaml({"repos": repos}) + "\n# versions: run 'pre-commit autoupdate' to get the newest"


@tool("makefile-gen", "cicd", "Write a Makefile with a self-documenting help target for Docker and Kubernetes work",
      arg("--image", default="app"), arg("--namespace", default="default"),
      example="dtk makefile-gen --image ghcr.io/me/api > Makefile && make help")
def makefile_gen(a):
    t = "\t"
    return "\n".join([
        f"IMAGE ?= {a.image}", "TAG ?= $(shell git rev-parse --short HEAD)", f"NS ?= {a.namespace}", "",
        ".DEFAULT_GOAL := help", ".PHONY: help test build push run deploy logs clean", "",
        "help: ## show this help",
        f"{t}@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {{FS = \":.*?## \"}}; {{printf \"  %-10s %s\\n\", $$1, $$2}}'", "",
        "test: ## run the tests", f"{t}@echo 'add your test command here'", "",
        "build: ## build the image", f"{t}docker build -t $(IMAGE):$(TAG) .", "",
        "push: build ## push the image", f"{t}docker push $(IMAGE):$(TAG)", "",
        "run: build ## run the image locally on port 8080", f"{t}docker run --rm -p 8080:8080 $(IMAGE):$(TAG)", "",
        "deploy: push ## deploy to Kubernetes", f"{t}kubectl -n $(NS) set image deploy/app app=$(IMAGE):$(TAG)",
        f"{t}kubectl -n $(NS) rollout status deploy/app --timeout=5m", "",
        "logs: ## follow the app logs", f"{t}kubectl -n $(NS) logs -f deploy/app --all-containers", "",
        "clean: ## remove local images of this app", f"{t}docker image rm $$(docker images -q $(IMAGE)) 2>/dev/null || true"])
