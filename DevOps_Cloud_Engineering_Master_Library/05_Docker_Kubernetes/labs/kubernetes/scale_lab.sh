#!/usr/bin/env bash
# Automatic scaling (HPA) under load. Needs metrics-server and the chart. About 100 seconds.
set -euo pipefail
cd "$(dirname "$0")/.."; IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' lab-control-plane); K="kubectl -n wallet"
helm -n wallet upgrade wallet helm/wallet --reuse-values --set autoscaling.enabled=true,autoscaling.min=2,autoscaling.max=5,autoscaling.cpuPercent=60 --wait --timeout 60s | grep REVISION
show() { printf '%3s s  %s\n' "$SECONDS" "$($K get hpa wallet-api --no-headers | awk '{print "cpu", $4, "min", $(NF-3), "max", $(NF-2), "pods now", $(NF-1)}')"; }
SECONDS=0; show; P=(); trap 'kill "${P[@]}" 2>/dev/null || true' EXIT
for _ in 1 2 3 4 5 6; do (while :; do curl -s --noproxy '*' -o /dev/null -H 'Host: wallet.bank.lab' "http://$IP:30080/v1/wallets/100"; done) & P+=($!); done
for _ in 1 2 3 4 5 6; do sleep 12; show; done; $K get events --field-selector involvedObject.name=wallet-api,involvedObject.kind=HorizontalPodAutoscaler -o jsonpath='{range .items[*]}{.message}{"\n"}{end}' | grep -i size | tail -3
