# dtk: DevOps toolkit (200 tools)

One command, `dtk`, with 200 small tools for daily DevOps and cloud work: JSON and YAML, time zones and cron, subnets and certificates, Docker, Kubernetes, Helm, Terraform, Ansible, git and CI/CD, Linux servers, monitoring and logs, security, databases, AWS, Azure and Google Cloud, and reliability math.

Every tool is plain Python. It works offline (only the network tools go to the network), and it runs the same on a laptop, a server or in CI.

## Install

You need Python 3.9 or newer.

```bash
cd devops-toolkit
pip install .            # gives you the `dtk` command (installs PyYAML too)
dtk list                 # all 200 tools
dtk list k8s             # only tools that match "k8s"
dtk cidr -h              # help for one tool
```

No install? Run it from this folder with `python3 -m dtk list`.

## Things to try first

```bash
dtk cidr 10.0.12.34/20                          # subnet calculator
dtk cron '*/15 9-17 * * mon-fri' -z Africa/Nairobi   # cron in words + next runs
dtk tls-expiry example.com api.example.com -d 30     # certificates that expire soon
kubectl get secret db -o yaml | dtk k8s-secret-decode
dtk secret-scan . && git push                   # stop before you push a key
terraform show -json tfplan | dtk tf-plan-summary -   # what a plan creates and destroys
kubectl get pods -A -o json | dtk k8s-pods-summary -  # crash loops and pending pods at a glance
dtk sql-safety migration.sql                    # DELETE without WHERE, DROP, TRUNCATE
```

## How the tools behave

- **Input:** most tools read a value, a file path, or text piped in. `dtk json-fmt file.json`, `dtk json-fmt '{"a":1}'` and `cat file.json | dtk json-fmt` all work.
- **Exit codes:** `0` means fine. Checks (every `*-lint` and `*-audit` tool, the scans, `http-check`, `tls-expiry`, `port-check`, `env-check`, `sql-safety`, `deploy-window`, `tf-plan-summary` when something is destroyed) exit `1` when they find a problem, so you can use them in scripts and CI gates. `2` means the input was wrong.
- **Safe by default:** tools only read and print. `docker-clean` and `version-bump` only show what they would change until you add `--yes` or `--write`. Most generators (`*-gen`) print to the screen and you choose where to save (`> file`); the few that create folders (`tf-module-gen`, `ansible-role-gen`, `helm-chart-gen`, `kustomize-gen`, and `pem-split -o`, `k8s-split -o`) never overwrite an existing one.
- **Passwords stay off the command line:** `pass-strength`, `htpasswd` and `totp` read the secret from a prompt or stdin, so it does not land in your shell history.
- **No secrets leave your machine:** `jwt`, `k8s-secret-decode`, `secret-scan` and `secret-entropy` work locally and mask what they find. Mark an example line with `secret-scan: ignore` to skip it.

## All 200 tools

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

### Network and HTTP (24)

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
| 41 | `mtu-calc` | Inner MTU and TCP MSS after tunnel overheads (VXLAN, WireGuard, IPsec, GTP-U ...) | `dtk mtu-calc vxlan --mtu 1500` |
| 42 | `mac-info` | Normalise a MAC address and show its formats and flags (unicast, local, OUI) | `dtk mac-info 00-1A-2B-3C-4D-5E` |
| 43 | `ipv6-tool` | Expand or shorten an IPv6 address or network and show its type | `dtk ipv6-tool 2001:db8::1/64` |
| 44 | `netmask` | Convert between /prefix and netmask, or print the whole IPv4 prefix table | `dtk netmask 255.255.252.0` |
| 45 | `spf-check` | Check an SPF record you paste: syntax, the 10-lookup limit, and the ending | `dtk spf-check 'v=spf1 ip4:203.0.113.0/24 include:_spf.google.com include:mailgun.org ~all'` |
| 46 | `http-bench` | Small load test of a URL you own: requests per second and latency percentiles | `dtk http-bench https://staging.example.com/health -n 500 -c 20` |
| 47 | `curl-parse` | Explain a curl command and rewrite it for Python requests or HTTPie | `dtk curl-parse "curl -X POST https://api.example.com/v1/items -H 'Content-Type: application/json' -d '{\"name\":\"a\"}'" -f python` |

