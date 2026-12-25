#!/usr/bin/env bash
# GitOps with Flux in the lab cluster: deploy by commit, repair drift, roll back by git revert.
# Needs: kind cluster "lab", Flux source-controller and kustomize-controller, image wallet-api, python3, git. About 60 seconds.
# The Git server is a small local one for this lab only (lab_git_server.py). Real projects use GitLab, GitHub or similar, with a deploy key.
set -euo pipefail
D=$(mktemp -d); HOST=$(docker network inspect kind -f '{{range .IPAM.Config}}{{.Gateway}} {{end}}' | tr ' ' '\n' | grep -m1 '\.'); step() { printf '\n=== %s\n' "$*"; }
export GIT_CONFIG_GLOBAL=$D/gc; git config --global user.name Lab; git config --global user.email lab@bank.lab; git config --global init.defaultBranch main
git init -q --bare "$D/config.git"; SRC=$(cd "$(dirname "$0")" && pwd)
python3 "$SRC/lab_git_server.py" "$HOST" 9300 "$D/config.git" & S=$!
trap 'kubectl delete ns gitops-demo --wait=false >/dev/null 2>&1; kubectl -n flux-system delete kustomization/demo gitrepository/demo --wait=false >/dev/null 2>&1; kill $S; rm -rf "$D"' EXIT
git clone -q "$D/config.git" "$D/w" 2>/dev/null; cd "$D/w"; mkdir app
cat > app/all.yaml <<'Y'
apiVersion: v1
kind: Namespace
metadata: { name: gitops-demo }
---
apiVersion: apps/v1
kind: Deployment
metadata: { name: web, namespace: gitops-demo }
spec:
  replicas: 2
  selector: { matchLabels: { app: web } }
  template:
    metadata: { labels: { app: web } }
    spec: { containers: [{ name: web, image: "nginx:1.27-alpine", env: [{ name: RELEASE, value: "one" }] }] }
Y
git add .; git commit -qm "Release one"; git push -q origin HEAD:main
kubectl apply -f - >/dev/null <<Y
apiVersion: source.toolkit.fluxcd.io/v1
kind: GitRepository
metadata: { name: demo, namespace: flux-system }
spec: { interval: 5s, url: "http://$HOST:9300/config.git", ref: { branch: main } }
---
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata: { name: demo, namespace: flux-system }
spec: { interval: 8s, path: ./app, prune: true, sourceRef: { kind: GitRepository, name: demo } }
Y
state() { kubectl -n gitops-demo get deploy web -o jsonpath='release {.spec.template.spec.containers[0].env[0].value}, replicas {.spec.replicas}' 2>/dev/null || echo none; }
until_is() { local t=$SECONDS; for _ in $(seq 60); do [ "$(state)" = "$1" ] && { echo "after $((SECONDS - t)) s: $(state)"; return; }; sleep 1; done; echo "NOT REACHED: $(state)"; kubectl -n flux-system get gitrepository,kustomization; exit 1; }
step "1. nobody runs kubectl apply for the application. The agent takes it from Git"; until_is "release one, replicas 2"
step "2. new release by commit"; sed -i 's/"one"/"two"/' app/all.yaml; git commit -qam "Release two"; git push -q origin HEAD:main; until_is "release two, replicas 2"
step "3. somebody changes production by hand"; kubectl -n gitops-demo scale deploy web --replicas=5; echo "now: $(state)"; until_is "release two, replicas 2"
step "4. rollback = git revert"; git revert --no-edit HEAD >/dev/null; git push -q origin HEAD:main; until_is "release one, replicas 2"
step "5. the history is the audit log"; git log --format='%h %an: %s'; kubectl -n flux-system get kustomization demo -o jsonpath='{.status.conditions[?(@.type=="Ready")].message}{"\n"}'
