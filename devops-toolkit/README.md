# dtk: DevOps toolkit (100 tools)

One command, `dtk`, with 100 small tools for daily DevOps and cloud work: JSON and YAML, time zones and cron, subnets and certificates, Docker, Kubernetes, git, Linux servers, Terraform, AWS and reliability math.

Every tool is plain Python. It works offline (only the network tools go to the network), and it runs the same on a laptop, a server or in CI.

## Install

You need Python 3.9 or newer.

```bash
cd devops-toolkit
pip install .            # gives you the `dtk` command (installs PyYAML too)
dtk list                 # all 100 tools
dtk list k8s             # only tools that match "k8s"
dtk cidr -h              # help for one tool
```

No install? Run it from this folder with `python3 -m dtk list`.

## Five things to try first

```bash
dtk cidr 10.0.12.34/20                          # subnet calculator
dtk cron '*/15 9-17 * * mon-fri' -z Africa/Nairobi   # cron in words + next runs
dtk tls-expiry example.com api.example.com -d 30     # certificates that expire soon
kubectl get secret db -o yaml | dtk k8s-secret-decode
dtk secret-scan . && git push                   # stop before you push a key
```

## How the tools behave

- **Input:** most tools read a value, a file path, or text piped in. `dtk json-fmt file.json`, `dtk json-fmt '{"a":1}'` and `cat file.json | dtk json-fmt` all work.
- **Exit codes:** `0` means fine. Checks (lint, scans, `http-check`, `tls-expiry`, `port-check`, `env-check`) exit `1` when they find a problem, so you can use them in scripts and CI. `2` means the input was wrong.
- **Safe by default:** tools only read and print. The one exception is `docker-clean`, which only shows what it would remove until you add `--yes`. Generators (`*-gen`) print to the screen; you choose where to save (`> file`).
- **No secrets leave your machine:** `jwt`, `k8s-secret-decode` and `secret-scan` work locally. `secret-scan` masks what it finds.

## All 100 tools

### Data and encoding (18)

| # | Tool | What it does | Example |
|---|---|---|---|
| 1 | `json-fmt` | Validate and pretty-print JSON | `dtk json-fmt response.json --sort-keys` |
| 2 | `json-min` | Minify JSON onto one line | `cat big.json \| dtk json-min` |
| 3 | `json-get` | Get values from JSON by path, like items[0].name or items[*].id | `kubectl get pods -o json \| dtk json-get 'items[*].metadata.name' -r` |
| 4 | `json-paths` | List every path, type and value in a JSON document | `dtk json-paths config.json` |
| 5 | `json-diff` | Show what changed between two JSON files | `dtk json-diff old.json new.json` |
| 6 | `yaml2json` | Convert YAML (one or more documents) to JSON | `dtk yaml2json deployment.yaml` |
| 7 | `json2yaml` | Convert JSON to YAML (no PyYAML needed) | `dtk json2yaml values.json > values.yaml` |
| 8 | `yaml-lint` | Check YAML files parse, and flag tabs, duplicate keys and trailing spaces | `dtk yaml-lint k8s/*.yaml` |
| 9 | `csv2json` | Convert CSV with a header row to a JSON array of objects | `dtk csv2json servers.csv --numbers` |
| 10 | `json2csv` | Convert a JSON array of objects to CSV | `dtk json2csv users.json > users.csv` |
| 11 | `b64` | Base64 encode or decode text (UTF-8 safe) | `echo -n 'admin:secret' \| dtk b64` |
| 12 | `url` | URL-encode or decode text | `dtk url 'name=a b&x=1/2'` |
| 13 | `jwt` | Decode a JWT's header and claims and show when it expires (no signature check) | `dtk jwt eyJhbGciOi...` |
| 14 | `hash` | Hash text or a file with md5, sha1, sha256 and sha512 | `dtk hash -f release.tar.gz -a sha256` |
| 15 | `uuid` | Generate UUIDs (v4 random by default, or v1/v5) | `dtk uuid -n 5` |
| 16 | `env2json` | Convert a .env file to JSON | `dtk env2json .env` |
| 17 | `json2env` | Convert a flat JSON object to .env lines | `dtk json2env secrets.json --export` |
| 18 | `toml2json` | Convert TOML (pyproject, Cargo, config files) to JSON (Python 3.11+) | `dtk toml2json pyproject.toml` |

