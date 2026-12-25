#!/usr/bin/env bash
# Turns an EMPTY Ubuntu 24.04 lab machine into one or more servers, and proves that each one works.
#   sudo bash server_role.sh ROLE...      roles: base web db app api proxy dns monitor logs backup jump virt      (all = every role, in the right order)
# For a lab VM only: it changes the firewall, SSH and installs software. It refuses to run without /etc/lab-machine. Running it twice is allowed.
set -euo pipefail
[ "$(id -u)" = 0 ] && [ -e /etc/lab-machine ] || { echo "Needs root and the file /etc/lab-machine (your promise that this is a lab VM)"; exit 2; }
. /etc/os-release; [ "$ID $VERSION_ID" = "ubuntu 24.04" ] || { echo "Tested only on Ubuntu 24.04, this is $PRETTY_NAME"; exit 2; }
export DEBIAN_FRONTEND=noninteractive; HERE=$(cd "$(dirname "$0")" && pwd); W=${WALLET:-$HERE/../../../17_Mobile_Money_Fintech/labs/wallet_api}; umask 022
need() { dpkg -s "$@" >/dev/null 2>&1 || apt-get install -y -qq --no-install-recommends "$@" >/dev/null; }
ok() { printf '  PASS  %s\n' "$1"; }; die() { printf '  FAIL  %s\n' "$1"; exit 1; }
test_that() { local t=$1; shift; for _ in $(seq 20); do if "$@" >/dev/null 2>&1; then ok "$t"; return; fi; sleep 1; done; die "$t"; }
secret() { mkdir -p /etc/lab-secrets; chmod 700 /etc/lab-secrets; [ -s "/etc/lab-secrets/$1" ] || (umask 077; openssl rand -hex 16 > "/etc/lab-secrets/$1"); cat "/etc/lab-secrets/$1"; }
open() { # firewall: everything closed, only the ports in this list are open
  touch /etc/lab-ports; for p in "$@"; do grep -qx "$p" /etc/lab-ports || echo "$p" >> /etc/lab-ports; done
  printf 'flush ruleset\ntable inet lab {\n chain in {\n  type filter hook input priority 0; policy drop;\n  iif lo accept\n  ct state established,related accept\n  meta l4proto { icmp, ipv6-icmp } accept\n' > /etc/nftables.new
  sed 's/^/  /; s/$/ accept/' /etc/lab-ports >> /etc/nftables.new; printf '  limit rate 5/minute log prefix "fw-drop "\n }\n}\n' >> /etc/nftables.new; nft -c -f /etc/nftables.new; mv /etc/nftables.new /etc/nftables.conf; systemctl enable -q nftables; nft -f /etc/nftables.conf; }

base() { need nftables chrony unattended-upgrades openssl curl ca-certificates
  open "tcp dport 22"; timedatectl set-timezone UTC; systemctl enable -q --now chrony
  printf 'PermitRootLogin no\nPasswordAuthentication no\nX11Forwarding no\nMaxAuthTries 3\n' > /etc/ssh/sshd_config.d/10-lab.conf; sshd -t; systemctl reload ssh
  test_that "root login by SSH is off" grep -q 'permitrootlogin no' <(sshd -T); test_that "firewall: closed by default" grep -q 'policy drop' <(nft list ruleset); test_that "time service runs" systemctl is-active chrony; }

