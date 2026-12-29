"""Docker and container tools (7 here, plus docker-cheats in cheats.py)."""
import re
import shlex
import shutil
import subprocess

from ..core import ToolError, arg, kv, load_yaml_docs, read_path, to_yaml, tool


def _logical_lines(text):
    """Join backslash-continued Dockerfile lines, keeping the first line number."""
    out, buf, start = [], "", 0
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not buf and (not s or s.startswith("#")):
            continue
        if not buf:
            start = n
        if s.endswith("\\"):
            buf += s[:-1] + " "
            continue
        buf += s
        out.append((start, buf))
        buf = ""
    if buf:
        out.append((start, buf))
    return out


@tool("dockerfile-lint", "container", "Check a Dockerfile for common mistakes (exit 1 on warnings)",
      arg("file", nargs="?", default="Dockerfile"), example="dtk dockerfile-lint ./Dockerfile")
def dockerfile_lint(a):
    lines = _logical_lines(read_path(a.file))
    if not lines:
        raise ToolError("the Dockerfile is empty")
    warn = []
    has_user = has_health = False
    stages = 0
    names = set()
    for n, line in lines:
        ins, _, rest = line.partition(" ")
        ins = ins.upper()
        if ins == "FROM":
            stages += 1
            words = [w for w in rest.split() if not w.startswith("--")]
            img = words[0] if words else ""
            if len(words) >= 3 and words[1].lower() == "as":
                names.add(words[2].lower())
            if img.lower() != "scratch" and img.lower() not in names and "$" not in img and "@" not in img:
                tag = img.rsplit("/", 1)[-1]
                if ":" not in tag:
                    warn.append((n, f"pin a tag for '{img}' (it uses :latest)"))
                elif tag.endswith(":latest"):
                    warn.append((n, f"avoid :latest in '{img}'"))
        elif ins == "USER":
            has_user = rest.strip() not in ("root", "0", "0:0")
        elif ins == "HEALTHCHECK":
            has_health = True
        elif ins == "ADD" and not re.search(r"https?://|\.tar|\.tgz|\.gz", rest):
            warn.append((n, "use COPY instead of ADD for local files"))
        elif ins == "RUN":
            if re.search(r"apt-get install", rest) and not re.search(r"-y\b|--yes|--assume-yes", rest):
                warn.append((n, "apt-get install needs -y"))
            if re.search(r"apt-get install", rest) and "--no-install-recommends" not in rest:
                warn.append((n, "add --no-install-recommends to apt-get install"))
            if re.search(r"apt-get (install|update)", rest) and "rm -rf /var/lib/apt/lists" not in rest:
                warn.append((n, "clean apt lists in the same RUN: rm -rf /var/lib/apt/lists/*"))
            if re.fullmatch(r"\s*apt-get update\s*", rest):
                warn.append((n, "run apt-get update and install in the same RUN"))
            if re.search(r"\bpip3? install\b", rest) and "--no-cache-dir" not in rest:
                warn.append((n, "add --no-cache-dir to pip install"))
            if re.search(r"\bapk add\b", rest) and "--no-cache" not in rest:
                warn.append((n, "use apk add --no-cache"))
            if re.search(r"curl[^|]*\|\s*(ba)?sh", rest):
                warn.append((n, "piping curl into a shell runs unchecked code"))
            if re.search(r"\bsudo\b", rest):
                warn.append((n, "sudo is not needed in a Dockerfile"))
            if re.search(r"\bcd\s", rest):
                warn.append((n, "use WORKDIR instead of cd"))
        elif ins in ("ENV", "ARG") and re.search(r"(PASSWORD|SECRET|TOKEN|API_?KEY)\s*[= ]\s*\S", rest, re.I):
            warn.append((n, f"{ins} looks like it bakes a secret into the image"))
        elif ins == "EXPOSE" and re.search(r"\b22\b", rest):
            warn.append((n, "exposing port 22 (SSH) in a container is rarely right"))
        elif ins in ("CMD", "ENTRYPOINT") and not rest.strip().startswith("["):
            warn.append((n, f"use the JSON form for {ins} so signals reach your process"))
    if not has_user:
        warn.append((0, "no USER: the container runs as root"))
    if not has_health:
        warn.append((0, "no HEALTHCHECK (fine on Kubernetes, which uses probes)"))
    if not warn:
        return f"No problems found ({stages} stage{'s' if stages != 1 else ''})."
    out = [f"{'line ' + str(n) if n else 'file'}: {msg}" for n, msg in warn]
    return ("\n".join(out) + f"\n\n{len(warn)} warnings", 1)


