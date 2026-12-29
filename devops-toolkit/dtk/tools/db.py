"""Database tools (12)."""
import csv
import io
import re
import urllib.parse
from datetime import date, datetime

from ..core import ToolError, arg, kv, read_path, read_src, table, tool

DEFAULT_PORTS = {"postgres": 5432, "postgresql": 5432, "mysql": 3306, "mariadb": 3306, "mongodb": 27017,
                 "redis": 6379, "rediss": 6380, "sqlserver": 1433, "mssql": 1433, "oracle": 1521, "clickhouse": 9000}


def parse_db_url(url):
    u = urllib.parse.urlsplit(url.strip())
    if not u.scheme or not u.netloc:
        raise ToolError("a database URL looks like postgres://user:pass@host:5432/dbname")  # secret-scan: ignore (example)
    scheme = u.scheme.split("+")[0]
    try:
        port = u.port or DEFAULT_PORTS.get(scheme)
    except ValueError:
        raise ToolError("the port is not a number")
    return {"scheme": scheme, "user": urllib.parse.unquote(u.username or ""),
            "password": urllib.parse.unquote(u.password or ""), "host": u.hostname or "", "port": port,
            "db": u.path.lstrip("/"), "params": dict(urllib.parse.parse_qsl(u.query)), "srv": "+srv" in u.scheme}


def _mask(p):
    return "*" * min(len(p), 8) if p else "-"


@tool("db-url", "db", "Split a database URL into parts, env vars, JDBC and libpq forms (password hidden)",
      arg("url"), arg("--show-password", action="store_true"),
      example="dtk db-url 'postgres://app:s3cret@db.internal:5432/shop?sslmode=require'")  # secret-scan: ignore (example)
def db_url(a):
    d = parse_db_url(a.url)
    pw = d["password"] if a.show_password else _mask(d["password"])
    rows = [("Engine", d["scheme"]), ("Host", d["host"]), ("Port", d["port"] or "-"), ("User", d["user"] or "-"),
            ("Password", pw), ("Database", d["db"] or "-")]
    rows += [(f"?{k}", v) for k, v in d["params"].items()]
    s = d["scheme"]
    if s in ("postgres", "postgresql"):
        rows += [("env", f"PGHOST={d['host']} PGPORT={d['port']} PGUSER={d['user']} PGDATABASE={d['db']}"),
                 ("JDBC", f"jdbc:postgresql://{d['host']}:{d['port']}/{d['db']}"),
                 ("libpq", f"host={d['host']} port={d['port']} dbname={d['db']} user={d['user']}"
                           + "".join(f" {k}={v}" for k, v in d["params"].items())),
                 ("psql", f"psql -h {d['host']} -p {d['port']} -U {d['user']} {d['db']}")]
    elif s in ("mysql", "mariadb"):
        rows += [("JDBC", f"jdbc:mysql://{d['host']}:{d['port']}/{d['db']}"),
                 ("mysql", f"mysql -h {d['host']} -P {d['port']} -u {d['user']} -p {d['db']}")]
    elif s == "redis" or s == "rediss":
        rows += [("redis-cli", f"redis-cli -h {d['host']} -p {d['port']}" + (" --tls" if s == "rediss" else "")
                  + (f" -n {d['db']}" if d["db"] else ""))]
    elif s == "mongodb":
        rows += [("mongosh", f"mongosh \"{s}{'+srv' if d['srv'] else ''}://{d['host']}{'' if d['srv'] else ':' + str(d['port'])}/{d['db']}\" -u {d['user']}")]
    return kv(rows)


@tool("db-conn-convert", "db", "Convert a libpq 'host=.. dbname=..' string or a JDBC URL into a normal database URL",
      arg("text"), example="dtk db-conn-convert 'host=db port=5432 dbname=shop user=app sslmode=require'")
