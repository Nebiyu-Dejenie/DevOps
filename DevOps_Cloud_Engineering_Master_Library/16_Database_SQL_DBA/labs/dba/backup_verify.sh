#!/usr/bin/env bash
# Logical backup + proof that it restores. "A backup you never restored is a hope."
# Usage: backup_verify.sh DBNAME BACKUP_DIR
# It restores into a temporary database named DBNAME_verify_<pid>, compares row counts, then drops it.
set -euo pipefail
DB=${1:?database name}; DIR=${2:?backup directory}
umask 077; mkdir -p "$DIR"
F="$DIR/${DB}_$(date +%Y%m%d_%H%M%S).dump"; V="${DB}_verify_$$"
trap 'dropdb --if-exists "$V" >/dev/null 2>&1 || true' EXIT

pg_dump -Fc -d "$DB" -f "$F.part"          # -Fc = compressed custom format
mv "$F.part" "$F"                          # a complete file never has the .part ending
( cd "$DIR" && sha256sum "$(basename "$F")" > "$(basename "$F").sha256" )
createdb "$V"
pg_restore --exit-on-error --no-owner -d "$V" "$F"

counts() {
  psql -X -qAt -d "$1" -c "SELECT format('SELECT %L, count(*) FROM %I.%I', schemaname||'.'||tablename, schemaname, tablename)
    FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema') ORDER BY 1" |
  while read -r q; do psql -X -qAt -d "$1" -c "$q" </dev/null; done
}
# On a busy live database the counts can differ, because rows arrive after the dump starts.
if diff <(counts "$DB") <(counts "$V") >/dev/null; then
  echo "OK backup=$F size=$(du -h "$F" | cut -f1) tables=$(counts "$V" | wc -l) restore=verified"
else
  echo "MISMATCH between $DB and its restored copy" >&2; exit 2
fi
