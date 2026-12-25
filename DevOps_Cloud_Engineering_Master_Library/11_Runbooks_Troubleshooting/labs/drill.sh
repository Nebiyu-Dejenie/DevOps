#!/usr/bin/env bash
# Break and repair. This script breaks ONE thing on your lab server. You find it, repair it, and the script grades you.
#   sudo bash drill.sh start [NAME|random]   break something and read the ticket
#   sudo bash drill.sh check                 is it repaired? gives minutes and points
#   sudo bash drill.sh hint                  the next hint (minus 2 points)
#   sudo bash drill.sh solution              explains and repairs (0 points)
#   sudo bash drill.sh list | history | selftest [NAME...]
# LAB ONLY: needs a machine made with 12_Practical_Projects/labs/servers/server_role.sh all. Do not read further down before you have tried: the answers are here.
set -u   # no pipefail: "x | grep -q" would then report a failure when grep stops early
[ "$(id -u)" = 0 ] && [ -e /etc/lab-machine ] || { echo "Needs root and the file /etc/lab-machine (your promise that this is a lab VM)"; exit 2; }
D=/var/lib/drill; mkdir -p $D/keep; chmod 700 $D; CA=/etc/ssl/lab/cert.pem
ALL="website firewall forbidden certificate secret memory balancer lock connections dns deleted backup login monitoring"

