"""Git and CI tools (9 here, plus git-cheats in cheats.py)."""
import os
import re
import shutil
import subprocess
import time
import unicodedata

from ..core import ToolError, arg, kv, read_src, table, tool

CC = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?: (?P<desc>.+)$")
CC_TYPES = ["feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"]


def git(*args, cwd=None):
    if not shutil.which("git"):
        raise ToolError("git is not installed or not on PATH")
    r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        raise ToolError((r.stderr or r.stdout).strip() or f"git {' '.join(args)} failed")
    return r.stdout.strip()


@tool("commit-lint", "git", "Check commit messages follow Conventional Commits (feat:, fix(api): ...)",
      arg("message", nargs="?", help="message, a file (e.g. .git/COMMIT_EDITMSG), or '-'"),
      arg("--range", help="check every commit in a git range instead, e.g. origin/main..HEAD"),
      example="dtk commit-lint --range origin/main..HEAD")
def commit_lint(a):
    msgs = []
    if a.range:
        log = git("log", "--format=%h%x00%s", a.range)
        msgs = [tuple(x.split("\0", 1)) for x in log.splitlines() if x]
    else:
        text = read_src(a.message)
        first = next((x for x in text.splitlines() if x.strip() and not x.startswith("#")), "")
        msgs = [("", first)]
    out, bad = [], 0
    for sha, subj in msgs:
        problems = []
        if subj.startswith(("Merge ", "Revert \"")):
            out.append(f"skip {sha} {subj}".replace("  ", " "))
            continue
        m = CC.match(subj)
        if not m:
            problems.append("should look like 'type(scope): description'")
        else:
            if m["type"] not in CC_TYPES:
                problems.append(f"type '{m['type']}' is not one of {', '.join(CC_TYPES)}")
            if m["desc"][0].isupper():
                problems.append("start the description in lower case")
            if m["desc"].endswith("."):
                problems.append("no full stop at the end")
        if len(subj) > 72:
            problems.append(f"subject is {len(subj)} characters (keep it under 73)")
        if problems:
            bad += 1
            out.append(f"FAIL {sha} {subj}".replace("  ", " "))
            out += ["     " + p for p in problems]
        else:
            out.append(f"ok   {sha} {subj}".replace("  ", " "))
    return ("\n".join(out), 1 if bad else 0)


SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+([0-9A-Za-z.-]+))?$")


def parse_semver(v):
    m = SEMVER.match(v.strip())
    if not m:
        raise ToolError(f"'{v}' is not a semantic version like 1.4.2 or v2.0.0-rc.1")
    return int(m[1]), int(m[2]), int(m[3]), m[4]


def semver_key(v):
    ma, mi, pa, pre = parse_semver(v)
    pre_key = (1,) if pre is None else (0,) + tuple((0, int(p)) if p.isdigit() else (1, p) for p in pre.split("."))
    return (ma, mi, pa, pre_key)


@tool("semver", "git", "Compare, sort or bump semantic versions",
      arg("versions", nargs="+", help="one version to see its bumps, two to compare, more to sort"),
      example="dtk semver 1.4.2 1.10.0")
def semver(a):
    vs = a.versions
    if len(vs) == 1:
        ma, mi, pa, pre = parse_semver(vs[0])
        p = "v" if vs[0].startswith("v") else ""
        return kv([("Version", vs[0]), ("Next patch", f"{p}{ma}.{mi}.{pa if pre else pa + 1}"),
                   ("Next minor", f"{p}{ma}.{mi + 1}.0"), ("Next major", f"{p}{ma + 1}.0.0"),
                   ("Pre-release", pre or "-")])
    if len(vs) == 2:
        x, y = semver_key(vs[0]), semver_key(vs[1])
        sign = "=" if x == y else ("<" if x < y else ">")
        return f"{vs[0]} {sign} {vs[1]}"
    return "\n".join(sorted(vs, key=semver_key))


@tool("changelog", "git", "Write a Markdown changelog from git commits, grouped by Conventional Commit type",
      arg("--since", help="tag or commit to start after (default: latest tag)"),
      arg("--to", default="HEAD"), arg("-C", "--repo", default=".", help="repository folder"),
      example="dtk changelog --since v1.2.0")
