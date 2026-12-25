---
title: "Docker and Kubernetes Complete Guide"
subtitle: "Document 05. From one container to a self-repairing platform"
---

# How to use this guide

**Tested:** everything marked **Tested output** ran on a Linux x86-64 machine: Docker with Compose, and Kubernetes 1.31.4 in a local cluster made with **kind** (Kubernetes in Docker, one node). **Not tested:** clusters with several nodes, ARM64 machines, managed cloud clusters, storage systems of vendors. Text about those is marked **illustrative**.

The example application is the demo wallet of Document 17. It runs with synthetic money.

| Your level | Read | Do |
|---|---|---|
| Beginner | Part A | Labs C1, C2 |
| Junior engineer | Part B, chapters 5 to 7 | Labs K1, K2 |
| Engineer | Chapters 8 to 11 | Labs K3, K4, K5 |
| Senior | Chapters 12 to 14 | Review the chart as if you had to approve it |

# Part A. Containers

# 1. What a container is

**One sentence:** a container is a normal Linux process that sees only its own files, its own network and its own process list, and that may use only a limited amount of memory and CPU.

> **Analogy.** A virtual machine is a house with its own foundation and heating. A container is a flat: own door, own rooms, but one shared building. The building is the Linux kernel.

| | Virtual machine | Container |
|---|---|---|
| Own kernel | yes | no, it shares the kernel of the host |
| Start | many seconds to minutes | below a second plus the start of the program |
| Isolation | strong | good, but weaker: one kernel for all |
| Typical use | databases, Windows, old systems, strong separation | applications, build jobs, tools |

**How Linux does it.** Three kernel features:

- **Namespaces** decide what a process *sees*: processes, network, mounts, host name, users.
- **cgroups** (control groups) decide how much it may *use*: memory, CPU, number of processes.
- **Layers** (overlay filesystem) let many containers share the same read-only files. Only the thin top layer is private and writable.

You can see that it is only a process: start a container and run `ps aux` on the host. The program is there.

| Term | Meaning |
|---|---|
| Image | Read-only package: files plus "how to start" |
| Container | One running copy of an image |
| Registry | Server that stores images |
| Tag | Movable name, for example `1.1.0` or `latest` |
| Digest | Fixed fingerprint, `sha256:…`. The same digest is always the same content |
| Volume | Storage that lives longer than the container |

# 2. A good Dockerfile

Compare two images of the same program, both built in the lab:

| | `Dockerfile.bad` | `Dockerfile` |
|---|---|---|
| Size on disk (**tested**) | 1.64 GB | 194 MB |
| Size to download (**tested**) | 425 MB | 47.8 MB |
| User | root | 10001 |
| Build tools inside | yes | no |

The rules behind the good one:

1. **Small base image.** Less to download, fewer packages with vulnerabilities.
2. **Multi-stage build.** The first stage builds, the last stage receives only the result.
3. **Copy the dependency list first, the program later.** A changed line of code then does not install all packages again (layer cache).
4. **`USER` with a number.** Kubernetes can then prove that it is not root.
5. **`CMD ["python3", "app.py"]`** and not `CMD python3 app.py`. In the first form the program itself is process 1 and receives the stop signal. In the second form a shell receives it, and the program is killed after the waiting time.
6. **No secrets in `ENV`, `ARG` or `COPY`.** Every layer can be read by everybody who has the image, also when a later layer deletes the file. Build secrets belong into `RUN --mount=type=secret`.
7. **Fixed versions.** `latest` is another program tomorrow.

## Commands of daily work

| Task | Command |
|---|---|
| Build | `docker build -t wallet-api:1.0.0 .` |
| What runs? | `docker ps`, with stopped ones `docker ps -a` |
| Messages | `docker logs -f --tail 50 NAME` |
| Look inside | `docker exec -it NAME sh` |
| Settings, addresses, exit code | `docker inspect NAME` |
| Resource use | `docker stats --no-stream` |
| Which layer is big? | `docker history IMAGE` |
| Disk use of Docker | `docker system df` |

> **Danger.** `docker system prune --volumes` and `docker compose down -v` delete **volumes**, which means data. Never use them on a server without knowing every volume. `docker system prune` without `--volumes` still removes stopped containers and their logs, which you may need for an investigation.

# 3. Networks, volumes and Compose

**Docker Compose** describes several containers in one file. It is right for development, tests and small internal services on one server. It does not move containers to another server when the first one dies.

