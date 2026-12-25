---
title: "Cloud, Hybrid Infrastructure and FinOps"
subtitle: "Document 04. Cloud ideas first, then AWS, Azure and Google Cloud"
---

# How to use this guide

**Tested:** the Terraform design in `labs/aws_three_tier` with `terraform validate`, `terraform test` (simulated provider) and the scanner checkov, and the cost exercise `labs/finops.py`. **Not tested:** nothing was created in a real cloud account. Commands for real accounts are **illustrative**. Prices in this document are **invented** round numbers. Service names and limits change, so **[VERIFY]** them in the provider's documentation.

| Your level | Read | Do |
|---|---|---|
| Beginner | Chapters 1 to 3 | Draw the picture of chapter 4 from memory |
| Junior engineer | Chapters 4 to 6 | Lab H1 |
| Engineer | Chapters 7 to 9 | Lab H2, scan findings judged |
| Senior | Chapters 10 to 12 | Decide for a real service: cloud, own data centre or both |

# 1. What cloud is

**One sentence:** cloud is computing power, storage and services that you order by an API in minutes and pay by use.

> **Analogy.** Electricity. You can own a generator, or you can use the grid. The grid is flexible, but you depend on it, you pay by use, and a forgotten heater costs money every hour.

Five properties (NIST definition): self-service, access by network, shared resources, fast growth and shrinking, measured use. A virtual machine that you request by e-mail and receive in three days is not cloud.

## Who is responsible for what?

| | Own data centre | IaaS (virtual machines) | PaaS (managed database, managed Kubernetes) | SaaS (e-mail, CRM) |
|---|---|---|---|---|
| Building, power, hardware | you | provider | provider | provider |
| Operating system, patches | you | **you** | provider | provider |
| Application | you | you | you | provider |
| **Data, users, rights, settings** | you | **you** | **you** | **you** |

The last row never moves. Most cloud incidents are wrong settings of the customer, for example a public storage bucket, and not a broken cloud.

# 2. Regions and zones

- **Region:** a geographic area, for example Frankfurt. Regions are independent.
- **Availability zone:** one or more data centres in a region with separate power and network, near enough for synchronous copies (about 1 to 2 ms).
- **Edge location:** small sites near users for caching.

Rules: two zones protect against a data centre failure. Two **regions** protect against a region failure and cost much more, in money and in complexity. **Data residency:** a financial regulator may demand that customer data stay in the country. If there is no region in your country, this can decide the whole question. **[CONFIRM]** with compliance before the first test with real data.

# 3. The same thing with three names

| Idea | AWS | Azure | Google Cloud |
|---|---|---|---|
| Border for cost and rights | Account | Subscription | Project |
| Private network | VPC (regional) | VNet (regional) | VPC (**global**) |
| Subnet | in one zone | in the region | in the region |
| Firewall at the server | Security group | Network security group | Firewall rules with tags |
| Virtual machine | EC2 | Virtual Machines | Compute Engine |
| Automatic group | Auto Scaling group | VM Scale Set | Managed instance group |
| Load balancer (HTTP) | ALB | Application Gateway | Application Load Balancer |
| Object storage | S3 | Blob Storage | Cloud Storage |
| Disk | EBS | Managed Disks | Persistent Disk, Hyperdisk |
| File share | EFS, FSx | Azure Files | Filestore |
| PostgreSQL | RDS, Aurora | Database for PostgreSQL | Cloud SQL, AlloyDB |
| Kubernetes | EKS | AKS | GKE |
| Functions | Lambda | Functions | Cloud Run functions |
| Rights | IAM roles | Entra ID and Azure RBAC | IAM, service accounts |
| Secrets, keys | Secrets Manager, KMS | Key Vault | Secret Manager, Cloud KMS |
| Audit log | CloudTrail | Activity Log | Cloud Audit Logs |
| Monitoring | CloudWatch | Azure Monitor | Cloud Monitoring |
| Private line | Direct Connect | ExpressRoute | Cloud Interconnect |
| VPN | Site-to-Site VPN | VPN Gateway | Cloud VPN |
| Administration without SSH port | Session Manager | Bastion | IAP tunnel |

