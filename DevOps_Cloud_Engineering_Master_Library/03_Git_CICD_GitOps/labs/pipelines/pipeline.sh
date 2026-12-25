#!/usr/bin/env bash
# A complete pipeline without a CI server: the same stages that GitHub Actions, GitLab or Jenkins would start.
# Usage: bash pipeline.sh VERSION [TARGET_DIRECTORY]      Every stage stops the pipeline when it fails.
set -euo pipefail
VERSION=${1:?version, for example 1.4.0}; TARGET=${2:-/tmp/pipeline-lab}; SRC=$(cd "$(dirname "$0")/demo" && pwd); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
stage() { printf '\n[%s] %s\n' "$(date +%T)" "$*"; }
[[ $VERSION =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "version must look like 1.4.0"; exit 2; }
stage "1 lint";        python3 -m py_compile "$SRC"/*.py; rm -rf "$SRC/__pycache__"; echo ok
stage "2 unit tests";  (cd "$SRC" && env -u FEE_RATE python3 -B -m unittest -q test_fees.py) 2>&1 | grep -vE '^-*$'
stage "3 security";    if command -v gitleaks >/dev/null; then gitleaks dir "$SRC" --no-banner --redact 2>&1 | tail -1; else echo "SKIP gitleaks is not installed"; fi
stage "4 build once";  tar --sort=name --mtime='2026-01-01' --owner=0 --group=0 --exclude='test_*' -C "$SRC" -cf - . | gzip -n > "$W/fees-$VERSION.tar.gz"; (cd "$W" && sha256sum "fees-$VERSION.tar.gz" | tee "fees-$VERSION.sha256")
stage "5 deploy";      R=$TARGET/releases/$VERSION; mkdir -p "$TARGET/releases"
[ -e "$R" ] && { echo "STOP: $VERSION exists already. A version never changes, use a new number."; exit 3; }
(cd "$W" && sha256sum -c --quiet "fees-$VERSION.sha256"); mkdir "$R"; tar -xzf "$W/fees-$VERSION.tar.gz" -C "$R"; echo "$VERSION" > "$R/VERSION"
OLD=$(readlink "$TARGET/current" || true); ln -sfn "releases/$VERSION" "$TARGET/current.new"; mv -T "$TARGET/current.new" "$TARGET/current"; echo "current -> $(readlink "$TARGET/current")"
stage "6 smoke test on the target"
if [ "$(python3 -B "$TARGET/current/fees.py" 1000)" = "10.00" ]; then echo "ok, version $(cat "$TARGET/current/VERSION") is live"
else echo "smoke test failed"; if [ -n "$OLD" ]; then ln -sfn "$OLD" "$TARGET/current.new"; mv -T "$TARGET/current.new" "$TARGET/current"; echo "rolled back: current -> $OLD"; fi; exit 4; fi
