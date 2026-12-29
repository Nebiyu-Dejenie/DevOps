"""Tests for tools 101 to 200 (monitoring, security, IaC, databases, CI/CD, more Kubernetes, cloud, Linux, network)."""
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

import yaml  # noqa: E402

from test_dtk import Handler, Tmp, has, ok, run  # noqa: E402


def ydocs(text):
    return [d for d in yaml.safe_load_all(text) if d is not None]


# ---------------------------------------------------------------- monitoring and logs

class Obs(Tmp):
    def test_prometheus(self):
        d = ydocs(ok(self, "prom-rule-gen", "target-down", "disk-full", "-t", "disk-full=85"))[0]
        rules = d["groups"][0]["rules"]
        self.assertEqual([r["alert"] for r in rules], ["TargetDown", "DiskAlmostFull"])
        self.assertIn("> 85", rules[1]["expr"])
        all_rules = self.file("all.yml", ok(self, "prom-rule-gen"))
        self.assertIn("No problems", ok(self, "prom-rules-lint", all_rules))
        bad = self.file("bad.yml", "groups:\n- name: g\n  rules:\n  - alert: cpu_high\n    expr: up == 0\n"
                                   "  - alert: cpu_high\n    expr: up == 0\n    for: 5 min\n  - record: myrecord\n    expr: sum(up)\n")
        o = ok(self, "prom-rules-lint", bad, code=1)
        for t in ("no 'for'", "used twice", "not a duration", "severity", "CamelCase", "level:metric"):
            self.assertIn(t, o)
        ok(self, "prom-rule-gen", "nope", code=2)
        sc = ydocs(ok(self, "prom-scrape-gen", "node", "10.0.1.10:9100"))[0]
        self.assertEqual(sc["scrape_configs"][0]["static_configs"][0]["targets"], ["10.0.1.10:9100"])
        self.assertIn("kubernetes_sd_configs", ok(self, "prom-scrape-gen", "pods", "--k8s"))
        am = ydocs(ok(self, "alertmanager-gen", "-r", "email"))[0]
        self.assertEqual(am["route"]["routes"][0]["receiver"], "critical")
        o = ok(self, "burn-rate", "--slo", "99.9")
        self.assertIn("0.0144", o)
        self.assertIn("2.0%", o)

    def test_json_logs(self):
        logs = ('{"time":"t1","level":"info","msg":"start"}\n{"time":"t2","level":"error","msg":"db down","path":"/x"}\n'
                'not json\n{"time":"t3","level":"warn","msg":"slow","path":"/y"}\n')
        o = ok(self, "log-json", "-", "-l", "warn", "-f", "path", stdin=logs)
        self.assertIn("ERROR  db down  path=/x", o)
        self.assertNotIn("start", o)
        self.assertIn("2 of 4 lines shown", o)
        self.assertIn("not json", ok(self, "log-json", "-", "--keep-other", stdin=logs))
        j = ok(self, "logfmt2json", "-", stdin='level=info msg="hello world" took=12ms\n')
        self.assertEqual(json.loads(j), {"level": "info", "msg": "hello world", "took": "12ms"})

    def test_time_logs(self):
        log = ("2026-12-29 10:00:01 ERROR a\n2026-12-29 10:00:30 ERROR b\n  at stack line\n"
               "2026-12-29 10:05:00 INFO c\n2026-12-29 11:00:00 ERROR d\n")
        f = self.file("app.log", log)
        o = ok(self, "log-time-hist", f, "-b", "hour")
        has(self, "2026-12-29 10:00 3", o)
        has(self, "2026-12-29 11:00 1", o)
        self.assertIn("10:00  2", ok(self, "log-time-hist", f, "-g", "ERROR"))
        o = ok(self, "log-between", f, "10:00", "10:01")
        self.assertIn("at stack line", o)
        self.assertNotIn("INFO c", o)
        ok(self, "log-between", f, "12:00", "13:00", code=1)
        syslog = "Dec 29 10:00:01 web1 sshd[123]: Accepted key\nDec 29 10:00:02 web1 CRON[9]: run\nDec 29 10:00:03 web2 sshd[5]: x\n"
        has(self, "sshd 2", ok(self, "syslog-parse", "-", stdin=syslog))
        self.assertEqual(json.loads(ok(self, "syslog-parse", "-", "--json", stdin=syslog).splitlines()[0])["pid"], "123")

    def test_dash_metrics_probes(self):
        d = json.loads(ok(self, "grafana-dashboard-gen", "API", "-p", "Rps=sum(rate(x[5m]))", "-p", "Err=sum(y)"))
        self.assertEqual(len(d["panels"]), 2)
        self.assertEqual(d["panels"][1]["gridPos"]["x"], 12)
        m = ('# HELP http_requests_total Requests\n# TYPE http_requests_total counter\n'
             'http_requests_total{code="200"} 5\nhttp_requests_total{code="500"} 1\n# TYPE up gauge\nup 1\n')
        o = ok(self, "metrics-parse", "-", stdin=m)
        has(self, "http_requests counter 2", o.replace("http_requests_total", "http_requests"))
        self.assertIn("3 series", o)
        self.assertIn("http_2xx", ok(self, "blackbox-gen", "https://example.com"))
        sh = ok(self, "healthcheck-script", "--url", "https://example.com", "--port", "db:5432", "--disk", "/:85",
                "--service", "nginx")
        self.assertTrue(sh.startswith("#!/usr/bin/env bash"))
        if shutil.which("bash"):
            p = self.file("c.sh", sh)
            r = subprocess.run(["bash", "-n", p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


# ---------------------------------------------------------------- security

class Sec(Tmp):
    def _cert(self):
        if not shutil.which("openssl"):
            self.skipTest("openssl not installed")
        key, crt = os.path.join(self.dir, "k.pem"), os.path.join(self.dir, "c.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes",
                        "-keyout", key, "-out", crt, "-days", "30", "-subj", "/CN=test.local",
                        "-addext", "subjectAltName=DNS:test.local,DNS:www.test.local"], check=True, capture_output=True)
        return key, crt

    def test_certs(self):
        key, crt = self._cert()
        o = ok(self, "cert-decode", crt)
        self.assertIn("www.test.local", o)
        self.assertIn("Self-signed  yes", o)
        bundle = self.file("bundle.pem", open(crt).read() + open(key).read())
        o = ok(self, "pem-split", bundle, "-o", os.path.join(self.dir, "parts"))
        self.assertIn("key-1.pem", o)
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "parts", "cert-1.pem")))
        o = ok(self, "csr-gen", "api.example.com", "--san", "www.example.com", "10.0.0.5")
        self.assertIn("DNS.2 = www.example.com", o)
        self.assertIn("IP.1 = 10.0.0.5", o)

    @staticmethod
    def _key(kind, comment):
        import base64
        import struct

        def sshstr(b):
            return struct.pack(">I", len(b)) + b
        if kind == "ed25519":
            blob = sshstr(b"ssh-ed25519") + sshstr(os.urandom(32))
            name = "ssh-ed25519"
        else:
            n = int.from_bytes(os.urandom(256), "big") | (1 << 2047) | 1
            blob = sshstr(b"ssh-rsa") + sshstr(b"\x01\x00\x01") + sshstr(b"\x00" + n.to_bytes(256, "big"))
            name = "ssh-rsa"
        return f"{name} {base64.b64encode(blob).decode()} {comment}".strip(), blob

    def test_ssh(self):
        import base64
        import hashlib
        ed, blob = self._key("ed25519", "me@laptop")
        fp = "SHA256:" + base64.b64encode(hashlib.sha256(blob).digest()).decode().rstrip("=")
        o = ok(self, "ssh-key-info", ed)
        self.assertIn(fp, o)
        has(self, "Bits 256", o)
        rsa, _ = self._key("rsa", "")
        has(self, "Bits 2048", ok(self, "ssh-key-info", rsa))
        if shutil.which("ssh-keygen"):
            k = os.path.join(self.dir, "id")
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", k], check=True)
            real = subprocess.run(["ssh-keygen", "-lf", k + ".pub"], capture_output=True, text=True).stdout.split()[1]
            self.assertIn(real, ok(self, "ssh-key-info", k + ".pub"))
        ak = self.file("authorized_keys", "\n".join([ed, rsa, 'from="10.0.0.0/8" ' + ed]) + "\n")
        o = ok(self, "authorized-keys-audit", ak, code=1)
        self.assertIn("RSA 2048 is weak", o)
        self.assertIn("same key as line 1", o)
        self.assertIn("no comment", o)
        self.assertIn("options: from=", o)
        cfg = self.file("sshd_config", "PermitRootLogin yes\nPasswordAuthentication no\nMaxAuthTries 6\n"
                                       "Match User x\n  PasswordAuthentication yes\n")
        o = ok(self, "sshd-audit", cfg, code=1)
        self.assertIn("PermitRootLogin no", o)
        self.assertIn("MaxAuthTries", o)
        self.assertNotIn("PasswordAuthentication no (keys", o)
        default = self.file("empty_config", "# nothing set\n")
        self.assertIn("the default", ok(self, "sshd-audit", default, code=1))
        good = self.file("good_config", "PermitRootLogin no\nPasswordAuthentication no\nClientAliveInterval 300\n")
        self.assertIn("No risky", ok(self, "sshd-audit", good))

    def test_passwords(self):
        o = ok(self, "pass-strength", "-", stdin="password1\n", code=1)
        self.assertIn("very weak", o)
        self.assertNotIn("password1", o)
        ok(self, "pass-strength", "-", stdin="Tq7#vLm2$xPz9!wR\n")
        from dtk.tools.sec import apr1
        self.assertEqual(apr1("password", "abcdefgh"), "$apr1$abcdefgh$FBwExRW4dCc8aL.OvjpIE1")
        o = ok(self, "htpasswd", "admin", "--salt", "abcdefgh", stdin="password\n")
        self.assertEqual(o.strip(), "admin:$apr1$abcdefgh$FBwExRW4dCc8aL.OvjpIE1")
        self.assertTrue(ok(self, "htpasswd", "u", "--sha", stdin="password\n").startswith("u:{SHA}W6ph5Mm5Pz8GgiULbPgzG37mj9g="))
        # RFC 6238 test vector: secret "12345678901234567890", time 59, 8 digits -> 94287082
        o = ok(self, "totp", "--digits", "8", "--at", "59", stdin="GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ\n")
        self.assertIn("94287082", o)

    def test_headers_perms_fw(self):
        o = ok(self, "csp-gen", "--script", "https://cdn.example.com", "--img", "data:")
        self.assertIn("script-src 'self' https://cdn.example.com", o)
        self.assertIn("frame-ancestors 'none'", o)
        self.assertIn("add_header X-Frame-Options", ok(self, "sec-headers-gen", "nginx"))
        self.assertNotIn("Strict-Transport", ok(self, "sec-headers-gen", "caddy", "--no-hsts"))
        f = self.file("p/open.txt", "x")
        os.chmod(f, 0o666)
        o = ok(self, "perm-audit", self.dir, code=1)
        self.assertIn("world-writable", o)
        os.chmod(f, 0o644)
        self.assertIn("Nothing risky", ok(self, "perm-audit", self.dir))
        for kind in ("ufw", "iptables", "nftables"):
            self.assertIn("5432", ok(self, "firewall-gen", kind, "--allow-from", "5432=10.0.0.0/16"))
        self.assertIn("SSH will be blocked", ok(self, "firewall-gen", "ufw", "--allow", "443"))
        if shutil.which("bash"):
            p = self.file("fw.sh", ok(self, "firewall-gen", "nftables"))
            self.assertEqual(subprocess.run(["bash", "-n", p]).returncode, 0)

    def test_entropy(self):
        self.file("s/conf.env", "TOKEN=" + "q8Zr2LkP9xVt4MnB7wYc3HsJ6dFg1Ae5" + "\nNAME=hello_world_example_value\n")
        o = ok(self, "secret-entropy", os.path.join(self.dir, "s"), code=1)
        self.assertIn("conf.env:1", o)
        self.assertNotIn("conf.env:2", o)


