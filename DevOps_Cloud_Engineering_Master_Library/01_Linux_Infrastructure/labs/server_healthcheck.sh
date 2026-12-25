#!/usr/bin/env bash
# Read-only Linux health check. It changes nothing.
# Usage: server_healthcheck.sh [-s "nginx postgresql"] [-t "db1.example.com:5432 127.0.0.1:22"]
# Exit code: 0 = all OK, 1 = at least one WARN, 2 = at least one CRIT (useful for cron and monitoring).
set -uo pipefail
SERVICES=""; TARGETS=""
DISK_WARN=${DISK_WARN:-80}; DISK_CRIT=${DISK_CRIT:-90}
MEM_WARN=${MEM_WARN:-15};   MEM_CRIT=${MEM_CRIT:-5}      # percent of memory still available
while getopts "s:t:h" o; do
  case $o in
    s) SERVICES=$OPTARG ;;
    t) TARGETS=$OPTARG ;;
    *) sed -n '2,4p' "$0"; exit 3 ;;
  esac
done
WORST=0
report() { # level, check, detail
  printf '%-4s  %-14s %s\n' "$1" "$2" "$3"
  case $1 in
    WARN) if (( WORST < 1 )); then WORST=1; fi ;;
    CRIT) WORST=2 ;;
  esac
}
level() { # value warn crit  (higher is worse)
  if (( $1 >= $3 )); then echo CRIT; elif (( $1 >= $2 )); then echo WARN; else echo OK; fi
}

echo "Host: $(uname -n)   Time: $(date '+%F %T %Z')   Kernel: $(uname -r)"
echo "Uptime:$(uptime)"
echo "-----"

# CPU: compare load with the number of CPUs
CPUS=$(nproc); read -r L1 L5 L15 _ < /proc/loadavg
PCT=$(awk -v l="$L5" -v c="$CPUS" 'BEGIN{printf "%d", 100*l/c}')
report "$(level "$PCT" 100 200)" cpu-load "load $L1 $L5 $L15 on $CPUS CPUs (5-min load = ${PCT}% of CPUs)"

# Memory: use MemAvailable, not MemFree. Linux uses free memory as file cache.
AV=$(awk '/^MemTotal/{t=$2} /^MemAvailable/{a=$2} END{printf "%d", 100*a/t}' /proc/meminfo)
if (( AV < MEM_CRIT )); then L=CRIT; elif (( AV < MEM_WARN )); then L=WARN; else L=OK; fi
report $L memory "${AV}% available"
SW=$(awk '/^SwapTotal/{t=$2} /^SwapFree/{f=$2} END{if(t) printf "%d", 100*(t-f)/t; else print -1}' /proc/meminfo)
if (( SW < 0 )); then report OK swap "no swap configured"; else report "$(level "$SW" 50 80)" swap "${SW}% used"; fi

# Disk: both space and inodes can run out
while read -r use mnt; do
  report "$(level "${use%\%}" "$DISK_WARN" "$DISK_CRIT")" disk-space "$use used on $mnt"
done < <(df -P -x tmpfs -x devtmpfs -x overlay -x squashfs -x iso9660 | awk 'NR>1{print $5, $6}')
while read -r use mnt; do
  [[ $use == *% ]] || continue            # some filesystems (btrfs) report no inode numbers
  report "$(level "${use%\%}" "$DISK_WARN" "$DISK_CRIT")" disk-inodes "$use used on $mnt"
done < <(df -Pi -x tmpfs -x devtmpfs -x overlay -x squashfs -x iso9660 | awk 'NR>1{print $5, $6}')
RO=$(awk '$3 ~ /^(ext[234]|xfs|btrfs)$/ && $4 ~ /(^|,)ro(,|$)/ {printf "%s ", $2}' /proc/mounts)
if [[ -n $RO ]]; then report WARN read-only "mounted read-only: $RO(expected, or a disk error?)"; else report OK read-only "no data filesystem is read-only"; fi

# Processes
Z=$(ps -eo stat= | awk '/^Z/{n++} END{print n+0}'); if (( Z > 5 )); then report WARN zombies "$Z zombie processes"; else report OK zombies "$Z zombie processes"; fi

# systemd services (skipped where systemd is not running, for example in a container)
if [[ -d /run/systemd/system ]]; then
  F=$(systemctl --failed --no-legend --plain | awk '{print $1}' | xargs)
  if [[ -n $F ]]; then report CRIT failed-units "$F"; else report OK failed-units "none"; fi
  for s in $SERVICES; do
    if systemctl is-active --quiet "$s"; then report OK "service" "$s active"; else report CRIT "service" "$s is $(systemctl is-active "$s")"; fi
  done
  if command -v timedatectl >/dev/null; then
    if [[ $(timedatectl show -p NTPSynchronized --value) == yes ]]; then report OK time-sync "clock synchronised"; else report WARN time-sync "clock NOT synchronised"; fi
  fi
else
  report WARN services "systemd is not running here: service and time checks skipped"
fi

# TCP reachability
# shellcheck disable=SC2016  # $1 and $2 belong to the inner bash
for t in $TARGETS; do
  if timeout 3 bash -c 'exec 3<>"/dev/tcp/$1/$2"' _ "${t%:*}" "${t##*:}" 2>/dev/null; then
    report OK tcp "$t reachable"; else report CRIT tcp "$t NOT reachable within 3 s"; fi
done
echo "-----"
case $WORST in 0) echo "RESULT: OK";; 1) echo "RESULT: WARN";; 2) echo "RESULT: CRIT";; esac
exit $WORST
