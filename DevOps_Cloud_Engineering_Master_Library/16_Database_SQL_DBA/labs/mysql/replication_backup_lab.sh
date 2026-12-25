#!/usr/bin/env bash
# MySQL 8.4 with Docker: replication with GTID, backup, restore to the second before a mistake. Creates and removes only the containers mylab-a, mylab-b, mylab-r and the network mylab.
set -euo pipefail
D=$(mktemp -d); umask 077; PW=$(openssl rand -hex 12); printf '[client]\nuser=root\npassword=%s\n' "$PW" > "$D/my.cnf"; chmod 644 "$D/my.cnf"; chmod 755 "$D"
clean() { docker rm -fv mylab-a mylab-b mylab-r >/dev/null 2>&1; docker network rm mylab >/dev/null 2>&1; rm -rf "$D"; }; trap clean EXIT
docker ps -a --format '{{.Names}}' | grep -q '^mylab-' && { echo "containers mylab-* exist already"; trap - EXIT; exit 2; }
docker network create mylab >/dev/null
start() { docker run -d --name "mylab-$1" --network mylab -v "$D/my.cnf:/lab.cnf:ro" -e MYSQL_ROOT_PASSWORD="$PW" mysql:8.4 --server-id="$2" --gtid-mode=ON --enforce-gtid-consistency=ON --innodb-buffer-pool-size=64M "${@:3}" >/dev/null; }
m() { local c=$1; shift; docker exec -i "mylab-$c" mysql --defaults-extra-file=/lab.cnf -N "$@"; }
up() { for _ in $(seq 90); do docker exec "mylab-$1" mysql --defaults-extra-file=/lab.cnf -h 127.0.0.1 -e 'select 1' >/dev/null 2>&1 && return; sleep 1; done; docker logs "mylab-$1" | tail -5; exit 1; }
start a 1; start b 2 --read-only=ON --super-read-only=OFF; start r 3; up a; up b; up r
echo "=== 1. replication from a to b"; m a -e "CREATE USER repl@'%' IDENTIFIED BY '$PW' REQUIRE SSL; GRANT REPLICATION SLAVE ON *.* TO repl@'%'; CREATE DATABASE pay; CREATE TABLE pay.t (id BIGINT AUTO_INCREMENT PRIMARY KEY, ref VARCHAR(20) UNIQUE, amount DECIMAL(18,2) NOT NULL, at DATETIME(6) DEFAULT NOW(6));"
m b -e "RESET BINARY LOGS AND GTIDS; CHANGE REPLICATION SOURCE TO SOURCE_HOST='mylab-a', SOURCE_USER='repl', SOURCE_PASSWORD='$PW', SOURCE_AUTO_POSITION=1, SOURCE_SSL=1; START REPLICA;" 2>/dev/null
ins() { for i in $(seq "$1" "$2"); do echo "INSERT INTO pay.t (ref, amount) VALUES ('P$i', $i);"; done | m a; }
state() { docker exec mylab-b mysql --defaults-extra-file=/lab.cnf -e 'SHOW REPLICA STATUS\G' | grep -E ' (Replica_IO_Running|Replica_SQL_Running|Seconds_Behind_Source|Last_SQL_Error):' | sed 's/^ */   /'; }
same() { for _ in $(seq 20); do [ "$(m a -e 'select @@gtid_executed')" = "$(m b -e 'select @@gtid_executed')" ] && return; sleep .5; done; return 1; }
ins 1 200; same; echo "   rows on a and b: $(m a -e 'select count(*) from pay.t') $(m b -e 'select count(*) from pay.t')"; state
echo "=== 2. not even the administrator can write on the replica"; m b -e "SET GLOBAL super_read_only=ON"; m b -e "INSERT INTO pay.t (ref, amount) VALUES ('X', 1)" 2>&1 | cut -c1-110 | sed 's/^/   /' || true
echo "=== 3. backup from the replica, without locking the source"; docker exec mylab-b mysqldump --defaults-extra-file=/lab.cnf --single-transaction --set-gtid-purged=ON --source-data=2 --databases pay 2>/dev/null > "$D/full.sql"; echo "   $(wc -c < "$D/full.sql") bytes, last line: $(tail -1 "$D/full.sql")"
ins 201 230; echo "=== 4. the mistake: DELETE without WHERE"; sleep 1; m a -e "DELETE FROM pay.t"; ins 231 235; same; echo "   rows on a and b: $(m a -e 'select count(*) from pay.t') $(m b -e 'select count(*) from pay.t')   <- the replica copied the mistake"
echo "=== 5. find the mistake in the binary log"; F=$(m a -e 'SHOW BINARY LOG STATUS' | cut -f1)
G=$(m a -e "SHOW BINLOG EVENTS IN '$F' LIMIT 100000" | awk -F'\t' '$3=="Gtid"{g=$6} $3=="Delete_rows"{print g; exit}' | grep -oE "[0-9a-f-]{36}:[0-9]+")
echo "   transaction number of the DELETE: ...${G##*:}"
echo "=== 6. restore into a THIRD server: backup, then the log without this one transaction"; m r -e "RESET BINARY LOGS AND GTIDS"; docker exec -i mylab-r mysql --defaults-extra-file=/lab.cnf < "$D/full.sql"; echo "   after the backup: $(m r -e 'select count(*) from pay.t') rows"
# The image has no mysqlbinlog, so the server reads the log as a replica that already "knows" the bad transaction
m r -e "SET GLOBAL gtid_purged='+$G'; CHANGE REPLICATION SOURCE TO SOURCE_HOST='mylab-a', SOURCE_USER='repl', SOURCE_PASSWORD='$PW', SOURCE_AUTO_POSITION=1, SOURCE_SSL=1; START REPLICA" 2>/dev/null; sleep 4; m r -e "STOP REPLICA"
echo "   after the log:    $(m r -e 'select count(*), sum(amount) from pay.t') (rows, sum). Expected 235 and $((235*236/2)).00"