# ---------------------------------------------------------------- Terraform, Ansible, Helm

PLAN = {"resource_changes": [
    {"address": "aws_s3_bucket.logs", "change": {"actions": ["create"]}},
    {"address": "aws_instance.web", "change": {"actions": ["delete", "create"]}},
    {"address": "aws_iam_role.ci", "change": {"actions": ["update"]}},
    {"address": "aws_vpc.main", "change": {"actions": ["no-op"]}}]}
STATE = {"resources": [
    {"mode": "managed", "type": "aws_instance", "name": "web", "instances": [{"index_key": 0, "attributes": {"id": "i-1"}},
                                                                          {"index_key": 1, "attributes": {"id": "i-2"}}]},
    {"mode": "managed", "module": "module.vpc", "type": "aws_vpc", "name": "this", "instances": [{"attributes": {"id": "vpc-1"}}]},
    {"mode": "data", "type": "aws_ami", "name": "ubuntu", "instances": [{}]}]}


class Iac(Tmp):
    def test_terraform(self):
        o = ok(self, "tf-plan-summary", "-", stdin=json.dumps(PLAN), code=1)
        self.assertIn("1 to add, 1 to change, 1 to replace, 0 to destroy", o)
        self.assertIn("-/+ aws_instance.web", o)
        ok(self, "tf-plan-summary", "-", stdin=json.dumps({"resource_changes": PLAN["resource_changes"][:1]}))
        o = ok(self, "tf-state-list", "-", stdin=json.dumps(STATE))
        self.assertIn("aws_instance.web[1]", o)
        self.assertIn("module.vpc.aws_vpc.this", o)
        self.assertIn("3 resources", o)
        self.file("tf/main.tf", 'terraform {\n  required_providers {\n    aws = {\n      source = "hashicorp/aws"\n    }\n  }\n}\n'
                                'variable "x" {\n  default = 1\n}\n'
                                'module "net" {\n  source = "git::https://example.com/net.git"\n}\n'
                                'resource "aws_security_group_rule" "in" {\n  type = "ingress"\n  cidr_blocks = ["0.0.0.0/0"]\n}\n'
                                'resource "aws_db_instance" "db" {\n  password = "hunter22"\n}\n')  # secret-scan: ignore (example)
        o = ok(self, "tf-lint", os.path.join(self.dir, "tf"), code=1)
        for t in ("no ?ref=", "no description", "no type", "provider aws has no version", "0.0.0.0/0", "password",
                  "required_version"):
            self.assertIn(t, o)
        self.assertIn('backend "s3"', ok(self, "tf-backend-gen", "s3", "acme-state"))
        self.assertIn('backend "gcs"', ok(self, "tf-backend-gen", "gcs", "acme-state"))
        outs = json.dumps({"vpc_id": {"value": "vpc-1", "sensitive": False}, "db_pw": {"value": "x", "sensitive": True},
                           "subnets": {"value": ["a", "b"]}})
        o = ok(self, "tf-outputs", "-", "-f", "export", stdin=outs)
        self.assertIn("export VPC_ID=vpc-1", o)
        self.assertIn("<sensitive>", o)

    def test_ansible(self):
        o = ok(self, "ansible-inventory-gen", "web=10.0.1.10,10.0.1.11", "db=10.0.2.5")
        self.assertIn("[web]\n10.0.1.10\n10.0.1.11", o)
        inv = ydocs(ok(self, "ansible-inventory-gen", "web=a,b", "--yaml"))[0]
        self.assertEqual(sorted(inv["all"]["children"]["web"]["hosts"]), ["a", "b"])
        pb = self.file("site.yml", ok(self, "ansible-playbook-gen", "web", "-p", "nginx", "-s", "nginx", "--user", "deploy"))
        self.assertEqual(ydocs(open(pb).read())[0][0]["hosts"], "web")
        self.assertIn("No problems", ok(self, "ansible-lint-lite", pb))
        bad = self.file("bad.yml", "- hosts: all\n  tasks:\n  - shell: apt-get install -y nginx\n"
                                   "  - name: pkg\n    apt: {name: nginx, state: latest}\n"
                                   "  - name: db\n    mysql_user: {name: app, password: hunter2}\n")
        o = ok(self, "ansible-lint-lite", bad, code=1)
        for t in ("has no name", "ansible.builtin.apt", "always reports changed", "state: latest", "plain text"):
            self.assertIn(t, o)
        ok(self, "ansible-role-gen", "nginx", "-o", os.path.join(self.dir, "roles"))
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "roles", "nginx", "tasks", "main.yml")))
        ok(self, "ansible-role-gen", "nginx", "-o", os.path.join(self.dir, "roles"), code=2)

    def test_helm_kustomize_cloudinit(self):
        a = self.file("a.yaml", "image:\n  tag: '1.0'\nreplicaCount: 2\n")
        b = self.file("b.yaml", "image:\n  tag: '1.1'\nreplicaCount: 2\ningress:\n  enabled: true\n")
        o = ok(self, "helm-values-diff", a, b, code=1)
        self.assertIn('~ image.tag: "1.0" -> "1.1"', o)
        self.assertIn("+ ingress.enabled = true", o)
        o = ok(self, "helm-set-flags", b)
        self.assertIn("--set-string 'image.tag=1.1'", o)
        self.assertIn("--set 'ingress.enabled=true'", o)
        ok(self, "helm-chart-gen", "api", "-o", self.dir)
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "api", "templates", "deployment.yaml")))
        self.assertEqual(ydocs(open(os.path.join(self.dir, "api", "values.yaml")).read())[0]["service"]["targetPort"], 8080)
        if shutil.which("helm"):
            self.assertEqual(subprocess.run(["helm", "lint", os.path.join(self.dir, "api")], capture_output=True).returncode, 0)
        out = os.path.join(self.dir, "deploy")
        ok(self, "kustomize-gen", "-o", out)
        k = ydocs(open(os.path.join(out, "overlays", "prod", "kustomization.yaml")).read())[0]
        self.assertEqual(k["resources"], ["../../base"])
        ok(self, "kustomize-gen", "-o", out, code=2)
        pub = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl me@laptop"
        o = ok(self, "cloud-init-gen", "deploy", pub, "--hostname", "web-1", "-c", "systemctl enable --now nginx")
        self.assertTrue(o.startswith("#cloud-config"))
        c = ydocs(o)[0]
        self.assertEqual(c["users"][0]["ssh_authorized_keys"], [pub])
        self.assertFalse(c["ssh_pwauth"])
        ok(self, "cloud-init-gen", "x", "not-a-key", code=2)


