#!/usr/bin/env bash
# Document 45: basic hardening for a LAB server (Ubuntu/Debian/RHEL family). Run: sudo bash harden_linux.sh apply | undo
# It changes sshd, sysctl and the firewall. On a real server: change approval, a second open SSH session and console access first.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "root needed"; exit 1; }
SSHF=/etc/ssh/sshd_config.d/00-lab-hardening.conf; SYSF=/etc/sysctl.d/90-lab-hardening.conf; NFTF=/etc/nftables.d/lab-hardening.nft; UNIT=$(systemctl list-unit-files ssh.service --no-legend | grep -q . && echo ssh || echo sshd)
case "${1:-}" in
apply)
  # Never lock yourself out: password login is switched off only if the calling user has a key
  U=${SUDO_USER:-root}; K=$(getent passwd "$U" | cut -d: -f6)/.ssh/authorized_keys
  [ -s "$K" ] || { echo "STOP: $U has no SSH key in $K. Without it you would lose access."; exit 1; }
  cat > "$SSHF" <<X
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
X11Forwarding no
MaxAuthTries 4
LoginGraceTime 30
ClientAliveInterval 300
ClientAliveCountMax 2
X
  sshd -t || { rm -f "$SSHF"; echo "STOP: sshd configuration is not valid, nothing changed"; exit 1; }
  cat > "$SYSF" <<X
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0
net.ipv4.conf.all.accept_source_route = 0
net.ipv4.conf.all.log_martians = 1
kernel.kptr_restrict = 2
kernel.dmesg_restrict = 1
fs.suid_dumpable = 0
X
  sysctl -q --load "$SYSF"; mkdir -p "${NFTF%/*}"
  cat > "$NFTF" <<X
table inet lab_hardening
delete table inet lab_hardening
table inet lab_hardening {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif "lo" accept
    meta l4proto { icmp, ipv6-icmp } accept
    tcp dport 22 ct state new limit rate 30/minute accept
    limit rate 5/minute log prefix "lab-drop: "
  }
}
X
  nft -c -f "$NFTF"; nft -f "$NFTF"; systemctl reload "$UNIT"
  echo "applied. TEST NOW in a second session, before you close this one. The firewall rule is not loaded at the next boot until you include $NFTF in /etc/nftables.conf";;
undo) rm -f "$SSHF" "$SYSF" "$NFTF"; nft delete table inet lab_hardening 2>/dev/null || true; systemctl reload "$UNIT"; sysctl -q --system; echo "undone (kernel values that no other file sets return at the next boot)";;
*) echo "usage: $0 apply|undo"; exit 1;;
esac