def changelog(a):
    since = a.since
    if since is None:
        try:
            since = git("describe", "--tags", "--abbrev=0", cwd=a.repo)
        except ToolError:
            since = None
    rng = f"{since}..{a.to}" if since else a.to
    log = git("log", "--no-merges", "--format=%h%x00%s", rng, cwd=a.repo)
    groups = {"Breaking changes": [], "Features": [], "Fixes": [], "Performance": [], "Other": []}
    for line in log.splitlines():
        if not line:
            continue
        sha, subj = line.split("\0", 1)
        m = CC.match(subj)
        text = f"- {m['desc']}" + (f" ({m['scope']})" if m and m["scope"] else "") + f" {sha}" if m else f"- {subj} {sha}"
        if m and m["bang"]:
            groups["Breaking changes"].append(text)
        elif m and m["type"] == "feat":
            groups["Features"].append(text)
        elif m and m["type"] == "fix":
            groups["Fixes"].append(text)
        elif m and m["type"] == "perf":
            groups["Performance"].append(text)
        else:
            groups["Other"].append(text)
    out = [f"## Changes {'since ' + since if since else ''}".rstrip()]
    for title, items in groups.items():
        if items:
            out += ["", f"### {title}", *items]
    if len(out) == 1:
        out.append("\nNo commits in this range.")
    return "\n".join(out)


@tool("stale-branches", "git", "List branches with no commits for N days (local or remote)",
      arg("-d", "--days", type=int, default=60), arg("-r", "--remote", action="store_true"),
      arg("-C", "--repo", default="."), example="dtk stale-branches -r -d 90")
def stale_branches(a):
    ref = "refs/remotes" if a.remote else "refs/heads"
    out = git("for-each-ref", "--sort=committerdate", "--format=%(refname:short)%00%(committerdate:unix)%00%(authorname)",
              ref, cwd=a.repo)
    now = time.time()
    rows = []
    for line in out.splitlines():
        name, ts, who = line.split("\0")
        if name.endswith("/HEAD"):
            continue
        age = (now - int(ts)) / 86400
        if age >= a.days:
            rows.append((name, f"{age:.0f} days", who))
    if not rows:
        return f"No branches older than {a.days} days."
    return table(rows, ["Branch", "Last commit", "Author"])


GITIGNORE = {
    "common": [".DS_Store", "Thumbs.db", "*.log", ".env", ".env.*", "!.env.example", ".idea/", ".vscode/*",
               "!.vscode/extensions.json", "*.swp", "tmp/"],
    "python": ["__pycache__/", "*.py[cod]", ".venv/", "venv/", "*.egg-info/", "dist/", "build/", ".pytest_cache/",
               ".mypy_cache/", ".ruff_cache/", ".coverage", "htmlcov/"],
    "node": ["node_modules/", "dist/", "build/", ".next/", ".nuxt/", "coverage/", "npm-debug.log*", "yarn-error.log",
             ".pnpm-store/", ".turbo/"],
    "go": ["bin/", "*.exe", "*.test", "*.out", "vendor/", "go.work.sum"],
    "terraform": [".terraform/", "*.tfstate", "*.tfstate.*", "crash.log", "*.tfvars", "!example.tfvars",
                  "override.tf", "override.tf.json", "*_override.tf", ".terraform.tfstate.lock.info"],
    "java": ["target/", "*.class", ".gradle/", "build/", "*.jar", "!gradle/wrapper/gradle-wrapper.jar"],
    "ansible": ["*.retry", ".vault_pass*", "inventory/*.local"],
    "kubernetes": ["kubeconfig*", "*.kubeconfig", "secrets/*.yaml", "!secrets/*.example.yaml"],
}


@tool("gitignore-gen", "git", "Write a .gitignore for one or more stacks",
      arg("stacks", nargs="+", choices=[k for k in GITIGNORE if k != "common"]),
      example="dtk gitignore-gen python terraform > .gitignore")
def gitignore_gen(a):
    out = ["# general"] + GITIGNORE["common"]
    for s in a.stacks:
        out += ["", f"# {s}"] + GITIGNORE[s]
    return "\n".join(out)


GHA = {
    "python": """name: CI
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip
      - run: pip install -r requirements.txt
      - run: python -m pytest -q
""",
    "node": """name: CI
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
      - run: npm ci
      - run: npm run lint --if-present
      - run: npm test
""",
    "docker": """name: Build and push image
on:
  push:
    branches: [main]
    tags: ["v*"]
permissions:
  contents: read
  packages: write
jobs:
  image:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - id: meta
        uses: docker/metadata-action@v5
        with:
          images: ghcr.io/${{ github.repository }}
      - uses: docker/build-push-action@v6
        with:
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
""",
    "terraform": """name: Terraform
on:
  pull_request:
    paths: ["**.tf"]
permissions:
  contents: read
jobs:
  plan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: hashicorp/setup-terraform@v3
      - run: terraform fmt -check -recursive
      - run: terraform init -backend=false
      - run: terraform validate
""",
}