Learn **one** provider deeply. With the first column you translate to the others.

## First read-only commands (illustrative)

```bash
aws sts get-caller-identity          # who am I, which account? ALWAYS first
aws ec2 describe-instances --query 'Reservations[].Instances[].[InstanceId,State.Name,InstanceType]' --output table
az account show                      # which subscription?
az vm list -d -o table
gcloud config list                   # which project?
gcloud compute instances list
```

The first command of each group prevents the classic accident: the right command in the wrong account.

# 4. The standard design

![Three layers in two zones](../assets/cloud_three_tier.svg)

1. Only the load balancer has a public address.
2. Application servers live in private networks. They reach the internet through NAT (network address translation), nobody reaches them.
3. The database network has **no** way to the internet at all.
4. Rules name **groups**, not addresses: "the application group may reach the database group on 5432". New servers fit automatically.
5. Two of everything, in two zones.

## Lab H1: this design as code

**Objective:** read, check and test a cloud design without paying. **Prerequisites:** Terraform 1.7 or newer.

```bash
cd labs/aws_three_tier
terraform init
terraform validate
terraform test          # simulated provider: no account, no costs
```

**Tested output:**

```
  run "production_survives_a_zone"... pass
  run "test_environment_is_cheap"... pass
  run "wrong_environment_is_refused"... pass
Success! 3 passed, 0 failed.
```

The tests express **decisions**: production has a second zone, deletion protection and 35 days of backup. The test environment is cheap. The database network has no route to the internet. If a colleague changes that by accident, the pipeline stops.

**Read these lines in `main.tf` and explain each one aloud:**

| Line | Why |
|---|---|
| `default_tags` | Without an owner tag no cost report works |
| `http_tokens = "required"` | A forged request through the application cannot steal the role of the server |
| `manage_master_user_password = true` | The password is in no file and not in the state |
| No rule for port 22 | Access goes through Session Manager, with an audit log |
| `aws_budgets_budget` | The first alarm of a cloud project is about money |

**Scan with checkov (tested): 93 passed, 8 failed.** Judge them:

| Finding | Judgement |
|---|---|
| No access log at the load balancer, no VPC flow log | Correct. Add them before production, plan the storage costs |
| No WAF before a public load balancer | Correct for a payment service |
| Default security group not closed | Correct, cheap to repair |
| Own encryption keys (CMK) for Performance Insights, more monitoring | A decision with compliance |
| Query logging of PostgreSQL | Careful: may write personal data into logs |

**If you ever apply it in your own account:** a NAT gateway, load balancer and database cost money **every hour**, also without traffic. Set the budget first, and run `terraform destroy` at the end. Production has deletion protection on purpose.

# 5. Storage

| Kind | Like | Use | Trap |
|---|---|---|---|
| Object | A cloakroom with a ticket | Backups, documents, logs | Public access by a wrong setting |
| Block | A disk | Databases, servers | One server at a time, one zone |
| File | A network drive | Shared directories | Slower, costs more |

For backups: versioning, **object lock** (nobody can delete before the date, not even an administrator), another account.

# 6. Identity

**Identity is the new firewall.** With stolen administrator keys nobody needs an open port.

1. MFA (multi-factor authentication) for every person. The root account only for emergencies, with a hardware key.
2. People log in through the company directory (SSO). No personal keys that live for years.
3. Programs use **roles** with short-lived credentials. The pipeline uses OIDC (Document 03), not a stored key.
4. Least rights: the policy in the lab allows exactly one action on exactly one secret.
5. Separate accounts for production, test, log archive, backup. A mistake in test then cannot reach production.

# 7. High availability and scaling