def db_conn_convert(a):
    t = a.text.strip()
    if t.startswith("jdbc:"):
        u = t[5:]
        if u.startswith("sqlserver://"):
            host, _, rest = u[12:].partition(";")
            params = dict(p.split("=", 1) for p in rest.split(";") if "=" in p)
            db = params.pop("databaseName", params.pop("database", ""))
            return f"sqlserver://{host}/{db}" + ("?" + urllib.parse.urlencode(params) if params else "")
        return u.replace("postgresql://", "postgres://", 1)
    pairs = dict(re.findall(r"(\w+)\s*=\s*('(?:[^'\\]|\\.)*'|\S+)", t))
    if not pairs:
        raise ToolError("expected key=value pairs or a jdbc: URL")
    pairs = {k: v.strip("'") for k, v in pairs.items()}
    user = urllib.parse.quote(pairs.pop("user", ""), safe="")
    pw = urllib.parse.quote(pairs.pop("password", ""), safe="")
    host, port, db = pairs.pop("host", "localhost"), pairs.pop("port", "5432"), pairs.pop("dbname", "")
    auth = f"{user}{':' + pw if pw else ''}@" if user else ""
    return f"postgres://{auth}{host}:{port}/{db}" + ("?" + urllib.parse.urlencode(pairs) if pairs else "")


CLAUSES = ["SELECT", "FROM", "WHERE", "GROUP BY", "ORDER BY", "HAVING", "LIMIT", "OFFSET", "UNION ALL", "UNION",
           "INSERT INTO", "VALUES", "UPDATE", "SET", "DELETE FROM", "RETURNING", "WITH",
           "LEFT OUTER JOIN", "RIGHT OUTER JOIN", "FULL OUTER JOIN", "LEFT JOIN", "RIGHT JOIN", "INNER JOIN",
           "FULL JOIN", "CROSS JOIN", "JOIN", "ON CONFLICT"]
KEYWORDS = set("""select from where and or not in is null as on join left right inner outer full cross group by order
having limit offset union all insert into values update set delete returning with distinct case when then else end
asc desc like ilike between exists count sum avg min max create table index primary key foreign references alter add
drop column default unique conflict do nothing true false interval""".split())


@tool("sql-format", "db", "Make a one-line SQL query readable: keywords in capitals, one clause per line",
      arg("src", nargs="?", help="SQL text, a .sql file, or '-'"),
      example="dtk sql-format \"select id,name from users u left join orders o on o.user_id=u.id where o.total>100 and u.active order by name\"")
def sql_format(a):
    sql = read_src(a.src)
    parts = re.split(r"('(?:[^']|'')*'|\"[^\"]*\"|--[^\n]*|/\*.*?\*/)", sql, flags=re.S)
    out = []
    for i, p in enumerate(parts):
        if i % 2:
            out.append(p)
            continue
        p = re.sub(r"\s+", " ", p)
        p = re.sub(r"\b([A-Za-z_]+)\b", lambda m: m[1].upper() if m[1].lower() in KEYWORDS else m[1], p)
        alt = "|".join(sorted(CLAUSES, key=len, reverse=True))
        p = re.sub(rf"\s*\b({alt})\b\s*", lambda m: f"\n{m[1]} ", p)
        p = re.sub(r"\s*\b(AND|OR)\b\s+", r"\n  \1 ", p)
        p = re.sub(r"\s*,\s*", ", ", p)
        out.append(p)
    text = "".join(out).strip()
    lines = []
    for line in text.split("\n"):
        line = line.rstrip()
        if line.startswith("SELECT ") and line.count(", ") >= 3:
            cols = line[7:].split(", ")
            lines.append("SELECT")
            lines += ["  " + c + ("," if j < len(cols) - 1 else "") for j, c in enumerate(cols)]
        elif line:
            lines.append(line)
    return "\n".join(lines).replace(" ;", ";")


def _mb(x):
    return f"{int(x // 1024)}GB" if x >= 1024 and x % 1024 == 0 else f"{int(x)}MB"


@tool("pg-tune", "db", "Starting values for postgresql.conf from RAM, CPUs, storage and workload",
      arg("--ram", type=float, required=True, help="RAM in GB"), arg("--cpus", type=int, required=True),
      arg("--type", choices=["web", "oltp", "dw", "mixed"], default="web"),
      arg("--storage", choices=["ssd", "hdd"], default="ssd"), arg("--connections", type=int),
      example="dtk pg-tune --ram 16 --cpus 4 --type oltp")
