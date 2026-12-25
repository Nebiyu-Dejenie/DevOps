# Shell kit: faster and safer work in Bash. Use it with:  echo 'source /PATH/shell_kit.sh' >> ~/.bashrc
# It changes only your own shell. On a company server ask first, or use it only on your administration computer.
case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac

# 1. Production is red. Lab is green. Everything unknown is yellow. Adapt the two patterns to your real host names.
: "${OPS_PROD:=(^|-)(prod|prd|p[0-9])(-|$)}" "${OPS_LAB:=(^|-)(lab|dev|test|srv)(-|$)|localhost}"
_ops_color() { local h=${HOSTNAME%%.*}; if [[ $h =~ $OPS_PROD ]]; then echo '41;97'; elif [[ $h =~ $OPS_LAB ]]; then echo '42;30'; else echo '43;30'; fi; }
_ops_prompt() { local e=$?; PS1="\[\e[$(_ops_color)m\] \u@\h \[\e[0m\] \t \w$( ((e)) && printf ' \[\e[31m\][exit %s]\[\e[0m\]' $e)\n\\$ "; }
PROMPT_COMMAND="_ops_prompt${PROMPT_COMMAND:+;$PROMPT_COMMAND}"

# 2. History with time, long, and shared by all windows. A command that begins with a space is not stored.
HISTTIMEFORMAT='%F %T  '; HISTSIZE=20000; HISTFILESIZE=50000; HISTCONTROL=ignoreboth; shopt -s histappend cmdhist checkwinsize; PROMPT_COMMAND="$PROMPT_COMMAND;history -a"

# 3. Questions before overwriting. For scripts use the full command, not these names.
alias rm='rm -I --one-file-system' cp='cp -i' mv='mv -i' ll='ls -lah --time-style=long-iso' ports='ss -tlnp' failed='systemctl --failed --no-pager' k=kubectl

# 4. Small helpers, all read-only
logs()  { journalctl -u "$1" -n "${2:-50}" --no-pager; }                                   # logs nginx 100
big()   { du -xhd1 "${1:-.}" 2>/dev/null | sort -h | tail -15; }                           # big /var
topmem() { ps -eo pid,user,rss,etime,args --sort=-rss | awk 'NR==1 || NR<=11{$3=(NR==1?"MB":int($3/1024)); print}' | cut -c1-140; }
cert()  { local h=${1%%:*} p=${1##*:}; [[ $1 == *:* ]] || p=443; openssl s_client -connect "$h:$p" -servername "$h" </dev/null 2>/dev/null | openssl x509 -noout -subject -enddate -ext subjectAltName; }   # cert api.example.com:443
times() { curl -sS -o /dev/null -w 'name %{time_namelookup}  connect %{time_connect}  tls %{time_appconnect}  first byte %{time_starttransfer}  all %{time_total}  HTTP %{http_code}\n' "$@"; }                 # times https://...
bak()   { cp -a -- "$1" "$1.$(date +%Y%m%d-%H%M%S).bak" && ls -l -- "$1".*.bak | tail -1; }  # a copy before each change
utc()   { date -u '+%F %T UTC'; }
psqlro() { PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=30s' psql -X --set=PROMPT1='READ-ONLY %/%R%# ' "$@"; }   # database without the danger of a change

# 5. One terminal per ticket, with a record of all output:  record INC-5512    (end: exit). Never type a password into it.
record() { mkdir -p ~/ops-records && script -qa -c "bash -i" ~/ops-records/"$(date +%Y%m%d)-${1:?ticket number}.log"; }