# ---------------------------------------------------------------- databases

class Db(Tmp):
    def test_urls(self):
        o = ok(self, "db-url", "postgres://app:s3cret@db.internal:5433/shop?sslmode=require")  # secret-scan: ignore (example)
        self.assertIn("PGHOST=db.internal PGPORT=5433", o)
        self.assertIn("jdbc:postgresql://db.internal:5433/shop", o)
        self.assertNotIn("s3cret", o)
        self.assertIn("3306", ok(self, "db-url", "mysql://u@h/d"))
        self.assertIn("redis-cli -h cache -p 6380 --tls", ok(self, "db-url", "rediss://cache"))
        self.assertEqual(ok(self, "db-conn-convert", "host=db port=5432 dbname=shop user=app sslmode=require").strip(),
                         "postgres://app@db:5432/shop?sslmode=require")
        self.assertEqual(ok(self, "db-conn-convert", "jdbc:postgresql://db:5432/shop").strip(), "postgres://db:5432/shop")

    def test_sql(self):
        o = ok(self, "sql-format", "select id,name,email,created from users u left join orders o on o.uid=u.id "
                                   "where o.total>100 and u.name='a and b' order by name")
        self.assertIn("SELECT\n  id,\n  name,", o)
        self.assertIn("\nLEFT JOIN orders", o)
        self.assertIn("\n  AND u.name='a and b'", o)
        o = ok(self, "sql-safety", "-", stdin="DELETE FROM users; UPDATE t SET a=1 WHERE id=2; DROP TABLE x;\n"
                                             "-- DELETE FROM commented;\nTRUNCATE logs; UPDATE t SET a=';' ;", code=1)
        self.assertIn("#1 changes every row", o)
        self.assertNotIn("#2", o)
        self.assertIn("#3 drops", o)
        self.assertIn("#4 empties", o)
        self.assertIn("#5 changes every row", o)
        self.assertNotIn("commented", o)
        ok(self, "sql-safety", "UPDATE t SET a=1 WHERE id=2")
        o = ok(self, "csv2sql", "people", "-", "--numbers", "--empty-null", stdin="name,age,note\nO'Neil,40,\nAna,31,hi\n")
        self.assertIn("('O''Neil', 40, NULL)", o)

    def test_tuning(self):
        o = ok(self, "pg-tune", "--ram", "16", "--cpus", "4", "--type", "oltp")
        self.assertIn("shared_buffers = 4GB", o)
        self.assertIn("effective_cache_size = 12GB", o)
        self.assertIn("random_page_cost = 1.1", o)
        self.assertIn("innodb_buffer_pool_size = 22912M", ok(self, "mysql-tune", "--ram", "32"))
        o = ok(self, "redis-mem", "--keys", "1e6", "--key-size", "30", "--value-size", "100", "--ram", "1")
        self.assertIn("194 bytes", o)
        has(self, "Fits? yes", o)
        o = ok(self, "pool-size", "--cores", "8", "--instances", "12", "--max-connections", "300")
        has(self, "Pool size per instance 17", o)

    def test_backups(self):
        names = "\n".join(f"db_2026-12-{d:02d}.dump" for d in range(1, 30)) + "\ndb_2026-11-30.dump\ndb_2025-12-31.dump\n"
        o = ok(self, "backup-retention", "-", "-d", "7", "-w", "4", "-m", "3", "-y", "2", stdin=names)
        self.assertIn("db_2026-12-29.dump  keep (daily)", o)
        self.assertIn("db_2025-12-31.dump  keep", o)
        dele = ok(self, "backup-retention", "-", "--only-delete", stdin=names).split()
        self.assertIn("db_2026-12-02.dump", dele)
        self.assertNotIn("db_2026-12-29.dump", dele)
        for eng in ("postgres", "mysql", "mongo", "redis"):
            o = ok(self, "dump-cmd", eng, "shop")
            self.assertIn("-mtime +14 -delete", o)
            if shutil.which("bash"):
                self.assertEqual(subprocess.run(["bash", "-n", self.file(f"{eng}.sh", o)]).returncode, 0)
        self.assertIn("pg_stat_activity", ok(self, "db-cheats", "running"))


