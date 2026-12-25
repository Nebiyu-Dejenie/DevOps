#!/usr/bin/env bash
# Document 43: DNS (BIND), DHCP (Kea), time (chrony) and LDAP (OpenLDAP) in private network namespaces.
# Needs root and: bind9 bind9-utils kea-dhcp4-server udhcpc chrony slapd ldap-utils dnsutils. The host's own network and services are not changed.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "root needed"; exit 1; }
W=$(mktemp -d /tmp/svc.XXXX); chmod 755 "$W"; S=svc-srv; C=svc-cli; SRV="ip netns exec $S"; CLI="ip netns exec $C"
stop() { kill $(jobs -p) 2>/dev/null || true; [ -f "$W/ldap/pid" ] && kill "$(cat "$W/ldap/pid")" 2>/dev/null || true; ip netns del $S 2>/dev/null || true; ip netns del $C 2>/dev/null || true; rm -rf "$W"; }
trap stop EXIT
ip netns add $S; ip netns add $C; ip link add eth0 netns $S type veth peer name eth0 netns $C
$SRV ip addr add 10.20.0.2/24 dev eth0; $SRV ip link set eth0 up; $SRV ip link set lo up; $CLI ip link set eth0 up; $CLI ip link set lo up

echo "=== DNS"; mkdir "$W/dns"; cat > "$W/dns/named.conf" <<X
options { directory "$W/dns"; listen-on { 10.20.0.2; }; listen-on-v6 { none; }; pid-file "$W/dns/pid"; session-keyfile "$W/dns/key"; recursion no; allow-transfer { none; }; dnssec-validation no; };
zone "bank.lab" { type primary; file "bank.lab.zone"; };
zone "0.20.10.in-addr.arpa" { type primary; file "reverse.zone"; };
controls { };
X
cat > "$W/dns/bank.lab.zone" <<'X'
$TTL 300
@     IN SOA ns1.bank.lab. admin.bank.lab. ( 2026122501 3600 900 604800 60 )  ; serial refresh retry expire negative-ttl
      IN NS  ns1
      IN MX  10 mail
ns1   IN A   10.20.0.2
mail  IN A   10.20.0.25
app1  IN A   10.20.0.11
app1  IN AAAA 2001:db8:20::11
api   IN CNAME app1
_ldap._tcp IN SRV 0 100 389 ns1
X
cat > "$W/dns/reverse.zone" <<'X'
$TTL 300
@  IN SOA ns1.bank.lab. admin.bank.lab. ( 2026122501 3600 900 604800 60 )
   IN NS ns1.bank.lab.
2  IN PTR ns1.bank.lab.
11 IN PTR app1.bank.lab.
X
chown -R bind "$W/dns"; named-checkconf "$W/dns/named.conf" && named-checkzone bank.lab "$W/dns/bank.lab.zone"
$SRV named -u bind -c "$W/dns/named.conf" -f 2>/dev/null & sleep 1

echo "=== DHCP"; mkdir -p /run/kea "$W/dhcp"; cat > "$W/dhcp/kea.json" <<X
{"Dhcp4":{"interfaces-config":{"interfaces":["eth0"]},"lease-database":{"type":"memfile","persist":false},"valid-lifetime":600,
"subnet4":[{"id":1,"subnet":"10.20.0.0/24","pools":[{"pool":"10.20.0.100 - 10.20.0.150"}],
"option-data":[{"name":"routers","data":"10.20.0.1"},{"name":"domain-name-servers","data":"10.20.0.2"},{"name":"domain-name","data":"bank.lab"}],
"reservations":[{"hw-address":"02:00:00:00:00:11","ip-address":"10.20.0.11","hostname":"app1"}]}],
"loggers":[{"name":"kea-dhcp4","output_options":[{"output":"stdout"}],"severity":"INFO"}]}}
X
$SRV kea-dhcp4 -t "$W/dhcp/kea.json" >/dev/null 2>&1 && echo "configuration is valid"
$SRV kea-dhcp4 -c "$W/dhcp/kea.json" > "$W/dhcp/log" 2>&1 & sleep 1.5
cat > "$W/dhcp/script" <<'X'
#!/bin/sh
[ "$1" = bound ] && { ip addr flush dev "$interface"; ip addr add "$ip/$mask" dev "$interface"; echo "got $ip/$mask router $router dns $dns domain $domain lease ${lease}s"; }; exit 0
X
chmod +x "$W/dhcp/script"
echo "any client:      $($CLI busybox udhcpc -i eth0 -n -q -s "$W/dhcp/script" 2>/dev/null)"
$CLI ip link set eth0 address 02:00:00:00:00:11; $CLI ip link set eth0 up
echo "reserved client: $($CLI busybox udhcpc -i eth0 -n -q -s "$W/dhcp/script" 2>/dev/null)"
echo "server log:"; grep -oE 'DHCP4_LEASE_(OFFER|ALLOC).*' "$W/dhcp/log" | cut -c1-110 | tail -2