### Docker and containers (8)

| # | Tool | What it does | Example |
|---|---|---|---|
| 48 | `dockerfile-lint` | Check a Dockerfile for common mistakes (exit 1 on warnings) | `dtk dockerfile-lint ./Dockerfile` |
| 49 | `image-parse` | Split an image reference into registry, repository, tag and digest | `dtk image-parse ghcr.io/org/api:1.4.2` |
| 50 | `compose-lint` | Check a docker-compose file for risky or missing settings | `dtk compose-lint compose.yaml` |
| 51 | `run2compose` | Turn a 'docker run' command into a compose service | `dtk run2compose 'docker run -d --name web -p 8080:80 -e TZ=UTC -v data:/data --restart always nginx:1.27'` |
| 52 | `docker-clean` | Show Docker disk use and what a cleanup would remove (dry run unless --yes) | `dtk docker-clean            # look first` |
| 53 | `dockerignore-gen` | Write a .dockerignore for python, node, go or java | `dtk dockerignore-gen node > .dockerignore` |
| 54 | `dockerfile-gen` | Write a multi-stage, non-root Dockerfile for python, node, go or a static site | `dtk dockerfile-gen go -p 8080 > Dockerfile` |
| 55 | `docker-cheats` | Searchable Docker and Compose commands | `dtk docker-cheats logs` |

### Kubernetes (26)

| # | Tool | What it does | Example |
|---|---|---|---|
| 56 | `k8s-units` | Convert CPU and memory quantities and total them across replicas | `dtk k8s-units -c 250m -m 768Mi -r 6` |
| 57 | `k8s-deploy-gen` | Write a Deployment and Service with probes, resources and a safe security context | `dtk k8s-deploy-gen api ghcr.io/me/api:1.2.0 -p 8080 -r 3 > api.yaml` |
| 58 | `k8s-lint` | Check manifests for missing limits, probes, pinned tags and risky security settings | `dtk k8s-lint k8s/*.yaml` |
| 59 | `k8s-secret` | Write a Secret manifest from KEY=value pairs or a .env file | `dtk k8s-secret db-creds --from-env .env.prod -n api \| kubectl apply -f -` |
| 60 | `k8s-secret-decode` | Decode the data of a Secret (YAML or JSON, e.g. from kubectl get secret -o yaml) | `kubectl get secret db-creds -o yaml \| dtk k8s-secret-decode` |
| 61 | `k8s-cronjob-gen` | Write a CronJob manifest | `dtk k8s-cronjob-gen backup alpine:3.20 '0 2 * * *' --cmd "sh -c 'echo backup'"` |
| 62 | `k8s-ingress-gen` | Write an Ingress with TLS for a host and service | `dtk k8s-ingress-gen api api.example.com api-svc` |
| 63 | `k8s-hpa-gen` | Write a HorizontalPodAutoscaler for a Deployment | `dtk k8s-hpa-gen api --min 3 --max 20 --cpu 60` |
| 64 | `k8s-configmap` | Write a ConfigMap from a .env file or KEY=value pairs | `dtk k8s-configmap app-config --from-env config.env` |
| 65 | `k8s-capacity` | How many pods fit on a node, given its allocatable CPU and memory | `dtk k8s-capacity --node-cpu 4 --node-memory 16Gi --pod-cpu 250m --pod-memory 512Mi --nodes 3` |
| 66 | `k8s-resources` | Total CPU and memory requests and limits across manifests (replicas counted) | `dtk k8s-resources k8s/*.yaml` |
| 67 | `k8s-images` | List every container image used in manifests | `dtk k8s-images k8s/*.yaml` |
| 68 | `k8s-netpol-gen` | Write NetworkPolicies: deny all by default, then allow one app to reach another | `dtk k8s-netpol-gen -n shop --allow web api 8080 --allow api db 5432` |
| 69 | `kubectl-cheats` | Searchable kubectl commands for daily work and incidents | `dtk kubectl-cheats rollout` |
| 70 | `k8s-pdb-gen` | Write a PodDisruptionBudget so drains and upgrades keep enough pods up | `dtk k8s-pdb-gen api --max-unavailable 1` |
| 71 | `k8s-rbac-gen` | Write a ServiceAccount, Role and RoleBinding with only the access you list | `dtk k8s-rbac-gen ci-deployer -n shop -r get,list,watch:pods -r get,patch,update:apps/deployments` |
| 72 | `k8s-pvc-gen` | Write a PersistentVolumeClaim | `dtk k8s-pvc-gen pg-data 50Gi --class gp3` |
| 73 | `k8s-job-gen` | Write a one-off Job (migrations, backfills) that cleans itself up | `dtk k8s-job-gen migrate ghcr.io/me/api:1.4.0 --cmd 'python manage.py migrate'` |
| 74 | `k8s-statefulset-gen` | Write a StatefulSet with a headless Service and per-pod storage | `dtk k8s-statefulset-gen redis redis:7.4 -p 6379 --size 5Gi` |
| 75 | `k8s-quota-gen` | Write a ResourceQuota and LimitRange for a team namespace | `dtk k8s-quota-gen team-a --cpu 16 --memory 32Gi --pods 100` |
| 76 | `k8s-split` | Split a multi-document YAML into one file per object (kind-name.yaml) | `helm template api ./chart \| dtk k8s-split - -o rendered/` |
| 77 | `k8s-diff` | Compare two sets of manifests: objects added, removed, and fields changed | `dtk k8s-diff old/*.yaml --new new/*.yaml` |
| 78 | `k8s-label-check` | Check every object has the labels your team requires | `dtk k8s-label-check k8s/*.yaml -l app.kubernetes.io/name,team,env` |
| 79 | `k8s-deprecations` | Find manifests that use API versions removed in newer Kubernetes releases | `dtk k8s-deprecations k8s/*.yaml --target 1.31` |
| 80 | `k8s-events-summary` | Group 'kubectl get events -o json' by reason and object, warnings first | `kubectl get events -A -o json \| dtk k8s-events-summary -` |
| 81 | `k8s-pods-summary` | From 'kubectl get pods -o json': phases, not-ready pods, restarts and why | `kubectl get pods -A -o json \| dtk k8s-pods-summary -` |