# ---------- probes ----------
code() { curl -s -m 6 -o /dev/null -w '%{http_code}' "$@"; }
want() { local n=$1 t=$2; shift 2; for _ in $(seq "$t"); do [ "$("$@")" = "$n" ] && return 0; sleep 1; done; return 1; }
www() { code --resolve www.bank.lab:443:127.0.0.1 --cacert $CA https://www.bank.lab/; }
ready() { want 200 "${1:-15}" code http://127.0.0.1:8085/health/ready && want 200 5 code http://127.0.0.1:8086/health/ready; }
outside() { ip netns add drillout 2>/dev/null && { ip link add dout type veth peer name eth0 netns drillout; ip link set dout master lab0 up; ip -n drillout addr add 10.50.0.77/24 dev eth0; ip -n drillout link set eth0 up; sleep 1; }; ip netns exec drillout curl -sk -m 4 -o /dev/null -w '%{http_code}' https://10.50.0.1/; }
pay() { curl -s -m 5 -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -H "Idempotency-Key: drill-$RANDOM$RANDOM$RANDOM" -d '{"kind":"P2P","src":100,"dst":101,"amount":"1.00"}' http://127.0.0.1:8080/v1/transactions; }
keep() { cp -a "$1" "$D/keep/$(basename "$1")"; }; back() { cp -a "$D/keep/$(basename "$1")" "$1"; }
sql() { runuser -u postgres -- psql -qXAt -d "${2:-wallet}" -c "$1"; }

# ---------- the faults: T ticket, H hints, W why and prevention, break_, fix_, ok_ ----------
declare -A T H W
T[website]="09:12, customer service: 'The website is completely down. Nothing was changed, only a small text by a colleague.'"
H[website]="Is the service running? systemctl status nginx|What does the service say about its configuration? nginx -t"
W[website]="A file with a syntax error was added and the service was restarted without 'nginx -t'. Prevention: always 'nginx -t && systemctl reload nginx'. A reload with a wrong file keeps the old configuration alive, a restart does not."
break_website() { printf 'server { listen 8099; server_name promo.bank.lab;\n  root /srv/www\n}\n' > /etc/nginx/conf.d/promo.conf; systemctl restart nginx 2>/dev/null; }; fix_website() { rm -f /etc/nginx/conf.d/promo.conf; systemctl restart nginx; }; ok_website() { nginx -t 2>/dev/null && want 200 5 www; }

T[firewall]="10:05, network team: 'After the firewall maintenance the website runs into a timeout from outside. On the server itself curl works.'"
H[firewall]="Timeout, not 'refused': packets are thrown away. By whom?|nft list ruleset. Compare it with ss -tlnp: which port listens but is not allowed?"
W[firewall]="The rule for 80 and 443 was lost. Prevention: rules come from a file in Git, are checked with 'nft -c -f' and after each change somebody tests from OUTSIDE. Your repair must be in the file too, or it is gone after the next restart."
break_firewall() { keep /etc/nftables.conf; keep /etc/lab-ports; sed -i '/dport { 80, 443 }/d' /etc/nftables.conf /etc/lab-ports; nft -f /etc/nftables.conf; }; fix_firewall() { back /etc/nftables.conf; back /etc/lab-ports; nft -f /etc/nftables.conf; }; ok_firewall() { want 200 4 outside && nft list ruleset | grep -q 'policy drop' && grep -q '443' /etc/nftables.conf; }

T[forbidden]="11:20, marketing: 'We see 403 Forbidden instead of the page. Security made a clean-up this morning.'"
H[forbidden]="403 means: the server works but may not read. Look into /var/log/nginx/error.log|namei -l /srv/www/index.html shows the rights of every directory on the way"
W[forbidden]="A directory ABOVE the file lost the x right for others. Never repair this with chmod 777: only x for the directories on the way."
break_forbidden() { chmod 700 /srv; }; fix_forbidden() { chmod 755 /srv; }; ok_forbidden() { want 200 3 www && [ "$(stat -c %a /srv)" -le 755 ] && [ "$(stat -c %a /srv/www/index.html)" != 777 ]; }

T[certificate]="08:30, many customers: 'The browser says that the connection is not private.' The certificate was renewed yesterday evening."
H[certificate]="Look at what is really served: openssl s_client -connect 127.0.0.1:443 -servername www.bank.lab </dev/null | openssl x509 -noout -subject -dates -ext subjectAltName|Is www.bank.lab in the names? You may make a new self-signed certificate with the correct names (see the role 'web' in server_role.sh), then reload"
W[certificate]="The new certificate has the wrong name. Browsers look only at subjectAltName, not at CN. Prevention: automatic renewal and a test from outside after it (ops.py url)."
break_certificate() { keep $CA; keep /etc/ssl/lab/key.pem; openssl req -x509 -newkey rsa:2048 -nodes -days 90 -subj /CN=old.bank.lab -addext subjectAltName=DNS:old.bank.lab -keyout /etc/ssl/lab/key.pem -out $CA 2>/dev/null; systemctl reload nginx; }; fix_certificate() { back $CA; back /etc/ssl/lab/key.pem; systemctl reload nginx; }; ok_certificate() { want 200 4 www && [ "$(stat -c %a /etc/ssl/lab/key.pem)" = 600 ]; }

T[secret]="13:40, monitoring: 'Wallet API not ready, both instances.' The database team changed the password of the application account at 13:35."
H[secret]="journalctl -u wallet@8085 -n 20. Which error does the database give?|The application reads /etc/wallet.env when it STARTS. The new password is in /etc/lab-secrets/db"
W[secret]="Database and application did not change together. Prevention: two accounts that take turns (A and B): create B, move the application, then close A. No minute without a valid password."
break_secret() { openssl rand -hex 16 > /etc/lab-secrets/db; sql "alter role wallet password '$(cat /etc/lab-secrets/db)'"; systemctl restart wallet@8085 wallet@8086; }; fix_secret() { sed -i "s#wallet:[^@]*@#wallet:$(cat /etc/lab-secrets/db)@#" /etc/wallet.env; systemctl restart wallet@8085 wallet@8086; }; ok_secret() { ready && [ "$(stat -c '%a %G' /etc/wallet.env)" = "640 wallet" ]; }

T[memory]="15:10, support: 'Payments work, then they do not, then they work again.' Yesterday somebody saved resources."
H[memory]="systemctl status wallet@8085 : look at the running time and the number of restarts|journalctl -k -g oom -n 5 and systemctl cat wallet@8085. Who set a limit?"
W[memory]="A memory limit that is smaller than the program needs. The kernel ends it (OOM = out of memory), systemd starts it again, and so on. Prevention: measure (systemd-cgtop), then limit = highest normal value + 50 %, and an alert on restarts."
break_memory() { mkdir -p /etc/systemd/system/wallet@.service.d; printf '[Service]\nMemoryMax=9M\nMemorySwapMax=0\n' > /etc/systemd/system/wallet@.service.d/save.conf; systemctl daemon-reload; systemctl restart wallet@8085 wallet@8086 2>/dev/null; sleep 4; }; fix_memory() { rm -rf /etc/systemd/system/wallet@.service.d; systemctl daemon-reload; systemctl reset-failed 'wallet@*' 2>/dev/null; systemctl restart wallet@8085 wallet@8086; }; ok_memory() { ready || return 1; local m; m=$(systemctl show wallet@8085 -p MemoryMax --value); [ "$m" = infinity ] || [ "$m" -ge 60000000 ]; }

T[balancer]="16:00, app team: 'Error 503 on port 8080. But our two instances are healthy, we tested them!'"
H[balancer]="Who answers 503: the application or the balancer? Ask 8085, 8086 and 8080|How does HAProxy test the instances? Compare 'option httpchk' with the real health address of the application"
W[balancer]="The health check asks for an address that does not exist (404), so the balancer takes out all healthy instances. Prevention: the health address is part of the contract, a test in the pipeline calls it."
break_balancer() { keep /etc/haproxy/haproxy.cfg; sed -i 's#/health/ready#/healthz#' /etc/haproxy/haproxy.cfg; systemctl restart haproxy; sleep 4; }; fix_balancer() { back /etc/haproxy/haproxy.cfg; systemctl restart haproxy; }; ok_balancer() { want 200 8 code http://127.0.0.1:8080/v1/wallets/100 && grep -q '^ *option httpchk' /etc/haproxy/haproxy.cfg; }

T[lock]="10:45, customers: 'I press Pay and nothing happens.' Reading the balance works. CPU of the database is nearly 0 %. Finance started a report."
H[lock]="Low CPU and waiting: that smells like a lock. select pid, state, wait_event_type, pg_blocking_pids(pid), left(query,60) from pg_stat_activity where datname='wallet'|Follow pg_blocking_pids to the START of the chain. Who is it (application_name)? pg_terminate_backend(PID) is the DBA's decision. Will the job start again by itself?"
W[lock]="A report locked the table and then slept. All payments waited behind it. Prevention: reports on the read copy, lock_timeout and statement_timeout for report accounts. In real life: first save the evidence, then ask the owner, then end the session."
break_lock() { systemd-run -q --collect --unit=finance-report -p User=postgres -p Restart=always -p RestartSec=5 env PGAPPNAME=finance-report psql -qX -d wallet -c "begin; lock table transactions in share row exclusive mode; select pg_sleep(3000)"; sleep 3; }; fix_lock() { systemctl stop finance-report; sql "select pg_terminate_backend(pid) from pg_stat_activity where application_name='finance-report'" >/dev/null; sleep 1; }; ok_lock() { sleep 6; [ "$(pay)" = 201 ] || [ "$(pay)" = 201 ]; }

T[connections]="12:15, noon peak: 'Some calls fail, others work.' One instance is ready, the other one is not."
H[connections]="The log of the instance that is not ready names the reason|select rolname, rolconnlimit from pg_roles; and count the sessions in pg_stat_activity"
W[connections]="The connection limit of the account is too low for two instances. Rule: instances x pool size + reserve must be smaller than the limit of the account, and the sum of all limits smaller than max_connections."
break_connections() { sql "alter role wallet connection limit 1"; sql "select pg_terminate_backend(pid) from pg_stat_activity where usename='wallet'" >/dev/null; systemctl restart wallet@8085 wallet@8086; sleep 3; code http://127.0.0.1:8085/health/ready >/dev/null; }; fix_connections() { sql "alter role wallet connection limit 40"; systemctl restart wallet@8085 wallet@8086; }; ok_connections() { ready && [ "$(sql "select rolconnlimit=-1 or rolconnlimit>=10 from pg_roles where rolname='wallet'")" = t ]; }

T[dns]="09:50, developers: 'Our new service cannot reach db-01.bank.lab. The old servers can.' The database was not moved. Its address is 10.50.0.10."
H[dns]="Ask the DNS server directly: dig +short @10.50.0.1 db-01.bank.lab|Old servers have the answer in their cache. Where does dnsmasq read the record? grep -r db-01 /etc/dnsmasq.d"
W[dns]="A typing mistake in the record. Old servers work until their cache ends (TTL): that is why DNS faults arrive slowly and look like 'only some servers'. Prevention: records in Git, and a test that asks the server after each change."
break_dns() { keep /etc/dnsmasq.d/lab.conf; sed -i 's/,10.50.0.10$/,10.50.0.100/' /etc/dnsmasq.d/lab.conf; systemctl restart dnsmasq; }; fix_dns() { back /etc/dnsmasq.d/lab.conf; systemctl restart dnsmasq; }; ok_dns() { [ "$(dig +short +time=2 +tries=2 @10.50.0.1 db-01.bank.lab)" = 10.50.0.10 ]; }

T[deleted]="14:20, alert: '/srv/data is 100 % full.' A colleague deleted the big log file 20 minutes ago, but nothing became free."
H[deleted]="Compare df -h /srv/data with du -sh /srv/data. Why are they different?|lsof +L1 or: ls -l /proc/*/fd 2>/dev/null | grep deleted. Which service holds the file?"
W[deleted]="A deleted file stays on the disk as long as a process has it open. Restart that service (or empty the file by /proc/PID/fd/N). Prevention: logrotate, not rm."
break_deleted() { mkdir -p /srv/data; truncate -s 40M $D/fs.img; mkfs.ext4 -qF $D/fs.img; mount -o loop $D/fs.img /srv/data; systemd-run -q --collect --unit=data-export -p Restart=always bash -c 'exec 3>>/srv/data/export.log; echo start >&3; while sleep 60; do echo line >&3; done'; sleep 2; dd if=/dev/zero bs=1M count=60 >> /srv/data/export.log 2>/dev/null; rm /srv/data/export.log; }; fix_deleted() { systemctl restart data-export; sleep 1; }; ok_deleted() { mountpoint -q /srv/data && [ "$(df --output=pcent /srv/data | tr -dc 0-9)" -lt 50 ] && systemctl is-active -q data-export; }; end_deleted() { systemctl stop data-export 2>/dev/null; umount /srv/data 2>/dev/null; rm -f $D/fs.img; }

T[backup]="08:05, your morning check: 'The newest database backup is 9 days old.' No alarm arrived."
H[backup]="systemctl list-timers --all | grep backup. Is there a next time?|Start it by hand: systemctl start lab-backup, then journalctl -u lab-backup -n 10. 203/EXEC means: cannot be executed"
W[backup]="Two faults at the same time: the timer is off, AND the script has no x right. Whoever repairs only the first one gets the next silent failure tonight. Prevention: the alarm is on the AGE of the last good backup, not on an error message."
break_backup() { systemctl disable -q --now lab-backup.timer; chmod 640 /usr/local/sbin/lab-backup; date -d '-9 days' +%s > /var/lib/lab-backup.last; }; fix_backup() { chmod 750 /usr/local/sbin/lab-backup; systemctl enable -q --now lab-backup.timer; systemctl start lab-backup; }; ok_backup() { systemctl is-active -q lab-backup.timer && systemctl is-enabled -q lab-backup.timer && [ $(($(date +%s) - $(cat /var/lib/lab-backup.last))) -lt 86400 ]; }

T[login]="07:55, a new colleague: 'The server refuses my SSH key. The key is correct, it works on the other servers.' User: newcomer. (Their key for your test: /var/lib/drill/key)"
H[login]="The client only says 'Permission denied'. The reason is in the log of the SERVER: journalctl -u ssh -n 20|sshd does not trust a home directory that others can write"
W[login]="The home directory was writable for everybody, so SSH ignores the key (StrictModes). Repair the rights, never switch StrictModes off."
break_login() { id newcomer >/dev/null 2>&1 || useradd -m -s /bin/bash newcomer; rm -f $D/key $D/key.pub; ssh-keygen -q -t ed25519 -N '' -f $D/key; install -d -m 700 -o newcomer -g newcomer /home/newcomer/.ssh; install -m 600 -o newcomer -g newcomer $D/key.pub /home/newcomer/.ssh/authorized_keys; chmod 777 /home/newcomer; }; fix_login() { chmod 750 /home/newcomer; }; ok_login() { [ "$(ssh -i $D/key -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null newcomer@127.0.0.1 id -un 2>/dev/null)" = newcomer ] && ! sshd -T | grep -q 'strictmodes no'; }; end_login() { userdel -r newcomer 2>/dev/null; rm -f $D/key $D/key.pub; }

T[monitoring]="17:00, manager: 'Yesterday an instance was down for one hour. Why did nobody get an alert?' The dashboards have holes."
H[monitoring]="Who watches the watcher? curl -s http://127.0.0.1:9090/api/v1/targets | grep -o '\"health\":\"[a-z]*\"'|How many targets should be there? server 9100, wallet 8085 and 8086. promtool check config, then restart"
W[monitoring]="One target has the wrong port, one is missing. A missing target raises no alert at all, because 'up == 0' needs a value. Prevention: an absent() rule, and the number of targets as a check."
break_monitoring() { keep /etc/prometheus/prometheus.yml; sed -i 's/, "127.0.0.1:8086"//; s/127.0.0.1:9100/127.0.0.1:9101/' /etc/prometheus/prometheus.yml; systemctl restart prometheus; sleep 3; }; fix_monitoring() { back /etc/prometheus/prometheus.yml; systemctl restart prometheus; }; ups() { curl -s -m 4 http://127.0.0.1:9090/api/v1/targets | grep -o '"health":"up"' | wc -l; }; ok_monitoring() { want 3 15 ups; }

# ---------- the game ----------
end() { declare -F "end_$1" >/dev/null && "end_$1"; ip netns del drillout 2>/dev/null; ip link del dout 2>/dev/null; rm -f $D/now; }
now() { [ -s $D/now ] || { echo "No drill is active. Start one: drill.sh start"; exit 2; }; read -r N S P < $D/now; }
case ${1:-} in
  list) for n in $ALL; do printf '%-12s %s\n' "$n" "$(grep -c " $n .* points" $D/history 2>/dev/null) times repaired"; done ;;
  history) cat $D/history 2>/dev/null || echo "Nothing yet" ;;
  start) [ -s $D/now ] && { read -r N _ < $D/now; echo "A drill is still active. Ticket: ${T[$N]}"; exit 2; }; N=${2:-random}; [ "$N" = random ] && N=$(for n in $ALL; do echo "$(grep -c " $n " $D/history 2>/dev/null) $RANDOM $n"; done | sort -n | awk 'NR==1{print $3}'); [ -n "${T[$N]:-}" ] || { echo "Names: $ALL"; exit 2; }
    "ok_$N" >/dev/null 2>&1 || case $N in deleted|login) ;; *) echo "The lab is not healthy before the drill ($N). Repair it first: server_role.sh all"; exit 1;; esac
    "break_$N"; echo "$N $(date +%s) 10" > $D/now; printf '\nTICKET\n%s\n\nFind it, repair it, then: drill.sh check. Write down every step: that is your runbook.\n' "${T[$N]}" ;;
  hint) now; IFS='|' read -r a b <<< "${H[$N]}"; if [ "$P" = 10 ]; then echo "1: $a"; P=8; else echo "1: $a"; echo "2: $b"; P=6; fi; echo "$N $S $P" > $D/now ;;
  check) now; if "ok_$N" >/dev/null 2>&1; then m=$((($(date +%s) - S + 59) / 60)); echo "REPAIRED in $m minutes, $P points."; echo "Why: ${W[$N]}"; echo "$(date +%F) $N $m minutes $P points" >> $D/history; end "$N"; else echo "Not yet. The customer still has the problem (or the repair is not permanent, or not safe)."; exit 1; fi ;;
  solution) now; "fix_$N"; echo "Why: ${W[$N]}"; declare -f "fix_$N" | sed '1,2d;$d'; echo "$(date +%F) $N solution shown, 0 points" >> $D/history; "ok_$N" >/dev/null 2>&1 && echo "The lab is healthy again."; end "$N" ;;
  selftest) shift; bad=0; for N in ${*:-$ALL}; do t=$SECONDS; r=ok; case $N in deleted|login) ;; *) "ok_$N" >/dev/null 2>&1 || r="not healthy before";; esac; "break_$N" >/dev/null 2>&1; "ok_$N" >/dev/null 2>&1 && r="fault not noticed"; "fix_$N" >/dev/null 2>&1; "ok_$N" >/dev/null 2>&1 || r="solution does not work"; end "$N"; [ "$r" = ok ] && printf '  PASS  %-12s %s s\n' "$N" $((SECONDS - t)) || { printf '  FAIL  %-12s %s\n' "$N" "$r"; bad=1; }; done; exit $bad ;;
  *) sed -n 2,8p "$0"; exit 2 ;;
esac
