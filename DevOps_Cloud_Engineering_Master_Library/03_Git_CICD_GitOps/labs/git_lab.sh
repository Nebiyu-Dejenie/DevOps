#!/usr/bin/env bash
# Git laboratory: team work, conflict, rebase, finding a bad commit, undo, rescue, protection against secrets.
# Works only in a new temporary directory. Usage: bash git_lab.sh
set -euo pipefail
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; cd "$D"
export GIT_CONFIG_GLOBAL=$D/gitconfig GIT_CONFIG_NOSYSTEM=1 GIT_EDITOR=true GIT_PAGER=cat
git config --global user.name "Lab User"; git config --global user.email lab@bank.lab; git config --global init.defaultBranch main; git config --global advice.detachedHead false; git config --global commit.gpgsign false
step() { printf '\n=== %s\n' "$*"; }
git init -q --bare server.git

step "1. First commit, push"
git clone -q server.git almaz 2>/dev/null; cd almaz
printf 'fee = 10\nlimit = 5000\n' > config.txt; git add config.txt; git commit -qm "Add configuration"; git push -q origin main; git log --oneline | sed 's/^[0-9a-f]* //'

step "2. Two people change the same line: conflict"
git clone -q ../server.git ../bekele
git switch -qc feature/fee; sed -i 's/fee = 10/fee = 12/' config.txt; git commit -qam "Raise fee to 12"
(cd ../bekele; sed -i 's/fee = 10/fee = 15/' config.txt; git commit -qam "Raise fee to 15"; git push -q origin main)
git fetch -q; git merge origin/main 2>&1 | tail -2 || true
cat config.txt
printf 'fee = 15\nlimit = 5000\n' > config.txt; git add config.txt; git commit -qm "Merge main, business owner decided: fee 15"; git status -sb | head -1

step "3. Rebase: the same work as a straight line"
git switch -q main; git pull -q; git switch -qc feature/limit; sed -i 's/5000/8000/' config.txt; git commit -qam "Raise limit"
(cd ../bekele; echo 'currency = ETB' >> config.txt; git commit -qam "Add currency"; git push -q origin main)
git fetch -q; git rebase -q origin/main 2>&1 | tail -1 || true
if [ -d .git/rebase-merge ]; then printf 'fee = 15\nlimit = 8000\ncurrency = ETB\n' > config.txt; git add config.txt; git rebase --continue >/dev/null; fi
git log --oneline --graph | sed 's/[0-9a-f]\{7\} //'

step "4. Find the commit that broke it, automatically: bisect"
git switch -q main; git merge -q feature/limit
for i in $(seq 1 12); do if [ "$i" = 8 ]; then sed -i 's/fee = 15/fee = -15/' config.txt; else echo "# note $i" >> config.txt; fi; git commit -qam "Change $i"; done
printf '#!/bin/sh\nf=$(sed -n "s/^fee = //p" config.txt); [ "$f" -ge 0 ]\n' > ../test.sh; chmod +x ../test.sh
git bisect start HEAD HEAD~12 >/dev/null; git bisect run ../test.sh > ../bisect.log 2>&1; echo "found: $(git log -1 --format=%s refs/bisect/bad), after $(grep -c "running" ../bisect.log) tests for 12 commits"; BAD=$(git rev-parse refs/bisect/bad); git bisect reset >/dev/null 2>&1

step "5. Undo in public history: revert, not reset"
git revert --no-edit "$BAD" >/dev/null; git log -1 --format=%s; ../test.sh && echo "test passes again"; git push -q origin main

step "6. Rescue a deleted branch with the reflog"
git switch -qc feature/lost; echo important > work.txt; git add work.txt; git commit -qm "Important work"; git switch -q main; git branch -qD feature/lost
SHA=$(git reflog --format='%h %gs' | awk '/Important work/{print $1; exit}'); git branch rescued "$SHA"; git show rescued:work.txt

step "7. A hook stops a secret before the commit"
cat > .git/hooks/pre-commit <<'H'
#!/bin/sh
if git diff --cached -U0 | grep -qE '^\+.*(password|secret|token)[[:space:]]*=[[:space:]]*[^$[:space:]]{8,}'; then echo "STOP: this looks like a secret"; exit 1; fi
H
chmod +x .git/hooks/pre-commit; echo 'password = NotRealButLong1' > app.ini; git add app.ini; git commit -m "Add settings" || echo "commit refused"