| Design | Survives | Extra cost (roughly) |
|---|---|---|
| One server, backup | Nothing, but recoverable | 0 |
| Two zones | Server, data centre | +60 to 100 % |
| Two regions, second one small | Region | +30 to 100 % more |
| Two regions active | Region, almost without interruption | More than double, plus difficult data questions |

**Calculate:** two components in a row, each 99.9 %, give 0.999 × 0.999 = 99.8 %. Two *parallel* ones, each 99 %, give 1 − 0.01 × 0.01 = 99.99 %, but only if they fail independently and the switch works.

**Autoscaling** needs three things: servers without own state, a start time shorter than the peak, and a database that can stand the additional connections. For predictable peaks (salary day) use a schedule.

# 8. Hybrid: cloud and own data centre

| Connection | Bandwidth | Delay | Use |
|---|---|---|---|
| VPN over the internet (IPsec) | up to about 1 Gbit/s per tunnel | varies | Start, administration, backup way |
| Private line | 1 to 100 Gbit/s | constant | Databases, many users. Weeks to months until it works |

**Good practice:** private line plus VPN as reserve, routes exchanged by BGP (Document 42), **addresses that do not overlap.** Two networks with `10.0.0.0/16` on both sides cannot talk simply. Plan addresses for all sites before the first cloud network.

DNS in both directions is the second classic problem: cloud servers must resolve internal names, and internal servers the private names of the cloud.

**What stays at home?** Often: the core ledger with very low delay to local partners, data with residency rules, special hardware. **What goes first?** Backup copies, development, websites, analysis with anonymous data.

## Six ways of migration

Rehost (move as it is), replatform (small improvement, such as a managed database), refactor (new design), repurchase (buy SaaS), retire (switch off), retain (keep). In most inventories you find systems nobody needs. **Retire first**: it is the cheapest migration.

## Scenario

*The VPN between the data centre and the cloud is up, but the application in the cloud cannot reach the partner database.*

Go along the path, and check **both directions**:

1. Name: does the cloud server resolve the name to the *private* address?
2. Route in the cloud: does the subnet send 10.20.0.0/16 to the VPN gateway?
3. Security group (stateful) and network ACL (**stateless**: the answer needs its own rule).
4. Tunnel: up, and do *both* counters rise? Only outgoing bytes = the other side has no way back.
5. Route and firewall in the data centre: the way back to the cloud network.
6. Small packets work, large ones hang → MTU (maximum packet size). A tunnel needs a smaller one, for example 1,400 bytes.
7. Database: does it accept the new source address?

Commands: `getent hosts NAME`, `nc -vz ADDRESS 5432`, `tcpdump` on both ends (Document 43).

# 9. FinOps

**One sentence:** FinOps brings engineers, finance and business together, so that every cost has an owner and a purpose.

Order of work: **see → clean up → resize → commit.** Never commit before cleaning up, or you buy waste for three years.

## Lab H2

```bash
python3 labs/finops.py
```

**Tested output (invented prices, shortened):**

```
monthly bill: 2,454
servers by owner:  payments 803   bi 584   NO OWNER 292
savings, largest first
     438  report-old: CPU 3 %. Two sizes smaller costs a quarter (check memory first)
     292  tmp-migration: no owner, CPU 0 %. Ask, stop for 14 days, then delete
     225  private endpoint for object storage instead of NAT
     205  test-db: run only 10 h on working days (218 h)
     200  retention rule for snapshots (ask compliance)
   1,491  total = 61% of the bill
```

**Judge the result:** the 61 % come from an example made for learning. Do not promise such a number. The *kinds* of waste are real: test systems at night, resources without an owner, forgotten disks and snapshots, too large servers, traffic through the wrong way.

"Stop for 14 days, then delete" is the safe method. Somebody may still need it, and a stopped server can be started again.

| Buying | Discount | Risk |
|---|---|---|
| On demand | 0 | none |
| Commitment for 1 or 3 years | medium to large | You pay also when you do not use it |
| Spare capacity (spot) | very large | Can be taken away in minutes. Only for work that can restart |

**Good unit:** cost per 1,000 payments. A rising bill with falling unit cost is a success.

