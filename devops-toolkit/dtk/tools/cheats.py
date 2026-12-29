"""Searchable references and cheat sheets (8 tools)."""
from ..core import arg, tool

PORTS = [
    ("20/21", "FTP data / control"), ("22", "SSH, SCP, SFTP"), ("23", "Telnet (avoid)"), ("25", "SMTP"),
    ("53", "DNS (UDP and TCP)"), ("67/68", "DHCP"), ("69", "TFTP"), ("80", "HTTP"), ("110", "POP3"),
    ("123", "NTP (UDP)"), ("143", "IMAP"), ("161/162", "SNMP / SNMP traps"), ("179", "BGP"), ("389", "LDAP"),
    ("443", "HTTPS"), ("445", "SMB"), ("465/587", "SMTP over TLS / submission"), ("514", "Syslog (UDP)"),
    ("636", "LDAPS"), ("873", "rsync"), ("993/995", "IMAPS / POP3S"), ("1433", "Microsoft SQL Server"),
    ("1521", "Oracle database"), ("1883/8883", "MQTT / MQTT over TLS"), ("2049", "NFS"),
    ("2181", "ZooKeeper"), ("2375/2376", "Docker API (2375 is unencrypted: never expose)"),
    ("2379/2380", "etcd client / peer"), ("2905", "M3UA (SIGTRAN)"), ("3000", "Grafana (common)"),
    ("3268", "Active Directory global catalog"), ("3306", "MySQL / MariaDB"), ("3389", "RDP"),
    ("3868", "Diameter"), ("4369", "Erlang port mapper (RabbitMQ)"), ("5060/5061", "SIP / SIP over TLS"),
    ("5432", "PostgreSQL"), ("5601", "Kibana"), ("5672", "AMQP (RabbitMQ)"), ("5900", "VNC"),
    ("5985/5986", "WinRM HTTP / HTTPS"), ("6379", "Redis"), ("6443", "Kubernetes API server"),
    ("8080", "HTTP alternative, Jenkins, proxies"), ("8200", "HashiCorp Vault"), ("8300-8302", "Consul"),
    ("8443", "HTTPS alternative"), ("8500", "Consul UI / API"), ("9000", "SonarQube, MinIO, PHP-FPM"),
    ("9090", "Prometheus"), ("9092", "Kafka"), ("9093", "Alertmanager"), ("9100", "Node exporter"),
    ("9200/9300", "Elasticsearch HTTP / transport"), ("10250", "kubelet API"), ("10255", "kubelet read-only (old)"),
    ("11211", "Memcached"), ("15672", "RabbitMQ management"), ("27017", "MongoDB"), ("30000-32767", "Kubernetes NodePort range"),
    ("36412", "S1AP (4G, SCTP)"), ("38412", "NGAP (5G, SCTP)"), ("2152", "GTP-U user plane"), ("2123", "GTP-C control"),
    ("8805", "PFCP (5G N4)"),
]

HTTP = [
    ("100", "Continue"), ("101", "Switching Protocols (websocket upgrade)"), ("200", "OK"), ("201", "Created"),
    ("202", "Accepted: work queued"), ("204", "No Content"), ("206", "Partial Content (range request)"),
    ("301", "Moved Permanently"), ("302", "Found (temporary redirect)"), ("304", "Not Modified (cache is fine)"),
    ("307", "Temporary Redirect, keep method"), ("308", "Permanent Redirect, keep method"),
    ("400", "Bad Request: the client sent something wrong"), ("401", "Unauthorized: no or bad credentials"),
    ("403", "Forbidden: known user, not allowed"), ("404", "Not Found"), ("405", "Method Not Allowed"),
    ("408", "Request Timeout"), ("409", "Conflict: e.g. version clash"), ("410", "Gone"),
    ("413", "Payload Too Large: raise client_max_body_size in nginx"), ("414", "URI Too Long"),
    ("415", "Unsupported Media Type: check Content-Type"), ("422", "Unprocessable Content: validation failed"),
    ("425", "Too Early"), ("429", "Too Many Requests: rate limited, read Retry-After"),
    ("431", "Request Header Fields Too Large: big cookies"), ("499", "Client Closed Request (nginx): client gave up"),
    ("500", "Internal Server Error: read the app log"), ("501", "Not Implemented"),
    ("502", "Bad Gateway: proxy could not talk to the upstream (down, wrong port, crashed)"),
    ("503", "Service Unavailable: overloaded, maintenance or no healthy backends"),
    ("504", "Gateway Timeout: upstream too slow; check proxy_read_timeout and the app"),
    ("505", "HTTP Version Not Supported"),
]