The lab file `labs/container/compose.yaml` shows the pattern for a payment service:

```yaml
api:
  networks: [front, back]
  depends_on: { db: { condition: service_healthy } }
  read_only: true
  cap_drop: [ALL]
  security_opt: ["no-new-privileges:true"]
  mem_limit: 200m
web:
  ports: ["127.0.0.1:8088:80"]
  networks: [front]
networks:
  back: { internal: true }
```

- The database is only in the network `back`. The web server is only in `front`. So a broken web server cannot reach the database.
- `ports` with `127.0.0.1` is important. Without the address, Docker opens the port on **all** network cards. Docker writes its own firewall rules, and on many systems they are used **before** the rules of `ufw`. Many people learned this from a database that was suddenly public.

## Lab C1: the wallet in containers

**Prerequisites:** Docker with Compose. **Steps:**

```bash
cd labs/container
bash test_container.sh
```

**Tested results** and what each one proves:

| Test | Result | What it proves |
|---|---|---|
| Same payment sent twice | same reference, balance 975.00 | Idempotency works behind the web server |
| Which user? | 10001 | Not root |
| Write into the filesystem | `OSError: [Errno 30] Read-only file system` | An attacker cannot place a program there |
| Web server to database | blocked | The two networks separate |
| Database container deleted | readiness gives HTTP 503 | The service reports honestly that it cannot work |
| New database container | balance still 975.00 | The data is in the volume, not in the container |
| 64 MB limit, program needs more | exit code 137 | See below |
| Stop | 395 ms, exit code 0, last log line `stopped` | Clean stop, no killed payment |

**Cleanup:** the script removes its containers and volumes itself.

## Lab C2: read an exit code

| Exit code | Meaning | Look at |
|---|---|---|
| 0 | Program ended normally. A server should not do that | Is the command correct? |
| 1, 2 | Program error | `docker logs` |
| 125, 126, 127 | Docker error, not executable, command not found | Command and path |
| 137 | 128 + signal 9 (killed). Often the memory limit | `docker inspect -f '{{.State.OOMKilled}}' NAME` |
| 143 | 128 + signal 15: asked to stop, and it did | Normal at a stop |

# 4. Registries

A registry is the store between build and production. Rules for a bank:

- Production servers read only from the **own** registry, not from the internet.
- Every image is scanned before it may enter, and again later, because new vulnerabilities become known for old images.
- Tags of releases are **immutable**. Production uses the digest.
- Images are signed, and the cluster accepts only signed ones (Document 07).
- **Check the architecture.** An x86-64 image does not run on an ARM64 server. The typical message is `exec format error`. `docker image inspect -f '{{.Architecture}}' IMAGE` shows it. Images for both are built with `docker buildx build --platform linux/amd64,linux/arm64`.

# Part B. Kubernetes

# 5. The idea

**One sentence:** you write down the wanted state, and Kubernetes compares it with reality again and again and repairs the difference.

> **Analogy.** A thermostat. You do not say "heat for ten minutes". You say "21 degrees", and the device works out the rest, also when someone opens a window.

![Parts of a Kubernetes cluster](../assets/k8s_architecture.svg)

What happens after `kubectl apply` of a Deployment with three replicas:

1. The **API server** checks who you are, if you may do it and if the text is valid. Then it stores the wish in **etcd**.
2. The **Deployment controller** sees a wish without pods. It creates a ReplicaSet, and that creates three Pod objects.
3. The **scheduler** chooses a node for each pod, by the *requests* for CPU and memory.
4. The **kubelet** of the node sees its new pod, asks containerd to load the image and start it, and runs the health checks.
5. When a pod is ready, its address is added to the Service. **kube-proxy** on every node now sends traffic there.

If the control plane is down, running pods **continue to work**. But nothing is repaired, moved or changed. **If etcd is lost without a backup, the description of the whole cluster is lost.** On your own clusters, `etcdctl snapshot save` is part of the daily backup.

## The objects you need every day

