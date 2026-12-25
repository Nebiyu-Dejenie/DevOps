#!/usr/bin/env bash
# Kubernetes behaviour that matters for network functions, on your own PC. LAB ONLY: it deletes pods and drains a node.
# Start:  kind create cluster --name core55 --config kind.yaml ; kubectl apply -f udr.yaml ; ./udr_lab.sh
# End:    kind delete cluster --name core55
set -uo pipefail
[ "$(kubectl config current-context)" = kind-core55 ] || { echo "Wrong cluster. This script runs only on kind-core55"; exit 1; }
k() { kubectl -n core "$@"; }
get() { k exec "$1" -- python -c "import urllib.request as u;print(u.urlopen('http://$2:7777/${3:-}',timeout=2).read().decode())" 2>&1 | grep -v "exit code" | tail -1; }
ready() { k rollout status sts/udr --timeout=90s >/dev/null && echo "both copies ready"; }
echo "== 1 fixed names and places"; ready; k get pods -l app=udr -o custom-columns=POD:.metadata.name,NODE:.spec.nodeName,CLASS:.status.qosClass
echo "udm asks udr-0.udr: $(get udm udr-0.udr)   udm asks udr-1.udr: $(get udm udr-1.udr)"
echo "== 2 only udm may ask"; a=$(get stranger udr-0.udr); echo "stranger asks: $a"; [ "$a" = udr-0 ] && echo "THE RULE IS NOT ENFORCED: this network plug-in ignores it here. Fix for the lab: kubectl apply -f ../../../05_Docker_Kubernetes/labs/kubernetes/kube-router-firewall.yaml"
echo "== 3 pod deleted: same name, same disk"; k exec udr-0 -- sh -c 'echo subscriber-1 > /data/record'; k delete pod udr-0 >/dev/null; sleep 1; ready
echo "record after the restart: $(k exec udr-0 -- cat /data/record), starts on this disk: $(k exec udr-0 -- sh -c 'wc -l < /data/started')"
echo "== 4 sick copy: out of the service, not restarted"; k exec udr-1 -- touch /data/sick; sleep 5; k get pod udr-1 --no-headers
echo "addresses behind udr-any: $(k get endpoints udr-any -o jsonpath='{.subsets[*].addresses[*].targetRef.name}')"; k exec udr-1 -- rm /data/sick; sleep 4; ready
echo "== 5 update under load"; k exec udm -- python -c "
import time,urllib.request as u
ok=bad=0;seen=set();end=time.time()+42
while time.time()<end:
    try: seen.add(u.urlopen('http://udr-any:7777/',timeout=2).read().decode()); ok+=1
    except Exception as e: bad+=1; print(type(e).__name__, e)
    time.sleep(.02)
print('requests',ok,'errors',bad,'answered by',sorted(seen))" & sleep 1; k rollout restart sts/udr >/dev/null; ready; wait
echo "== 6 third copy without a third node"; k scale sts/udr --replicas=3 >/dev/null; sleep 4; k get pod udr-2 --no-headers; k get events --field-selector involvedObject.name=udr-2,reason=FailedScheduling -o jsonpath='{.items[-1:].message}'; echo; k scale sts/udr --replicas=2 >/dev/null
echo "== 7 maintenance of both nodes: the budget protects the last copy"; N0=$(k get pod udr-0 -o jsonpath='{.spec.nodeName}'); N1=$(k get pod udr-1 -o jsonpath='{.spec.nodeName}'); sleep 3
kubectl drain "$N0" --ignore-daemonsets --delete-emptydir-data --timeout=40s 2>&1 | grep -E "evicted|drained|rror"
k get pods -l app=udr --no-headers; k get events --field-selector involvedObject.name=udr-0,reason=FailedScheduling -o jsonpath='{.items[-1:].message}'; echo
kubectl drain "$N1" --ignore-daemonsets --delete-emptydir-data --timeout=8s 2>&1 | grep -iE "budget|evicted" | head -1
kubectl uncordon "$N0" "$N1"; ready