DOCKER = [
    ("docker ps -a", "all containers, running and stopped"),
    ("docker logs -f --tail 100 NAME", "follow the last 100 log lines"),
    ("docker exec -it NAME sh", "open a shell inside a running container"),
    ("docker inspect NAME --format '{{.State.Health.Status}}'", "health of a container"),
    ("docker stats --no-stream", "CPU and memory of every container once"),
    ("docker build -t app:1.0 .", "build an image from the Dockerfile here"),
    ("docker build --no-cache --pull -t app:1.0 .", "clean rebuild with fresh base images"),
    ("docker buildx build --platform linux/amd64,linux/arm64 -t app:1.0 --push .", "multi-arch build and push"),
    ("docker run -d --name web -p 8080:80 --restart unless-stopped nginx:1.27", "run a service in the background"),
    ("docker run --rm -it --entrypoint sh IMAGE", "debug an image with a shell"),
    ("docker cp NAME:/path/file .", "copy a file out of a container"),
    ("docker image ls --format '{{.Size}}\\t{{.Repository}}:{{.Tag}}' | sort -h", "images by size"),
    ("docker history IMAGE", "layers and their sizes"),
    ("docker system df", "disk used by images, containers, volumes, cache"),
    ("docker system prune -f", "remove stopped containers, dangling images, unused networks"),
    ("docker volume ls -f dangling=true", "volumes no container uses"),
    ("docker network inspect bridge", "containers and IPs on a network"),
    ("docker compose up -d --build", "start or update a compose stack"),
    ("docker compose logs -f SERVICE", "follow one service's logs"),
    ("docker compose ps", "state of the stack"),
    ("docker compose down -v", "stop the stack and delete its volumes (data is lost)"),
    ("docker compose config", "show the final merged compose file"),
    ("docker tag app:1.0 ghcr.io/me/app:1.0 && docker push ghcr.io/me/app:1.0", "tag and push to a registry"),
    ("docker save app:1.0 | gzip > app.tar.gz", "export an image to a file (offline sites)"),
    ("docker load < app.tar.gz", "import an image file"),
    ("docker events --since 10m", "what Docker did in the last 10 minutes"),
]

KUBECTL = [
    ("kubectl config get-contexts", "clusters you can talk to"),
    ("kubectl config use-context NAME", "switch cluster"),
    ("kubectl config set-context --current --namespace=NS", "set the default namespace"),
    ("kubectl get pods -A -o wide", "all pods, with node and IP"),
    ("kubectl get pods --field-selector=status.phase!=Running -A", "pods that are not running"),
    ("kubectl describe pod POD", "events and reasons: start here when a pod fails"),
    ("kubectl logs POD -c CONTAINER --previous", "logs of the crashed container before the restart"),
    ("kubectl logs -f deploy/NAME --all-containers --since=15m", "follow a deployment's logs"),
    ("kubectl exec -it POD -- sh", "shell inside a pod"),
    ("kubectl debug -it POD --image=busybox:1.36 --target=CONTAINER", "debug container in a running pod"),
    ("kubectl get events -A --sort-by=.lastTimestamp | tail -30", "latest cluster events"),
    ("kubectl top nodes / kubectl top pods -A --sort-by=memory", "live CPU and memory (needs metrics-server)"),
    ("kubectl rollout status deploy/NAME", "wait for a rollout"),
    ("kubectl rollout history deploy/NAME", "previous revisions"),
    ("kubectl rollout undo deploy/NAME", "roll back to the previous revision"),
    ("kubectl rollout restart deploy/NAME", "restart all pods one by one"),
    ("kubectl scale deploy/NAME --replicas=3", "change replicas"),
    ("kubectl set image deploy/NAME app=IMAGE:TAG", "deploy a new image"),
    ("kubectl apply -f k8s/ --dry-run=server", "check manifests against the cluster without changing it"),
    ("kubectl diff -f k8s/", "what apply would change"),
    ("kubectl port-forward svc/NAME 8080:80", "reach a service from your laptop"),
    ("kubectl get secret NAME -o jsonpath='{.data.KEY}' | base64 -d", "read one secret value"),
    ("kubectl auth can-i create deployments --as=system:serviceaccount:NS:SA", "test RBAC"),
    ("kubectl cordon NODE && kubectl drain NODE --ignore-daemonsets --delete-emptydir-data", "empty a node for maintenance"),
    ("kubectl uncordon NODE", "let pods schedule again"),
    ("kubectl get pod POD -o yaml | less", "the full live object"),
    ("kubectl explain deployment.spec.strategy", "built-in field documentation"),
    ("kubectl api-resources", "every resource type and short name"),
]