| Object | Job | Remember |
|---|---|---|
| Pod | One or more containers with one address | Mortal. Never create important ones alone |
| Deployment | Keeps N equal pods, does updates | For programs without own data |
| StatefulSet | Pods with a fixed name and own disk | Databases, queues |
| DaemonSet | One pod on every node | Log and monitoring agents |
| Job, CronJob | Work that ends, by schedule | Reports, reconciliation |
| Service | Stable name and address for changing pods | Finds pods by **labels** |
| Ingress | HTTP entrance by host name and path | Needs an ingress controller |
| ConfigMap | Settings | A change does not restart pods by itself |
| Secret | Passwords, keys | **base64 is not encryption** |
| PersistentVolumeClaim | "I need 20 GB" | Check what happens on deletion (`reclaimPolicy`) |
| Namespace | Room in the cluster | Borders for rights, quotas and network rules |

![Way of a request](../assets/k8s_traffic.svg)

# 6. Lab K1: a cluster and the wallet

**Prerequisites:** Docker, `kind`, `kubectl`, `helm`, about 4 GB of free memory. **Safety:** check with `kubectl config current-context` that you talk to `kind-lab`. This one habit prevents the worst accidents.

```bash
cd labs
kind create cluster --name lab --config kubernetes/kind.yaml
kind load docker-image wallet-api:1.0.0 wallet-api:1.1.0 postgres:16-alpine traefik:v3.2 --name lab
kubectl create namespace wallet
# LAB values. In production they come from a secret store (Document 07), never from the command line
P=$(openssl rand -hex 16)
kubectl -n wallet create secret generic wallet-db  --from-literal=password="$P"
kubectl -n wallet create secret generic wallet-api --from-literal=DATABASE_URL="postgresql://wallet:$P@db/wallet" \
        --from-literal=CALLBACK_SECRET="$(openssl rand -hex 16)"
kubectl -n wallet create configmap db-init --from-file=1.sql=../../17_Mobile_Money_Fintech/labs/wallet_api/schema.sql \
        --from-file=2.sql=../../17_Mobile_Money_Fintech/labs/wallet_api/seed.sql
kubectl apply -f kubernetes/traefik.yaml
kubectl -n wallet apply -f kubernetes/database.yaml
helm -n wallet upgrade --install wallet helm/wallet --set ingress.enabled=true --wait
kubectl -n wallet get pods
```

**Tested result:** the cluster was ready after 30 seconds. Then `db-0` and three `wallet-api` pods were `Running`.

**Two real problems of this lab**, because errors teach more than success:

- *No pod could start.* The event said `runc init error(s): failed to update /proc/self/oom_score_adj: Permission denied`. The machine did not allow processes to lower their OOM (out of memory) score. The way to the solution: `kubectl describe pod` → message → look for the option in containerd → `restrict_oom_score_adj`. It is now in `kind.yaml`.
- *`kind load` failed* with `content digest … not found`, because the image store held only one architecture of the image. The solution was `docker save --platform linux/amd64 IMAGE | docker exec -i lab-control-plane ctr -n k8s.io images import -`.

**Cleanup:** `kind delete cluster --name lab`.

# 7. Health checks, resources, updates

## Three checks with three different jobs

| Check | Question | If it fails |
|---|---|---|
| `startupProbe` | Has it finished starting? | The other checks wait |
| `livenessProbe` | Is it stuck forever? | The container is **restarted** |
| `readinessProbe` | Can it work now? | It receives **no traffic**, no restart |

> **The most expensive mistake:** a liveness check that asks the database. When the database is slow for a minute, Kubernetes restarts all application pods at the same time. A small problem becomes an outage. Only the readiness check may ask the database.

## Requests and limits

- **Request** = reserved. The scheduler plans with it.
- **Limit** = maximum. More memory than the limit → killed (exit code 137). More CPU than the limit → slowed down.

The chart sets a memory limit but no CPU limit. That is a decision, and people discuss it: a CPU limit gives equal behaviour every day, but it also slows a payment down when the node has free CPU. With *requests* for CPU every pod already receives its fair part. Your company may demand limits. Then set them, and watch `container_cpu_cfs_throttled_seconds_total`.

## Lab K2: an update while customers work

```bash
bash labs/kubernetes/release_lab.sh        # about 80 seconds
```

**Tested output, part 1.** Six customers send requests without a pause while version 1.0.0 becomes 1.1.0:

```
=== 1. update 1.0.0 -> 1.1.0 while customers work
REVISION: 2
   customers saw: {200: 3427}
```

3,427 requests, no error. Four settings together make that possible: `maxUnavailable: 0`, a correct readiness check, `preStop: sleep 5` (time for the load balancers to forget the pod) and a program that stops cleanly.

