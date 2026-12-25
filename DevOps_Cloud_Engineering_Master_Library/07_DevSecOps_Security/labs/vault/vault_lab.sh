#!/usr/bin/env bash
# HashiCorp Vault: unseal, policies, dynamic database passwords, encryption as a service, audit log. Needs vault, psql, a local PostgreSQL where you may create roles. About 20 seconds.
#   ADMIN_URL=postgresql://admin:password@127.0.0.1/training  bash vault_lab.sh       LAB ONLY: one key, no TLS, everything in a temporary directory
set -euo pipefail
: "${ADMIN_URL:?}"; D=$(mktemp -d); export VAULT_ADDR=http://127.0.0.1:18200 HOME=$D no_proxy='*' NO_PROXY='*'; trap 'kill "${P:-0}" 2>/dev/null || true; rm -rf "$D"' EXIT; umask 077
DBU=${ADMIN_URL#*//}; DBP=${DBU#*:}; DBP=${DBP%%@*}; DBU=${DBU%%:*}
step() { printf '\n=== %s\n' "$*"; }; f() { python3 -c "import json,sys; d=json.load(sys.stdin); print(eval('d'+sys.argv[1]))" "$1"; }
printf 'storage "file" { path = "%s/data" }\nlistener "tcp" { address = "127.0.0.1:18200", tls_disable = true }\ndisable_mlock = true\n' "$D" > "$D/v.hcl"; vault server -config="$D/v.hcl" > "$D/log" 2>&1 & P=$!; sleep 2
step "1. start: Vault is sealed. Its own data is encrypted, and it does not have the key"; vault status 2>/dev/null | grep -E '^(Initialized|Sealed)' || true
vault operator init -key-shares=5 -key-threshold=3 -format=json > "$D/init.json"; for i in 0 1 2; do vault operator unseal "$(f "['unseal_keys_b64'][$i]" < "$D/init.json")" | grep -E '^(Sealed|Unseal Progress)'; done; VAULT_TOKEN=$(f "['root_token']" < "$D/init.json"); export VAULT_TOKEN
vault audit enable file file_path="$D/audit.log" >/dev/null; vault secrets enable -path=kv kv-v2 >/dev/null; vault secrets enable database >/dev/null; vault secrets enable transit >/dev/null; vault auth enable approle >/dev/null
step "2. least privilege: the wallet may read only its own secrets"; vault kv put kv/wallet callback_secret="$(openssl rand -hex 8)" >/dev/null; vault kv put kv/payroll x=1 >/dev/null
vault policy write wallet - >/dev/null <<'H'
path "kv/data/wallet"          { capabilities = ["read"] }
path "database/creds/wallet"   { capabilities = ["read"] }
path "transit/encrypt/phone"   { capabilities = ["update"] }
H
vault write auth/approle/role/wallet token_policies=wallet token_ttl=10m >/dev/null; R=$(vault read -field=role_id auth/approle/role/wallet/role-id); S=$(vault write -f -field=secret_id auth/approle/role/wallet/secret-id)
APP=$(vault write -field=token auth/approle/login role_id="$R" secret_id="$S"); as_app() { VAULT_TOKEN=$APP "$@"; }
echo "own secret: $(as_app vault kv get -field=callback_secret kv/wallet >/dev/null && echo readable)"; echo "payroll:    $(as_app vault kv get kv/payroll 2>&1 | grep -o 'permission denied')"
step "3. dynamic password: created on request, dies by itself"
vault write database/config/pg plugin_name=postgresql-database-plugin allowed_roles=wallet username="$DBU" password="$DBP" connection_url="postgresql://{{username}}:{{password}}@${ADMIN_URL#*@}" >/dev/null
vault write database/roles/wallet db_name=pg default_ttl=5s max_ttl=1m creation_statements="CREATE ROLE \"{{name}}\" LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}' IN ROLE pg_read_all_data" >/dev/null
as_app vault read -format=json database/creds/wallet > "$D/c.json"; U=$(f "['data']['username']" < "$D/c.json"); export PGPASSWORD; PGPASSWORD=$(f "['data']['password']" < "$D/c.json"); HOSTDB=${ADMIN_URL#*@}
try() { psql "postgresql://$U@$HOSTDB" -XAtc "select 'login works'" 2>/dev/null || echo "login refused"; }; echo "user $U"; echo "now:           $(try)"; sleep 8; echo "after 8 s:     $(try)"; psql "$ADMIN_URL" -XAtc "select 'user still exists: ' || count(*) from pg_roles where rolname='$U'"
step "4. encryption as a service: the application never sees the key"; vault write -f transit/keys/phone >/dev/null; C=$(as_app vault write -field=ciphertext transit/encrypt/phone plaintext="$(printf '+251900000001' | base64)"); echo "stored in the database: ${C:0:40}..."
echo "wallet decrypts: $(as_app vault write transit/decrypt/phone ciphertext="$C" 2>&1 | grep -o 'permission denied')"; echo "admin decrypts:  $(vault write -field=plaintext transit/decrypt/phone ciphertext="$C" | base64 -d)"
step "5. audit log: who, what, when. Secrets are only stored as hash"; python3 - "$D/audit.log" <<'PY'
import json, sys
for l in open(sys.argv[1]):
    e = json.loads(l)
    if e["type"] == "response" and "wallet" in e["auth"].get("policies", []): print("  ", e["time"][11:19], e["request"]["operation"], e["request"]["path"], "DENIED" if e.get("error") else "ok")
PY
step "6. emergency: seal"; vault operator seal >/dev/null; as_app vault kv get kv/wallet 2>&1 | grep -oi 'vault is sealed' || true