web() { need nginx-light; mkdir -p /srv/www /etc/ssl/lab; echo '<h1>Bank Lab</h1>' > /srv/www/index.html
  [ -s /etc/ssl/lab/key.pem ] || openssl req -x509 -newkey rsa:2048 -nodes -days 90 -subj /CN=www.bank.lab -addext "subjectAltName=DNS:www.bank.lab,DNS:api.bank.lab" -keyout /etc/ssl/lab/key.pem -out /etc/ssl/lab/cert.pem 2>/dev/null
  cat > /etc/nginx/sites-available/www <<'N'
server { listen 80 default_server; return 301 https://$host$request_uri; }
server { listen 443 ssl default_server; server_name www.bank.lab; ssl_certificate /etc/ssl/lab/cert.pem; ssl_certificate_key /etc/ssl/lab/key.pem;
  server_tokens off; add_header Strict-Transport-Security "max-age=86400" always; add_header X-Content-Type-Options nosniff always; root /srv/www; location / { try_files $uri $uri/ =404; } }
N
  rm -f /etc/nginx/sites-enabled/default; ln -sf ../sites-available/www /etc/nginx/sites-enabled/www; nginx -t 2>/dev/null; systemctl enable -q nginx; systemctl reload-or-restart nginx; open "tcp dport { 80, 443 }"
  test_that "HTTPS page with the correct certificate name" curl -sf --cacert /etc/ssl/lab/cert.pem --resolve www.bank.lab:443:127.0.0.1 https://www.bank.lab/; test_that "HTTP is sent to HTTPS" grep -q '^HTTP.* 301' <(curl -sI http://127.0.0.1/); }

sql() { runuser -u postgres -- psql -qXAt -v ON_ERROR_STOP=1 "$@"; }
db() { need postgresql postgresql-client; systemctl enable -q --now postgresql; local p; p=$(secret db)
  printf "listen_addresses = 'localhost'\npassword_encryption = scram-sha-256\nlog_min_duration_statement = 500\nlog_lock_waits = on\nidle_in_transaction_session_timeout = '60s'\n" > /etc/postgresql/16/main/conf.d/lab.conf; systemctl restart postgresql
  echo "select 'create role wallet login' where not exists (select from pg_roles where rolname='wallet') \gexec
alter role wallet password '$p' connection limit 40;
select 'create database wallet owner wallet' where not exists (select from pg_database where datname='wallet') \gexec
revoke connect on database wallet from public;" | sql -d postgres
  export PGPASSWORD=$p; for f in schema seed; do psql -qX -v ON_ERROR_STOP=1 -h 127.0.0.1 -U wallet -d wallet -f "$W/$f.sql" >/dev/null 2>&1; done
  test_that "application account can log in with its password" psql -h 127.0.0.1 -U wallet -d wallet -c 'select 1'; if PGPASSWORD=wrong psql -h 127.0.0.1 -U wallet -d wallet -c 'select 1' >/dev/null 2>&1; then die "wrong password accepted"; else ok "wrong password is refused"; fi; unset PGPASSWORD
  test_that "application account is not a superuser" grep -qx f <(sql -d wallet -c "select rolsuper from pg_roles where rolname='wallet'"); }

app() { need python3-psycopg2; id wallet >/dev/null 2>&1 || useradd --system --home-dir /nonexistent --shell /usr/sbin/nologin wallet; install -D -m 644 "$W/wallet_api.py" /opt/wallet/wallet_api.py
  install -m 640 -g wallet /dev/null /etc/wallet.env; printf 'DATABASE_URL=postgresql://wallet:%s@127.0.0.1/wallet\nCALLBACK_SECRET=%s\n' "$(secret db)" "$(secret callback)" > /etc/wallet.env
  cat > /etc/systemd/system/wallet@.service <<'U'
[Unit]
Description=Demo wallet API on port %i
After=network-online.target postgresql.service
[Service]
User=wallet
EnvironmentFile=/etc/wallet.env
Environment=PORT=%i BIND=127.0.0.1
ExecStart=/usr/bin/python3 /opt/wallet/wallet_api.py
SyslogIdentifier=wallet-%i
Restart=on-failure
RestartSec=2
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
MemoryMax=256M
[Install]
WantedBy=multi-user.target
U
  systemctl daemon-reload; systemctl enable -q wallet@8085 wallet@8086; systemctl restart wallet@8085 wallet@8086
  for p in 8085 8086; do test_that "instance $p is ready (with database)" curl -sf http://127.0.0.1:$p/health/ready; done; test_that "the secret file is not readable for other users" test "$(stat -c '%a %G' /etc/wallet.env)" = "640 wallet"; }

api() { web >/dev/null; cat > /etc/nginx/conf.d/api.conf <<N
limit_req_zone \$binary_remote_addr zone=api:1m rate=20r/s;
map \$http_x_api_key \$client { default ""; "$(secret apikey)" "partner-a"; }
log_format api '{"time":"\$time_iso8601","client":"\$client","status":\$status,"seconds":\$request_time,"path":"\$uri"}';
server { listen 8443 ssl; server_name api.bank.lab; ssl_certificate /etc/ssl/lab/cert.pem; ssl_certificate_key /etc/ssl/lab/key.pem; server_tokens off; client_max_body_size 64k; access_log /var/log/nginx/api.log api; default_type application/json;
  error_page 401 @e401; error_page 429 @e429; error_page 502 504 @e503; location @e401 { return 401 '{"error":"NO_VALID_KEY"}'; } location @e429 { return 429 '{"error":"TOO_FAST"}'; } location @e503 { return 503 '{"error":"NOT_AVAILABLE"}'; }
  location /v1/ { if (\$client = "") { return 401; } limit_req zone=api burst=10 nodelay; limit_req_status 429; proxy_pass http://127.0.0.1:8085; proxy_set_header Host \$host; proxy_set_header X-Client \$client; proxy_read_timeout 10s; }
  location / { return 404 '{"error":"NOT_FOUND"}'; } }
N
  chmod 640 /etc/nginx/conf.d/api.conf; nginx -t 2>/dev/null; systemctl reload nginx; open "tcp dport 8443"; sleep 1
  local c=(curl -s -o /dev/null -w '%{http_code}\n' --cacert /etc/ssl/lab/cert.pem --resolve api.bank.lab:8443:127.0.0.1) u=https://api.bank.lab:8443/v1/wallets/100 k; k="X-Api-Key: $(secret apikey)"
  test_that "without a key: 401" grep -qx 401 <("${c[@]}" $u); test_that "with the key: 200" grep -qx 200 <("${c[@]}" -H "$k" $u); test_that "metrics are not public: 404" grep -qx 404 <("${c[@]}" https://api.bank.lab:8443/metrics)
  echo "        60 fast calls: $("${c[@]}" -Z --parallel-max 30 -H "$k" "$u?n=[1-60]" | sort | uniq -c | xargs)"; }

proxy() { need haproxy; cat > /etc/haproxy/haproxy.cfg <<'H'
global
  user haproxy
  group haproxy
  maxconn 2000
defaults
  mode http
  timeout connect 2s
  timeout client 15s
  timeout server 15s
  retries 2
  option redispatch
frontend in
  bind :8080
  http-request deny if { path_beg /metrics }
  default_backend wallet
backend wallet
  balance leastconn
  option httpchk GET /health/ready
  default-server check inter 1s fall 2 rise 2
  server a 127.0.0.1:8085
  server b 127.0.0.1:8086
H
  haproxy -c -q -f /etc/haproxy/haproxy.cfg; systemctl enable -q haproxy; systemctl restart haproxy; open "tcp dport 8080"; test_that "proxy answers" curl -sf http://127.0.0.1:8080/v1/wallets/100
  systemctl stop wallet@8085; local bad=0; for _ in $(seq 40); do curl -sf -o /dev/null http://127.0.0.1:8080/v1/wallets/100 || bad=$((bad+1)); done; systemctl start wallet@8085; [ $bad = 0 ] && ok "one of two instances stopped: 40 calls, 0 errors" || die "$bad errors"; }

dns() { need dnsmasq udhcpc dnsutils iproute2; printf '[NetDev]\nName=lab0\nKind=bridge\n' > /etc/systemd/network/30-lab0.netdev; printf '[Match]\nName=lab0\n[Network]\nAddress=10.50.0.1/24\nConfigureWithoutCarrier=yes\n[Link]\nRequiredForOnline=no\n' > /etc/systemd/network/30-lab0.network; networkctl reload   # files, so that the network is there after a restart too
  mkdir -p /etc/systemd/system/dnsmasq.service.d; printf '[Unit]\nWants=sys-subsystem-net-devices-lab0.device\nAfter=sys-subsystem-net-devices-lab0.device\n[Service]\nRestart=on-failure\nRestartSec=3\n' > /etc/systemd/system/dnsmasq.service.d/lab.conf; systemctl daemon-reload; for _ in $(seq 20); do ip -4 addr show lab0 2>/dev/null | grep -q 10.50.0.1 && break; sleep 1; done
  printf 'interface=lab0\nbind-interfaces\nexcept-interface=lo\ndomain-needed\nbogus-priv\nno-resolv\nserver=127.0.0.53\ndomain=bank.lab\nlocal=/bank.lab/\nhost-record=db-01.bank.lab,10.50.0.10\ncname=wallet-db.bank.lab,db-01.bank.lab\ndhcp-range=10.50.0.100,10.50.0.150,12h\ndhcp-option=option:router,10.50.0.1\ndhcp-host=52:54:00:aa:bb:01,10.50.0.20,printer-01\n' > /etc/dnsmasq.d/lab.conf
  dnsmasq --test 2>/dev/null; systemctl enable -q dnsmasq; systemctl restart dnsmasq; open 'iifname "lab0" udp dport { 53, 67 }' 'iifname "lab0" tcp dport 53'
  test_that "name to address" grep -qx 10.50.0.10 <(dig +short @10.50.0.1 db-01.bank.lab); test_that "alias" grep -qx 10.50.0.10 <(dig +short @10.50.0.1 wallet-db.bank.lab); test_that "address to name" grep -q db-01 <(dig +short -x 10.50.0.10 @10.50.0.1)
  ip netns del client 2>/dev/null || true; ip netns add client; ip link add vc type veth peer name eth0 netns client; ip link set vc master lab0 up; ip -n client link set eth0 address 52:54:00:aa:bb:01 up
  test_that "a new machine gets its reserved address by DHCP" grep -q 'lease of 10.50.0.20' <(ip netns exec client udhcpc -i eth0 -n -q -s /bin/true 2>&1); ip netns del client; }

monitor() { need prometheus prometheus-node-exporter; cat > /etc/prometheus/prometheus.yml <<'P'
global: { scrape_interval: 5s, evaluation_interval: 5s }
rule_files: [rules.yml]
scrape_configs:
  - { job_name: server, static_configs: [{ targets: ["127.0.0.1:9100"] }] }
  - { job_name: wallet, static_configs: [{ targets: ["127.0.0.1:8085", "127.0.0.1:8086"] }] }
P
  cat > /etc/prometheus/rules.yml <<'P'
groups:
  - name: lab
    rules:
      - { alert: InstanceDown, expr: "up == 0", for: 10s, labels: { severity: page }, annotations: { summary: "{{ $labels.job }} {{ $labels.instance }} does not answer" } }
      - { alert: DiskFull, expr: "node_filesystem_avail_bytes{fstype!~'tmpfs|vfat'} / node_filesystem_size_bytes < 0.15", for: 5m, labels: { severity: ticket } }
P
  promtool check config /etc/prometheus/prometheus.yml >/dev/null; echo 'ARGS="--web.listen-address=127.0.0.1:9090 --storage.tsdb.retention.time=15d"' > /etc/default/prometheus; echo 'ARGS="--web.listen-address=127.0.0.1:9100"' > /etc/default/prometheus-node-exporter; systemctl enable -q prometheus prometheus-node-exporter; systemctl restart prometheus prometheus-node-exporter
  q() { curl -sf --get http://127.0.0.1:9090/api/v1/query --data-urlencode "query=$1" | grep -o '"value":\[[^]]*' | grep -c "\"$2\"\$"; }; three() { [ "$(q up 1)" = 3 ]; }; firing() { curl -sf http://127.0.0.1:9090/api/v1/alerts | grep -q '"state":"firing"'; }
  test_that "three targets are up" three; systemctl stop wallet@8086; sleep 8; test_that "a stopped instance raises the alert" firing; systemctl start wallet@8086; }

logs() { need rsyslog logrotate; mkdir -p /var/log/central /var/spool/rsyslog; chown syslog:adm /var/log/central /var/spool/rsyslog; printf 'module(load="imtcp")\ntemplate(name="PerHost" type="string" string="/var/log/central/%%HOSTNAME%%/%%PROGRAMNAME%%.log")\nruleset(name="in") { action(type="omfile" dynaFile="PerHost" dirCreateMode="0750" fileCreateMode="0640") }\ninput(type="imtcp" port="514" ruleset="in")\n' > /etc/rsyslog.d/10-server.conf
  printf '*.* action(type="omfwd" target="127.0.0.1" port="514" protocol="tcp" template="RSYSLOG_SyslogProtocol23Format" queue.type="LinkedList" queue.filename="fwd" queue.saveOnShutdown="on" queue.maxDiskSpace="200m" action.resumeRetryCount="-1")\n' > /etc/rsyslog.d/90-client.conf
  printf '/var/log/central/*/*.log {\n daily\n rotate 30\n compress\n missingok\n notifempty\n create 0640 syslog adm\n su syslog adm\n postrotate\n  /usr/lib/rsyslog/rsyslog-rotate\n endscript\n}\n' > /etc/logrotate.d/lab-central; rsyslogd -N1 >/dev/null 2>&1; logrotate -d /etc/logrotate.d/lab-central >/dev/null 2>&1; systemctl enable -q rsyslog; systemctl restart rsyslog; open "ip saddr 10.0.0.0/8 tcp dport 514"
  local m; m="ref TX$RANDOM$RANDOM"; logger -t payment "$m FAILED PARTNER_TIMEOUT"; test_that "a message arrives in the file of its host and program" grep -q "$m" "/var/log/central/$(hostname)/payment.log"; }

backup() { need restic; id backup-lab >/dev/null 2>&1 || useradd --system --shell /usr/sbin/nologin backup-lab; mkdir -p /srv/backup; chmod 700 /srv/backup; secret restic >/dev/null
  cat > /usr/local/sbin/lab-backup <<'B'
#!/bin/bash
set -euo pipefail; export RESTIC_REPOSITORY=/srv/backup/repo RESTIC_PASSWORD_FILE=/etc/lab-secrets/restic RESTIC_CACHE_DIR=/var/cache/restic; umask 077
[ -d $RESTIC_REPOSITORY ] || restic init -q; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; cd "$d"
runuser -u postgres -- pg_dump -Fc wallet > wallet.dump; pg_restore --list wallet.dump > /dev/null; tar -cf etc.tar -C / etc/nginx etc/haproxy etc/postgresql 2>/dev/null || true
restic backup -q --host "$(hostname)" --tag daily wallet.dump etc.tar; restic forget -q --keep-daily 7 --keep-weekly 4 --prune; restic check -q; date +%s > /var/lib/lab-backup.last
B
  chmod 750 /usr/local/sbin/lab-backup; printf '[Service]\nType=oneshot\nExecStart=/usr/local/sbin/lab-backup\n' > /etc/systemd/system/lab-backup.service; printf '[Timer]\nOnCalendar=*-*-* 01:30\nRandomizedDelaySec=10m\nPersistent=true\n[Install]\nWantedBy=timers.target\n' > /etc/systemd/system/lab-backup.timer; systemctl daemon-reload; systemctl enable -q --now lab-backup.timer
  systemctl start lab-backup; test_that "backup ran and was checked" test -s /var/lib/lab-backup.last; local d; d=$(mktemp -d); RESTIC_PASSWORD_FILE=/etc/lab-secrets/restic restic -q -r /srv/backup/repo dump latest /wallet.dump > "$d/w.dump"
  sql -d postgres -c 'drop database if exists restore_test' -c 'create database restore_test' 2>/dev/null; runuser -u postgres -- pg_restore --no-owner -d restore_test < "$d/w.dump"; local a b; a=$(sql -d wallet -c 'select count(*),sum(amount) from ledger'); b=$(sql -d restore_test -c 'select count(*),sum(amount) from ledger'); sql -d postgres -c 'drop database restore_test'; rm -rf "$d"; [ "$a" = "$b" ] && ok "restored into another database, ledger is equal ($a)" || die "restore differs: $a / $b"; }

jump() { need openssh-server openssh-client; getent group jump >/dev/null || groupadd jump; id tech >/dev/null 2>&1 || useradd -m -s /bin/bash -G jump tech; id admin2 >/dev/null 2>&1 || useradd -m -s /bin/bash admin2
  printf 'Match Group jump\n  AllowTcpForwarding local\n  PermitOpen 127.0.0.1:22\n  X11Forwarding no\n  AllowAgentForwarding no\n  PermitTTY no\n  ForceCommand /usr/sbin/nologin\n' > /etc/ssh/sshd_config.d/20-jump.conf; grep -q LogLevel /etc/ssh/sshd_config.d/10-lab.conf || echo 'LogLevel VERBOSE' >> /etc/ssh/sshd_config.d/10-lab.conf; sshd -t; systemctl reload ssh; sleep 1
  local d s; d=$(mktemp -d); ssh-keygen -q -t ed25519 -N '' -f "$d/k"; for u in tech admin2; do install -d -m 700 -o $u -g $u /home/$u/.ssh; install -m 600 -o $u -g $u "$d/k.pub" /home/$u/.ssh/authorized_keys; done; printf 'Host *\n IdentityFile %s/k\n StrictHostKeyChecking accept-new\n UserKnownHostsFile %s/h\n LogLevel ERROR\n BatchMode yes\nHost jump\n HostName 127.0.0.1\n User tech\nHost inside\n HostName 127.0.0.1\n User admin2\n ProxyJump jump\nHost database\n HostName 127.0.0.1\n Port 5432\n ProxyJump jump\n' "$d" "$d" > "$d/c"; s="ssh -F $d/c"
  test_that "through the jump server to the inside server" grep -qx admin2 <($s inside id -un); if $s jump id >/dev/null 2>&1; then die "shell on the jump server"; else ok "no shell on the jump server itself"; fi; if $s -o ConnectTimeout=5 -W 127.0.0.1:5432 jump </dev/null 2>/dev/null; then die "database port reachable"; else ok "another destination (5432) is refused"; fi
  test_that "the log shows who came, with the key" grep -q 'Accepted publickey for tech' <(journalctl -u ssh -n 80 --no-pager); rm -f /home/{tech,admin2}/.ssh/authorized_keys; rm -rf "$d"; }

virt() { if grep -qEw 'vmx|svm' /proc/cpuinfo && [ -e /dev/kvm ]; then ok "this machine can host virtual machines (hardware support is on)"; else echo "  INFO  no hardware support for virtual machines here. Physical: switch it on in the firmware. Inside a VM: nested virtualisation. See Document 38"; fi; }

[ "${1:-}" ] || { sed -n 2,4p "$0"; exit 2; }; [ "$1" = all ] && set -- base web db app api proxy dns monitor logs backup jump virt
apt-get update -qq; for r in "$@"; do declare -F "$r" >/dev/null || { echo "unknown role $r"; exit 2; }; T=$SECONDS; echo "== $r"; "$r"; echo "        $((SECONDS - T)) s"; done