IMAGE_RE = re.compile(r"^(?:(?P<reg>[^/]+[.:][^/]*|localhost)/)?(?P<repo>[a-z0-9]+(?:[._/-][a-z0-9]+)*)"
                      r"(?::(?P<tag>[\w][\w.-]{0,127}))?(?:@(?P<digest>[a-z0-9]+:[a-f0-9]{32,}))?$")


@tool("image-parse", "container", "Split an image reference into registry, repository, tag and digest",
      arg("image"), example="dtk image-parse ghcr.io/org/api:1.4.2")
def image_parse(a):
    m = IMAGE_RE.match(a.image.strip())
    if not m:
        raise ToolError(f"'{a.image}' is not a valid image reference")
    reg = m["reg"] or "docker.io"
    repo = m["repo"]
    if reg == "docker.io" and "/" not in repo:
        repo = "library/" + repo
    tag = m["tag"] or ("" if m["digest"] else "latest")
    rows = [("Registry", reg), ("Repository", repo), ("Tag", tag or "-"), ("Digest", m["digest"] or "-"),
            ("Full name", f"{reg}/{repo}" + (f":{tag}" if tag else "") + (f"@{m['digest']}" if m["digest"] else ""))]
    if tag == "latest" and not m["digest"]:
        rows.append(("Note", "no tag given, so Docker uses :latest; pin a version for deploys"))
    return kv(rows)


@tool("compose-lint", "container", "Check a docker-compose file for risky or missing settings",
      arg("file", nargs="?", default="docker-compose.yml"), example="dtk compose-lint compose.yaml")
def compose_lint(a):
    docs = load_yaml_docs(read_path(a.file), a.file)
    if not docs or not isinstance(docs[0], dict):
        raise ToolError("not a compose file")
    services = docs[0].get("services") or {}
    if not services:
        raise ToolError("no services found")
    warn, host_ports = [], {}
    for name, s in services.items():
        s = s or {}
        img = s.get("image")
        if img and ":" not in img.rsplit("/", 1)[-1]:
            warn.append(f"{name}: image '{img}' has no tag")
        elif img and img.endswith(":latest"):
            warn.append(f"{name}: image uses :latest")
        if "restart" not in s and "deploy" not in s:
            warn.append(f"{name}: no restart policy (try restart: unless-stopped)")
        if s.get("privileged"):
            warn.append(f"{name}: privileged: true gives full host access")
        if s.get("network_mode") == "host":
            warn.append(f"{name}: network_mode host skips network isolation")
        for v in s.get("volumes") or []:
            if isinstance(v, str) and v.startswith("/var/run/docker.sock"):
                warn.append(f"{name}: mounts the Docker socket (root on the host)")
        env = s.get("environment") or {}
        items = env.items() if isinstance(env, dict) else [e.split("=", 1) + [""] for e in env]
        for item in items:
            k, v = item[0], item[1]
            if re.search(r"PASSWORD|SECRET|TOKEN|KEY", str(k), re.I) and v and "${" not in str(v):
                warn.append(f"{name}: {k} is written in plain text; use an env file or secrets")
        if "healthcheck" not in s:
            warn.append(f"{name}: no healthcheck")
        for p in s.get("ports") or []:
            p = str(p.get("published")) if isinstance(p, dict) else str(p)
            parts = p.split(":")
            hp = parts[-2] if len(parts) >= 2 else None
            if hp:
                if hp in host_ports:
                    warn.append(f"{name}: host port {hp} is also used by {host_ports[hp]}")
                host_ports[hp] = name
                if len(parts) == 2 and hp in ("5432", "3306", "6379", "27017", "9200"):
                    warn.append(f"{name}: database port {hp} is open on all interfaces; bind to 127.0.0.1")
    if not warn:
        return f"No problems found in {len(services)} services."
    return ("\n".join(warn) + f"\n\n{len(warn)} warnings", 1)


