#!/usr/bin/env bash
# Document 45: read-only hardening audit for Linux. Changes nothing. Run with sudo to see everything.
# Exit code: number of FAIL lines (0 = clean). Compare with your company's baseline: this is a starting point, not a certification.
set -uo pipefail; F=0; W=0
ok() { printf 'PASS  %s\n' "$1"; }; bad() { printf 'FAIL  %s\n' "$1"; F=$((F+1)); }; warn() { printf 'WARN  %s\n' "$1"; W=$((W+1)); }
check() { if eval "$2" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi; }
have() { command -v "$1" >/dev/null 2>&1; }
. /etc/os-release; echo "$(hostname) | $PRETTY_NAME | $(uname -m) | $(date -Is)"
echo "-- accounts"
n=$(awk -F: '$3==0 && $1!="root"{print $1}' /etc/passwd | paste -sd,); [ -z "$n" ] && ok "only root has UID 0" || bad "more accounts with UID 0: $n"
if [ -r /etc/shadow ]; then n=$(awk -F: '$2==""{print $1}' /etc/shadow | paste -sd,); [ -z "$n" ] && ok "no account without a password field" || bad "empty password: $n"; else warn "cannot read /etc/shadow, run with sudo"; fi
n=$(grep -rhsE '^[^#]*NOPASSWD' /etc/sudoers /etc/sudoers.d 2>/dev/null | wc -l); [ "$n" = 0 ] && ok "no sudo rule without password" || warn "$n sudo rule(s) with NOPASSWD: justified?"
echo "-- SSH"
if have sshd && c=$(sshd -T 2>/dev/null); then
  for want in "permitrootlogin no" "passwordauthentication no" "permitemptypasswords no" "x11forwarding no"; do echo "$c" | grep -qx "$want" && ok "sshd: $want" || bad "sshd should have: $want (now: $(echo "$c" | grep "^${want% *} "))"; done
else warn "sshd configuration not readable or sshd not installed"; fi
echo "-- network"
rules=$(nft list ruleset 2>/dev/null)          # first into a variable: 'nft | grep -q' with pipefail gives a false alarm
if grep -q 'hook input' <<<"$rules"; then ok "a firewall with an input chain is loaded"; elif have firewall-cmd && firewall-cmd --state >/dev/null 2>&1; then ok "firewalld is running"; else bad "no active host firewall found"; fi
echo "      listening on all addresses: $(ss -Hltnu 2>/dev/null | awk '$5 ~ /^(0\.0\.0\.0|\[::\]|\*):/{sub(/.*:/,"",$5); print $1"/"$5}' | sort -u | paste -sd' ')"
for k in net.ipv4.conf.all.accept_redirects=0 net.ipv4.conf.all.send_redirects=0 net.ipv4.conf.all.accept_source_route=0 net.ipv4.tcp_syncookies=1 kernel.randomize_va_space=2 fs.protected_hardlinks=1; do v=$(sysctl -n "${k%=*}" 2>/dev/null); [ "$v" = "${k#*=}" ] && ok "$k" || bad "$k (now: ${v:-unknown})"; done
echo "-- files"
check "/etc/shadow is not readable for others" '[ "$(( 8#$(stat -Lc %a /etc/shadow) & 7 ))" = 0 ]'
n=$(find / -xdev -type f -perm -0002 -not -path '/proc/*' 2>/dev/null | head -20 | wc -l); [ "$n" = 0 ] && ok "no world-writable files on /" || bad "$n or more world-writable files: find / -xdev -type f -perm -0002"
echo "      programs with SUID: $(find / -xdev -type f -perm -4000 2>/dev/null | wc -l) (compare with yesterday's list)"
echo "-- protection and evidence"
if have aa-status && aa-status --enabled 2>/dev/null; then ok "AppArmor is enabled"; elif have getenforce && [ "$(getenforce)" = Enforcing ]; then ok "SELinux is enforcing"; else bad "no mandatory access control (SELinux or AppArmor)"; fi
check "audit daemon is running" 'pgrep -x auditd'
check "journal is kept after a reboot" '[ -d /var/log/journal ]'
check "time is synchronised" 'timedatectl show -p NTPSynchronized --value | grep -qx yes'
echo "-- updates"
if have apt-get; then n=$(apt-get -s upgrade 2>/dev/null | grep -c '^Inst.*-security'); elif have dnf; then n=$(dnf -q updateinfo list --security 2>/dev/null | wc -l); elif have zypper; then n=$(zypper -q lp -g security 2>/dev/null | grep -c security); else n='?'; fi
[ "$n" = 0 ] && ok "no known open security updates (package list may be old)" || bad "$n open security updates"
[ -f /var/run/reboot-required ] && warn "a restart is waiting"
echo "== $F fail, $W warn"; exit "$F"