### Git and CI (10)

| # | Tool | What it does | Example |
|---|---|---|---|
| 82 | `commit-lint` | Check commit messages follow Conventional Commits (feat:, fix(api): ...) | `dtk commit-lint --range origin/main..HEAD` |
| 83 | `semver` | Compare, sort or bump semantic versions | `dtk semver 1.4.2 1.10.0` |
| 84 | `changelog` | Write a Markdown changelog from git commits, grouped by Conventional Commit type | `dtk changelog --since v1.2.0` |
| 85 | `stale-branches` | List branches with no commits for N days (local or remote) | `dtk stale-branches -r -d 90` |
| 86 | `gitignore-gen` | Write a .gitignore for one or more stacks | `dtk gitignore-gen python terraform > .gitignore` |
| 87 | `gha-gen` | Write a GitHub Actions workflow for python, node, docker or terraform | `dtk gha-gen docker > .github/workflows/image.yml` |
| 88 | `secret-scan` | Scan files for leaked keys, tokens and passwords (exit 1 if any found; a line with 'secret-scan: ignore' is skipped) | `dtk secret-scan . && git push` |
| 89 | `branch-name` | Turn a ticket title into a clean branch name | `dtk branch-name 'Fix: nginx 502 on /api upload' -t fix -k OPS-142` |
| 90 | `git-version` | Work out a version from git tags and commits (for builds and image tags) | `docker build -t app:$(dtk git-version) .` |
| 91 | `git-cheats` | Searchable git commands, including how to undo things | `dtk git-cheats undo` |

### Linux and servers (19)

