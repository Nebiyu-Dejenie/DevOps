---
title: "DevOps Engineering and Automation"
subtitle: "Document 02. Terraform, Ansible, CloudFormation, APIs and self-service"
---

# How to use this guide

All labs are in `labs/`. **Tested:** Terraform 1.9 with real providers but without a cloud account, Ansible against an Ubuntu 24.04 server, the webhook receiver, and the CloudFormation template with `cfn-lint`. **Not done:** creation of real cloud resources, because this costs money and needs your account.

# 1. What DevOps really means

**One sentence:** DevOps is a way of working in which the people who build software and the people who run it share one goal, one process and one responsibility.

> **Analogy.** A restaurant where cooks never speak with waiters. The cook says "the food was good when it left the kitchen", the waiter says "the guests are angry". DevOps puts both at one table, and gives them a hatch in the wall (automation) instead of a letter box (tickets).

**DevOps is not** a tool, not a job title for "the person with Jenkins", and not "developers have root in production".

| CALMS | Meaning | Question to measure it |
|---|---|---|
| **C**ulture | No blame, shared goals | Does an engineer report their own mistake? |
| **A**utomation | Machines repeat, humans decide | How many manual steps does a release have? |
| **L**ean | Small changes, short waits | How old is the oldest finished but unreleased change? |
| **M**easurement | Facts | Do we know our failure rate? |
| **S**haring | Knowledge is written | Can a colleague do it from the document? |

**DORA measures:** *deployment frequency*, *lead time for changes*, *change failure rate*, *time to restore a failed deployment*. Speed and stability normally grow **together**, because small changes are easier to test and to reverse.

# 2. Infrastructure as Code

**One sentence:** Infrastructure as Code (IaC) describes servers and services in text files, and a tool makes reality equal to the text.

![The way from Git to a running service](../assets/iac_flow.svg)

| Word | Meaning | Example |
|---|---|---|
| **Declarative** | You describe the *result* | "nginx is present" |
| **Imperative** | You describe the *steps* | "run apt install" |
| **Idempotent** | The second run changes nothing | `mkdir -p`, not `echo >> file` |
| **Drift** | Reality is different from the code | Somebody changed it by hand |
| **State** | What the tool remembers | `terraform.tfstate` |

**Which tool?** Terraform (or its open fork OpenTofu) *creates* things through an API: network, server, DNS entry. Ansible *configures* the inside: packages, files, services. They complement each other.

# 3. Terraform

## The words

- **Provider:** a plug-in for one API (aws, azurerm, google, proxmox, local).
- **Resource:** a thing that Terraform creates and owns.
- **Data source:** a thing that it only reads.
- **Module:** a reusable package of resources with inputs and outputs.
- **State:** the map from code to reality. It contains **secrets in clear text**, so it must be remote, encrypted, locked, and never in Git.

**The rhythm:** `fmt` → `init` → `validate` → `test` → `plan` → *a human reads it* → `apply` → `plan` again.

## Lab T1: environments from a module

**Objective:** build the configuration for two environments with one module, see drift, stop a dangerous mistake. **Needs:** Terraform ≥ 1.7. No cloud account: the resources are files, certificates and passwords. **Cleanup:** `terraform destroy`.

```bash
cd labs/terraform
terraform init && terraform validate && terraform test
terraform plan -out p.tfplan && terraform apply p.tfplan
terraform plan -detailed-exitcode; echo $?
```

**Tested output:**

```
  run "defaults_are_good"... pass
  run "one_prod_server_is_refused"... pass
Success! 2 passed, 0 failed.

Apply complete! Resources: 12 added, 0 changed, 0 destroyed.

Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
0
```

The exit code of `-detailed-exitcode`: **0** = no difference, **1** = error, **2** = difference. A nightly job with this command is a *drift alarm*. After a manual change of `inventory.ini`, the result was **2**.

**Read a plan like a contract.** The signs:

| Sign | Meaning | Your reaction |
|---|---|---|
| `+` | create | Is the number correct? |
| `~` | change in place | Read each line |
| `-` | delete | **Why?** |
| `-/+` | **delete and create again** | For a database or a disk: **stop** |

In the lab, one more test server gave:

```
  # module.environment["test"].local_file.inventory must be replaced
-/+ resource "local_file" "inventory" {
      ~ content = <<-EOT # forces replacement
          + test-app2 ansible_host=192.0.2.12
Plan: 1 to add, 0 to change, 1 to destroy.
```

For a text file, it is harmless. With a database, the same three characters mean data loss.

**Protection in three levels:**

1. `precondition` in the module. Tested: `prod needs at least 2 servers, so that one can fail.`
2. `lifecycle { prevent_destroy = true }` for databases and buckets.
3. Deletion protection in the cloud service itself.

