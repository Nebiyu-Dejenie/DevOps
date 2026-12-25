#!/usr/bin/env bash
# Release experiments in the lab cluster: update under load, broken release with rollback, network rules, database failure.
# Needs: kind cluster "lab", namespace wallet with the chart installed (see Document 05, lab K1). About 80 seconds.
set -euo pipefail
cd "$(dirname "$0")/.."; IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' lab-control-plane); export IP
K="kubectl -n wallet"; up() { helm -n wallet upgrade wallet helm/wallet --set ingress.enabled=true "$@"; }; step() { printf '\n=== %s\n' "$*"; }
load() { python3 - "$1" <<'P' &
import collections, http.client, os, sys, threading, time
end, n = time.time() + float(sys.argv[1]), collections.Counter()
def run():
    while time.time() < end:
        try: c = http.client.HTTPConnection(os.environ["IP"], 30080, timeout=5); c.request("GET", "/v1/wallets/100", headers={"Host": "wallet.bank.lab"}); r = c.getresponse(); r.read(); n[r.status] += 1; c.close()
        except OSError as e: n[type(e).__name__] += 1
        time.sleep(0.02)
t = [threading.Thread(target=run) for _ in range(6)]; [x.start() for x in t]; [x.join() for x in t]; print("   customers saw:", dict(n))
P
L=$!; sleep 1; }
step "1. update 1.0.0 -> 1.1.0 while customers work"; load 30; up --set image.tag=1.1.0 --wait --timeout 60s | grep REVISION; $K get pods -l app.kubernetes.io/name=wallet -o 'custom-columns=POD:.metadata.name,IMAGE:.spec.containers[0].image,READY:.status.containerStatuses[0].ready'; wait $L
step "2. a release that never becomes ready"; load 16; up --set image.tag=9.9.9 --atomic --timeout 12s 2>&1 | tail -1 | cut -c1-140 || true; wait $L; helm -n wallet history wallet | tail -3 | cut -f1,3,6
step "3. network rules"; try() { kubectl -n "$1" exec "$2" -- timeout 4 "${@:3}" >/dev/null 2>&1 && echo allowed || echo blocked; }
kubectl -n default run probe --image=nginx:1.27-alpine --restart=Never >/dev/null 2>&1 || true; kubectl -n default wait --for=condition=Ready pod/probe --timeout=30s >/dev/null; A=$($K get pod -l app.kubernetes.io/name=wallet -o name | head -1)
echo "   other namespace -> API: $(try default probe wget -qO- http://wallet-api.wallet/health/live)"; echo "   API -> database: $(try wallet "$A" python3 -c "import socket; socket.create_connection(('db',5432),2)")"; echo "   API -> Kubernetes API: $(try wallet "$A" python3 -c "import socket; socket.create_connection(('kubernetes.default',443),2)")"; kubectl -n default delete pod probe --now >/dev/null
step "4. the database is away: pods stay alive, but receive no traffic"; $K scale sts/db --replicas=0 >/dev/null; sleep 14; $K get pods -l app.kubernetes.io/name=wallet --no-headers | awk '{print "  ", $1, "ready", $2, "restarts", $4}'; curl -s --noproxy '*' -o /dev/null -w '   customer sees: HTTP %{http_code}\n' -H 'Host: wallet.bank.lab' "http://$IP:30080/v1/wallets/100"
$K scale sts/db --replicas=1 >/dev/null; $K rollout status sts/db --timeout=40s >/dev/null; $K wait --for=condition=Ready pod -l app.kubernetes.io/name=wallet --timeout=30s >/dev/null; curl -s --noproxy '*' -H 'Host: wallet.bank.lab' "http://$IP:30080/v1/wallets/100"; echo "   (the same balance as before: the volume survived)"