# 10. Capacity

In the cloud capacity is a limit in a table: **quotas** per account and region (number of CPUs, addresses, load balancers). A disaster exercise fails when the second region has a quota of 20 CPUs and you need 200. Check quotas for the emergency region now, not in the emergency.

# 11. Security minimum for a new account

- [ ] Root with hardware MFA, no root keys
- [ ] SSO, no personal long-lived keys
- [ ] Audit log in all regions to a separate account, not deletable
- [ ] Block public access to object storage for the whole account
- [ ] Encryption by default
- [ ] Budget alarm, tags required
- [ ] Threat detection of the provider switched on (GuardDuty, Defender for Cloud, Security Command Center)
- [ ] Allowed regions limited
- [ ] Everything by Terraform, manual access read-only

# 12. Senior view: cloud, own data centre, or both?

| Question | Points to cloud | Points to own data centre |
|---|---|---|
| Load | Changes strongly | Constant for years |
| Team | Small, no hardware people | Hardware knowledge exists |
| Law | Allowed, region available | Data must stay in the country |
| Time | Needed next month | Hardware already paid |
| Network | Users worldwide, good lines | Weak or expensive international line |

Two honest sentences for management: **Cloud is not automatically cheaper.** Constant load is often cheaper on own hardware, if you count people and electricity correctly. **Hybrid is not the best of both worlds automatically.** It is two worlds plus a connection that must be operated.

**Exit plan:** know how you would leave. Data export, open formats, containers, Terraform. Being independent of every special service has a price too: you lose the best services.

> **Memory sentence.** *Region for law and distance, zone for failure, group for access, tag for money.*

# 13. Revise and prove it

## Interview questions

**1. Explain the shared responsibility model.** Provider: security *of* the cloud. You: security *in* the cloud. Example: patches of a virtual machine are yours, of a managed database not, but its users are.

**2. Difference between security group and network ACL?** Stateful at the server against stateless at the subnet. *The word "stateless" with its consequence for the answer packets is what they want.*

**3. How do you design for a zone failure?** Two zones, load balancer with health check, database standby with synchronous copy, enough capacity in the remaining zone. *Do not forget the capacity.*

**4. The cloud bill doubled. What do you do?** Cost by service, by day, by tag. Find the day it began, compare with changes. Common causes: traffic, forgotten resources, logs. Then a budget alarm.

**5. When would you not use the cloud?** Residency, constant load, special hardware, delay. *A candidate who says "always cloud" loses points.*

## Practice

1. Two services in a row with 99.95 % each. Total availability?
2. Which network overlaps with 10.20.0.0/16: `10.20.128.0/20`, `10.21.0.0/16`, `10.0.0.0/8`?
3. A server costs 0.20 per hour. How much does "only on working days, 10 hours" save per month (730 h against 218 h)?
4. Why does the lab use one NAT gateway in test and two in production?
5. The storage bucket with backups is in the same account as production. What is the danger?

**Answers.** (1) 99.90 %. (2) The first and the third. (3) 512 h × 0.20 = 102.40. (4) Test saves money and accepts a failure of the zone. In production each zone must work alone. (5) Whoever takes over the account can delete production and backups together.

## Assessment

- [ ] You drew the three-layer design with ports from memory.
- [ ] `terraform test` ran, and you added one own assertion that fails first and then passes.
- [ ] You judged the 8 checkov findings with your own reasons.
- [ ] You translated five AWS terms to Azure and Google Cloud without the table.
- [ ] You wrote a one-page decision for one real service.

*Practical evidence with a real free account is still needed before you call cloud work "mastered".*

# 14. References

- `docs.aws.amazon.com` (Well-Architected Framework), `learn.microsoft.com/azure`, `cloud.google.com/docs`
- NIST SP 800-145 (definition of cloud), `finops.org`
- Related: Documents 02 (Terraform), 07 (security), 08 (disaster recovery), 42 (routing), 43 (SSH and tunnels)
