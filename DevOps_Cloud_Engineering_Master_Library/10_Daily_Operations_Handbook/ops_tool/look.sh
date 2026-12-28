#!/bin/sh
# Reads the state of a Linux server. It changes nothing and needs no root. Paste the output into the page Desk of the app.
export LC_ALL=C; s() { echo "=== $1"; }
s time; date '+%F %T %Z'; s host; uname -sr; head -2 /etc/os-release 2>/dev/null
s up; cat /proc/uptime /proc/loadavg; s cpus; grep -c ^processor /proc/cpuinfo
s mem; grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree|Dirty):' /proc/meminfo
s pressure; grep -H some /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io 2>/dev/null
s disk; df -PkT 2>/dev/null | grep -vE ' (tmpfs|devtmpfs|squashfs|overlay|efivarfs) '
s inode; df -Pi 2>/dev/null | grep -vE '^(tmpfs|devtmpfs|overlay|efivarfs|shm)'
s readonly; awk '$4 ~ /^ro(,|$)/ && $3 ~ /^(ext[34]|xfs|btrfs)$/ {print $2}' /proc/mounts
s failed; systemctl --failed --no-legend --plain 2>/dev/null | head -20
s stuck; for p in /proc/[0-9]*; do awk '/^Name:/{n=$2} /^State:/{s=$2} END{if ((s=="D"||s=="Z") && n !~ /^(kworker|sh$|awk$|sort$|uniq$|head$)/) print s, n}' $p/status 2>/dev/null; done | sort | uniq -c | head -10
s top; ps -eo pcpu,pmem,rss,etimes,comm --sort=-pcpu 2>/dev/null | head -6; s topmem; ps -eo pcpu,pmem,rss,etimes,comm --sort=-rss 2>/dev/null | head -6
s files; cat /proc/sys/fs/file-nr; s conntrack; cat /proc/sys/net/netfilter/nf_conntrack_count /proc/sys/net/netfilter/nf_conntrack_max 2>/dev/null
s tcp; awk '/^TcpExt:/ {if (!h) {split($0,n); h=1} else for (i=2;i<=NF;i++) if (n[i]=="ListenOverflows"||n[i]=="ListenDrops") print n[i], $i}' /proc/net/netstat
s oom; journalctl -k --since -7days --no-pager -o short-iso 2>/dev/null | grep -iE 'out of memory|oom-kill' | tail -3
s errors; journalctl -p err --since -1hour --no-pager -o cat 2>/dev/null | cut -c1-160 | sort | uniq -c | sort -rn | head -5
s clock; timedatectl show -p NTPSynchronized 2>/dev/null; s reboot; ls /var/run/reboot-required 2>/dev/null; s end