### Time and scheduling (5)

| # | Tool | What it does | Example |
|---|---|---|---|
| 19 | `epoch` | Convert between Unix timestamps and dates (seconds, ms or ISO 8601) | `dtk epoch 1767225600 -z Africa/Nairobi` |
| 20 | `tz` | Show one moment in several time zones | `dtk tz '2026-12-30 09:00' -f Africa/Nairobi -t America/New_York Asia/Tokyo` |
| 21 | `cron` | Explain a cron expression in words and list its next run times | `dtk cron '*/15 9-17 * * mon-fri' -z Africa/Nairobi` |
| 22 | `duration` | Add up durations like 1h30m + 45m - 10s and convert to seconds | `dtk duration 1h30m + 2:15:00 - 45m` |
| 23 | `cron-gen` | Write a cron expression from plain words | `dtk cron-gen weekdays at 9:30` |

### Network and HTTP (17)

| # | Tool | What it does | Example |
|---|---|---|---|
| 24 | `cidr` | Subnet calculator: network, mask, broadcast, host range and count | `dtk cidr 10.0.12.34/20` |
| 25 | `subnet-split` | Split a network into smaller subnets by count or by prefix | `dtk subnet-split 10.0.0.0/16 -n 6` |
| 26 | `ip-info` | Show an IP as integer, hex and binary, its type and reverse-DNS name | `dtk ip-info 169.254.169.254` |
| 27 | `cidr-contains` | Check which networks contain an IP (exit 1 if none) | `dtk cidr-contains 10.1.4.20 10.0.0.0/16 10.1.0.0/16` |
| 28 | `cidr-overlap` | Find overlapping networks in a list (VPC and subnet planning) | `dtk cidr-overlap 10.0.0.0/16 10.0.128.0/20 172.16.0.0/12` |
| 29 | `port-check` | Check if TCP ports are open on a host you run (exit 1 if any are closed) | `dtk port-check db.internal 5432,6379` |
| 30 | `dns` | Resolve a name to addresses, or an IP back to a name | `dtk dns github.com` |
| 31 | `http-check` | Check a URL: status, time, size, and optional expected status or text | `dtk http-check https://example.com/health -e 200 -c ok` |
| 32 | `http-headers` | Show response headers and which security headers are missing | `dtk http-headers https://example.com` |
| 33 | `tls-cert` | Show a server's TLS certificate: subject, issuer, names and expiry | `dtk tls-cert github.com` |
| 34 | `tls-expiry` | Check certificate expiry for many hosts; exit 1 if any expire soon | `dtk tls-expiry example.com api.example.com:8443 -d 30` |
| 35 | `latency` | Measure TCP connect time to host:port several times (ping without ICMP) | `dtk latency api.example.com 443 -n 10` |
| 36 | `wait-for` | Wait until host:port accepts connections (for scripts and containers) | `dtk wait-for db:5432 -t 120 && ./migrate.sh` |
| 37 | `local-ip` | Show this machine's hostname and local IP addresses | `dtk local-ip` |
| 38 | `url-parse` | Split a URL into scheme, host, port, path and query parameters | `dtk url-parse 'https://user@api.example.com:8443/v1/items?limit=10&tag=a&tag=b#top'` |
| 39 | `ports` | Look up well-known ports (web, databases, Kubernetes, telecom) | `dtk ports redis` |
| 40 | `http-status` | Explain HTTP status codes and what to check for each | `dtk http-status 502` |

