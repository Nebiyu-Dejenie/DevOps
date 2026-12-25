---
title: "Git, CI/CD and GitOps"
subtitle: "Document 03. From a changed line to a safe release"
---

# How to use this guide

**Tested:** `labs/git_lab.sh`, `labs/pipelines/pipeline.sh` and `labs/release/release_strategies.sh`. The GitHub Actions file was checked with `actionlint`. The GitLab and Jenkins files are **illustrative**, because no such server was available. All labs work in temporary directories.

# Part A. Git

# 1. What Git stores

**One sentence:** Git stores a series of snapshots of your project, each with an author, a reason and a link to its predecessor.

> **Analogy.** A computer game with save points. A commit is a save point, a branch is another way through the game, and a merge brings both ways together.

| Place | Command to go there |
|---|---|
| Working directory | edit |
| Staging area (index) | `git add -p` (part by part) |
| Local repository | `git commit` |
| Remote repository | `git push` |

A **branch** is only a movable name for a commit. **HEAD** is "where I am". A commit is identified by a hash of its content and its history, so nobody can change old history unnoticed.

# 2. Lab G1: seven situations of daily work

```bash
bash labs/git_lab.sh          # about 1 second, removes its directory afterwards
```

**Situation 2, a conflict.** Two people changed the same line. Tested output:

```
CONFLICT (content): Merge conflict in config.txt
<<<<<<< HEAD
fee = 12
=======
fee = 15
>>>>>>> origin/main
```

Above `=======` is your version, below is the other one. **Do not guess:** a fee is a business decision. Ask, write the correct result, remove the marks, test, commit.

**Situation 3, rebase.** It puts your commits on top of the newest state, and the history is a straight line. **Golden rule: never rebase commits that others already use.** On your own branch, `git push --force-with-lease` is safer than `--force`.

**Situation 4, bisect.** "It worked two weeks ago." Git searches by halving. Tested: `found: Change 8, after 4 tests for 12 commits`. For 1,000 commits, about 10 tests are enough.

**Situation 5, undo.**

| Situation | Command |
|---|---|
| Not committed yet | `git restore FILE` (the change is lost) |
| Last commit, not pushed | `git commit --amend` or `git reset --soft HEAD~1` |
| **Already pushed** | `git revert COMMIT`: a new commit with the opposite change |
| Everything seems lost | `git reflog`: Git remembers for weeks where you were |

**Situation 7, hook.** `STOP: this looks like a secret`, `commit refused`. A local hook can be skipped, therefore the server must check too. **If a secret was pushed: rotate it first.** Cleaning the history is only the second step, because copies exist.

# 3. Workflows

| Workflow | Idea | Good for |
|---|---|---|
| **Trunk-based** | Short branches (1–2 days), unfinished work behind a *feature flag* | Teams with good tests |
| **GitHub flow** | Branch → pull request → main → deployment | Most teams |
| **GitFlow** | develop, release and hotfix branches | Products with several supported versions |

**A good pull request:** small (under 400 lines), one purpose, a description of *why*, how it was tested, risk and rollback. **A good review** asks: is it right, can I understand it, what happens on failure, what about security? It discusses the code and not the person.

**Protect `main`:** no direct push, successful checks, one or two approvals (for payments always a second person), signed commits if required.

**Commit message:** `Raise partner timeout to 12 s` and in the body *why*. Not: `fix`.

# Part B. CI/CD

# 4. The pipeline

**CI** (*Continuous Integration*): every change is built and tested at once. **Continuous Delivery:** every change *could* go to production. **Continuous Deployment:** it goes there automatically.

![Pipeline](../assets/pipeline.svg)

**The most important rule: build once.** The same artifact with the same checksum goes to test and then to production. If you build again for production, you deploy something that nobody has tested.

## Lab P1: a complete pipeline without a CI server

```bash
bash labs/pipelines/pipeline.sh 1.0.0 /tmp/pipeline-lab
```

**Tested output** (shortened):

```
[1 lint] ok
[2 unit tests] Ran 3 tests in 0.000s  OK
[3 security] no leaks found
[4 build once] b804c338d03d1bb3...  fees-1.0.0.tar.gz
[5 deploy] current -> releases/1.0.0
[6 smoke test on the target] ok, version 1.0.0 is live
```

| Experiment | Result |
|---|---|
| Same version again | `STOP: 1.0.0 exists already. A version never changes, use a new number.` |
| Minimum fee broken in the code | Stage 2 fails: `['4.00', '100.00'] != ['5.00', '100.00']`. Nothing is deployed |
| Wrong setting *only on the target* (`FEE_RATE=0.02`) | All tests pass, the **smoke test** fails: `rolled back: current -> releases/1.0.0` |