**Why `for_each` and not `count`?** With `count`, resources have numbers. If you remove the first of three, all others move, and Terraform wants to rebuild them. `for_each` uses names.

## Work in a team

Remote state with a lock, one state per environment and per responsibility (a small *blast radius*), fixed versions in `.terraform.lock.hcl` (this file belongs in Git), the plan as a comment in the pull request, and only the pipeline applies.

| Problem | Solution |
|---|---|
| *Error acquiring the state lock* | Somebody is working. Ask first. `force-unlock` only when the process is really dead |
| A resource exists already | `import` block, then plan until there is no difference |
| Renamed a resource, and the plan deletes it | `moved { from = ... to = ... }` |
| State lost | Older version of the bucket. This is why versioning is on |
| Provider upgrade changes many things | One provider at a time, in the test environment |

# 4. CloudFormation

CloudFormation is the tool of AWS. The state is kept by AWS itself, in a *stack*, and a failed creation is rolled back automatically. A *change set* is the equivalent of the plan.

`labs/cloudformation/private-bucket.yaml` creates a private, encrypted, versioned bucket. **Tested with `cfn-lint`:** no findings. With a typing mistake:

```
E3002 Additional properties are not allowed ('VersionningConfiguration' was unexpected. Did you mean 'VersioningConfiguration'?)
```

`DeletionPolicy: Retain` keeps the bucket when somebody deletes the stack.

**Terraform or CloudFormation?** Several providers or on-premises → Terraform. Only AWS, no state of your own → CloudFormation or CDK. On Azure: Bicep. The principle is the same.

# 5. Ansible

**One sentence:** Ansible connects by SSH (or WinRM), compares each server with the description, and corrects the difference. No agent is necessary.

| Word | Meaning |
|---|---|
| Inventory | List of servers in groups |
| Module | One ability: `apt`, `copy`, `service` |
| Task, play, playbook | One step; steps for a group; the file |
| Role | Reusable package of tasks, files, defaults |
| Handler | Runs only after a change, once, at the end: restart |
| Facts | Data that Ansible reads from the server |
| Vault | Encrypted variables |

## Lab A1: deploy the wallet API to a real server

**Objective:** a complete, secure deployment with one command. **Needs:** a lab VM (Ubuntu 24.04) with your SSH key, and the database from Document 20. **Rollback:** set the old `wallet_api_version` and run it again.

```bash
cd labs/ansible
cp inventory.example.ini inventory.ini                                   # enter your server
cp group_vars/wallet/vault.example.yml group_vars/wallet/vault.yml       # enter lab values
ansible-vault encrypt group_vars/wallet/vault.yml
ansible-playbook site.yml --check --diff --ask-vault-pass                # look only
ansible-playbook site.yml --ask-vault-pass
```

It installs packages, a system user without login, the release directory, the encrypted settings, a **sandboxed systemd service**, Nginx with TLS, and then tests the result through the web server.

**Tested output:**

| Run | Result |
|---|---|
| First complete run | API answers through HTTPS |
| Same again | `ok=17 changed=0 failed=0` |
| A line in `/etc/wallet.env` changed by hand, then `--check` | `changed: [lab-app1]` at exactly this task, server not touched |
| Next normal run | File corrected, service restarted |
| `systemd-analyze security wallet-api` | **1.3 OK** (Nginx with the standard unit: 9.6 UNSAFE) |

**`changed=0` in the second run is the quality mark of a playbook.** If a task is always "changed", you cannot see real changes any more.

**Details worth copying**

- `serial: 1` and `max_fail_percentage: 0`: one server after the other, stop at the first failure.
- `validate:` checks a file before it replaces the old one.
- `no_log: true` hides secrets. Remember: `--diff` can show them for other tasks.
- `creates:` makes a command idempotent.
- `proxy_next_upstream off` in Nginx: the web server must never send a payment twice.
- `ansible-lint` finds bad style. Tested: *0 failures, profile production*.

| Problem | First check |
|---|---|
| `UNREACHABLE` | `ssh` by hand with the same user and key |
| *Missing sudo password* | `-K`, or a precise sudo rule for the automation user |
| Works in `--check`, fails in reality | Check mode cannot know the result of earlier tasks |
| Slow | `pipelining`, more `forks`, fewer facts |
| Different result on one server | `ansible HOST -m setup`: other version, architecture |

# 6. REST APIs, JSON and webhooks

**API call:** you ask. **Webhook:** you are informed when something happens.

> **Analogy.** API: you telephone the post office every hour. Webhook: the postman rings the bell. But anybody can ring a bell, so look through the door viewer first.

```bash
curl -sS --fail-with-body -m 10 --retry 3 -H "Authorization: Bearer $TOKEN" https://api.example.com/v1/servers | jq -r '.items[] | select(.status != "ok") | .name'
```