### Docker and containers (8)

| # | Tool | What it does | Example |
|---|---|---|---|
| 41 | `dockerfile-lint` | Check a Dockerfile for common mistakes (exit 1 on warnings) | `dtk dockerfile-lint ./Dockerfile` |
| 42 | `image-parse` | Split an image reference into registry, repository, tag and digest | `dtk image-parse ghcr.io/org/api:1.4.2` |
| 43 | `compose-lint` | Check a docker-compose file for risky or missing settings | `dtk compose-lint compose.yaml` |
| 44 | `run2compose` | Turn a 'docker run' command into a compose service | `dtk run2compose 'docker run -d --name web -p 8080:80 -e TZ=UTC -v data:/data --restart always nginx:1.27'` |
| 45 | `docker-clean` | Show Docker disk use and what a cleanup would remove (dry run unless --yes) | `dtk docker-clean            # look first` |
| 46 | `dockerignore-gen` | Write a .dockerignore for python, node, go or java | `dtk dockerignore-gen node > .dockerignore` |
| 47 | `dockerfile-gen` | Write a multi-stage, non-root Dockerfile for python, node, go or a static site | `dtk dockerfile-gen go -p 8080 > Dockerfile` |
| 48 | `docker-cheats` | Searchable Docker and Compose commands | `dtk docker-cheats logs` |

### Kubernetes (14)

| # | Tool | What it does | Example |
|---|---|---|---|
| 49 | `k8s-units` | Convert CPU and memory quantities and total them across replicas | `dtk k8s-units -c 250m -m 768Mi -r 6` |
| 50 | `k8s-deploy-gen` | Write a Deployment and Service with probes, resources and a safe security context | `dtk k8s-deploy-gen api ghcr.io/me/api:1.2.0 -p 8080 -r 3 > api.yaml` |
| 51 | `k8s-lint` | Check manifests for missing limits, probes, pinned tags and risky security settings | `dtk k8s-lint k8s/*.yaml` |
| 52 | `k8s-secret` | Write a Secret manifest from KEY=value pairs or a .env file | `dtk k8s-secret db-creds --from-env .env.prod -n api \| kubectl apply -f -` |
| 53 | `k8s-secret-decode` | Decode the data of a Secret (YAML or JSON, e.g. from kubectl get secret -o yaml) | `kubectl get secret db-creds -o yaml \| dtk k8s-secret-decode` |
| 54 | `k8s-cronjob-gen` | Write a CronJob manifest | `dtk k8s-cronjob-gen backup alpine:3.20 '0 2 * * *' --cmd "sh -c 'echo backup'"` |
| 55 | `k8s-ingress-gen` | Write an Ingress with TLS for a host and service | `dtk k8s-ingress-gen api api.example.com api-svc` |
| 56 | `k8s-hpa-gen` | Write a HorizontalPodAutoscaler for a Deployment | `dtk k8s-hpa-gen api --min 3 --max 20 --cpu 60` |
| 57 | `k8s-configmap` | Write a ConfigMap from a .env file or KEY=value pairs | `dtk k8s-configmap app-config --from-env config.env` |
| 58 | `k8s-capacity` | How many pods fit on a node, given its allocatable CPU and memory | `dtk k8s-capacity --node-cpu 4 --node-memory 16Gi --pod-cpu 250m --pod-memory 512Mi --nodes 3` |
| 59 | `k8s-resources` | Total CPU and memory requests and limits across manifests (replicas counted) | `dtk k8s-resources k8s/*.yaml` |
| 60 | `k8s-images` | List every container image used in manifests | `dtk k8s-images k8s/*.yaml` |
| 61 | `k8s-netpol-gen` | Write NetworkPolicies: deny all by default, then allow one app to reach another | `dtk k8s-netpol-gen -n shop --allow web api 8080 --allow api db 5432` |
| 62 | `kubectl-cheats` | Searchable kubectl commands for daily work and incidents | `dtk kubectl-cheats rollout` |