# ---------------------------------------------------------------- Kubernetes, more

PODS = {"items": [
    {"metadata": {"namespace": "shop", "name": "api-1"}, "status": {"phase": "Running", "containerStatuses": [
        {"name": "api", "ready": False, "restartCount": 7, "state": {"waiting": {"reason": "CrashLoopBackOff"}}}]}},
    {"metadata": {"namespace": "shop", "name": "api-2"}, "status": {"phase": "Running", "containerStatuses": [
        {"name": "api", "ready": True, "restartCount": 0, "state": {"running": {}}}]}},
    {"metadata": {"namespace": "shop", "name": "big"}, "status": {"phase": "Pending", "conditions": [
        {"type": "PodScheduled", "status": "False", "reason": "Unschedulable", "message": "0/3 nodes: Insufficient cpu"}]}}]}
EVENTS = {"items": [
    {"type": "Warning", "reason": "BackOff", "count": 12, "message": "Back-off restarting",
     "involvedObject": {"kind": "Pod", "namespace": "shop", "name": "api-1"}},
    {"type": "Normal", "reason": "Pulled", "involvedObject": {"kind": "Pod", "namespace": "shop", "name": "api-2"}}]}


class K8sMore(Tmp):
    def test_generators(self):
        for argv in (["k8s-pdb-gen", "api", "--min-available", "50%"],
                     ["k8s-rbac-gen", "ci", "-n", "shop", "-r", "get,list:pods,apps/deployments"],
                     ["k8s-pvc-gen", "data", "20Gi", "--class", "gp3"],
                     ["k8s-job-gen", "migrate", "img:1", "--cmd", "python manage.py migrate"],
                     ["k8s-statefulset-gen", "redis", "redis:7.4", "-p", "6379"],
                     ["k8s-quota-gen", "team-a"]):
            docs = ydocs(ok(self, *argv))
            self.assertTrue(all("kind" in d for d in docs), argv)
        rb = ydocs(ok(self, "k8s-rbac-gen", "ci", "-r", "get,list:pods,apps/deployments"))
        self.assertEqual([r["apiGroups"] for r in rb[1]["rules"]], [[""], ["apps"]])
        self.assertEqual(ydocs(ok(self, "k8s-pdb-gen", "api"))[0]["spec"]["maxUnavailable"], 1)
        job = ydocs(ok(self, "k8s-job-gen", "m", "i:1", "--cmd", "sh -c 'echo hi'"))[0]
        self.assertEqual(job["spec"]["template"]["spec"]["containers"][0]["command"], ["sh", "-c", "echo hi"])
        ok(self, "k8s-pvc-gen", "x", "lots", code=2)

    def test_split_diff_labels_deprecations(self):
        multi = ok(self, "k8s-deploy-gen", "api", "img:1")
        f = self.file("all.yaml", multi)
        o = ok(self, "k8s-split", f, "-o", os.path.join(self.dir, "split"))
        self.assertIn("deployment-api.yaml", o)
        self.assertIn("service-api.yaml", o)
        f2 = self.file("new.yaml", ok(self, "k8s-deploy-gen", "api", "img:2", "-r", "4"))
        o = ok(self, "k8s-diff", f, "--new", f2, code=1)
        self.assertIn("spec.replicas: 2 -> 4", o)
        self.assertIn('"img:1" -> "img:2"', o)
        ok(self, "k8s-diff", f, "--new", f)
        o = ok(self, "k8s-label-check", f, code=1)
        self.assertIn("missing app.kubernetes.io/part-of, team", o)
        ok(self, "k8s-label-check", f, "-l", "app.kubernetes.io/name")
        old = self.file("old.yaml", "apiVersion: batch/v1beta1\nkind: CronJob\nmetadata: {name: c}\n---\n"
                                    "apiVersion: autoscaling/v2beta2\nkind: HorizontalPodAutoscaler\nmetadata: {name: h}\n")
        o = ok(self, "k8s-deprecations", old, "--target", "1.25", code=1)
        self.assertIn("BREAKS", o)
        self.assertIn("warn", o)
        self.assertIn("No removed", ok(self, "k8s-deprecations", f))

    def test_cluster_json(self):
        o = ok(self, "k8s-pods-summary", "-", stdin=json.dumps(PODS), code=1)
        self.assertIn("3 pods: 2 Running, 1 Pending", o)
        self.assertIn("CrashLoopBackOff", o)
        self.assertIn("Insufficient cpu", o)
        o = ok(self, "k8s-events-summary", "-", stdin=json.dumps(EVENTS))
        self.assertLess(o.index("BackOff"), o.index("Pulled"))
        has(self, "Pod/shop/api-1 12", o)