@tool("gha-gen", "git", "Write a GitHub Actions workflow for python, node, docker or terraform",
      arg("kind", choices=list(GHA)), example="dtk gha-gen docker > .github/workflows/image.yml")
def gha_gen(a):
    return GHA[a.kind].rstrip("\n")


SECRET_PATTERNS = [
    ("AWS access key", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("AWS secret key", r"(?i)aws.{0,20}(secret|private).{0,20}['\"][0-9a-zA-Z/+]{40}['\"]"),
    ("GitHub token", r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{60,}\b"),
    ("GitLab token", r"\bglpat-[A-Za-z0-9_-]{20,}\b"),
    ("Slack token", r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    ("Google API key", r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ("Stripe key", r"\b(sk|rk)_(live|test)_[0-9a-zA-Z]{20,}\b"),
    ("Private key", r"-----BEGIN (RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY( BLOCK)?-----"),
    ("JWT", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    ("Password in URL", r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s:@]{3,}@"),
    ("Assigned secret", r"(?i)\b(password|passwd|secret|api_?key|token)\b\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"),
]
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".terraform", "dist", "build", ".tox"}


@tool("secret-scan", "git", "Scan files for leaked keys, tokens and passwords (exit 1 if any found; "
      "a line with 'secret-scan: ignore' is skipped)",
      arg("paths", nargs="*", default=["."]), arg("--max-size", type=int, default=1024 * 1024),
      example="dtk secret-scan . && git push")
def secret_scan(a):
    pats = [(n, re.compile(p)) for n, p in SECRET_PATTERNS]
    hits, files = [], 0
    for root in a.paths:
        walker = [(os.path.dirname(root) or ".", [], [os.path.basename(root)])] if os.path.isfile(root) else os.walk(root)
        for d, dirs, names in walker:
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for nm in names:
                p = os.path.join(d, nm)
                try:
                    if os.path.getsize(p) > a.max_size:
                        continue
                    with open(p, "rb") as fh:
                        raw = fh.read()
                except OSError:
                    continue
                if b"\0" in raw[:4096]:
                    continue
                files += 1
                text = raw.decode("utf-8", "replace")
                for n, line in enumerate(text.splitlines(), 1):
                    if "secret-scan: ignore" in line or "gitleaks:allow" in line:
                        continue
                    for label, rx in pats:
                        m = rx.search(line)
                        if m:
                            s = m.group(0)
                            shown = s[:6] + "..." + s[-3:] if len(s) > 12 else s[:3] + "..."
                            hits.append((f"{p}:{n}", label, shown))
                            break
    if not hits:
        return f"No secrets found in {files} files."
    return (table(hits, ["Where", "Looks like", "Match (masked)"]) + f"\n\n{len(hits)} possible secrets", 1)


def slug(text, sep="-", limit=50):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9]+", sep, t).strip(sep).lower()
    return t[:limit].rstrip(sep)


@tool("branch-name", "git", "Turn a ticket title into a clean branch name",
      arg("title", nargs="+"), arg("-t", "--type", default="feat", help="prefix, e.g. feat, fix, chore"),
      arg("-k", "--ticket", help="ticket id like OPS-142"),
      example="dtk branch-name 'Fix: nginx 502 on /api upload' -t fix -k OPS-142")
def branch_name(a):
    s = slug(" ".join(a.title))
    if not s:
        raise ToolError("the title has no letters or digits")
    return f"{a.type}/" + (f"{a.ticket.upper()}-" if a.ticket else "") + s


@tool("git-version", "git", "Work out a version from git tags and commits (for builds and image tags)",
      arg("-C", "--repo", default="."), example="docker build -t app:$(dtk git-version) .")
def git_version(a):
    sha = git("rev-parse", "--short", "HEAD", cwd=a.repo)
    dirty = bool(git("status", "--porcelain", cwd=a.repo))
    try:
        desc = git("describe", "--tags", "--long", "--match", "v[0-9]*", cwd=a.repo)
        m = re.match(r"^(.*)-(\d+)-g[0-9a-f]+$", desc)
        tag, ahead = m[1], int(m[2])
        version = tag.lstrip("v") if ahead == 0 else f"{tag.lstrip('v')}-dev.{ahead}+{sha}"
    except ToolError:
        count = git("rev-list", "--count", "HEAD", cwd=a.repo)
        version = f"0.0.0-dev.{count}+{sha}"
    return version + (".dirty" if dirty else "")
