#!/usr/bin/env python3
"""Loads the invented logs into OpenSearch and answers five questions of an investigation. Standard library only.
  docker run -d --name lab-search -p 127.0.0.1:9201:9200 -e discovery.type=single-node -e DISABLE_SECURITY_PLUGIN=true -e OPENSEARCH_JAVA_OPTS='-Xms512m -Xmx512m' opensearchproject/opensearch:2.18.0
  python3 make_logs.py > logs.ndjson && python3 opensearch_lab.py logs.ndjson
DISABLE_SECURITY_PLUGIN is only acceptable in this local lab."""
import json, os, sys, time, urllib.error, urllib.request
URL = os.getenv("OPENSEARCH_URL", "http://127.0.0.1:9201"); op = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
def call(method, path, body=None, kind="application/json"):
    raw = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else None
    with op(urllib.request.Request(URL + path, raw, {"Content-Type": kind}, method=method), timeout=60) as r: return json.load(r)
for _ in range(60):
    try: call("GET", "/_cluster/health?wait_for_status=yellow&timeout=5s"); break
    except (OSError, urllib.error.URLError): time.sleep(1)
kw = {"type": "keyword"}
call("PUT", "/_index_template/logs", {"index_patterns": ["logs-*"], "template": {"settings": {"number_of_shards": 1, "number_of_replicas": 0}, "mappings": {"dynamic": False, "properties": {
    "@timestamp": {"type": "date"}, **{k: kw for k in ("service", "host", "trace_id", "ref", "kind", "status", "level", "user")}, "source_ip": {"type": "ip"}, "duration_ms": {"type": "integer"}, "message": {"type": "text"}}}}})
lines = open(sys.argv[1]).read().splitlines(); t = time.time()
for i in range(0, len(lines), 5000):
    r = call("POST", "/_bulk", "".join('{"create":{"_index":"logs-2026.06.24"}}\n' + l + "\n" for l in lines[i:i + 5000]).encode(), "application/x-ndjson")
    if r["errors"]: raise SystemExit(json.dumps(r["items"][0]))
call("POST", "/logs-*/_refresh"); n = call("GET", "/logs-*/_count")["count"]; size = call("GET", "/logs-*/_stats/store")["_all"]["primaries"]["store"]["size_in_bytes"]
print(f"{n} documents in {time.time() - t:.1f} s, raw {sum(map(len, lines)) / 1e6:.1f} MB, index {size / 1e6:.1f} MB")
def ask(title, query, aggs=None, size=0, show=None):
    r = call("POST", "/logs-*/_search", {"size": size, "track_total_hits": True, "query": query, **({"aggs": aggs} if aggs else {})}); print(f"\n{title}  [{r['took']} ms, {r['hits']['total']['value']} hits]"); show(r); return r
term = lambda k, v: {"term": {k: v}}
ask("1. Which errors exist?", term("level", "ERROR"), {"m": {"terms": {"field": "status"}, "aggs": {"k": {"terms": {"field": "kind"}}}}}, show=lambda r: [print("  ", b["key"], b["doc_count"], "-", {x["key"]: x["doc_count"] for x in b["k"]["buckets"]}) for b in r["aggregations"]["m"]["buckets"]])
ask("2. When did it begin and end?", term("status", "timeout"), {"a": {"min": {"field": "@timestamp"}}, "z": {"max": {"field": "@timestamp"}}, "t": {"date_histogram": {"field": "@timestamp", "fixed_interval": "15m", "min_doc_count": 1}}}, show=lambda r: (print("  ", r["aggregations"]["a"]["value_as_string"], "to", r["aggregations"]["z"]["value_as_string"]), [print("  ", b["key_as_string"][11:16], b["doc_count"]) for b in r["aggregations"]["t"]["buckets"]]))
ask("3. Only one server? (no: the cause is not a server)", term("status", "timeout"), {"h": {"terms": {"field": "host"}}}, show=lambda r: print("  ", {b["key"]: b["doc_count"] for b in r["aggregations"]["h"]["buckets"]}))
ask("4. Response time in and outside the outage", term("kind", "BANK_TRANSFER"), {"p": {"filters": {"filters": {"11:04-11:57": {"range": {"@timestamp": {"gte": "2026-06-24T11:04:00Z", "lt": "2026-06-24T11:57:00Z"}}}, "before 11:04": {"range": {"@timestamp": {"lt": "2026-06-24T11:04:00Z"}}}}}, "aggs": {"d": {"percentiles": {"field": "duration_ms", "percents": [50, 95]}}}}}, show=lambda r: [print("  ", k, {p: round(v) for p, v in b["d"]["values"].items()}, "ms") for k, b in r["aggregations"]["p"]["buckets"].items()])
ask("5. Who attacks the jump server?", {"bool": {"filter": [term("service", "sshd"), {"match": {"message": "failed login"}}]}}, {"ip": {"terms": {"field": "source_ip"}}, "u": {"terms": {"field": "user"}}}, show=lambda r: print("  ", {b["key"]: b["doc_count"] for b in r["aggregations"]["ip"]["buckets"]}, {b["key"]: b["doc_count"] for b in r["aggregations"]["u"]["buckets"]}))
