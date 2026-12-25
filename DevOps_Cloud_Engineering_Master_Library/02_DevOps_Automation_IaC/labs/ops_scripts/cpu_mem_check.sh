#!/usr/bin/env bash
# CPU, memory, swap and waiting time. Read-only, about 5 seconds. Exit: 0 OK, 1 warning, 2 critical
set -uo pipefail
W=0; say() { printf '%-9s%s\n' "$1" "$2"; case $1 in WARNING) [ $W -lt 1 ] && W=1;; CRITICAL) W=2;; esac; return 0; }
grade() { awk -v v="$1" -v w="$2" -v c="$3" 'BEGIN{print (v>=c)?"CRITICAL":(v>=w)?"WARNING":"OK"}'; }
C=$(nproc); read -r L _ < /proc/loadavg
cpu() { awk '/^cpu /{t=0; for(i=2;i<=9;i++)t+=$i; print t,$5,$6,$9}' /proc/stat; }
swp() { awk '/^pswpin|^pswpout/{s+=$2} END{print s}' /proc/vmstat; }
read -r t1 i1 w1 s1 <<<"$(cpu)"; p1=$(swp); sleep 5; read -r t2 i2 w2 s2 <<<"$(cpu)"; p2=$(swp); d=$((t2 - t1))
busy=$((100 - 100 * (i2 - i1 + w2 - w1) / d)); io=$((100 * (w2 - w1) / d)); st=$((100 * (s2 - s1) / d))
say "$(grade "$busy" 85 95)" "CPU busy $busy% of $C cores, load $L"
say "$(grade "$io" 20 40)" "waiting for disk $io%"
say "$(grade "$st" 5 15)" "steal $st% (taken by the virtualization host)"
read -r mt ma <<<"$(awk '/^MemTotal/{t=$2} /^MemAvailable/{a=$2} END{print t,a}' /proc/meminfo)"; used=$((100 - 100 * ma / mt))
say "$(grade "$used" 85 95)" "memory used $used%, available $((ma / 1024)) MB"
say "$(grade "$(((p2 - p1) / 5))" 100 1000)" "swap activity $(((p2 - p1) / 5)) pages per second"
[ -r /proc/pressure/memory ] && say "$(grade "$(sed -n 's/^some avg10=\([0-9.]*\).*/\1/p' /proc/pressure/memory)" 5 20)" "memory pressure: $(sed -n 's/^some avg10=\([0-9.]*\).*/\1/p' /proc/pressure/memory)% of the last 10 s"
echo "top processes by CPU time and memory:"; ps -eo pid,user,pcpu,rss,etime,comm --sort=-rss | head -4 | sed 's/^/  /'
exit $W
