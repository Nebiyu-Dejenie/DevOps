#!/usr/bin/env bash
# Capstone: a complete small payment platform. Release by Git, payments, backup, TOTAL LOSS of the platform, rebuild from Git and backup, financial check. About 90 seconds.
# Needs the lab cluster of Document 05 (kind "lab", Traefik, Flux source- and kustomize-controller, images wallet-api:1.1.0 and postgres:16-alpine). Uses only the namespace "platform".
set -euo pipefail
S=$(cd "$(dirname "$0")" && pwd); L=$S/../../05_Docker_Kubernetes/labs; W=$S/../../17_Mobile_Money_Fintech/labs/wallet_api; D=$(mktemp -d); umask 077
[ "$(kubectl config current-context)" = kind-lab ] || { echo "wrong cluster"; exit 2; }
HOST=$(docker network inspect kind -f '{{range .IPAM.Config}}{{.Gateway}} {{end}}' | tr ' ' '\n' | grep -m1 '\.'); IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' lab-control-plane); export IP
K="kubectl -n platform"; step() { printf '\n=== %3s s  %s\n' "$SECONDS" "$*"; }; export GIT_CONFIG_GLOBAL=$D/gc; git config --global user.name Lab; git config --global user.email lab@bank.lab; git config --global init.defaultBranch main
trap 'kubectl -n flux-system delete kustomization/platform gitrepository/platform --wait=false >/dev/null 2>&1; kubectl delete ns platform --wait=false >/dev/null 2>&1; kill "${G:-0}" 2>/dev/null; rm -rf "$D"' EXIT
secrets() { kubectl create ns platform --dry-run=client -o yaml | kubectl apply -f - >/dev/null 2>&1; $K create secret generic wallet-db --from-file=password="$D/safe_pw" >/dev/null; $K create secret generic wallet-api --from-literal=DATABASE_URL="postgresql://wallet:$(cat "$D/safe_pw")@db/wallet" --from-file=CALLBACK_SECRET="$D/safe_cb" >/dev/null; }
sql() { $K exec db-0 -- psql -U wallet -d wallet -qXAtc "$1"; }
ready() { for _ in $(seq 70); do [ "$($K get deploy wallet-api -o jsonpath='{.status.readyReplicas}' 2>/dev/null)" = 2 ] && return; sleep 1; done; $K get pods; exit 1; }
pay() { python3 - "$1" <<'P'
import collections, http.client, json, os, sys, uuid
n = collections.Counter()
for i in range(int(sys.argv[1])):
    c = http.client.HTTPConnection(os.environ["IP"], 30080, timeout=8); a, b = (100, 101) if i % 2 else (101, 100)
    c.request("POST", "/v1/transactions", json.dumps({"src": a, "dst": b, "amount": 1}), {"Host": "platform.bank.lab", "Content-Type": "application/json", "Idempotency-Key": uuid.uuid4().hex}); r = c.getresponse(); r.read(); n[r.status] += 1
print("  ", sys.argv[1], "payments, answers:", dict(n))
P
}
check() { sql "select 'payments ' || (select count(*) from transactions where status='SUCCESS') || ', ledger lines ' || count(*) || ', sum of the ledger ' || sum(case direction when 'D' then -amount else amount end) from ledger"; }
step "1. checks before anything is released"; helm lint "$L/helm/wallet" | tail -1; printf '%s' "$(openssl rand -hex 12)" > "$D/safe_pw"; printf '%s' "$(openssl rand -hex 12)" > "$D/safe_cb"
step "2. the wanted state goes into Git (no secrets inside)"; git init -q --bare "$D/config.git"; git clone -q "$D/config.git" "$D/w" 2>/dev/null; cd "$D/w"; mkdir app
kubectl create ns platform --dry-run=client -o yaml > app/ns.yaml; kubectl create configmap db-init -n platform --from-file=1.sql="$W/schema.sql" --from-file=2.sql="$W/seed.sql" --dry-run=client -o yaml > app/init.yaml
cp "$L/kubernetes/database.yaml" app/db.yaml; helm template wallet "$L/helm/wallet" --set replicas=2,image.tag=1.1.0,ingress.enabled=true,ingress.host=platform.bank.lab > app/wallet.yaml
printf 'namespace: platform\nresources: [ns.yaml, init.yaml, db.yaml, wallet.yaml]\n' > app/kustomization.yaml; git add .; git commit -qm "Wallet 1.1.0"; git push -q origin HEAD:main; echo "   $(git ls-files | wc -l) files, commit $(git rev-parse --short HEAD)"
step "3. secrets come from the safe, the rest is done by the GitOps agent"; secrets; python3 "$L/gitops/lab_git_server.py" "$HOST" 9301 "$D/config.git" & G=$!; sleep 1
kubectl apply -f - >/dev/null <<Y
apiVersion: source.toolkit.fluxcd.io/v1
kind: GitRepository
metadata: { name: platform, namespace: flux-system }
spec: { interval: 5s, url: "http://$HOST:9301/config.git", ref: { branch: main } }
---
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata: { name: platform, namespace: flux-system }
spec: { interval: 5s, retryInterval: 3s, path: ./app, prune: true, sourceRef: { kind: GitRepository, name: platform } }
Y
ready; sleep 3; $K get pods --no-headers | awk '{print "  ", $1, $2, $3}'
step "4. customers pay"; pay 200; echo "   $(check)"
step "5. backup, then 25 more payments that are NOT in the backup"; $K exec db-0 -- pg_dump -U wallet -d wallet -Fc > "$D/backup.dump"; echo "   $(stat -c %s "$D/backup.dump") bytes, readable: $(docker run -i --rm --entrypoint pg_restore postgres:16-alpine --list < "$D/backup.dump" | grep -c 'TABLE DATA') tables"; pay 25; before=$(sql "select ref from transactions" | sort | tee "$D/outside" | wc -l); T=$SECONDS
step "6. TOTAL LOSS: somebody deletes the whole namespace, with all disks"; { kubectl delete ns platform --wait=false; $K delete pods --all --force --grace-period=0; kubectl wait --for=delete ns/platform --timeout=40s; } >/dev/null 2>&1 || true
curl -s --noproxy '*' -o /dev/null -w '   customers see HTTP %{http_code}\n' -H 'Host: platform.bank.lab' "http://$IP:30080/v1/wallets/100"
step "7. rebuild: secrets from the safe, platform from Git, data from the backup"; for _ in 1 2 3 4 5 6 7 8; do secrets && break; sleep 1; done 2>/dev/null; ready; echo "   platform is running again, but with an EMPTY start database: $(check)"
$K exec -i db-0 -- pg_restore -U wallet -d wallet --clean --if-exists --single-transaction < "$D/backup.dump"; echo "   after the restore: $(check)"; curl -s --noproxy '*' -H 'Host: platform.bank.lab' "http://$IP:30080/v1/wallets/100"; echo; echo "   RTO measured: $((SECONDS - T)) s"
step "8. the financial check decides if we may open"; sql "select ref from transactions" | sort > "$D/now"; echo "   payments known outside but missing inside: $(comm -23 "$D/outside" "$D/now" | wc -l) (of $before). First: $(comm -23 "$D/outside" "$D/now" | head -1)"; echo "   -> these go to reconciliation BEFORE customers may use the platform again"
