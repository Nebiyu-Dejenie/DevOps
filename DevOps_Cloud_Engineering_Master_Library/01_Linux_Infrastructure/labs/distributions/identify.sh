#!/bin/sh
# Document 34: identify any Linux system with read-only commands. Works on a server, a VM and in a container.
. /etc/os-release
printf 'name        : %s\nid / family : %s / %s\narchitecture: %s\nkernel      : %s\n' "$PRETTY_NAME" "$ID" "${ID_LIKE:-$ID}" "$(uname -m)" "$(uname -r)"
printf 'libc        : %s\n' "$(ldd --version 2>&1 | head -1)"
for t in apt dnf yum zypper; do command -v $t >/dev/null 2>&1 && printf 'package tool: %s\n' "$t"; done
if command -v rpm >/dev/null 2>&1 && rpm -q bash >/dev/null 2>&1; then printf 'packages    : %s, for example %s\nwho owns ls : %s\n' "$(rpm -qa | wc -l)" "$(rpm -q bash)" "$(rpm -qf "$(command -v ls)")"
else printf 'packages    : %s, for example %s\nwho owns ls : %s\n' "$(dpkg -l | grep -c '^ii')" "$(dpkg-query -W -f='${Package}-${Version}' bash)" "$(dpkg -S /bin/ls 2>/dev/null || dpkg -S /usr/bin/ls)"; fi
printf 'crypto rule : %s\n' "$(grep -v '^#' /etc/crypto-policies/config 2>/dev/null || echo 'no system-wide crypto policy')"
printf 'admin group : %s\n' "$(getent group wheel sudo | cut -d: -f1 | tr '\n' ' ')"
printf 'first login : '; grep -hE '^(UID_MIN|PASS_MAX_DAYS|UMASK)' /etc/login.defs /usr/etc/login.defs 2>/dev/null | tr -s '\t ' ' ' | tr '\n' ' '; echo
[ -d /sys/fs/selinux ] && command -v getenforce >/dev/null 2>&1 && printf 'SELinux     : %s\n' "$(getenforce)"; :