| # | Tool | What it does | Example |
|---|---|---|---|
| 92 | `chmod` | Convert file permissions between 755 and rwxr-xr-x and explain them | `dtk chmod 640` |
| 93 | `du-top` | Show which folders under a path use the most space | `dtk du-top /var -n 10` |
| 94 | `big-files` | Find the largest files under a path, optionally older than N days | `dtk big-files /var/log --older 30` |
| 95 | `sysinfo` | One-screen summary of this machine: OS, CPU, load, memory, disk, uptime | `dtk sysinfo` |
| 96 | `proc-top` | List processes using the most memory (Linux, reads /proc) | `dtk proc-top -n 10` |
| 97 | `log-errors` | Count errors and warnings in a log and group the most common messages | `journalctl -u nginx --since today \| dtk log-errors -` |
| 98 | `access-log-stats` | Summarise an nginx or Apache access log: status codes, top paths, IPs and errors | `dtk access-log-stats /var/log/nginx/access.log` |
| 99 | `nginx-gen` | Write an nginx reverse-proxy server block with TLS, headers and websockets | `dtk nginx-gen api.example.com 127.0.0.1:8000 > /etc/nginx/sites-available/api` |
| 100 | `systemd-gen` | Write a hardened systemd service unit for a long-running program | `dtk systemd-gen api '/opt/api/venv/bin/gunicorn app:app' -u api -w /opt/api` |
| 101 | `ssh-config-gen` | Write an ~/.ssh/config entry, with an optional jump host | `dtk ssh-config-gen prod-db 10.0.3.15 -u admin -j bastion >> ~/.ssh/config` |
| 102 | `password` | Generate strong random passwords, tokens or passphrases | `dtk password -k hex -l 64` |
| 103 | `bytes` | Convert data sizes between bytes, KB/MB/GB (1000) and KiB/MiB/GiB (1024) | `dtk bytes 500GiB` |
| 104 | `env-check` | Check that required environment variables are set (exit 1 if any are missing) | `dtk env-check -f .env.example && ./start.sh` |
| 105 | `linux-cheats` | Searchable Linux commands for disks, logs, network and services | `dtk linux-cheats disk` |
| 106 | `logrotate-gen` | Write a logrotate rule for an app's logs | `dtk logrotate-gen '/var/log/myapp/*.log' -k 30 --size 200M > /etc/logrotate.d/myapp` |
| 107 | `crontab-lint` | Check a crontab file line by line and show when each job runs next | `crontab -l \| dtk crontab-lint -` |
| 108 | `fstab-check` | Check /etc/fstab lines for mistakes before a reboot finds them | `dtk fstab-check /etc/fstab` |
| 109 | `sysctl-tune` | Suggested kernel settings for a web server, Kubernetes node or database, with reasons | `dtk sysctl-tune k8s-node > /etc/sysctl.d/90-dtk.conf` |
| 110 | `disk-forecast` | Predict when a disk fills up from dated usage samples (straight-line trend) | `dtk disk-forecast usage.txt --size 500G` |

### Cloud, Terraform and reliability (26)

| # | Tool | What it does | Example |
|---|---|---|---|
| 111 | `sla` | Turn an availability percentage into allowed downtime, or downtime into a percentage | `dtk sla 99.95 --chain 3` |
| 112 | `error-budget` | How much of an SLO error budget is used, and how fast it is burning | `dtk error-budget --slo 99.9 --total 4200000 --failed 2900 --elapsed 12` |
| 113 | `cloud-cost` | Estimate monthly and yearly cost from hourly prices, storage and data transfer | `dtk cloud-cost --hourly 0.0832 --count 3 --storage-gb 300 --egress-gb 500 --discount 30` |
| 114 | `transfer-time` | How long a copy or backup takes for a size and link speed | `dtk transfer-time 2TB 1Gbps` |
| 115 | `aws-arn` | Split an AWS ARN into partition, service, region, account and resource | `dtk aws-arn arn:aws:iam::123456789012:role/deploy` |
| 116 | `aws-regions` | Look up AWS region codes and names (offline list; check AWS for new regions) | `dtk aws-regions europe` |
| 117 | `tf-vars-gen` | Read variable blocks in .tf files and write a terraform.tfvars template | `dtk tf-vars-gen ./infra > terraform.tfvars.example` |
| 118 | `tf-module-gen` | Create a Terraform module skeleton (main, variables, outputs, versions, README) | `dtk tf-module-gen vpc -o modules` |
| 119 | `iam-policy-gen` | Write a least-privilege AWS IAM policy for one S3 bucket | `dtk iam-policy-gen my-backups -a write --prefix db/` |
| 120 | `backoff` | Show a retry schedule with exponential backoff and jitter | `dtk backoff -b 1 -n 8 --jitter equal` |
| 121 | `capacity` | Size a service with Little's law: requests per second and latency to concurrency and instances | `dtk capacity --rps 1200 --latency 85 --per-instance 40` |
| 122 | `percentile` | p50/p90/p95/p99 and more from a list of numbers (latencies, sizes) | `awk '{print $NF}' access.log \| dtk percentile -` |
| 123 | `tf-cheats` | Searchable Terraform commands | `dtk tf-cheats state` |
| 124 | `aws-cheats` | Searchable AWS CLI commands | `dtk aws-cheats s3` |
| 125 | `aws-sg-audit` | Find security group rules open to the whole internet on sensitive ports | `aws ec2 describe-security-groups \| dtk aws-sg-audit -` |
| 126 | `aws-iam-audit` | Flag wide IAM policy statements: '*' actions or resources, NotAction, PassRole | `dtk aws-iam-audit policy.json` |
| 127 | `cost-report` | Summarise a cost CSV (from a billing export): total, top items and their share | `dtk cost-report billing.csv --by service --cost amount` |
| 128 | `instance-picker` | Pick the smallest EC2 instance types that fit a CPU and memory need (offline list) | `dtk instance-picker --cpu 6 --memory 20` |
| 129 | `s3-uri` | Read an S3 URL in any form (s3://, virtual-hosted, path-style) into bucket, key and region | `dtk s3-uri https://my-bucket.s3.eu-west-1.amazonaws.com/logs/2026/12/app.log.gz` |
| 130 | `azure-id` | Split an Azure resource ID into subscription, resource group, provider, type and name | `dtk azure-id /subscriptions/0000-1111/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-web-1` |
| 131 | `gcp-cheats` | Searchable Google Cloud (gcloud) commands | `dtk gcp-cheats ssh` |
| 132 | `az-cheats` | Searchable Azure CLI (az) commands | `dtk az-cheats aks` |
| 133 | `tag-audit` | Check cloud resources in JSON output for required tags (owner, env, cost centre) | `aws ec2 describe-instances \| dtk tag-audit - -t owner,env,cost-center` |
| 134 | `vpc-plan` | Plan subnets for a VPC: public, private and database tiers across availability zones | `dtk vpc-plan 10.20.0.0/16 -z 3 --tiers public,private,db --sizes 24,20,24` |
| 135 | `commit-savings` | Is a 1- or 3-year commitment worth it? Break-even and savings against on-demand | `dtk commit-savings --on-demand 0.192 --committed 0.121 --years 1 --usage 80` |
| 136 | `lambda-cost` | Estimate AWS Lambda cost from requests, duration and memory (type your region's prices) | `dtk lambda-cost --requests 30e6 --duration 120 --memory 1024` |

### Monitoring and logs (14)

| # | Tool | What it does | Example |
|---|---|---|---|
| 137 | `prom-rule-gen` | Write Prometheus alert rules for common problems (down, CPU, memory, disk, pods, 5xx, certs) | `dtk prom-rule-gen target-down disk-full -t disk-full=85 > alerts.yml` |
| 138 | `prom-rules-lint` | Check Prometheus rule files: for, severity, summary, names, durations, duplicates | `dtk prom-rules-lint rules/*.yml` |
| 139 | `prom-scrape-gen` | Write a Prometheus scrape job for fixed targets or for annotated Kubernetes pods | `dtk prom-scrape-gen node 10.0.1.10:9100 10.0.1.11:9100` |
| 140 | `alertmanager-gen` | Write an Alertmanager config: route by severity to Slack, email or a webhook | `dtk alertmanager-gen -r slack --channel '#ops-alerts' > alertmanager.yml` |
| 141 | `burn-rate` | Multi-window burn-rate alert thresholds for an SLO (the SRE workbook method) | `dtk burn-rate --slo 99.9` |
| 142 | `log-json` | Read JSON-lines logs as readable text, filtered by level, text or field | `kubectl logs deploy/api \| dtk log-json -l warn -f trace_id,path` |
| 143 | `log-time-hist` | Count log lines per minute or hour and draw bars, to spot spikes | `dtk log-time-hist /var/log/nginx/access.log -b 10min -g ' 502 '` |
| 144 | `log-between` | Print only the log lines between two times (stack traces stay with their line) | `dtk log-between app.log '2026-12-29 10:00' '2026-12-29 10:15'` |
| 145 | `grafana-dashboard-gen` | Write a Grafana dashboard JSON from titles and PromQL queries | `dtk grafana-dashboard-gen API -p 'Requests=sum(rate(http_requests_total[5m]))' -p 'p95=histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))'` |
| 146 | `metrics-parse` | Read Prometheus /metrics output: metric names, types and series counts (cardinality) | `curl -s localhost:9100/metrics \| dtk metrics-parse - -g node_disk` |
| 147 | `logfmt2json` | Convert logfmt lines (key=value key2="two words") to JSON lines | `dtk logfmt2json app.log \| dtk log-json - -l error` |
| 148 | `syslog-parse` | Split syslog lines into time, host, program and message; count by program | `dtk syslog-parse /var/log/syslog` |
| 149 | `blackbox-gen` | Write blackbox-exporter checks for URLs plus the Prometheus job that runs them | `dtk blackbox-gen https://example.com https://api.example.com/health` |
| 150 | `healthcheck-script` | Write a bash health-check script for URLs, ports, disks and services (cron friendly) | `dtk healthcheck-script --url https://example.com/health --port db:5432 --disk /:85 --service nginx > check.sh` |

### Security (14)

| # | Tool | What it does | Example |
|---|---|---|---|
| 151 | `cert-decode` | Read PEM certificates offline: subject, issuer, names, dates, days left | `dtk cert-decode /etc/nginx/certs/fullchain.pem` |
| 152 | `csr-gen` | Write an OpenSSL config and the commands to make a key and CSR with SAN names | `dtk csr-gen api.example.com --san www.example.com 10.0.0.5 > csr.cnf` |
| 153 | `pem-split` | List the blocks in a PEM bundle, and optionally save each to its own file | `dtk pem-split fullchain.pem -o parts/` |
| 154 | `ssh-key-info` | Show type, size and fingerprints of SSH public keys (as ssh-keygen -lf does) | `dtk ssh-key-info ~/.ssh/id_ed25519.pub` |
| 155 | `authorized-keys-audit` | Check an authorized_keys file: weak or old key types, duplicates, missing comments | `dtk authorized-keys-audit /home/deploy/.ssh/authorized_keys` |
| 156 | `sshd-audit` | Check an sshd_config for risky settings (root login, passwords, weak crypto) | `dtk sshd-audit /etc/ssh/sshd_config` |
| 157 | `pass-strength` | Estimate how strong a password is, without printing it (reads stdin) | `dtk pass-strength      # then type the password` |
| 158 | `htpasswd` | Make an htpasswd line for nginx or Apache basic auth (apr1, reads the password from stdin) | `dtk htpasswd admin >> /etc/nginx/.htpasswd     # then type the password` |
| 159 | `totp` | Show the current 6-digit TOTP code for a base32 secret (test your 2FA setup) | `dtk totp        # then paste the base32 secret` |
| 160 | `csp-gen` | Build a Content-Security-Policy header, strict by default | `dtk csp-gen --script https://cdn.jsdelivr.net --img data: --connect https://api.example.com` |
| 161 | `sec-headers-gen` | Write security response headers for nginx, Apache or Caddy | `dtk sec-headers-gen nginx > /etc/nginx/snippets/security-headers.conf` |
| 162 | `perm-audit` | Find setuid/setgid files, world-writable files and folders, and files with no owner | `sudo dtk perm-audit /opt` |
| 163 | `firewall-gen` | Write a default-deny firewall for ufw, iptables or nftables that keeps SSH open | `dtk firewall-gen ufw --allow 22,443 --allow-from 9100=10.0.0.0/8 > fw.sh` |
| 164 | `secret-entropy` | Find random-looking strings (likely keys or tokens) that pattern scanners miss | `dtk secret-entropy config/ .env.example` |

### Terraform, Ansible and Helm (14)

| # | Tool | What it does | Example |
|---|---|---|---|
| 165 | `tf-plan-summary` | Summarise 'terraform show -json' plan output; exit 1 if anything is deleted or replaced | `terraform show -json tfplan \| dtk tf-plan-summary -` |
| 166 | `tf-state-list` | List resources in a Terraform state file by type and module | `terraform state pull \| dtk tf-state-list -` |
| 167 | `tf-lint` | Check .tf files for unpinned versions and modules, missing descriptions, open ingress, secrets | `dtk tf-lint infra/` |
| 168 | `tf-backend-gen` | Write a remote state backend block (S3, Azure, GCS) and the commands to create its storage | `dtk tf-backend-gen s3 acme-tf-state -k network/prod.tfstate -r eu-west-1` |
| 169 | `tf-outputs` | Turn 'terraform output -json' into .env lines, a table or shell exports | `terraform output -json \| dtk tf-outputs - -f export > out.sh` |
| 170 | `ansible-inventory-gen` | Write an Ansible inventory (INI or YAML) from group=host lists or a CSV | `dtk ansible-inventory-gen web=10.0.1.10,10.0.1.11 db=10.0.2.5 > inventory.ini` |
| 171 | `ansible-playbook-gen` | Write a starter playbook: packages, a service, a user, a config file | `dtk ansible-playbook-gen web -p nginx,certbot -s nginx --user deploy > site.yml` |
| 172 | `ansible-lint-lite` | Quick checks for playbooks: unnamed tasks, shell instead of modules, latest, secrets | `dtk ansible-lint-lite site.yml roles/*/tasks/*.yml` |
| 173 | `ansible-role-gen` | Create an Ansible role folder: tasks, handlers, defaults, templates, meta | `dtk ansible-role-gen nginx -o roles` |
| 174 | `helm-values-diff` | Show which Helm values differ between two values files | `dtk helm-values-diff values-staging.yaml values-prod.yaml` |
| 175 | `helm-set-flags` | Turn a values YAML into --set flags (for one-line installs and CI) | `dtk helm-set-flags overrides.yaml` |
| 176 | `helm-chart-gen` | Create a small, clean Helm chart (Deployment, Service, helpers, values) | `dtk helm-chart-gen api -i ghcr.io/me/api -p 8080 -o charts` |
| 177 | `kustomize-gen` | Create a Kustomize base and overlays (dev, prod) around your manifests | `dtk kustomize-gen -o deploy --overlays staging prod` |
| 178 | `cloud-init-gen` | Write cloud-init user-data: a sudo user with your SSH key, packages, updates, commands | `dtk cloud-init-gen deploy ~/.ssh/id_ed25519.pub --hostname web-1 -c 'systemctl enable --now nginx'` |

### Databases (12)

| # | Tool | What it does | Example |
|---|---|---|---|
| 179 | `db-url` | Split a database URL into parts, env vars, JDBC and libpq forms (password hidden) | `dtk db-url 'postgres://app:s3cret@db.internal:5432/shop?sslmode=require'` |
| 180 | `db-conn-convert` | Convert a libpq 'host=.. dbname=..' string or a JDBC URL into a normal database URL | `dtk db-conn-convert 'host=db port=5432 dbname=shop user=app sslmode=require'` |
| 181 | `sql-format` | Make a one-line SQL query readable: keywords in capitals, one clause per line | `dtk sql-format "select id,name from users u left join orders o on o.user_id=u.id where o.total>100 and u.active order by name"` |
| 182 | `pg-tune` | Starting values for postgresql.conf from RAM, CPUs, storage and workload | `dtk pg-tune --ram 16 --cpus 4 --type oltp` |
| 183 | `mysql-tune` | Starting values for my.cnf (InnoDB) from RAM and whether the server is only for MySQL | `dtk mysql-tune --ram 32` |
| 184 | `redis-mem` | Rough memory needed for Redis keys, and a maxmemory setting | `dtk redis-mem --keys 5e6 --key-size 24 --value-size 200 --ram 8` |
| 185 | `backup-retention` | Decide which dated backups to keep (daily, weekly, monthly, yearly); never deletes | `ls /backups \| dtk backup-retention - --only-delete` |
| 186 | `csv2sql` | Turn a CSV file into INSERT statements | `dtk csv2sql customers customers.csv --numbers --empty-null > load.sql` |
| 187 | `sql-safety` | Flag dangerous SQL before you run it: DELETE/UPDATE without WHERE, DROP, TRUNCATE | `dtk sql-safety migration.sql && psql -f migration.sql` |
| 188 | `db-cheats` | Searchable PostgreSQL, MySQL, Redis and MongoDB commands for daily checks | `dtk db-cheats locks` |
| 189 | `pool-size` | Size database connection pools so all app instances fit under max_connections | `dtk pool-size --cores 8 --instances 12 --max-connections 300` |
| 190 | `dump-cmd` | Write backup and restore commands (with date stamp, compression, clean-up) for a database | `dtk dump-cmd postgres shop --host db.internal --dir /backups` |

### CI/CD and release (10)

| # | Tool | What it does | Example |
|---|---|---|---|
| 191 | `gitlab-ci-gen` | Write a .gitlab-ci.yml with test, image build and manual deploy stages | `dtk gitlab-ci-gen python > .gitlab-ci.yml` |
| 192 | `jenkinsfile-gen` | Write a declarative Jenkinsfile: checkout, test, build image, approve, deploy | `dtk jenkinsfile-gen --image registry.example.com/shop/api > Jenkinsfile` |
| 193 | `gha-lint` | Check GitHub Actions workflows for unpinned actions, wide permissions and script injection | `dtk gha-lint .github/workflows/*.yml` |
| 194 | `gha-matrix` | Expand a GitHub Actions matrix (with include and exclude) to see every job it makes | `dtk gha-matrix .github/workflows/ci.yml -j test` |
| 195 | `docker-tags` | Work out image tags from a git ref and commit (like docker/metadata-action) | `dtk docker-tags ghcr.io/me/api --ref refs/tags/v1.4.2 --sha 3f9c2a1d` |
| 196 | `version-bump` | Bump the version in package.json, pyproject.toml, Chart.yaml or VERSION (dry run unless --write) | `dtk version-bump minor --write && git commit -am 'chore: release'` |
| 197 | `deploy-window` | Exit 1 outside the allowed deploy days and hours, or on a freeze date (for CI gates) | `dtk deploy-window --days mon-thu --hours 09-16 --freeze 2026-12-20:2027-01-05 \|\| exit 1` |
| 198 | `dora` | DORA metrics from a CSV of deployments: frequency, lead time, change failure rate, time to restore | `dtk dora deployments.csv` |
| 199 | `pre-commit-gen` | Write a .pre-commit-config.yaml for your stacks (with a leaked-secret check) | `dtk pre-commit-gen python terraform shell > .pre-commit-config.yaml && pre-commit install` |
| 200 | `makefile-gen` | Write a Makefile with a self-documenting help target for Docker and Kubernetes work | `dtk makefile-gen --image ghcr.io/me/api > Makefile && make help` |

## Run the tests

```bash
cd devops-toolkit
python3 -m unittest discover -s tests -v      # every tool is tested
DTK_NET=1 python3 -m unittest discover -s tests   # also tests that use the internet
```

The tests start a small local web server for the HTTP tools, a temporary git repository for the git tools, and use openssl for the certificate tools when it is installed. A last test fails if any of the 200 tools has no test.

## Add your own tool

Each tool is one function in `dtk/tools/<group>.py`:

```python
@tool("my-tool", "linux", "One line that says what it does",
      arg("path", help="a folder"), example="dtk my-tool /var/log")
def my_tool(a):
    return f"you asked about {a.path}"
```

Return text, or `(text, exit_code)` for a check. Raise `ToolError("message")` for bad input. Then add a test in `tests/test_dtk_more.py`.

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
  dtk/tools/obs.py     Prometheus rules and scrapes, Alertmanager, Grafana, logs
  dtk/tools/sec.py     certificates, SSH, sshd, passwords, headers, firewalls
  dtk/tools/iac.py     Terraform plans and state, Ansible, Helm, Kustomize, cloud-init
  dtk/tools/db.py      database URLs, SQL format and safety, tuning, backups
  dtk/tools/k8s_more.py  RBAC, PDB, jobs, quotas, diffs, deprecations, pod triage
  dtk/tools/cicd.py    GitLab CI, Jenkins, Actions checks, image tags, deploy gates, DORA
  dtk/tools/cloud_more.py  AWS audits, costs, instance picker, VPC planner, Azure, GCP
  dtk/tools/sysnet.py  logrotate, crontab, fstab, sysctl, MTU, IPv6, SPF, load test, curl
  tests/test_dtk.py       tests for the first 100 tools
  tests/test_dtk_more.py  tests for the next 100 tools
  tests/test_zz_coverage.py  fails if any tool has no test
```