**Part 2.** A release with an image that does not exist:

```
=== 2. a release that never becomes ready
Error: UPGRADE FAILED: release wallet failed, and has been rolled back due to atomic being set: context deadline exceeded
   customers saw: {200: 1780}
```

The new pod never became ready, so no old pod was removed. `--atomic` went back automatically. **Remember what is not protected:** the database. If the release changed the schema, `helm rollback` does not change it back. Use the expand and contract method of Document 03.

## Lab K3: scaling

`bash labs/kubernetes/scale_lab.sh` starts six loops without a pause. It needs **metrics-server** in the cluster, which measures CPU and memory. The HorizontalPodAutoscaler (HPA) compares the CPU use with the *request*. **Tested output:**

```
  0 s  cpu <unknown>/60% min 2 max 5 pods now 0
 37 s  cpu 384%/60% min 2 max 5 pods now 2
 49 s  cpu 34%/60% min 2 max 5 pods now 4
 61 s  cpu 25%/60% min 2 max 5 pods now 5
```

Read it like an engineer: the first reaction came after **about half a minute**. Autoscaling does not help against a jump in one second. For the salary day you set more pods *before*. And every new pod opens database connections, so 5 → 50 pods can break the database. Scaling moves the bottleneck, it does not remove it.

# 8. Helm

**Helm** is the package manager: templates plus values gives the final objects.

| Command | Job |
|---|---|
| `helm lint DIR` | Check the chart |
| `helm template NAME DIR` | Show the result, change nothing |
| `helm upgrade --install NAME DIR --wait --atomic` | Install or update, go back on failure |
| `helm history NAME`, `helm rollback NAME REVISION` | List, go back |
| `helm get values NAME` | Which values are really in use? |

The lab chart has a `values.schema.json`. With `replicas: 0` Helm refuses: *Must be greater than or equal to 1* (**tested**). So a typing mistake cannot switch off the payment service. The chart creates no secrets. It only asks for the name of an existing one.

# 9. Storage

- A **PersistentVolumeClaim** asks, a **StorageClass** creates, a **PersistentVolume** is the result.
- `ReadWriteOnce` = one node. `ReadWriteMany` = many nodes, needs for example NFS.
- `reclaimPolicy: Delete` removes the real disk when the claim is deleted. For databases use `Retain`.
- **A volume is not a backup.** It holds your deletion error as faithfully as your data.

**Tested** in part 4 of `release_lab.sh`: the database pod was stopped and started again, and the balance was the same.

**Should the production database run in Kubernetes?** It can, with a good operator (CloudNativePG, Crunchy and others) and a team that knows both worlds. For the core ledger of a small team, a database on own servers or a managed service is often the calmer choice. "It is possible" is not the same as "we can repair it at 3 o'clock at night".

# 10. Security

| Layer | Do | In the lab chart |
|---|---|---|
| Rights in the cluster (RBAC, role-based access control) | Small roles per namespace, `cluster-admin` for almost nobody | Pods receive no token: `automountServiceAccountToken: false` |
| Pod | Not root, no more rights, read-only files, no capabilities | yes |
| Namespace | Label `pod-security.kubernetes.io/enforce: restricted` | The database image gave a warning, because it wants to start as root |
| Network | Default: everybody talks to everybody. NetworkPolicy closes it | yes |
| Secrets | Encryption of etcd, external store | from outside |
| Images | Scan, signature, own registry | Document 07 |

## Lab K4: does the network rule really work?

**Tested output, first attempt:**

```
   other namespace -> API: allowed
   API -> Kubernetes API: allowed
```

The rule existed, `kubectl get networkpolicy` showed it, and **it had no effect.** The reason: Kubernetes only stores the rule. The **network plugin** must enforce it, and the plugin could not do that on this machine. After adding a component that enforces rules (`kube-router-firewall.yaml`) the same test said:

```
   other namespace -> API: blocked
   API -> database: allowed
   API -> Kubernetes API: blocked
```

> **Lesson for every security control:** an existing rule is not a working rule. Test that the forbidden thing is really impossible, and repeat the test after every cluster update.

The scanner `checkov` read the chart: **84 checks passed, 6 failed**. Do not repair findings blindly. Judge them:

| Finding | Judgement |
|---|---|
| Default namespace used (2) | False alarm: Helm gives the namespace at installation |
| CPU limit missing | Decision, see chapter 7 |
| Image without digest | Correct. In production set the digest |
| Pull policy not `Always` | Not needed with a digest |
| Secret as environment variable | Correct point. A mounted file is safer, because environment variables appear in dumps. The program must support it |

# 11. GitOps with Flux

In Document 03 you learned the idea: an agent in the cluster reads Git and makes the cluster equal to it. Here is the real thing.

```bash
flux install --components=source-controller,kustomize-controller
bash labs/gitops/gitops_lab.sh
```

(In our test the controllers of Flux 2.4.0 came from its release file `install.yaml`, because the normal registry was blocked.)

**Tested output:**

```
=== 1. nobody runs kubectl apply for the application. The agent takes it from Git
after 2 s: release one, replicas 2
=== 2. new release by commit
after 5 s: release two, replicas 2
=== 3. somebody changes production by hand
now: release two, replicas 5
after 3 s: release two, replicas 2
=== 4. rollback = git revert
after 2 s: release one, replicas 2
=== 5. the history is the audit log
7ca5f97 Lab: Revert "Release two"
02c7333 Lab: Release two
832f474 Lab: Release one
```

Point 3 is the difference from a pipeline: the manual change disappeared after 3 seconds. That is good for security and surprising at night. **If you must change something by hand in an emergency**, first stop the agent for this application (`flux suspend kustomization NAME`), and write the change into Git afterwards. The lab uses intervals of 5 and 8 seconds. Normal values are 1 to 10 minutes, or a webhook.

# 12. Troubleshooting

**The fixed order:** `get` → `describe` (read the events at the end) → `logs` (after a crash `logs --previous`) → `get endpointslices` → `exec` or `debug`.

## Lab K5: the failure gallery

```bash
kubectl create namespace broken
kubectl -n broken apply -f labs/kubernetes/failures.yaml
kubectl -n broken get pods
```

Find the seven causes yourself before you read on. **Tested output:**

```
NAME   READY   STATUS                       RESTARTS      AGE
f1     0/1     ErrImageNeverPull            0             28s
f2     0/1     Error                        2 (26s ago)   28s
f3     0/1     CrashLoopBackOff             2 (16s ago)   28s
f4     0/1     Pending                      0             28s
f5     0/1     CreateContainerConfigError   0             28s
f6     0/1     Running                      0             28s
```

| | Evidence (tested) | Cause | Repair |
|---|---|---|---|
| f1 | `Container image "nginx:1.27-alpin" is not present` | Typing mistake in the tag. With a registry you see `ErrImagePull`, `ImagePullBackOff` | Correct the tag. Else: login, network |
| f2 | logs: `KeyError: 'DATABASE_URL'` | Setting missing | Add the secret |
| f3 | last state `OOMKilled 137` | Memory limit too small, or a leak | Measure first, then change the limit |
| f4 | `0/1 nodes are available: 1 Insufficient cpu` | Request larger than any free node | Correct the request or add nodes |
| f5 | `secret "not-there" not found` | Name wrong or other namespace | Create or correct it |
| f6 | `Readiness probe failed: … :8080: connection refused` | Check asks the wrong port | Correct the port |
| f7 | `endpointslices` shows no endpoints | Selector `shopp`, label `shop` | Correct the selector |

`f7` is the nasty one: no error anywhere, all pods healthy, and nobody can reach the service. **An empty list of endpoints means: wrong label or no ready pod.**

**What a customer sees when no pod is ready** depends on the ingress controller. **Tested:** Traefik first answered **404**, after setting `allowemptyservices` it answered **503**. That matters: 404 says "does not exist", 503 says "try again later". Partner systems react differently to both.

## Scenario

*Monday, 09:10. After the weekend update the wallet answers slowly, and pods restart again and again.*

1. **Look:** `kubectl -n wallet get pods` → restarts 14. `describe` → last state `OOMKilled`.
2. **Decide:** customers are affected and there was a release → `helm rollback` first, search later. **Check before:** did the release change the database?
3. **Confirm:** no new restarts, response time normal.
4. **Search:** memory curve since the release. A line that always rises is a leak. A higher flat line is a new need.
5. **Do not** simply double the limit. A leak then only needs two days instead of one.
6. **Write down:** time, effect, decision, open question for the developers.

# 13. Production operations