`--retry` is safe for GET. For a POST you need an idempotency key (Document 20). Handle **429** (too many requests) by waiting as `Retry-After` says. Read all *pages*, not only the first.

## Lab W1: a safe webhook receiver

`labs/webhook/webhook_receiver.py --selftest`, **tested output:**

```
PASS  valid request                      202 accepted
PASS  same delivery again                200 already received
PASS  wrong signature                    401 bad signature
PASS  ten minutes old (replay)           401 too old
PASS  unknown action                     400 unknown action
PASS  command injection in the target    400 target not allowed
```

**Six rules:** check the signature with a constant-time comparison, check the age, remember the delivery number, answer quickly and work later, choose from a *fixed list* of actions, and never put text from outside into a shell.

# 7. Immutable infrastructure

**Changeable servers** ("pets") are repaired and updated for years. After three years, no two are equal. **Immutable servers** ("cattle") are never changed: you build a new image, start new servers, move the traffic, delete the old ones.

| | Changeable + Ansible | Immutable |
|---|---|---|
| Update | On the running server | New image |
| Rollback | Reverse the change | Old image |
| Good for | Databases, small numbers | Applications, containers, auto-scaling |
| Needs | Discipline | Image pipeline (Packer), data outside the server |

A mixture is normal: immutable for the application, careful changes for the database.

# 8. Self-service

**Goal:** a team gets a test environment in ten minutes without a ticket, and still inside the rules.

Form or pull request → automatic checks (name, size, owner, **end date**, budget) → pipeline → result by message → automatic removal at the end date. The *golden path* must be easier than the shadow way. This is **platform engineering**: the internal platform is a product, and developers are its customers.

**Limits for safety:** a list of allowed sizes, quotas, policy as code (OPA, Checkov, Sentinel), approval only for exceptions, everything recorded.

# 9. Scenario: "The pipeline deleted production"

A junior engineer renamed a module. The plan said `12 to add, 12 to destroy`. The pipeline applied it, because the approval looked only at "green".

- **Immediately:** stop the pipeline, protect the state (copy of the version), restore the database from backup, recreate the network from the code before the change.
- **Reason:** no `moved` block, no `prevent_destroy`, no alarm for deletions, one state for everything.
- **Improvement:** the pipeline *refuses* plans with deletions in production without a second approval: `terraform show -json p.tfplan | jq '[.resource_changes[] | select(.change.actions | index("delete"))] | length'`. Separate the state of the database. Deletion protection.

# 10. Senior view

- Automate what is **frequent, risky or needed at night**. A task of 5 minutes once a year needs a good document, not a week of programming.
- The automation account is the most powerful user in the company. Protect the pipeline like a domain controller.
- *If the code cannot rebuild it, you do not have IaC, you have a diary.* Test it: rebuild an environment from zero every quarter.
- Introduce it in steps: first read-only inventory, then new systems, then import of old ones.

# 11. Revise and prove it

**Memory: P-A-P** (*plan, apply, plan*). "**Terraform builds the house, Ansible furnishes it.**" "**changed=0 or it is not finished.**"

**Interview questions with reasoning**

1. *Difference between Terraform and Ansible?* I explain creation through APIs with state, against configuration over SSH without state, and give the example from my lab where Terraform creates the inventory and Ansible uses it.
2. *Somebody changed a firewall rule by hand during an incident. What now?* It was perhaps right in the incident. The next day: bring it into the code, or let the code remove it. The drift check shows it. No blame, but no permanent manual change.
3. *How do you handle secrets in Terraform?* They land in the state even if the output is `sensitive`. So: protected state, better a reference to Vault or the cloud's secret store, and short-lived credentials.
4. *How do you test infrastructure code?* Format and lint, `validate`, unit tests with `terraform test`, policy scan, plan review, a real temporary environment, smoke test.

**Practice.** (1) What does `-/+` mean? (2) Exit code 2 of `plan -detailed-exitcode`? (3) Why is `shell: echo x >> file` bad? (4) What does a handler do if five tasks notify it?

*Answers:* (1) Destroy and create again. (2) There is a difference. (3) Adds a line in each run. (4) It runs once.

**Assessment (half a day).** Extend lab A1 by a second server: put both behind HAProxy (Document 46), deploy version 1.1.0 without an interruption, show `changed=0`, roll back. *Evidence:* Git history, output, a load test without errors.

# References

- Terraform: <https://developer.hashicorp.com/terraform/docs> · OpenTofu: <https://opentofu.org/docs/> · Ansible: <https://docs.ansible.com> · CloudFormation: <https://docs.aws.amazon.com/cloudformation/> · DORA: <https://dora.dev>

These pages were not opened while writing.
