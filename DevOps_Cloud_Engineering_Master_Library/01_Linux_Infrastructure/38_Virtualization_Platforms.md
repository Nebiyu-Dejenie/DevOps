---
title: "VMware, Hyper-V, KVM and Proxmox Administration"
subtitle: "Document 38. One physical server, many safe worlds"
---

# How to use this guide

KVM image commands and the checks inside a virtual machine are **tested** (QEMU 8 on Ubuntu 24.04). Commands for Proxmox VE, ESXi, Hyper-V and FusionCompute are **illustrative**. You have a Proxmox homelab, so chapter 6 is your practice field. Never practise on the production cluster.

# 1. The idea

**One sentence:** virtualization lets several independent operating systems share one physical server.

> **Analogy.** An apartment house. The building is the hardware, the house manager is the hypervisor, and each flat is a virtual machine (VM) with its own door and kitchen. A container is a room in a shared flat: cheaper and quicker, but the kitchen (kernel) is shared.

![Where does it run?](../assets/virt_types.svg)

| Runs directly on the hardware | Runs inside a VM |
|---|---|
| ESXi, Hyper-V, Proxmox VE (Debian + KVM), FusionCompute's host software | Windows Server, Ubuntu, databases, Kubernetes nodes |

vCenter, the *manager* of vSphere, is itself normally a VM. **An operating system manages one computer. A hypervisor manages virtual computers. A virtualization platform manages many hypervisors.**

## Vocabulary

| Term | Meaning |
|---|---|
| Host / guest | Physical server / virtual machine |
| vCPU | A share of processor time, not a real core |
| Overcommit | Promise more than you have |
| Datastore, storage pool | Place for virtual disks |
| Thin / thick disk | Space is used when needed / reserved at once |
| Guest agent, VMware Tools | Helper in the guest: clean shutdown, IP address, quiet filesystem |
| Live migration (vMotion) | Move a running VM to another host |
| HA | Restart VMs on another host after a failure |
| Quorum | More than half of the cluster agrees |
| Passthrough | One VM gets a real device |

# 2. How it works inside

Modern processors have instructions for virtualization: Intel VT-x, AMD-V, and EL2 on ARM. The guest runs directly on the processor. Only special actions, such as access to a disk, go to the hypervisor. This is a *VM exit*.

**KVM** turns the Linux kernel into a hypervisor. **QEMU** imitates the hardware. **libvirt** (`virsh`) manages both. **virtio** devices are drivers that know that they are virtual, and are much faster than an imitated network card.

**Am I in a VM?** Tested:

```
$ systemd-detect-virt
qemu
$ cat /sys/class/dmi/id/product_name
Ubuntu 24.04 PC v2 (i440FX + PIIX, arch_caps fix, 1996)
```

`none` means physical hardware. `grep -cE 'vmx|svm' /proc/cpuinfo` counts processors with virtualization support (x86). If it is 0 on a physical host, look in the BIOS.

# 3. The platforms

| | VMware vSphere | Microsoft Hyper-V | KVM / libvirt | Proxmox VE | Huawei FusionCompute |
|---|---|---|---|---|---|
| Base | Own hypervisor | Windows | Linux kernel | Debian, KVM, LXC | KVM-based in newer versions **[CONFIRM]** |
| Manager | vCenter | Hyper-V Manager, Failover Cluster, SCVMM | `virsh`, Cockpit, OpenStack | Web interface, port 8006 | VRM portal |
| Licence | Subscription | Windows licence | Open source | Open source, support optional | Commercial |
| Live migration | vMotion | Live Migration | Yes | Yes | Yes |
| Good for | Large companies | Windows companies | Your own platform, clouds | Small and medium companies, labs | Huawei solutions |

**FusionSphere** is the name of Huawei's virtualization and cloud product family, and FusionCompute is its virtualization layer. The structure and names depend on the version. Use the documentation of the installed version **[CONFIRM]**. **Compatibility first:** check hypervisor version, server model, RAID card, network card and firmware in *both* vendors' lists before you propose a deployment.

# 4. Give the right resources

**Processor.** Start small. A VM with 16 vCPUs waits until enough real cores are free. **CPU ready** (VMware) or **steal time** (`st` in `top`, Linux guest) shows this waiting. Above about 5% for a longer time, the host is too full or the VM too large.

