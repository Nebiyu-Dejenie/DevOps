#!/usr/bin/env bash
# SSH lab: two private sshd servers on 127.0.0.1 with their own keys and config.
# It does not read or change /etc/ssh, ~/.ssh or any running SSH service.
# Needs openssh-server installed. Run as root in a lab VM or container.
# shellcheck disable=SC2016  # $SSH_CONNECTION must expand on the server, not here
set -euo pipefail
SSHD=$(command -v sshd || echo /usr/sbin/sshd)
[[ $EUID -eq 0 ]] || { echo "Run as root in a lab VM (sshd needs it to switch users)." >&2; exit 1; }
D=$(mktemp -d /root/sshlab.XXXXXX); ME=$(id -un); WEB=""
cleanup() { for f in "$D"/*.pid; do [[ -f $f ]] && kill "$(cat "$f")" 2>/dev/null; done; [[ -n $WEB ]] && kill "$WEB" 2>/dev/null; rm -rf "$D"; }
trap cleanup EXIT
step() { echo; echo "### $*"; }
try()  { "$@" 2>&1 | tail -2 || true; }
mkdir -p /run/sshd

step "1. Create key pairs (a real key should have a passphrase: leave out -N '')"
ssh-keygen -q -t ed25519 -N '' -C "lab-admin" -f "$D/admin"
ssh-keygen -q -t ed25519 -N '' -C "lab-other" -f "$D/other"
ssh-keygen -lf "$D/admin.pub"
cp "$D/admin.pub" "$D/authorized_keys"; chmod 600 "$D/authorized_keys"

start_server() { # name port
  ssh-keygen -q -t ed25519 -N '' -C "host-$1" -f "$D/$1.host"
  cat > "$D/$1.conf" <<C
Port $2
ListenAddress 127.0.0.1
HostKey $D/$1.host
PidFile $D/$1.pid
AuthorizedKeysFile $D/authorized_keys
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
MaxAuthTries 3
LogLevel VERBOSE
Subsystem sftp internal-sftp
C
  "$SSHD" -t -f "$D/$1.conf"                     # ALWAYS test the configuration first
  "$SSHD" -f "$D/$1.conf" -E "$D/$1.log"
}
step "2. Start two servers: bastion (port 2201) and app (port 2202)"
start_server bastion 2201; start_server app 2202; sleep 0.5
# Collect host keys. In real life compare the fingerprint over a trusted path (for example the iBMC console).
ssh-keyscan -p 2201 127.0.0.1 >  "$D/known_hosts" 2>/dev/null
ssh-keyscan -p 2202 127.0.0.1 >> "$D/known_hosts" 2>/dev/null
cat > "$D/config" <<C
Host *
  User $ME
  IdentityFile $D/admin
  IdentitiesOnly yes
  UserKnownHostsFile $D/known_hosts
  StrictHostKeyChecking yes
  BatchMode yes
  ConnectTimeout 3
  LogLevel ERROR
Host bastion
  HostName 127.0.0.1
  Port 2201
Host app
  HostName 127.0.0.1
  Port 2202
  ProxyJump bastion
C
S=(ssh -F "$D/config")

step "3. Key login works"
"${S[@]}" bastion 'echo "logged in, server side port: ${SSH_CONNECTION##* }"'
step "4. Jump through the bastion to app (ProxyJump)"
"${S[@]}" app 'echo "reached app, server side port: ${SSH_CONNECTION##* }"'
step "5. Copy a file with scp and check it"
echo "report $(date +%F)" > "$D/report.txt"; scp -q -F "$D/config" "$D/report.txt" "app:$D/copied.txt"; cmp "$D/report.txt" "$D/copied.txt" && echo "copy is identical"
step "6. Local port forwarding: local 8081 -> through bastion -> 127.0.0.1:8080"
mkdir "$D/www"; echo "hello from the hidden web service" > "$D/www/index.html"
python3 -m http.server 8080 --bind 127.0.0.1 --directory "$D/www" >/dev/null 2>&1 & WEB=$!
"${S[@]}" -N -L 8081:127.0.0.1:8080 bastion & T=$!; sleep 1; curl -s --noproxy '*' http://127.0.0.1:8081/; kill $T

step "7. FAILURE: wrong key -> Permission denied"
try "${S[@]}" -i "$D/other" -o IdentitiesOnly=yes -o "IdentityFile=$D/other" -F /dev/null -p 2201 -o "UserKnownHostsFile=$D/known_hosts" -o BatchMode=yes "$ME@127.0.0.1" true
echo "server log:"; grep -E 'Failed publickey|Connection closed by authenticating' "$D/bastion.log" | tail -1
step "8. FAILURE: nothing listens on the port -> Connection refused"
try ssh -F /dev/null -p 2299 -o BatchMode=yes "$ME@127.0.0.1" true
step "9. FAILURE: bad permissions on authorized_keys (StrictModes)"
chmod 666 "$D/authorized_keys"; try "${S[@]}" bastion true; grep 'bad ownership or modes' "$D/bastion.log" | tail -1; chmod 600 "$D/authorized_keys"
step "10. FAILURE: server host key changed"
kill "$(cat "$D/app.pid")"; sleep 0.3; rm "$D"/app.host*; start_server app 2202; sleep 0.5
{ "${S[@]}" app true 2>&1 || true; } | grep -E 'IDENTIFICATION HAS CHANGED|verification failed'
echo "Fix, ONLY after confirming the change is legitimate:"
ssh-keygen -R '[127.0.0.1]:2202' -f "$D/known_hosts" 2>&1 | head -1; ssh-keyscan -p 2202 127.0.0.1 >> "$D/known_hosts" 2>/dev/null
"${S[@]}" app 'echo "works again"'
step "11. FAILURE: broken configuration is caught by sshd -t before a restart"
{ cat "$D/app.conf"; echo "PermitRootLogon no"; } > "$D/broken.conf"; "$SSHD" -t -f "$D/broken.conf" 2>&1 | head -1 || true
echo; echo "PASS: lab complete (cleanup runs automatically)"
