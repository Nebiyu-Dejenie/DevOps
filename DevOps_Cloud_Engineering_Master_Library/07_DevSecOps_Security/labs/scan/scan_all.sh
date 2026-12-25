#!/usr/bin/env bash
# Four security checks that belong into every pipeline. Needs gitleaks, pip-audit, checkov.  bash scan_all.sh
# Uses an invented bad project in a temporary directory. The key inside is not real.
set -uo pipefail
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; cd "$D"; fail=0; git init -q .; result() { if [ "$1" = 0 ]; then echo "  -> PASS"; else echo "  -> STOP THE PIPELINE"; fail=1; fi; }
printf 'requests==2.19.1\njinja2==2.10\n' > requirements.txt
printf 'FROM python:latest\nADD . /app\nCMD python app.py\n' > Dockerfile
printf 'resource "aws_security_group" "db" {\n  name = "db"\n  ingress {\n    from_port   = 5432\n    to_port     = 5432\n    protocol    = "tcp"\n    cidr_blocks = ["0.0.0.0/0"]\n  }\n}\n' > main.tf
printf 'api_key = "%s_%s"\n' ghp "$(openssl rand -hex 18)" > settings.ini; git add .; git -c user.name=Lab -c user.email=lab@bank.lab commit -qm "first version"
git rm -q settings.ini; git -c user.name=Lab -c user.email=lab@bank.lab commit -qm "remove the key"
echo "1. secrets in the whole history (gitleaks). The key was deleted in the last commit"; gitleaks git --no-banner --redact -v . 2>/dev/null | sed "s,\x1b\[[0-9;]*m,,g" | grep -E "^(RuleID|File|Commit)" | sed 's/^/  /'; result "${PIPESTATUS[0]}"
echo "2. known vulnerabilities in packages (pip-audit)"; pip-audit -r requirements.txt --no-deps --disable-pip -f json 2>/dev/null | python3 -c "
import json, sys; n = 0
for d in json.load(sys.stdin)['dependencies']:
    v = d['vulns']; n += len(v); print(f\"  {d['name']} {d['version']}: {len(v)} findings, for example {v[0]['id'] if v else '-'}, repaired in {v[0]['fix_versions'][:1] if v else '-'}\")
sys.exit(n > 0)"; result $?
echo "3. infrastructure code and Dockerfile (checkov)"; checkov -d . --framework terraform dockerfile --compact --quiet 2>/dev/null | grep '^Check:' | sort -u | sed 's/^/  /' | head -8; result "${PIPESTATUS[0]}"
echo; exit $fail