GIT = [
    ("git status -sb", "short status with branch"),
    ("git log --oneline --graph --decorate -20", "recent history as a graph"),
    ("git switch -c feature/x", "new branch"),
    ("git add -p", "stage parts of files"),
    ("git commit --amend --no-edit", "add staged changes to the last commit (before pushing)"),
    ("git fetch --prune", "update remote branches, drop deleted ones"),
    ("git pull --rebase", "update without a merge commit"),
    ("git rebase -i HEAD~5", "clean up the last 5 commits"),
    ("git stash push -m 'wip' / git stash pop", "park and restore changes"),
    ("git diff --staged", "what will be committed"),
    ("git restore FILE", "throw away changes in a file"),
    ("git restore --staged FILE", "unstage a file"),
    ("git reset --soft HEAD~1", "undo the last commit, keep changes staged"),
    ("git revert SHA", "undo a pushed commit with a new commit"),
    ("git reflog", "find lost commits after a bad reset"),
    ("git cherry-pick SHA", "copy one commit to this branch"),
    ("git bisect start / good / bad", "find the commit that broke something"),
    ("git blame -L 10,30 FILE", "who changed these lines"),
    ("git log -S 'text' --oneline", "commits that added or removed some text"),
    ("git tag -a v1.2.0 -m 'v1.2.0' && git push origin v1.2.0", "make and push a release tag"),
    ("git branch --merged main | grep -v main", "branches already merged"),
    ("git push --force-with-lease", "safer force push"),
    ("git clean -fdn", "show untracked files that clean would delete (-n is a dry run)"),
    ("git worktree add ../hotfix main", "second working folder for a hotfix"),
    ("git config --global pull.rebase true", "always rebase on pull"),
]

LINUX = [
    ("df -hT", "disk space per filesystem"), ("du -xh --max-depth=1 / | sort -h", "biggest folders"),
    ("free -h", "memory and swap"), ("uptime / top / htop", "load and busy processes"),
    ("ps aux --sort=-%mem | head", "top memory users"), ("ss -tulpn", "listening ports and programs"),
    ("ss -tan state established | wc -l", "count open TCP connections"),
    ("lsof -i :8080", "who uses a port"), ("lsof +L1", "deleted files still holding disk space"),
    ("journalctl -u NAME -f --since '1 hour ago'", "follow a service log"),
    ("journalctl -p err -b", "errors since boot"), ("systemctl status NAME", "state of a service"),
    ("systemctl --failed", "failed units"), ("dmesg -T | tail -50", "kernel messages (OOM, disk errors)"),
    ("grep -i 'killed process' /var/log/syslog /var/log/messages", "OOM killer events"),
    ("tail -F /var/log/nginx/error.log", "follow a log even after rotation"),
    ("find / -xdev -type f -size +500M 2>/dev/null", "files bigger than 500 MB"),
    ("find /var/log -name '*.gz' -mtime +30 -delete", "delete compressed logs older than 30 days"),
    ("ip a / ip r", "addresses and routes"), ("dig +short NAME / dig NAME @8.8.8.8", "DNS lookup"),
    ("curl -sv -o /dev/null https://HOST", "TLS and HTTP handshake details"),
    ("curl -w '%{time_total}\\n' -o /dev/null -s URL", "time one request"),
    ("openssl s_client -connect HOST:443 -servername HOST </dev/null | openssl x509 -noout -dates",
     "certificate dates"),
    ("tcpdump -i any -nn port 53", "watch DNS packets"), ("mtr -rwzc 50 HOST", "path and packet loss report"),
    ("rsync -avzP --dry-run SRC DEST", "copy with progress (remove --dry-run to copy)"),
    ("tar -czf backup-$(date +%F).tar.gz DIR", "dated archive"),
    ("chown -R app:app DIR && chmod -R u=rwX,go=rX DIR", "fix ownership and safe permissions"),
    ("sudo -u USER -i", "become another user"), ("last -n 20 / who", "recent and current logins"),
    ("crontab -l / crontab -e", "list or edit cron jobs"), ("timedatectl / chronyc tracking", "time and NTP sync"),
    ("vmstat 1 5 / iostat -xz 1 3", "CPU, memory and disk pressure"),
]

TERRAFORM = [
    ("terraform init -upgrade", "download providers and modules"),
    ("terraform fmt -recursive", "format every file"), ("terraform validate", "check syntax and types"),
    ("terraform plan -out=tfplan", "save a plan to apply later"), ("terraform apply tfplan", "apply exactly that plan"),
    ("terraform plan -target=module.vpc", "plan one part only (for emergencies)"),
    ("terraform plan -refresh-only", "see drift between state and the real world"),
    ("terraform state list", "resources in the state"), ("terraform state show ADDRESS", "one resource's attributes"),
    ("terraform state mv OLD NEW", "rename without destroying (or use a moved block)"),
    ("terraform import ADDRESS ID", "adopt an existing resource (or use an import block)"),
    ("terraform state rm ADDRESS", "forget a resource without deleting it"),
    ("terraform output -json", "outputs for scripts"), ("terraform workspace list / select NAME", "workspaces"),
    ("terraform providers lock -platform=linux_amd64 -platform=darwin_arm64", "lock file for all platforms"),
    ("terraform force-unlock LOCK_ID", "remove a stuck state lock (be sure nobody is running)"),
    ("terraform graph | dot -Tsvg > graph.svg", "dependency picture"),
    ("TF_LOG=DEBUG terraform plan", "debug provider errors"),
    ("terraform console", "try expressions and functions"),
]

