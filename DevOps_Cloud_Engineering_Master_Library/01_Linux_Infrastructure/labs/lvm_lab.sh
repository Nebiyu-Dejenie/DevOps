#!/usr/bin/env bash
# LVM lab on two small file-backed "disks". It never touches a real disk.
# Needs root and the lvm2 package. Run it in a lab VM.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Run as root in a lab VM." >&2; exit 1; }
D=$(mktemp -d /var/tmp/lvmlab.XXXXXX); VG=labvg$$; A=""; B=""
cleanup() {
  mountpoint -q "$D/data" && umount "$D/data"
  vgremove -ff -y "$VG" >/dev/null 2>&1 || true
  for l in $A $B; do pvremove -ff -y "$l" >/dev/null 2>&1 || true; losetup -d "$l" || true; done
  rm -rf "$D"
}
trap cleanup EXIT
step() { echo; echo "### $*"; }
truncate -s 300M "$D/disk1.img"; truncate -s 300M "$D/disk2.img"; mkdir "$D/data"
A=$(losetup -f --show "$D/disk1.img"); B=$(losetup -f --show "$D/disk2.img")

step "1. Physical volume -> volume group -> logical volume -> filesystem -> mount"
pvcreate -q "$A"; vgcreate -q "$VG" "$A"; lvcreate -q -y -L 200M -n data "$VG"
mkfs.ext4 -q "/dev/$VG/data"; mount "/dev/$VG/data" "$D/data"
echo "ledger file" > "$D/data/important.txt"; df -h "$D/data"

step "2. The filesystem is getting full. Add a second disk and grow ONLINE"
pvcreate -q "$B"; vgextend -q "$VG" "$B"
lvextend -q -r -L +250M "/dev/$VG/data" 2>&1 | tail -1       # -r also grows the filesystem
df -h "$D/data"; echo "data still here: $(cat "$D/data/important.txt")"

step "3. Final layout"
pvs --select vg_name="$VG"; vgs "$VG"; lvs "$VG"
echo; echo "PASS (cleanup runs automatically)"