The third experiment shows why a test after the deployment is necessary: the code was right, the environment was not.

The switch uses a link and `mv -T`, which is *atomic*: at every moment, `current` shows a complete version.

## The same in three products

| Idea | GitHub Actions | GitLab CI/CD | Jenkins |
|---|---|---|---|
| File | `.github/workflows/*.yml` | `.gitlab-ci.yml` | `Jenkinsfile` |
| Worker | runner | runner | agent |
| Only one deployment at a time | `concurrency` | `resource_group` | `disableConcurrentBuilds()` |
| Approval | environment protection rule | `when: manual` + protected environment | `input` |
| Login to a cloud without a stored key | OIDC, `id-token: write` | OIDC, `id_tokens` | plug-in |
| You operate | nothing, or own runners | nothing, or the server | **everything**, including plug-in updates |

The complete files are in `labs/pipelines/`.

# 5. Security in the pipeline

| Check | Finds | Examples |
|---|---|---|
| Secret scan | Keys in Git | gitleaks |
| **SAST** | Unsafe code | Semgrep, CodeQL |
| **SCA** | Known faults in libraries | Trivy, OWASP Dependency-Check, Dependabot |
| IaC scan | Open bucket, missing encryption | Checkov, tfsec |
| Image scan | Old packages | Trivy, Grype |
| **DAST** | Faults of the running application | OWASP ZAP |
| Signature, SBOM | Did *we* build this, and what is inside? | cosign, Syft |

**The pipeline is an attack target.** It has access to production and executes code from others. So: minimum rights per job, foreign actions pinned to a commit hash, no secrets for pull requests from forks, temporary runners, and change of the pipeline file only with review.

**Do not block for everything.** Start with a report. Then block only *new, critical, fixable* findings. Otherwise people learn to ignore it.

# 6. Artifacts and versions

Store artifacts in a repository (Nexus, Artifactory, GitHub Packages, Harbor for images), with checksum, version, commit and build number, and with a deletion rule. **Semantic version** `2.4.1`: MAJOR (breaks something), MINOR (new function), PATCH (correction). Never use `latest` in production: nobody can say what is running.

# Part C. Releases

# 7. Four strategies, measured

`labs/release/release_strategies.sh` runs a load of about 400 requests per second through HAProxy, and does all four. **Tested output:**

| Strategy | Requests | Errors | Remark |
|---|---|---|---|
| **Recreate** | 962 | **2 + the clients waited** | About one second without a server |
| **Rolling** with draining | 2,382 | 0 | v2 37%, v3 63% during the change |
| **Blue-green** | 1,912 | 0 | Rollback by one command: 26 ms |
| **Canary** 5% | 1,904 | 18 of 90 canary requests | Rule: more than 1% errors → removed automatically |

| | Recreate | Rolling | Blue-green | Canary |
|---|---|---|---|---|
| Extra servers | 0 | 0–1 | **100%** | A few |
| Two versions at the same time? | No | Yes | Short | Yes, longer |
| Rollback | Slow | Medium | Immediate | Immediate |
| Finds faults that only real users show | No | Hardly | No | **Yes** |
| Needs | Window | Health check, draining | Double capacity | Good measurements |

**Draining:** the load balancer sends no *new* requests to the server, and the running ones finish. Without draining and a clean stop (SIGTERM), rolling also loses requests.

**A canary needs enough data.** With 20 requests, one error is 5% and says nothing. The lab demands at least 30 requests. In reality you compare the canary with the old version *at the same time*, for error rate, latency and business numbers such as successful payments.

## The database is the difficult part

Two versions of the program use one database at the same time. So change the schema in steps: **expand → migrate → contract**.

1. Add the new column, allowed to be empty. Old and new code work.
2. New code writes both. Fill the old rows in small batches (Document 22, lab O5).
3. New code reads the new column.
4. Weeks later, remove the old one.

**Rollback of the code is easy, rollback of data is not.** Each release needs an answer to: "If we go back after two hours, what happens to the data of these two hours?"

**Feature flag:** deployment and release are separated. The code is there, but off. You switch it on for 1% of the users. Remove old flags.

# Part D. GitOps

# 8. Git is the truth, an agent makes it real

![GitOps](../assets/gitops.svg)

**One sentence:** in GitOps, an agent inside the cluster compares continuously what Git says with what is running, and corrects the difference.

| | Classic pipeline (push) | GitOps (pull) |
|---|---|---|
| Who changes production? | CI server with a powerful key | Agent inside, CI needs no access |
| Drift | Unnoticed | Found and corrected |
| Rollback | Start an old job | `git revert` |
| Audit | Log of the CI server | Git history |