def pg_tune(a):
    ram = a.ram * 1024
    conns = a.connections or {"web": 200, "oltp": 300, "dw": 40, "mixed": 100}[a.type]
    sb = ram / 4
    ecs = ram * 3 / 4
    mwm = min(ram / (8 if a.type == "dw" else 16), 2048)
    wal_buf = min(max(sb * 0.03, 0.0625), 16)
    gather = max(1, min(a.cpus // 2, 4))
    wm = max(4, (ram - sb) / (conns * 3) / gather)
    if a.type == "dw":
        wm /= 2
    minw, maxw = {"web": (1024, 4096), "oltp": (2048, 8192), "dw": (4096, 16384), "mixed": (1024, 4096)}[a.type]
    rows = [("max_connections", conns), ("shared_buffers", _mb(sb)), ("effective_cache_size", _mb(ecs)),
            ("maintenance_work_mem", _mb(mwm)), ("work_mem", f"{int(wm * 1024)}kB"), ("wal_buffers", _mb(wal_buf) if wal_buf >= 1 else "-1"),
            ("min_wal_size", _mb(minw)), ("max_wal_size", _mb(maxw)), ("checkpoint_completion_target", "0.9"),
            ("default_statistics_target", 500 if a.type == "dw" else 100),
            ("random_page_cost", "1.1" if a.storage == "ssd" else "4"),
            ("effective_io_concurrency", 200 if a.storage == "ssd" else 2)]
    if a.cpus >= 4:
        rows += [("max_worker_processes", a.cpus), ("max_parallel_workers_per_gather", gather),
                 ("max_parallel_workers", a.cpus), ("max_parallel_maintenance_workers", gather)]
    return ("# postgresql.conf starting point; measure, then adjust\n"
            + "\n".join(f"{k} = {v}" for k, v in rows)
            + ("\n# more than ~300 connections: put PgBouncer in front" if conns > 300 else ""))


@tool("mysql-tune", "db", "Starting values for my.cnf (InnoDB) from RAM and whether the server is only for MySQL",
      arg("--ram", type=float, required=True, help="RAM in GB"), arg("--shared", action="store_true",
                                                                   help="the server also runs other programs"),
      arg("--connections", type=int, default=200),
      example="dtk mysql-tune --ram 32")
def mysql_tune(a):
    pool = a.ram * (0.5 if a.shared else 0.7)
    pool_gb = max(0.125, round(pool * 8) / 8)
    inst = max(1, min(8, int(pool_gb)))
    redo = min(max(pool_gb / 4, 0.5), 16)
    rows = [("innodb_buffer_pool_size", f"{int(pool_gb * 1024)}M"), ("innodb_buffer_pool_instances", inst),
            ("innodb_redo_log_capacity", f"{int(redo * 1024)}M"), ("innodb_flush_log_at_trx_commit", 1),
            ("innodb_flush_method", "O_DIRECT"), ("innodb_file_per_table", "ON"),
            ("max_connections", a.connections), ("table_open_cache", 4000), ("tmp_table_size", "64M"),
            ("max_heap_table_size", "64M"), ("slow_query_log", "ON"), ("long_query_time", 1),
            ("log_bin", "mysql-bin"), ("binlog_expire_logs_seconds", 604800)]
    return "[mysqld]\n# starting point; check with real load\n" + "\n".join(f"{k} = {v}" for k, v in rows)


@tool("redis-mem", "db", "Rough memory needed for Redis keys, and a maxmemory setting",
      arg("--keys", type=float, required=True), arg("--key-size", type=int, default=30, help="bytes per key name"),
      arg("--value-size", type=int, default=100, help="bytes per value"),
      arg("--ram", type=float, help="server RAM in GB, for maxmemory"),
      example="dtk redis-mem --keys 5e6 --key-size 24 --value-size 200 --ram 8")
def redis_mem(a):
    overhead = 64
    per = a.key_size + a.value_size + overhead
    raw = per * a.keys
    total = raw * 1.25
    rows = [("Per key (approx)", f"{per} bytes"), ("Data", f"{raw / 2**30:.2f} GiB"),
            ("With fragmentation (x1.25)", f"{total / 2**30:.2f} GiB")]
    if a.ram:
        mm = a.ram * 0.75
        rows.append(("maxmemory", f"{mm:.1f}gb  (leave a quarter for the OS, forks and buffers)"))
        rows.append(("Fits?", "yes" if total / 2**30 <= mm else "NO: add RAM, shrink values, or use a cluster"))
    return kv(rows) + "\n\nThis is an estimate; check real use with: redis-cli INFO memory"


DATE_IN_NAME = re.compile(r"(\d{4})-?(\d{2})-?(\d{2})")


@tool("backup-retention", "db", "Decide which dated backups to keep (daily, weekly, monthly, yearly); never deletes",
      arg("file", nargs="?", help="list of backup names with dates, e.g. from ls, or '-'"),
      arg("-d", "--daily", type=int, default=7), arg("-w", "--weekly", type=int, default=4),
      arg("-m", "--monthly", type=int, default=6), arg("-y", "--yearly", type=int, default=1),
      arg("--only-delete", action="store_true", help="print only names to delete (for piping into rm)"),
      example="ls /backups | dtk backup-retention - --only-delete")
def backup_retention(a):
    items = []
    for name in read_path(a.file).split():
        m = DATE_IN_NAME.search(name)
        if m:
            try:
                items.append((date(int(m[1]), int(m[2]), int(m[3])), name))
            except ValueError:
                pass
    if not items:
        raise ToolError("no names with a date like 2026-12-29 or 20261229")
    items.sort(reverse=True)
    keep = {}
    for label, n, key in (("daily", a.daily, lambda d: d), ("weekly", a.weekly, lambda d: d.isocalendar()[:2]),
                          ("monthly", a.monthly, lambda d: (d.year, d.month)), ("yearly", a.yearly, lambda d: d.year)):
        seen = []
        for d, name in items:
            k = key(d)
            if k in seen:
                continue
            if len(seen) >= n:
                break
            seen.append(k)
            keep.setdefault(name, label)
    delete = [n for _, n in items if n not in keep]
    if a.only_delete:
        return "\n".join(delete)
    rows = [(n, f"keep ({keep[n]})" if n in keep else "delete") for _, n in items]
    return table(rows, ["Backup", "Decision"]) + f"\n\nkeep {len(keep)}, delete {len(delete)}"


def _sql_lit(v, numbers, empty_null):
    if v == "" and empty_null:
        return "NULL"
    if numbers and re.fullmatch(r"-?\d+(\.\d+)?", v):
        return v
    return "'" + v.replace("'", "''") + "'"


@tool("csv2sql", "db", "Turn a CSV file into INSERT statements",
      arg("table"), arg("file", nargs="?"), arg("--numbers", action="store_true", help="leave numbers unquoted"),
      arg("--empty-null", action="store_true", help="empty cells become NULL"),
      arg("-b", "--batch", type=int, default=100, help="rows per INSERT"),
      example="dtk csv2sql customers customers.csv --numbers --empty-null > load.sql")
def csv2sql(a):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", a.table):
        raise ToolError("table name has odd characters")
    rows = [r for r in csv.reader(io.StringIO(read_path(a.file))) if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise ToolError("need a header row and at least one data row")
    head = ", ".join('"' + h.strip().replace('"', '""') + '"' for h in rows[0])
    out = []
    data = rows[1:]
    for i in range(0, len(data), max(1, a.batch)):
        chunk = data[i:i + a.batch]
        vals = ",\n  ".join("(" + ", ".join(_sql_lit(c, a.numbers, a.empty_null) for c in r) + ")" for r in chunk)
        out.append(f"INSERT INTO {a.table} ({head}) VALUES\n  {vals};")
    return "\n".join(out)


def _statements(sql):
    sql = re.sub(r"--[^\n]*|/\*.*?\*/", " ", sql, flags=re.S)
    parts, cur, q = [], "", None
    for ch in sql:
        if q:
            cur += ch
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
            cur += ch
        elif ch == ";":
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return [p for p in parts if p]


@tool("sql-safety", "db", "Flag dangerous SQL before you run it: DELETE/UPDATE without WHERE, DROP, TRUNCATE",
      arg("src", nargs="?", help="SQL text, a .sql file, or '-'"),
      example="dtk sql-safety migration.sql && psql -f migration.sql")
def sql_safety(a):
    warn = []
    for n, st in enumerate(_statements(read_src(a.src)), 1):
        s = re.sub(r"'(?:[^']|'')*'", "''", st)
        up = re.sub(r"\s+", " ", s.upper())
        short = re.sub(r"\s+", " ", st)[:70]
        if re.match(r"^(DELETE FROM|UPDATE) ", up) and " WHERE " not in f" {up} ":
            warn.append(f"#{n} changes every row (no WHERE): {short}")
        if re.search(r"WHERE (1 ?= ?1|TRUE)\b", up):
            warn.append(f"#{n} WHERE that is always true: {short}")
        if re.match(r"^DROP (TABLE|DATABASE|SCHEMA|INDEX|VIEW)", up):
            warn.append(f"#{n} drops an object: {short}")
        if re.match(r"^TRUNCATE", up):
            warn.append(f"#{n} empties a table: {short}")
        if re.match(r"^ALTER TABLE .* DROP (COLUMN )?", up):
            warn.append(f"#{n} drops a column: {short}")
        if re.match(r"^GRANT ALL", up):
            warn.append(f"#{n} grants all privileges: {short}")
        if re.match(r"^ALTER TABLE .* (ADD COLUMN .* NOT NULL)(?!.* DEFAULT)", up):
            warn.append(f"#{n} adds a NOT NULL column without DEFAULT (fails on full tables): {short}")
        if re.match(r"^CREATE (UNIQUE )?INDEX (?!CONCURRENTLY)", up):
            warn.append(f"#{n} CREATE INDEX locks writes on PostgreSQL; consider CONCURRENTLY: {short}")
    if not warn:
        return "No dangerous statements found."
    return ("\n".join(warn) + "\n\nTake a backup and run it in a transaction first.", 1)


DB_CHEATS = [
    ("psql -h HOST -U USER -d DB", "connect to PostgreSQL"), ("\\l  \\dt  \\d TABLE  \\du  \\x", "psql: databases, tables, describe, roles, expanded view"),
    ("SELECT pid, now()-query_start AS age, state, query FROM pg_stat_activity WHERE state <> 'idle' ORDER BY age DESC;", "PostgreSQL: running queries"),
    ("SELECT pg_cancel_backend(PID);  -- or pg_terminate_backend", "PostgreSQL: stop a query"),
    ("SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) FROM pg_statio_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 10;", "PostgreSQL: biggest tables"),
    ("SELECT * FROM pg_locks l JOIN pg_stat_activity a USING (pid) WHERE NOT granted;", "PostgreSQL: waiting locks"),
    ("SELECT client_addr, state, replay_lag FROM pg_stat_replication;", "PostgreSQL: replication lag"),
    ("EXPLAIN (ANALYZE, BUFFERS) SELECT ...;", "PostgreSQL: real query plan"),
    ("pg_dump -Fc -d DB -f db.dump && pg_restore -d NEWDB db.dump", "PostgreSQL: backup and restore"),
    ("mysql -h HOST -u USER -p DB", "connect to MySQL"), ("SHOW FULL PROCESSLIST;", "MySQL: running queries"),
    ("KILL QUERY ID;", "MySQL: stop a query"), ("SHOW ENGINE INNODB STATUS\\G", "MySQL: locks and deadlocks"),
    ("SHOW REPLICA STATUS\\G", "MySQL: replication state (SHOW SLAVE STATUS on old versions)"),
    ("SELECT table_name, ROUND((data_length+index_length)/1024/1024) AS mb FROM information_schema.tables ORDER BY mb DESC LIMIT 10;", "MySQL: biggest tables"),
    ("mysqldump --single-transaction --routines DB | gzip > db.sql.gz", "MySQL: consistent backup"),
    ("redis-cli -h HOST INFO memory", "Redis: memory use"), ("redis-cli --bigkeys", "Redis: largest keys"),
    ("redis-cli --latency", "Redis: latency"), ("redis-cli SLOWLOG GET 10", "Redis: slow commands"),
    ("redis-cli --scan --pattern 'session:*' | head", "Redis: find keys safely (never KEYS * in production)"),
    ("mongosh --eval 'db.currentOp({active:true})'", "MongoDB: running operations"),
    ("mongodump --uri URI --gzip --archive=db.gz", "MongoDB: backup"),
]


@tool("db-cheats", "db", "Searchable PostgreSQL, MySQL, Redis and MongoDB commands for daily checks",
      arg("query", nargs="*"), example="dtk db-cheats locks")
def db_cheats(a):
    q = " ".join(a.query).lower()
    hits = [r for r in DB_CHEATS if not q or q in r[0].lower() or q in r[1].lower()]
    if not hits:
        return ("Nothing matches.", 1)
    return "\n\n".join(f"{d}\n  {c}" for c, d in hits)


@tool("pool-size", "db", "Size database connection pools so all app instances fit under max_connections",
      arg("--cores", type=int, required=True, help="CPU cores of the database server"),
      arg("--spindles", type=int, default=1, help="disks (1 for SSD)"),
      arg("--instances", type=int, default=1, help="app instances or pods"),
      arg("--max-connections", type=int, default=100, help="the database's max_connections"),
      arg("--reserve", type=int, default=10, help="connections kept for admins and jobs"),
      example="dtk pool-size --cores 8 --instances 12 --max-connections 300")
def pool_size(a):
    ideal = a.cores * 2 + a.spindles
    budget = max(a.max_connections - a.reserve, 1)
    per = max(1, min(ideal, budget // max(a.instances, 1)))
    used = per * a.instances
    rows = [("Ideal busy connections on the DB", ideal), ("Pool size per instance", per),
            ("Total at full use", f"{used} of {a.max_connections}")]
    if a.instances * 2 > budget:
        rows.append(("Note", "too many instances for direct connections: put PgBouncer or ProxySQL in front"))
    return kv(rows)


@tool("dump-cmd", "db", "Write backup and restore commands (with date stamp, compression, clean-up) for a database",
      arg("engine", choices=["postgres", "mysql", "mongo", "redis"]), arg("db", nargs="?", default="app"),
      arg("--host", default="localhost"), arg("--user", default="backup"), arg("--dir", default="/var/backups/db"),
      arg("--keep-days", type=int, default=14),
      example="dtk dump-cmd postgres shop --host db.internal --dir /backups")
def dump_cmd(a):
    stamp = "$(date +%F_%H%M)"
    f = f"{a.dir}/{a.db}_{stamp}"
    if a.engine == "postgres":
        b = f"pg_dump -h {a.host} -U {a.user} -Fc -Z 6 -d {a.db} -f {f}.dump"
        r = f"pg_restore -h {a.host} -U {a.user} -d {a.db}_restore --no-owner {a.dir}/{a.db}_DATE.dump"
        ext = "dump"
        tip = "password: use ~/.pgpass (chmod 600), not the command line"
    elif a.engine == "mysql":
        b = f"mysqldump -h {a.host} -u {a.user} --single-transaction --routines --triggers {a.db} | gzip > {f}.sql.gz"
        r = f"gunzip < {a.dir}/{a.db}_DATE.sql.gz | mysql -h {a.host} -u {a.user} -p {a.db}_restore"
        ext = "sql.gz"
        tip = "password: use ~/.my.cnf [client] (chmod 600), not the command line"
    elif a.engine == "mongo":
        b = f"mongodump --host {a.host} --username {a.user} --db {a.db} --gzip --archive={f}.archive.gz"
        r = f"mongorestore --host {a.host} --username {a.user} --gzip --archive={a.dir}/{a.db}_DATE.archive.gz --nsFrom='{a.db}.*' --nsTo='{a.db}_restore.*'"
        ext = "archive.gz"
        tip = "password: use --config with a file, or a URI from a secret store"
    else:
        b = f"redis-cli -h {a.host} --rdb {f}.rdb && gzip {f}.rdb"
        r = "stop redis, copy the file to its 'dir' as dump.rdb (see CONFIG GET dir), start redis"
        ext = "rdb.gz"
        tip = "redis needs AUTH: set REDISCLI_AUTH in the environment"
    return "\n".join([
        "#!/usr/bin/env bash", "set -euo pipefail", f"mkdir -p {a.dir}", "", "# backup", b, "",
        f"# keep {a.keep_days} days", f"find {a.dir} -name '{a.db}_*.{ext}' -mtime +{a.keep_days} -delete", "",
        "# restore (test this every month)", f"# {r}", "", f"# {tip}"])