@tool("run2compose", "container", "Turn a 'docker run' command into a compose service",
      arg("command", nargs="+", help="the docker run command (quote it)"),
      example="dtk run2compose 'docker run -d --name web -p 8080:80 -e TZ=UTC -v data:/data --restart always nginx:1.27'")
def run2compose(a):
    args = shlex.split(" ".join(a.command))
    while args and args[0] in ("docker", "run", "container", "sudo"):
        args.pop(0)
    svc, name = {}, "app"
    lists = {"-p": "ports", "--publish": "ports", "-e": "environment", "--env": "environment",
             "-v": "volumes", "--volume": "volumes", "--add-host": "extra_hosts", "--dns": "dns",
             "--cap-add": "cap_add", "--cap-drop": "cap_drop", "--env-file": "env_file",
             "-l": "labels", "--label": "labels", "--device": "devices"}
    singles = {"--restart": "restart", "-w": "working_dir", "--workdir": "working_dir", "-u": "user",
               "--user": "user", "--network": "networks", "--net": "networks", "-h": "hostname",
               "--hostname": "hostname", "--entrypoint": "entrypoint", "--memory": "mem_limit",
               "-m": "mem_limit", "--cpus": "cpus", "--platform": "platform"}
    flags = {"--privileged": "privileged", "--init": "init", "--read-only": "read_only", "-t": "tty",
             "--tty": "tty", "-i": "stdin_open", "--interactive": "stdin_open"}
    i = 0
    while i < len(args):
        t = args[i]
        if not t.startswith("-"):
            break
        key, val = (t.split("=", 1) + [None])[:2] if t.startswith("--") and "=" in t else (t, None)
        if key in ("-d", "--detach", "--rm"):
            i += 1
            continue
        if key in ("-it", "-ti"):
            svc["tty"] = svc["stdin_open"] = True
            i += 1
            continue
        if key == "--name":
            name = val or args[i + 1]
            i += 1 if val else 2
            continue
        if key in flags:
            svc[flags[key]] = True
            i += 1
            continue
        if key in lists or key in singles:
            if val is None:
                if i + 1 >= len(args):
                    raise ToolError(f"{key} needs a value")
                val = args[i + 1]
                i += 2
            else:
                i += 1
            if key in lists:
                svc.setdefault(lists[key], []).append(val)
            elif singles[key] == "networks":
                svc["networks"] = [val]
            else:
                svc[singles[key]] = float(val) if key == "--cpus" else val
            continue
        raise ToolError(f"option {key} is not supported yet; add it by hand")
    if i >= len(args):
        raise ToolError("no image found in the command")
    svc = {"image": args[i], **svc}
    if args[i + 1:]:
        svc["command"] = args[i + 1:]
    if "environment" in svc:
        svc["environment"] = dict((e.split("=", 1) + [""])[:2] for e in svc["environment"])
    doc = {"services": {name: svc}}
    named = [v.split(":")[0] for v in svc.get("volumes", []) if not v.startswith(("/", ".", "~", "$"))]
    if named:
        doc["volumes"] = {v: {} for v in named}
    nets = [n for n in svc.get("networks", []) if n not in ("host", "bridge", "none")]
    if nets:
        doc["networks"] = {n: {"external": True} for n in nets}
    return to_yaml(doc)