# ---------------------------------------------------------------- CI/CD

class Cicd(Tmp):
    def test_generators(self):
        for lang in ("python", "node", "go"):
            self.assertIn("deploy-prod", ydocs(ok(self, "gitlab-ci-gen", lang))[0])
        self.assertIn("pipeline {", ok(self, "jenkinsfile-gen"))
        self.assertIn("gitleaks", ok(self, "pre-commit-gen", "python", "terraform"))
        ok(self, "pre-commit-gen", "cobol", code=2)
        mk = ok(self, "makefile-gen", "--image", "ghcr.io/me/api")
        self.assertIn("\tdocker build -t $(IMAGE):$(TAG) .", mk)
        if shutil.which("make"):
            p = self.file("Makefile", mk)
            r = subprocess.run(["make", "-f", p, "help"], capture_output=True, text=True)
            self.assertIn("build", r.stdout)

    def test_gha(self):
        good = self.file("ok.yml", ok(self, "gha-gen", "python").replace("    runs-on:", "    timeout-minutes: 15\n    runs-on:"))
        self.assertIn("No problems", ok(self, "gha-lint", good))
        bad = self.file("bad.yml", "on: pull_request_target\njobs:\n  x:\n    runs-on: ubuntu-latest\n    steps:\n"
                                   "      - uses: someone/action@main\n"
                                   "      - run: echo \"${{ github.event.pull_request.title }}\"\n"
                                   "      - run: echo ${{ secrets.TOKEN }}\n")
        o = ok(self, "gha-lint", bad, code=1)
        for t in ("pull_request_target", "permissions", "timeout-minutes", "follows a branch", "untrusted", "echoes a secret"):
            self.assertIn(t, o)
        m = self.file("m.yml", "jobs:\n  test:\n    strategy:\n      matrix:\n        os: [ubuntu, windows]\n"
                               "        py: ['3.11', '3.12']\n        exclude:\n          - {os: windows, py: '3.11'}\n"
                               "        include:\n          - {os: ubuntu, py: '3.12', experimental: true}\n"
                               "          - {os: macos, py: '3.12'}\n")
        o = ok(self, "gha-matrix", m)
        self.assertIn("4 jobs", o)
        has(self, "ubuntu 3.12 true", o)

    def test_release(self):
        o = ok(self, "docker-tags", "ghcr.io/me/api", "--ref", "refs/tags/v1.4.2", "--sha", "3f9c2a1d00")
        self.assertEqual(o.split(), ["ghcr.io/me/api:1.4.2", "ghcr.io/me/api:1.4", "ghcr.io/me/api:1",
                                     "ghcr.io/me/api:latest", "ghcr.io/me/api:sha-3f9c2a1"])
        self.assertIn(":pr-42", ok(self, "docker-tags", "x", "--ref", "refs/pull/42/merge", "--sha", "abcdef1"))
        self.assertIn(":edge", ok(self, "docker-tags", "x", "--ref", "refs/heads/main", "--sha", "abcdef1"))
        self.file("pkg/package.json", '{\n  "name": "x",\n  "version": "1.4.2"\n}\n')
        self.file("pkg/Chart.yaml", "apiVersion: v2\nname: x\nversion: 0.3.9\n")
        d = os.path.join(self.dir, "pkg")
        o = ok(self, "version-bump", "minor", "-C", d)
        self.assertIn("1.5.0", o)
        self.assertIn('"1.4.2"', open(os.path.join(d, "package.json")).read())
        ok(self, "version-bump", "patch", "-C", d, "--write")
        self.assertIn('"version": "1.4.3"', open(os.path.join(d, "package.json")).read())
        self.assertIn("version: 0.3.10", open(os.path.join(d, "Chart.yaml")).read())
        self.assertIn("OK", ok(self, "deploy-window", "--at", "2026-12-29T10:00"))  # Tuesday
        o = ok(self, "deploy-window", "--at", "2026-12-31T17:30", code=1)  # Thursday evening
        self.assertIn("outside 09:00-16:00", o)
        o = ok(self, "deploy-window", "--at", "2026-12-29T10:00", "--freeze", "2026-12-20:2027-01-05", code=1)
        self.assertIn("change freeze", o)
        ok(self, "deploy-window", "--at", "2027-01-02T10:00", code=1)  # Saturday
        csvt = ("date,lead_time_hours,failed,restore_minutes\n2026-12-01,20,no,\n2026-12-02,30,yes,45\n"
                "2026-12-08,10,no,\n2026-12-14,5,no,\n")
        o = ok(self, "dora", "-", stdin=csvt)
        self.assertIn("4 in 14 days", o)
        self.assertIn("25.0%", o)
        self.assertIn("45 min", o)


