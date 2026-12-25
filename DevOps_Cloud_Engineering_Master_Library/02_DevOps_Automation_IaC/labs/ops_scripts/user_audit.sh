#!/usr/bin/env bash
# Accounts, rights and keys for the monthly review. Read-only. Run with sudo for complete results. Exit: number of points to explain
set -uo pipefail
N=0; ask() { echo "CHECK  $*"; N=$((N + 1)); }; [ "$(id -u)" = 0 ] || echo "note: without root, password and sudo data are incomplete"
echo "== $(hostname), $(date +%F)"; awk -F: '$3==0 && $1!="root"{print $1}' /etc/passwd | while read -r u; do echo "CHECK  $u has UID 0"; done; N=$((N + $(awk -F: '$3==0 && $1!="root"' /etc/passwd | wc -l)))
echo "people with a login shell:"; while IFS=: read -r u _ id _ _ home shell; do
  case $shell in */nologin|*/false|*/sync|*/shutdown|*/halt|'') continue;; esac; [ "$id" -ge 1000 ] || [ "$id" = 0 ] || { ask "system account $u can log in ($shell)"; continue; }
  L=$(last -n 1 "$u" 2>/dev/null | awk 'NR==1 && NF{print $4,$5,$6}'); K=0; [ -r "$home/.ssh/authorized_keys" ] && K=$(grep -cE '^(ssh-|ecdsa|sk-)' "$home/.ssh/authorized_keys")
  P=$(getent shadow "$u" 2>/dev/null | cut -d: -f2); case $P in '') p='unknown or EMPTY';; '!'*|'*') p=locked;; *) p='set';; esac
  printf '  %-16s uid %-6s password %-9s keys %-3s last login %s\n' "$u" "$id" "$p" "$K" "${L:-never seen}"
  [ "$(id -u)" = 0 ] && [ -z "$P" ] && ask "$u has an empty password"
done < /etc/passwd
for g in sudo wheel admin docker; do M=$(getent group "$g" | cut -d: -f4); [ -n "$M" ] && echo "group $g: $M" && [ "$g" = docker ] && ask "members of docker are practically root: $M"; done
R=$(grep -rhsE 'NOPASSWD' /etc/sudoers /etc/sudoers.d | grep -v '^#'); [ -n "$R" ] && ask "sudo without password: $(tr '\n' ';' <<<"$R")"
echo "== $N points need an explanation"; exit "$N"