echo "=== DNS from the client"
for q in "app1.bank.lab A" "app1.bank.lab AAAA" "api.bank.lab A" "_ldap._tcp.bank.lab SRV"; do printf '%-26s %s\n' "$q" "$($CLI dig @10.20.0.2 +short +time=1 $q | tr '\n' ' ')"; done
printf '%-26s %s\n' "reverse 10.20.0.11" "$($CLI dig @10.20.0.2 +short -x 10.20.0.11)"
$CLI dig @10.20.0.2 nothere.bank.lab | grep -oE 'status: [A-Z]+' ; $CLI dig @10.20.0.2 example.com | grep -oE 'status: [A-Z]+' | sed 's/$/   (not our zone, recursion is off)/'
sed -i 's/2026122501/2026122502/; $a new1 IN A 10.20.0.' "$W/dns/bank.lab.zone"; echo "a typing mistake in the zone:"; named-checkzone bank.lab "$W/dns/bank.lab.zone" 2>&1 | head -2 || true

echo "=== Time"; mkdir "$W/ntp"; printf 'local stratum 8\nallow 10.20.0.0/24\npidfile %s/s.pid\nbindcmdaddress %s/s.sock\ncmdport 0\n' "$W/ntp" "$W/ntp" > "$W/ntp/s.conf"
$SRV chronyd -x -d -f "$W/ntp/s.conf" >/dev/null 2>&1 & sleep 1
$CLI timeout 15 chronyd -Q -t 10 "server 10.20.0.2 iburst" "pidfile $W/ntp/c.pid" 2>&1 | grep -oE 'System clock wrong.*|No suitable.*' || true

echo "=== LDAP"; mkdir -p "$W/ldap/db"; PW=$(openssl rand -hex 12); cat > "$W/ldap/slapd.conf" <<X
include /etc/ldap/schema/core.schema
include /etc/ldap/schema/cosine.schema
include /etc/ldap/schema/inetorgperson.schema
include /etc/ldap/schema/nis.schema
pidfile $W/ldap/pid
modulepath /usr/lib/ldap
moduleload back_mdb
database mdb
suffix "dc=bank,dc=lab"
rootdn "cn=admin,dc=bank,dc=lab"
rootpw $(slappasswd -s "$PW")
directory $W/ldap/db
index uid eq
access to attrs=userPassword by self write by anonymous auth by * none
access to * by users read by * none
X
cat > "$W/ldap/data.ldif" <<X
dn: dc=bank,dc=lab
objectClass: dcObject
objectClass: organization
o: Lab Bank
dc: bank

dn: ou=people,dc=bank,dc=lab
objectClass: organizationalUnit
ou: people

dn: ou=groups,dc=bank,dc=lab
objectClass: organizationalUnit
ou: groups

dn: uid=almaz,ou=people,dc=bank,dc=lab
objectClass: inetOrgPerson
objectClass: posixAccount
cn: Almaz Training
sn: Training
uid: almaz
uidNumber: 5001
gidNumber: 5000
homeDirectory: /home/almaz
loginShell: /bin/bash
userPassword: $(slappasswd -s "user-$PW")

dn: cn=dba,ou=groups,dc=bank,dc=lab
objectClass: posixGroup
cn: dba
gidNumber: 5000
memberUid: almaz
X
slapadd -q -f "$W/ldap/slapd.conf" -l "$W/ldap/data.ldif"; $SRV slapd -h ldap://10.20.0.2 -f "$W/ldap/slapd.conf"; sleep 1
U="uid=almaz,ou=people,dc=bank,dc=lab"; L="$CLI ldapsearch -x -LLL -H ldap://10.20.0.2 -b dc=bank,dc=lab"
echo "without login:"; $L '(uid=almaz)' cn 2>&1 | head -2 || true; echo "wrong password:"; $L -D "$U" -w wrong '(uid=almaz)' cn 2>&1 | head -1 || true
echo "correct login:"; $L -D "$U" -w "user-$PW" '(|(uid=almaz)(memberUid=almaz))' uidNumber memberUid | grep .
echo "=== done, everything is removed"
