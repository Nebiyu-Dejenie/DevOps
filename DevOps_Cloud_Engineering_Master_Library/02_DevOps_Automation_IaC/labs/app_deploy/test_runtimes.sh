#!/usr/bin/env bash
# Builds and starts the same small service in Java, Node.js, Python and .NET, then measures start time, memory and a clean stop.
# Needs java 21 (javac), node, python3. For .NET: docker with mcr.microsoft.com/dotnet/sdk:8.0 (skipped if missing). Ports 9201-9204 on 127.0.0.1.
set -uo pipefail
S=$(cd "$(dirname "$0")" && pwd); D=$(mktemp -d); P=(); trap 'kill "${P[@]}" 2>/dev/null; rm -rf "$D"' EXIT; FAIL=0
printf '%-8s %10s %10s %22s %s\n' runtime "ready ms" "memory MB" "open request at stop" "stop"
measure() { # name port command...
  local name=$1 port=$2; shift 2; local t0 ms pid rss code slow; t0=$(date +%s%N); "$@" > "$D/$name.log" 2>&1 & pid=$!; P+=("$pid")
  for _ in $(seq 100); do curl -sf --noproxy '*' -o /dev/null "http://127.0.0.1:$port/health" && break; sleep 0.05; done; ms=$((($(date +%s%N) - t0) / 1000000))
  for _ in $(seq 50); do curl -s --noproxy '*' -o /dev/null "http://127.0.0.1:$port/"; done; rss=$(($(awk '/VmRSS/{print $2}' "/proc/$pid/status") / 1024))
  curl -s --noproxy '*' -m 5 "http://127.0.0.1:$port/slow" > "$D/slow" & slow=$!; sleep 0.4; kill -TERM "$pid"; wait "$slow"; wait "$pid"; code=$?
  if grep -q ok "$D/slow"; then r=answered; else r="LOST"; FAIL=1; fi; printf '%-8s %10s %10s %22s %s\n' "$name" "$ms" "$rss" "$r" "exit $code"
}
unset JAVA_TOOL_OPTIONS
(cd "$D" && cp "$S/java/App.java" . && javac App.java && jar cfe app.jar App App*.class) && PORT=9201 measure java 9201 java -Xmx128m -jar "$D/app.jar"
PORT=9202 measure node 9202 node "$S/node/app.js"
PORT=9203 measure python 9203 python3 "$S/python/app.py"
if docker image inspect mcr.microsoft.com/dotnet/sdk:8.0 >/dev/null 2>&1; then
  cp -r "$S/dotnet" "$D/src"; docker run --rm --network none -v "$D:/w" -w /w/src -e DOTNET_CLI_TELEMETRY_OPTOUT=1 mcr.microsoft.com/dotnet/sdk:8.0 dotnet publish -c Release -r linux-x64 --self-contained false -p:PublishSingleFile=false -o /w/out > "$D/build.log" 2>&1 || { tail -5 "$D/build.log"; exit 1; }
  C=$(docker run -d --network host -v "$D/out:/app:ro" -e ASPNETCORE_URLS=http://127.0.0.1:9204 mcr.microsoft.com/dotnet/sdk:8.0 dotnet /app/app.dll); t0=$(date +%s%N)
  for _ in $(seq 100); do curl -sf --noproxy '*' -o /dev/null http://127.0.0.1:9204/health && break; sleep 0.05; done; ms=$((($(date +%s%N) - t0) / 1000000)); pid=$(docker inspect -f '{{.State.Pid}}' "$C"); rss=$(($(awk '/VmRSS/{print $2}' "/proc/$pid/status") / 1024))
  curl -s --noproxy '*' -m 5 http://127.0.0.1:9204/slow > "$D/slow" & slow=$!; sleep 0.4; docker stop -t 20 "$C" >/dev/null; wait $slow; code=$(docker inspect -f '{{.State.ExitCode}}' "$C"); docker rm "$C" >/dev/null; if grep -q ok "$D/slow"; then r=answered; else r=LOST; FAIL=1; fi
  printf '%-8s %10s %10s %22s %s\n' dotnet "$ms" "$rss" "$r" "exit $code"; docker run --rm -v "$D:/w" mcr.microsoft.com/dotnet/sdk:8.0 rm -rf /w/out /w/src
else echo "dotnet   SKIP: image is missing"; fi; exit $FAIL
