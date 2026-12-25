#!/usr/bin/env bash
# A backup counts only after a successful restore. Checks the newest dump, then restores it into a NEW temporary database and removes that database.
# Usage: bash backup_verify.sh DIRECTORY 'PATTERN' MAX_AGE_HOURS [CHECK_SQL]      e.g. bash backup_verify.sh /backup 'mm_*.dump' 26 'select count(*) from mm.transactions'
# Run it on a TEST server. Needs the right to create databases. Exit: 0 = restored, 2 = not usable
set -euo pipefail
DIR=${1:?directory}; PAT=${2:?pattern}; AGE=${3:?hours}; SQL=${4:-select count(*) from pg_class}; bad() { echo "CRITICAL $*"; exit 2; }
F=$(find "$DIR" -maxdepth 1 -name "$PAT" -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-); [ -n "$F" ] || bad "no file $PAT in $DIR"
H=$((($(date +%s) - $(stat -c %Y "$F")) / 3600)); [ "$H" -le "$AGE" ] || bad "newest backup is $H hours old: $F"; echo "OK  $F, $H h old, $(du -h "$F" | cut -f1)"
P=$(find "$DIR" -maxdepth 1 -name "$PAT" -printf '%T@ %s\n' | sort -n | tail -2 | head -1 | cut -d' ' -f2); S=$(stat -c %s "$F"); [ $((S * 2)) -ge "$P" ] || bad "size fell from $P to $S bytes"
[ -f "$F.sha256" ] && { (cd "$DIR" && sha256sum -c --quiet "$(basename "$F").sha256") || bad "checksum is wrong"; echo "OK  checksum"; }
N=$(pg_restore --list "$F" | grep -c 'TABLE DATA') || bad "archive is not readable"; echo "OK  archive lists $N tables with data"
DB=verify_$(date +%s)_$$; createdb "$DB"; trap 'dropdb --if-exists "$DB"' EXIT; T0=$(date +%s)
pg_restore --exit-on-error --no-owner --no-privileges -j 2 -d "$DB" "$F" || bad "restore failed"; echo "OK  restored in $(($(date +%s) - T0)) s, check query returns $(psql -XAt -d "$DB" -c "$SQL")"