AWS = [
    ("aws sts get-caller-identity", "who am I (account, role)"),
    ("aws configure list-profiles / export AWS_PROFILE=NAME", "switch profile"),
    ("aws sso login --profile NAME", "sign in with IAM Identity Center"),
    ("aws ec2 describe-instances --filters Name=instance-state-name,Values=running --query "
     "'Reservations[].Instances[].[InstanceId,InstanceType,PrivateIpAddress,Tags[?Key==`Name`]|[0].Value]' --output table",
     "running instances"),
    ("aws ssm start-session --target i-0123456789", "shell on an instance without SSH"),
    ("aws s3 ls s3://BUCKET/prefix/ --recursive --human-readable --summarize", "list and size a prefix"),
    ("aws s3 sync ./dist s3://BUCKET --delete --dryrun", "preview a sync (remove --dryrun to run)"),
    ("aws s3 presign s3://BUCKET/key --expires-in 3600", "temporary download link"),
    ("aws logs tail /aws/lambda/NAME --follow --since 15m", "follow CloudWatch logs"),
    ("aws eks update-kubeconfig --name CLUSTER --region REGION", "kubectl access to EKS"),
    ("aws ecr get-login-password | docker login --username AWS --password-stdin ACCOUNT.dkr.ecr.REGION.amazonaws.com",
     "log Docker in to ECR"),
    ("aws iam simulate-principal-policy --policy-source-arn ARN --action-names s3:GetObject", "test a permission"),
    ("aws ce get-cost-and-usage --time-period Start=2026-12-01,End=2027-01-01 --granularity MONTHLY "
     "--metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE", "cost by service"),
    ("aws rds describe-db-instances --query 'DBInstances[].[DBInstanceIdentifier,DBInstanceStatus,Engine]'",
     "databases and state"),
    ("aws secretsmanager get-secret-value --secret-id NAME --query SecretString --output text", "read a secret"),
    ("aws cloudformation describe-stack-events --stack-name NAME --max-items 20", "why a stack failed"),
]


def _ref(name, category, help_, rows, headers, example):
    def fn(a):
        q = " ".join(a.query).lower()
        hits = [r for r in rows if not q or q in r[0].lower() or q in r[1].lower()]
        if not hits:
            return ("Nothing matches.", 1)
        w = min(max(len(r[0]) for r in hits), 60)
        out = [f"{headers[0].ljust(w)}  {headers[1]}", f"{'-' * w}  {'-' * len(headers[1])}"]
        for k, v in hits:
            if len(k) > w:
                out += [k, f"{' ' * w}  {v}"]
            else:
                out.append(f"{k.ljust(w)}  {v}")
        return "\n".join(out)
    tool(name, category, help_, arg("query", nargs="*", help="words to search for"), example=example)(fn)


_ref("ports", "net", "Look up well-known ports (web, databases, Kubernetes, telecom)", PORTS,
     ("Port", "Service"), "dtk ports redis")
_ref("http-status", "net", "Explain HTTP status codes and what to check for each", HTTP,
     ("Code", "Meaning"), "dtk http-status 502")
_ref("docker-cheats", "container", "Searchable Docker and Compose commands", DOCKER,
     ("Command", "What it does"), "dtk docker-cheats logs")
_ref("kubectl-cheats", "k8s", "Searchable kubectl commands for daily work and incidents", KUBECTL,
     ("Command", "What it does"), "dtk kubectl-cheats rollout")
_ref("git-cheats", "git", "Searchable git commands, including how to undo things", GIT,
     ("Command", "What it does"), "dtk git-cheats undo")
_ref("linux-cheats", "linux", "Searchable Linux commands for disks, logs, network and services", LINUX,
     ("Command", "What it does"), "dtk linux-cheats disk")
_ref("tf-cheats", "cloud", "Searchable Terraform commands", TERRAFORM, ("Command", "What it does"),
     "dtk tf-cheats state")
_ref("aws-cheats", "cloud", "Searchable AWS CLI commands", AWS, ("Command", "What it does"), "dtk aws-cheats s3")