# ---------------------------------------------------------------- cloud, more

class CloudMore(Tmp):
    def test_audits(self):
        sg = {"SecurityGroups": [{"GroupId": "sg-1", "GroupName": "db", "IpPermissions": [
            {"IpProtocol": "tcp", "FromPort": 5432, "ToPort": 5432, "IpRanges": [{"CidrIp": "0.0.0.0/0"}]},
            {"IpProtocol": "tcp", "FromPort": 443, "ToPort": 443, "IpRanges": [{"CidrIp": "0.0.0.0/0"}]},
            {"IpProtocol": "tcp", "FromPort": 22, "ToPort": 22, "IpRanges": [{"CidrIp": "10.0.0.0/8"}]}]}]}
        o = ok(self, "aws-sg-audit", "-", stdin=json.dumps(sg), code=1)
        self.assertIn("PostgreSQL 5432", o)
        self.assertNotIn("443-443", o)
        pol = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"},
                                                      {"Effect": "Allow", "Action": ["iam:PassRole"], "Resource": "*"},
                                                      {"Sid": "ok", "Effect": "Allow", "Action": "s3:GetObject",
                                                       "Resource": "arn:aws:s3:::b/*"}]}
        o = ok(self, "aws-iam-audit", "-", stdin=json.dumps(pol), code=1)
        self.assertIn("full admin", o)
        self.assertIn("privilege escalation", o)
        self.assertNotIn("ok:", o)
        res = {"Reservations": [{"Instances": [{"InstanceId": "i-1", "Tags": [{"Key": "Name", "Value": "web"}, {"Key": "Owner", "Value": "ops"}]},
                                               {"InstanceId": "i-2", "Tags": [{"Key": "owner", "Value": "x"}, {"Key": "env", "Value": "prod"}]}]}]}
        o = ok(self, "tag-audit", "-", stdin=json.dumps(res), code=1)
        self.assertIn("i-1", o)
        self.assertNotIn("i-2", o)

    def test_costs(self):
        o = ok(self, "cost-report", "-", stdin="service,cost\nEC2,100\nS3,20\nEC2,80\nRDS,$50.50\n")
        has(self, "EC2 180.00 71.9%", o)
        self.assertIn("Total 250.50", o)
        o = ok(self, "commit-savings", "--on-demand", "0.192", "--committed", "0.121", "--usage", "100")
        self.assertIn("worth it", o)
        self.assertIn("NOT worth", ok(self, "commit-savings", "--on-demand", "0.192", "--committed", "0.121", "--usage", "50"))
        o = ok(self, "lambda-cost", "--requests", "1e6", "--duration", "1000", "--memory", "1024")
        has(self, "GB-seconds 1,000,000", o)
        has(self, "Total / month 16.87", o)

    def test_parsers_and_picker(self):
        o = ok(self, "s3-uri", "https://my-bucket.s3.eu-west-1.amazonaws.com/logs/a%20b.gz")
        has(self, "Bucket my-bucket", o)
        has(self, "Region eu-west-1", o)
        has(self, "Key logs/a b.gz", o)
        has(self, "Bucket b", ok(self, "s3-uri", "https://s3.amazonaws.com/b/k"))
        has(self, "Key k/x", ok(self, "s3-uri", "s3://b/k/x"))
        o = ok(self, "azure-id", "/subscriptions/abc/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-1")
        has(self, "Resource group rg-prod", o)
        has(self, "Type Microsoft.Compute/virtualMachines", o)
        o = ok(self, "instance-picker", "--cpu", "6", "--memory", "20")
        self.assertIn("m7i.2xlarge", o)
        self.assertNotIn("m7g", o)
        o = ok(self, "vpc-plan", "10.20.0.0/16", "-z", "3")
        self.assertIn("10.20.0.0/20", o)
        self.assertIn("10.20.48.0/24", o)
        ok(self, "vpc-plan", "10.0.0.0/24", "--sizes", "25,25,25", code=2)
        self.assertIn("gcloud", ok(self, "gcp-cheats", "ssh"))
        self.assertIn("az aks", ok(self, "az-cheats", "aks"))