### Git and CI (10)

| # | Tool | What it does | Example |
|---|---|---|---|
| 63 | `commit-lint` | Check commit messages follow Conventional Commits (feat:, fix(api): ...) | `dtk commit-lint --range origin/main..HEAD` |
| 64 | `semver` | Compare, sort or bump semantic versions | `dtk semver 1.4.2 1.10.0` |
| 65 | `changelog` | Write a Markdown changelog from git commits, grouped by Conventional Commit type | `dtk changelog --since v1.2.0` |
| 66 | `stale-branches` | List branches with no commits for N days (local or remote) | `dtk stale-branches -r -d 90` |
| 67 | `gitignore-gen` | Write a .gitignore for one or more stacks | `dtk gitignore-gen python terraform > .gitignore` |
| 68 | `gha-gen` | Write a GitHub Actions workflow for python, node, docker or terraform | `dtk gha-gen docker > .github/workflows/image.yml` |
| 69 | `secret-scan` | Scan files for leaked keys, tokens and passwords (exit 1 if any found) | `dtk secret-scan . && git push` |
| 70 | `branch-name` | Turn a ticket title into a clean branch name | `dtk branch-name 'Fix: nginx 502 on /api upload' -t fix -k OPS-142` |
| 71 | `git-version` | Work out a version from git tags and commits (for builds and image tags) | `docker build -t app:$(dtk git-version) .` |
| 72 | `git-cheats` | Searchable git commands, including how to undo things | `dtk git-cheats undo` |

### Linux and servers (14)

| # | Tool | What it does | Example |
|---|---|---|---|
| 73 | `chmod` | Convert file permissions between 755 and rwxr-xr-x and explain them | `dtk chmod 640` |
| 74 | `du-top` | Show which folders under a path use the most space | `dtk du-top /var -n 10` |
| 75 | `big-files` | Find the largest files under a path, optionally older than N days | `dtk big-files /var/log --older 30` |
| 76 | `sysinfo` | One-screen summary of this machine: OS, CPU, load, memory, disk, uptime | `dtk sysinfo` |
| 77 | `proc-top` | List processes using the most memory (Linux, reads /proc) | `dtk proc-top -n 10` |
| 78 | `log-errors` | Count errors and warnings in a log and group the most common messages | `journalctl -u nginx --since today \| dtk log-errors -` |
| 79 | `access-log-stats` | Summarise an nginx or Apache access log: status codes, top paths, IPs and errors | `dtk access-log-stats /var/log/nginx/access.log` |
| 80 | `nginx-gen` | Write an nginx reverse-proxy server block with TLS, headers and websockets | `dtk nginx-gen api.example.com 127.0.0.1:8000 > /etc/nginx/sites-available/api` |
| 81 | `systemd-gen` | Write a hardened systemd service unit for a long-running program | `dtk systemd-gen api '/opt/api/venv/bin/gunicorn app:app' -u api -w /opt/api` |
| 82 | `ssh-config-gen` | Write an ~/.ssh/config entry, with an optional jump host | `dtk ssh-config-gen prod-db 10.0.3.15 -u admin -j bastion >> ~/.ssh/config` |
| 83 | `password` | Generate strong random passwords, tokens or passphrases | `dtk password -k hex -l 64` |
| 84 | `bytes` | Convert data sizes between bytes, KB/MB/GB (1000) and KiB/MiB/GiB (1024) | `dtk bytes 500GiB` |
| 85 | `env-check` | Check that required environment variables are set (exit 1 if any are missing) | `dtk env-check -f .env.example && ./start.sh` |
| 86 | `linux-cheats` | Searchable Linux commands for disks, logs, network and services | `dtk linux-cheats disk` |

### Cloud, Terraform and reliability (14)