**Argo CD** has a graphical interface and shows each application with *Synced / OutOfSync* and *Healthy / Degraded*. **Flux** is a set of small controllers without its own large interface. Both can roll back and use Helm and Kustomize. Document 05 contains a tested GitOps lab.

```yaml
# Argo CD application, illustrative
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata: { name: wallet-prod, namespace: argocd }
spec:
  project: payments
  source: { repoURL: https://git.bank.lab/platform/config.git, path: wallet/prod, targetRevision: main }
  destination: { server: https://kubernetes.default.svc, namespace: wallet }
  syncPolicy: { automated: { prune: true, selfHeal: true } }
```

`selfHeal` corrects manual changes. **During an incident** this can surprise you: you scale to 10, and the agent goes back to 3. Change it in Git, or pause the synchronisation *visibly* and with an end time.

**Secrets do not belong in Git in clear text:** External Secrets Operator with Vault, SOPS or Sealed Secrets.

# 9. When the pipeline is red

| Symptom | Probably | Check |
|---|---|---|
| Test fails only sometimes | *Flaky*: time, order, shared data | Repeat 20 times locally. Repair it or remove it with a ticket |
| Works on my PC | Different version, hidden file | Same container image locally |
| `No space left on device` | Runner full of images | `docker system df`, cleaning job |
| `403` on push to the registry | Token expired or too few rights | Scope of the token, date |
| Waits for ever | No runner with this label | Runner status |
| Suddenly red without a change | A dependency has a new version | Pin versions, lock file |
| Deployment green, users complain | No smoke test, wrong check | Test the business function |

**Method:** first red stage, not the last line → what changed since the last green build → reproduce the exact command → smallest correction. **Never disable a test to get a release through.**

# 10. Scenario: a Friday release

16:30, the product manager wants the new fee today. The pipeline is green, and the canary shows 0.4% errors, normal is 0.1%.

**Your answer:** "The errors are four times higher. It is Friday, the support is smaller, and Saturday is market day with double load. I leave the canary at 0%, we look at the errors now, and release on Monday at 10:00. If the fee must start today for legal reasons, we can switch the *old* version by configuration." You offer a way, and you name the risk in the language of the business.

# 11. Senior view

- Pipeline time is a cost for everybody: 40 people × 5 runs × 20 minutes. Aim below 10 minutes, with parallel stages and caches.
- Offer templates to the teams. 50 copied pipeline files cannot be corrected.
- Measure the DORA numbers, but never as a comparison of persons.
- The emergency way (*break glass*) must exist: written, tested, recorded, with a review the next day.

# 12. Revise and prove it

**Memory: "Build once, deploy many, watch always."** Strategies: **R-R-B-C** (recreate, rolling, blue-green, canary) = rising safety and effort. Database: **E-M-C** (expand, migrate, contract).

**Interview questions with reasoning**

1. *Merge or rebase?* Rebase for my private branch, to have a clean history. Merge for shared branches, because it does not change what others have.
2. *How do you roll back?* It depends on what changed: code → old artifact, configuration → revert, data → usually forward with a correction. I test the rollback before the release.
3. *Blue-green or canary for a payment system?* Canary shows real behaviour with small damage, but both versions must understand the same data and the same open transactions. I use canary with a compatible schema and compare success rates per version.
4. *A password is in the Git history. What do you do?* Rotate, check its use in logs, inform security, then clean, and add a scan at the server.
5. *What is different in GitOps compared with "the pipeline runs kubectl apply"?* The direction, the continuous correction and the missing key outside.

**Practice.** (1) Which command undoes a pushed commit? (2) Why "build once"? (3) A canary gets 25 requests and 1 error. Stop it? (4) What does `--force-with-lease` protect?

*Answers:* (1) `git revert`. (2) What was tested is what runs. (3) Too little data, continue to watch. (4) It refuses if somebody else pushed in the meantime.

**Assessment.** Put `labs/pipelines` into your own private repository, activate the workflow, protect `main`, open a pull request with an error, show that it is blocked, correct it, and deploy to your lab server. *Evidence:* links and a one-page description with rollback.

# References

- Pro Git (free book): <https://git-scm.com/book> · GitHub Actions: <https://docs.github.com/actions> · GitLab CI/CD: <https://docs.gitlab.com/ci/> · Jenkins: <https://www.jenkins.io/doc/> · Argo CD: <https://argo-cd.readthedocs.io> · Flux: <https://fluxcd.io/flux/>