@tool("docker-clean", "container", "Show Docker disk use and what a cleanup would remove (dry run unless --yes)",
      arg("--yes", action="store_true", help="really remove stopped containers, dangling images, unused networks"),
      arg("--all-images", action="store_true", help="with --yes, also remove unused tagged images"),
      example="dtk docker-clean            # look first\ndtk docker-clean --yes      # then clean")
def docker_clean(a):
    if not shutil.which("docker"):
        raise ToolError("docker is not installed or not on PATH")

    def run(*cmd):
        r = subprocess.run(["docker", *cmd], capture_output=True, text=True)
        if r.returncode:
            raise ToolError((r.stderr or r.stdout).strip() or "docker command failed")
        return r.stdout.strip()

    out = ["Disk use:", run("system", "df")]
    if not a.yes:
        stopped = run("ps", "-aq", "-f", "status=exited", "-f", "status=created").split()
        dangling = run("images", "-q", "-f", "dangling=true").split()
        out += ["", f"Would remove {len(stopped)} stopped containers and {len(dangling)} dangling images,",
                "plus unused networks and build cache. Run again with --yes to do it."]
        return "\n".join(out)
    out += ["", run("container", "prune", "-f"), run("image", "prune", "-f", *(["-a"] if a.all_images else [])),
            run("network", "prune", "-f"), run("builder", "prune", "-f")]
    return "\n".join(x for x in out if x)


IGNORE = {
    "common": [".git", ".gitignore", ".dockerignore", "Dockerfile*", "docker-compose*.yml", "compose*.yaml",
               "*.md", ".env", ".env.*", "!.env.example", ".vscode", ".idea", "*.log", "tmp", ".DS_Store",
               "coverage", ".github"],
    "python": ["__pycache__", "*.pyc", ".venv", "venv", ".pytest_cache", ".mypy_cache", "*.egg-info", "dist",
               "build", ".tox"],
    "node": ["node_modules", "npm-debug.log*", "yarn-error.log", ".next", "dist", "build", ".turbo",
             ".nyc_output"],
    "go": ["bin", "vendor", "*.test", "*.out"],
    "java": ["target", ".gradle", "build", "*.class", ".mvn/wrapper/maven-wrapper.jar"],
}


@tool("dockerignore-gen", "container", "Write a .dockerignore for python, node, go or java",
      arg("lang", choices=[k for k in IGNORE if k != "common"]), example="dtk dockerignore-gen node > .dockerignore")
def dockerignore_gen(a):
    return "\n".join(["# general"] + IGNORE["common"] + ["", f"# {a.lang}"] + IGNORE[a.lang])


DOCKERFILES = {
    "python": """# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN groupadd --system app && useradd --system --gid app --home /app app

FROM base AS deps
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM base
COPY --from=deps /install /usr/local
COPY --chown=app:app . .
USER app
EXPOSE {port}
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:{port}/health')" || exit 1
CMD ["python", "-m", "app"]
""",
    "node": """# syntax=docker/dockerfile:1
FROM node:22-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev

FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build --if-present

FROM node:22-alpine
ENV NODE_ENV=production
WORKDIR /app
COPY --from=deps --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app .
USER node
EXPOSE {port}
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1:{port}/health || exit 1
CMD ["node", "server.js"]
""",
    "go": """# syntax=docker/dockerfile:1
FROM golang:1.23-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/app .

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/app /app
USER nonroot:nonroot
EXPOSE {port}
ENTRYPOINT ["/app"]
""",
    "static": """# syntax=docker/dockerfile:1
FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY --chown=nginx:nginx ./dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1:8080/ || exit 1
""",
}


@tool("dockerfile-gen", "container", "Write a multi-stage, non-root Dockerfile for python, node, go or a static site",
      arg("lang", choices=list(DOCKERFILES)), arg("-p", "--port", type=int, default=8000),
      example="dtk dockerfile-gen go -p 8080 > Dockerfile")
def dockerfile_gen(a):
    return DOCKERFILES[a.lang].replace("{port}", str(a.port)).rstrip("\n")
