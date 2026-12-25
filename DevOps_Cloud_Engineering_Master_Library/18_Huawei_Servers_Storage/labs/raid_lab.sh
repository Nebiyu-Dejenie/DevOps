#!/usr/bin/env bash
# Software RAID 1 lab on file-backed disks: build, fail a disk, replace it, rebuild.
# It never touches a real disk. Needs root, mdadm and a kernel with md support. Use a lab VM.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Run as root in a lab VM." >&2; exit 1; }
D=$(mktemp -d /var/tmp/raidlab.XXXXXX); MD=/dev/md/lab$$; L=()
cleanup() {
  mountpoint -q "$D/m" && umount "$D/m"
  mdadm --stop "$MD" >/dev/null 2>&1 || true
  for l in "${L[@]}"; do mdadm --zero-superblock "$l" >/dev/null 2>&1 || true; losetup -d "$l" || true; done
  rm -rf "$D"
}
trap cleanup EXIT
step() { echo; echo "### $*"; }
state() { mdadm --detail "$MD" | grep -E 'State :|Active Devices|Failed Devices|/dev/loop'; }
mkdir "$D/m"
for i in 1 2 3; do truncate -s 100M "$D/d$i"; L+=("$(losetup -f --show "$D/d$i")"); done
sum() { sha256sum "$D/m/data" | cut -c1-16; }

step "1. Create a mirror from two disks"
mdadm --create "$MD" --run --level=1 --raid-devices=2 --metadata=1.2 "${L[0]}" "${L[1]}" 2>&1 | tail -1
mdadm --wait "$MD" 2>/dev/null || true
mkfs.ext4 -q "$MD"; mount "$MD" "$D/m"; head -c 20M /dev/urandom > "$D/m/data"; sync; BEFORE=$(sum); state
step "2. Disk failure: the array is DEGRADED but the data is still readable"
mdadm "$MD" --fail "${L[1]}" 2>&1; state; echo "checksum same: $([[ $(sum) == "$BEFORE" ]] && echo yes || echo NO)"
step "3. Remove the failed disk, add the replacement, wait for the rebuild"
mdadm "$MD" --remove "${L[1]}" 2>&1; mdadm "$MD" --add "${L[2]}" 2>&1; mdadm --wait "$MD" 2>/dev/null || true; state
step "4. RAID is not a backup: a deletion is mirrored to both disks at once"
rm "$D/m/data"; find "$D/m" -name data | grep . || echo "file is gone from the array, and RAID cannot bring it back"
echo; echo "PASS (cleanup runs automatically)"