| Topic | Standard |
|---|---|
| Control plane | 3 nodes in 3 failure zones, daily etcd backup, tested restore |
| Updates | A new minor version about every 4 months, each supported about 14 months. Plan 2 to 3 updates a year. Never skip a minor version for the control plane |
| Maintenance of a node | `kubectl cordon` → `kubectl drain --ignore-daemonsets` → work → `kubectl uncordon`. The PodDisruptionBudget keeps enough pods alive |
| Certificates | On clusters made with kubeadm they are valid for one year. `kubeadm certs check-expiration` |
| Quotas | ResourceQuota and LimitRange per namespace |
| Monitoring | Document 06: nodes, pods, API server, etcd, and the business |

`kubectl drain` moves work off a node. In production that is a change with approval.

**Who may do what?**

| Task | Technician | Platform engineer | Needs approval |
|---|---|---|---|
| Read: `get`, `describe`, `logs` | yes | yes | no |
| Restart a Deployment by runbook | if the runbook says so | yes | by local rule |
| Rollback | no | yes | incident lead |
| `drain`, cluster update, RBAC | no | yes | change process |
| Delete a volume or namespace | no | no, not alone | change process, second person |

# 14. Senior view: do you need Kubernetes?

Kubernetes solves the problems of many services and many teams. It brings its own: updates, network, certificates, more things that can break at night.

| Situation | My recommendation |
|---|---|
| 1 to 5 services, one small team | Virtual machines with systemd (Document 46), or Compose |
| Changing load, many services, cloud | Managed Kubernetes |
| Own data centre, many teams | Own cluster, but at least 3 people who know it |

> **Memory sentence.** *Deployment keeps it alive, Service finds it, Ingress lets people in, probes tell the truth.*

# 15. Revise and prove it

## Interview questions

**1. What is the difference between a container and a virtual machine?**
Good answer: kernel shared or own, with the consequences for start time, density and isolation. *The interviewer wants to hear the word kernel and one disadvantage.*

**2. A pod is in CrashLoopBackOff. What do you do?**
`describe`, `logs --previous`, exit code, then what changed last. *Weak answer: "I delete the pod".* The new one has the same problem.

**3. Liveness or readiness?**
Restart against no traffic, plus the database trap of chapter 7. *The trap shows experience.*

**4. How do you update without an outage?**
Name all four settings of lab K2 and the database schema. *Most candidates forget the clean stop and the schema.*

**5. Are Kubernetes Secrets secure?**
Only encoded in base64. Needed: encryption of etcd, small RBAC rights, better an external store.

**6. A Service exists, all pods run, no connection. Why?**
Endpoints empty → labels. Endpoints filled → port, NetworkPolicy, program listens only on 127.0.0.1.

## Practice

1. Change the readiness path in the chart to `/wrong` and run an update. What do customers notice?
2. Which command shows the messages of a container that crashed a minute ago?
3. A pod requests 2 CPU and uses 0.1. What is the effect?
4. Why does the chart have a PodDisruptionBudget?
5. Your colleague stored the password in a ConfigMap. Write one polite sentence and the correct way.

**Answers.** (1) Nothing. The new pod never becomes ready, the old ones stay. (2) `kubectl logs POD --previous`. (3) 1.9 CPU are blocked for others, new pods stay Pending on an almost idle node. (4) So that a drain or an update of nodes takes at most one pod at a time. (5) For example: "Everybody with read access to the namespace can see ConfigMaps. Could we move the password into the secret store and change it, because it was visible?" *Changing it is the part people forget.*

## Assessment

You may call this skill *practised* when you can do the following alone and have saved the output as evidence:

- [ ] Lab C1 runs, and you can explain every line of the Dockerfile.
- [ ] You found at least five of the seven causes in lab K5 without the table.
- [ ] Update, failed update and rollback under load, with your own numbers.
- [ ] You proved that a forbidden connection is really blocked.
- [ ] You explained to another person what happens after `kubectl apply`.

# 16. References

- Docker documentation: `docs.docker.com`
- Kubernetes documentation: `kubernetes.io/docs`, especially *Concepts*, *Pod Security Standards* and *Version Skew Policy*
- Helm: `helm.sh/docs`. Flux: `fluxcd.io/docs`. kind: `kind.sigs.k8s.io`
- Related: Document 03 (releases), 06 (monitoring), 07 (security), 08 (backup), 46 (without containers)

Support periods of Kubernetes versions change. **[VERIFY]** them on `kubernetes.io/releases` before you plan.