# ---------------------------------------------------------------- Linux and network, more

class Server:
    def __enter__(self):
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self.srv.server_address[1]

    def __exit__(self, *a):
        self.srv.shutdown()
        self.srv.server_close()


class SysNet(Tmp):
    def test_linux(self):
        o = ok(self, "logrotate-gen", "/var/log/app/*.log", "-k", "30", "--reload", "systemctl reload app")
        self.assertIn("rotate 30", o)
        self.assertIn("postrotate", o)
        self.assertIn("copytruncate", ok(self, "logrotate-gen", "/x.log", "--copytruncate"))
        tab = self.file("cron", "MAILTO=me\n*/5 * * * * /usr/bin/backup.sh >> /var/log/b.log 2>&1\n"
                                "0 25 * * * /bin/true\n@daily date +%F\n")
        o = ok(self, "crontab-lint", tab, code=1)
        self.assertIn("ok   line 2: Every 5 minutes", o)
        self.assertIn("FAIL line 3", o)
        self.assertIn("unescaped %", o)
        fstab = self.file("fstab", "UUID=1234-ABCD / ext4 defaults 0 2\n//nas/share /mnt/nas cifs rw 0 0\n"
                                   "/dev/sdb1 /data xfs defaults,nofail 0 2\n/dev/sdc1 /data ext4 defaults 0 2\n")
        o = ok(self, "fstab-check", fstab, code=1)
        for t in ("root should have fsck pass 1", "_netdev", "also used on line 3"):
            self.assertIn(t, o)
        self.assertIn("vm.max_map_count", ok(self, "sysctl-tune", "k8s-node"))
        usage = "2026-12-01 400\n2026-12-11 420\n2026-12-21 440\n"
        o = ok(self, "disk-forecast", "-", "--size", "500G", stdin=usage)
        has(self, "Growth 2.00 GB per day", o)
        has(self, "Full in 30 days", o)
        ok(self, "disk-forecast", "-", "--size", "500G", stdin="2026-12-01 480\n2026-12-11 490\n", code=1)

    def test_net_calcs(self):
        o = ok(self, "mtu-calc", "vxlan")
        has(self, "Inner MTU 1450", o)
        has(self, "TCP MSS (IPv4) 1410", o)
        ok(self, "mtu-calc", "teleport", code=2)
        o = ok(self, "mac-info", "00-1A-2B-3C-4D-5E")
        has(self, "Colon 00:1a:2b:3c:4d:5e", o)
        has(self, "Cisco 001a.2b3c.4d5e", o)
        self.assertIn("fe80::21a:2bff:fe3c:4d5e", o)
        self.assertIn("locally administered", ok(self, "mac-info", "02:00:00:00:00:01"))
        o = ok(self, "ipv6-tool", "2001:db8::1/48")
        has(self, "Full 2001:0db8:0000:0000:0000:0000:0000:0001", o)
        self.assertIn("documentation", o)
        has(self, "/64 subnets inside 65,536", o)
        has(self, "Prefix /22", ok(self, "netmask", "255.255.252.0"))
        has(self, "Netmask 255.255.255.192", ok(self, "netmask", "/26"))
        self.assertIn("/30", ok(self, "netmask"))
        ok(self, "netmask", "255.0.255.0", code=2)
        self.assertIn("DNS lookups at this level: 1", ok(self, "spf-check", "v=spf1 ip4:203.0.113.0/24 include:_spf.google.com ~all"))
        o = ok(self, "spf-check", "v=spf1 " + " ".join(f"include:s{i}.example.com" for i in range(11)) + " +all", code=1)
        self.assertIn("limit is 10", o)
        self.assertIn("anyone", o)

    def test_http_and_curl(self):
        with Server() as port:
            o = ok(self, "http-bench", f"http://127.0.0.1:{port}/", "-n", "20", "-c", "4")
            self.assertIn("200: 20", o)
            self.assertIn("req/s", o)
        cmd = ("curl -s -X POST https://api.example.com/v1/items -H 'Content-Type: application/json' "
               "-H 'Authorization: Bearer abc' -d '{\"name\":\"a\"}' -k")
        o = ok(self, "curl-parse", cmd)
        has(self, "Method POST", o)
        self.assertIn("Authorization: ***", o)
        self.assertIn("TLS checks", o)
        py = ok(self, "curl-parse", cmd, "-f", "python")
        compile(py, "x", "exec")
        self.assertIn('json={"name": "a"}', py)
        self.assertIn("verify=False", py)
        self.assertIn("http POST", ok(self, "curl-parse", cmd, "-f", "httpie"))


if __name__ == "__main__":
    unittest.main()
