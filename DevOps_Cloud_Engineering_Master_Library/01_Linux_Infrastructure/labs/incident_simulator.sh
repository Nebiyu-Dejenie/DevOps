#!/usr/bin/env bash
# Create a realistic Linux fault, so you can practise finding it. LAB VM ONLY.
# Usage (root): incident_simulator.sh cpu | memory | diskfull | deleted | inodes | perms | random | clean
# Every fault is limited (cgroup limits, 64 MB test filesystem) and removed by "clean".
set -euo pipefail
[[ $EUID -eq 0 && -d /run/systemd/system ]] || { echo "Needs root and systemd (use a lab VM)." >&2; exit 1; }
W=/var/tmp/incident; M=$W/payments
fs() { # small filesystem, so the real disk is never filled
  mkdir -p $M; mountpoint -q $M && return
  truncate -s 64M $W/fs.img; mkfs.ext4 -q -F -N 2000 $W/fs.img; mount -o loop $W/fs.img $M; }
run() { local u=$1; shift; systemd-run -q --unit="$u" --collect "$@"; }
F=${1:-}
[[ $F == random ]] && F=$(shuf -n1 -e cpu memory diskfull deleted inodes perms) && echo "A fault is active. Find it." 
case $F in
  cpu)      run inc-worker1 -p CPUQuota=95% bash -c 'while :; do :; done' ;;
  memory)   run inc-worker2 -p MemoryMax=80M -p MemorySwapMax=0 python3 -c 'import time
x = []
while True:
    x.append(bytearray(2_000_000)); time.sleep(0.05)' ;;
  diskfull) fs; mkdir -p $M/log; dd if=/dev/zero of=$M/log/debug.log bs=1M count=100 2>/dev/null || true ;;
  deleted)  fs; run inc-writer bash -c "exec 9>$M/app.log; head -c 50M /dev/zero >&9; rm $M/app.log; sleep infinity" ;;
  inodes)   fs; mkdir -p $M/sessions; (cd $M/sessions && for i in $(seq 3000); do : > "s$i" || break; done) 2>/dev/null || true ;;
  perms)    fs; mkdir -p $M/reports; echo "daily report" > $M/reports/today.csv; chown -R nobody $M/reports; chmod 700 $M/reports
            [[ ${1:-} == random ]] || echo "Test: sudo -u daemon cat $M/reports/today.csv" ;;
  clean)    systemctl stop inc-worker1 inc-worker2 inc-writer 2>/dev/null || true; systemctl reset-failed 'inc-*' 2>/dev/null || true
            mountpoint -q $M && umount $M; rm -rf $W; echo "clean" ;;
  *) sed -n '2,4p' "$0"; exit 1 ;;
esac