**Memory.** Do not overcommit memory for databases. *Ballooning* takes memory back from a guest, and swapping on the host makes everything slow.

**Calculation.** Host: 2 × 24 cores, 512 GB. Rule for mixed loads: 4 vCPU per core → about 190 vCPU. Memory: 512 − 32 for the host = 480 GB. **N+1:** in a cluster of 3 hosts, only 2 may be necessary. So the usable memory is 960 GB and not 1,440 GB. *If your cluster is at 80% on 3 hosts, a failed host means 120% on the other two.*

**NUMA.** Each processor has its own near memory. A VM that fits into one processor is faster.

# 5. Virtual network and storage

**A virtual switch** (Linux bridge `vmbr0`, vSwitch) connects VMs like a physical switch. The port of the physical switch is a *trunk* with several VLANs, and each VM gets its VLAN tag (Document 41). Use separate networks for management, VM traffic, storage and migration.

**Security:** the management interface of the hypervisor belongs into the management network. Whoever controls the host, controls all VMs, including their disks.

**Storage choices:** local disks (fast, no live HA), SAN with FC or iSCSI, NFS, or distributed storage (Ceph, vSAN).

## Lab V1: disks, snapshots, clones (tested)

```bash
qemu-img create -f qcow2 base.qcow2 20G
qemu-img snapshot -c before base.qcow2 && qemu-img snapshot -l base.qcow2
qemu-img create -f qcow2 -b base.qcow2 -F qcow2 clone.qcow2
qemu-img info clone.qcow2; ls -lh
```

**Output:**

```
ID        TAG               VM SIZE                DATE     VM CLOCK
1         before                0 B 2026-12-25 09:35:20 00:00:00.000

virtual size: 20 GiB (21474836480 bytes)
disk size: 196 KiB
backing file: base.qcow2
```

**Learn from it:** the 20 GiB disk uses 196 KiB (*thin*). The clone depends on `base.qcow2`: if you change or delete the base, **all clones are damaged**. `qemu-img` must never write to a disk of a running VM.

# 6. Lab V2: Proxmox VE in your homelab

**Objective:** template, clone, snapshot, backup, restore. **Needs:** your Proxmox lab host. **Risk:** choose free VM numbers. `qm destroy` deletes disks for ever. **Cleanup:** at the end.

```bash
# 1. cloud image -> template (check the checksum of the download first)
qm create 9000 --name ubuntu-tpl --memory 2048 --cores 2 --net0 virtio,bridge=vmbr0 --scsihw virtio-scsi-single --agent 1
qm importdisk 9000 noble-server-cloudimg-amd64.img local-lvm
qm set 9000 --scsi0 local-lvm:vm-9000-disk-0 --ide2 local-lvm:cloudinit --boot order=scsi0 --serial0 socket
qm set 9000 --ciuser labadmin --sshkeys ~/.ssh/id_ed25519.pub --ipconfig0 ip=dhcp
qm template 9000
# 2. a server in one minute
qm clone 9000 201 --name app1 --full && qm set 201 --ipconfig0 ip=192.0.2.11/24,gw=192.0.2.1 && qm start 201
# 3. snapshot, mistake, rollback
qm snapshot 201 before-update && qm rollback 201 before-update
# 4. backup and restore under a NEW number
vzdump 201 --mode snapshot --storage local --compress zstd
qmrestore /var/lib/vz/dump/vzdump-qemu-201-*.vma.zst 299 --storage local-lvm --unique
# health
pveversion; pvesm status; qm list; pvecm status
```

**Verify:** SSH with your key works on `app1`; after the rollback, your test file is gone; VM 299 starts (disconnect its network first, because it has the same address).

**Troubleshooting:** no IP address → is the guest agent installed, and is DHCP in this VLAN? `importdisk` fails → name of the storage with `pvesm status`. VM does not start → `journalctl -u pvedaemon` and `qm start 201` in the shell.

# 7. The life of a VM

Request → approval (owner, purpose, end date) → template → configuration by automation → monitoring and backup → monthly patches → size review → **decommission**. Without an end date, you will find VMs that nobody knows after three years. This is *VM sprawl*: cost and security risk.

# 8. Snapshot or backup?

