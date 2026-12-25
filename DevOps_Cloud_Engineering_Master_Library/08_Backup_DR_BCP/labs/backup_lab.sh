#!/usr/bin/env bash
# File backup with restic: encryption, deduplication, retention, integrity check, restore test, simulated ransomware. About 20 seconds, temporary directory only.
set -euo pipefail
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; export RESTIC_REPOSITORY=$D/repo RESTIC_CACHE_DIR=$D/cache; umask 077
openssl rand -hex 24 > "$D/key"; export RESTIC_PASSWORD_FILE=$D/key          # production: secret store AND a sealed copy at another place. Without the key the backup is worthless
step() { printf '\n=== %s\n' "$*"; }; mkdir "$D/data"; for i in $(seq 40); do head -c 500000 /dev/urandom > "$D/data/doc$i.pdf"; done; echo "fee=12" > "$D/data/app.conf"
step "1. first backup"; restic init -q; restic backup -q --tag daily "$D/data"; du -sh "$D/data" "$D/repo" | awk '{print $1}' | paste -sd' ' | sed 's/ / of data -> /; s/$/ in the backup/'
step "2. one small change: only the difference is stored"; echo "fee=15" > "$D/data/app.conf"; restic backup --tag daily "$D/data" | grep -E "^(Files|Added)"
step "3. is the text readable for the storage provider?"; grep -rqa "fee=15" "$D/repo" && echo "YES, bad" || echo "no, the repository is encrypted"
step "4. ransomware at 02:00: files destroyed, and the nightly backup runs afterwards"; for f in "$D"/data/*.pdf; do openssl rand 500000 > "$f"; done; echo "pay us" > "$D/data/README_NOW.txt"; restic backup --tag daily "$D/data" | grep -E "^(Files|Added)"; echo "-> 40 changed files in one night is itself an alarm"
step "5. choose the last good backup and restore to ANOTHER directory"; ID=$(restic snapshots --json | python3 -c "import json,sys; print(json.load(sys.stdin)[1]['short_id'])"); T=$(date +%s%3N); restic restore -q "$ID" --target "$D/restore"; echo "restored in $(( $(date +%s%3N) - T )) ms: $(find "$D/restore" -name '*.pdf' | wc -l) documents, $(cat "$D/restore$D/data/app.conf"), README_NOW: $(find "$D/restore" -name 'README*' | wc -l)"
step "6. check the repository, reading all data"; restic check -q --read-data && echo "no errors"
step "7. a damaged storage is discovered"; f=$(find "$D/repo/data" -type f -size +100k | head -1); chmod u+w "$f"; printf 'XXXX' | dd of="$f" bs=1 seek=2000 conv=notrunc status=none; restic check --read-data 2>&1 | grep -iE "does not match|error|hash" | cut -c1-90 | sed -n 1,2p || true
step "8. retention: show only (dry run)"; restic forget --dry-run --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --no-lock 2>&1 | grep -E "keep [0-9]+ snap|remove [0-9]+ snap"