| # | Tool | What it does | Example |
|---|---|---|---|
| 87 | `sla` | Turn an availability percentage into allowed downtime, or downtime into a percentage | `dtk sla 99.95 --chain 3` |
| 88 | `error-budget` | How much of an SLO error budget is used, and how fast it is burning | `dtk error-budget --slo 99.9 --total 4200000 --failed 2900 --elapsed 12` |
| 89 | `cloud-cost` | Estimate monthly and yearly cost from hourly prices, storage and data transfer | `dtk cloud-cost --hourly 0.0832 --count 3 --storage-gb 300 --egress-gb 500 --discount 30` |
| 90 | `transfer-time` | How long a copy or backup takes for a size and link speed | `dtk transfer-time 2TB 1Gbps` |
| 91 | `aws-arn` | Split an AWS ARN into partition, service, region, account and resource | `dtk aws-arn arn:aws:iam::123456789012:role/deploy` |
| 92 | `aws-regions` | Look up AWS region codes and names (offline list; check AWS for new regions) | `dtk aws-regions europe` |
| 93 | `tf-vars-gen` | Read variable blocks in .tf files and write a terraform.tfvars template | `dtk tf-vars-gen ./infra > terraform.tfvars.example` |
| 94 | `tf-module-gen` | Create a Terraform module skeleton (main, variables, outputs, versions, README) | `dtk tf-module-gen vpc -o modules` |
| 95 | `iam-policy-gen` | Write a least-privilege AWS IAM policy for one S3 bucket | `dtk iam-policy-gen my-backups -a write --prefix db/` |
| 96 | `backoff` | Show a retry schedule with exponential backoff and jitter | `dtk backoff -b 1 -n 8 --jitter equal` |
| 97 | `capacity` | Size a service with Little's law: requests per second and latency to concurrency and instances | `dtk capacity --rps 1200 --latency 85 --per-instance 40` |
| 98 | `percentile` | p50/p90/p95/p99 and more from a list of numbers (latencies, sizes) | `awk '{print $NF}' access.log \| dtk percentile -` |
| 99 | `tf-cheats` | Searchable Terraform commands | `dtk tf-cheats state` |
| 100 | `aws-cheats` | Searchable AWS CLI commands | `dtk aws-cheats s3` |

## Run the tests

```bash
cd devops-toolkit
python3 -m unittest discover -s tests -v      # every tool is tested
DTK_NET=1 python3 -m unittest discover -s tests   # also tests that use the internet
```

The tests start a small local web server for the HTTP tools and a temporary git repository for the git tools. A last test fails if any of the 100 tools has no test.

## Add your own tool

Each tool is one function in `dtk/tools/<group>.py`:

```python
@tool("my-tool", "linux", "One line that says what it does",
      arg("path", help="a folder"), example="dtk my-tool /var/log")
def my_tool(a):
    return f"you asked about {a.path}"
```

Return text, or `(text, exit_code)` for a check. Raise `ToolError("message")` for bad input. Then add a test in `tests/test_dtk.py`.

## Layout

```
devops-toolkit/
  dtk/cli.py           the dtk command and `dtk list`
  dtk/core.py          tool registry, input helpers, YAML writer
  dtk/tools/data.py    JSON, YAML, CSV, base64, JWT, hashes, .env
  dtk/tools/timeutil.py  epoch, time zones, cron, durations
  dtk/tools/net.py     subnets, ports, DNS, HTTP, TLS
  dtk/tools/containers.py  Dockerfile and compose checks, generators
  dtk/tools/k8s.py     manifests: generate, lint, sum resources
  dtk/tools/gitci.py   commits, versions, changelog, CI, secret scan
  dtk/tools/linux.py   permissions, disk, processes, logs, configs
  dtk/tools/cloud.py   SLA, error budget, cost, Terraform, AWS, capacity
  dtk/tools/cheats.py  the eight searchable cheat sheets
  tests/test_dtk.py    tests for all 100 tools
```