| | Snapshot | Backup |
|---|---|---|
| Where | On the same storage | On another system |
| Survives a storage failure | **No** | Yes |
| Life | Hours, at most a few days | By retention plan |
| Effect | Grows and makes the VM slow | None |

**Rule:** before the change take a snapshot, and after the successful check delete it. A forgotten snapshot fills the datastore, and then *all* VMs on it stop.

**Databases:** a snapshot without preparing the database is like pulling the power plug. PostgreSQL can normally recover from it, if all its disks are in the *same* snapshot. The database's own backup remains necessary. Never roll back a payment database by a snapshot: the payments after the snapshot disappear, but the partner has executed them.

# 9. High availability and migration

**HA restarts, it does not continue.** After a host failure, the VM starts on another host. Users see one or several minutes of interruption. For less, you need redundancy inside the application (Document 04).

**Requirements:** shared or replicated storage, the same networks on all hosts, a compatible processor level, free resources, and quorum with three votes (or two hosts plus a small third vote).

**Split brain:** two halves of a cluster do not see each other, and both start the same VM on the same disk. Quorum and *fencing* (switching the other node off, for example through iBMC) prevent it.

**Anti-affinity rule:** two database nodes must not be on the same host. Without the rule, one failed host takes both.

# 10. Six typical problems

| Symptom | Check | Reason and solution |
|---|---|---|
| All VMs slow | Host CPU ready, disk latency, host swap | Overload, backup window, RAID rebuild |
| One VM slow | `st` in top, memory balloon, size | Too many vCPUs, neighbour, missing virtio |
| Datastore full | Snapshots, thin disks, ISO files | Delete old snapshots *through the manager*, never files by hand |
| VM has no network | VLAN tag, bridge, port of the switch | Trunk does not allow the VLAN |
| Clock is wrong | `chronyc tracking` | Use NTP *or* host time, not both |
| Migration fails | Processor type, local disk, CD image mounted | Remove the ISO, set a common CPU type |

# 11. Senior view

- **Failure domain:** how many customers are lost with one host, one rack, one storage? Draw it.
- **Exit plan:** licence models change. Keep VMs reproducible by automation and know how to export the disks (`qemu-img convert`).
- **Do not virtualize everything blindly:** very large databases, special cards, or hard licence rules can justify a physical server.
- **Order of restart after a complete blackout:** storage → network → hypervisor → DNS, AD, NTP → database → application. Print it on paper: the document is on a VM that is down.

# 12. Revise and prove it

**Memory: C-M-S-N** (CPU, Memory, Storage, Network) for every slow VM, first on the host, then in the guest. "**HA restarts, backup restores, snapshot regrets.**"

**Interview questions with reasoning**

1. *A VM has 16 vCPUs and is slow. The team wants 32.* I measure CPU ready first. If it is high, *fewer* vCPUs can make it faster, because the scheduler finds free cores more easily.
2. *Two-node cluster, the link between them breaks. What happens?* Without a third vote, no side has a majority, or both think that they are alone. I would add a quorum device on independent infrastructure.
3. *Can you use snapshots as backup for the payment system?* No: same storage, performance, and the rollback destroys transactions that exist at partners.
4. *VM or container?* VM for another kernel, strong separation, Windows, old software. Container for many copies of a modern application. Often containers *in* VMs.

**Practice.** (1) 4 hosts with 256 GB, N+1, 24 GB for each host system: how much memory for VMs? (2) What does `st` 12% mean? (3) Why must clones keep their base image?

*Answers:* (1) 3 × 232 = 696 GB. (2) For 12% of the time, the VM wanted to run, but the host gave the processor to others. (3) Unchanged blocks are read from it.

**Assessment.** Lab V2 without the guide in 60 minutes, plus: turn the lab host off without a clean shutdown (approved, lab only), start it again, and write what happened to each VM.

# References

- Proxmox VE Administration Guide: <https://pve.proxmox.com/pve-docs/> · KVM: <https://linux-kvm.org> · libvirt: <https://libvirt.org/docs.html>
- VMware by Broadcom: <https://techdocs.broadcom.com> · Hyper-V: <https://learn.microsoft.com/windows-server/virtualization/>
- Huawei FusionCompute documentation: <https://support.huawei.com/enterprise/> (needs your browser and account)

These pages were not opened while writing.
