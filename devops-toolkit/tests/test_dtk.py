"""Tests for all 100 tools. Run: python -m unittest discover -s tests -v

Tools that reach the internet (tls-cert, tls-expiry, dns of a public name) run only when DTK_NET=1.
docker-clean runs only when a Docker daemon answers.
"""
import contextlib
import http.server
import io
import re
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dtk.cli import main  # noqa: E402
from dtk.core import TOOLS  # noqa: E402

TESTED = set()


def run(*argv, stdin=None):
    TESTED.add(argv[0])
    out, err = io.StringIO(), io.StringIO()
    old = sys.stdin
    sys.stdin = io.StringIO(stdin or "")
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(argv))
    finally:
        sys.stdin = old
    return code, out.getvalue(), err.getvalue()


def has(test, pattern, text):
    """assertIn that ignores how many spaces align the columns."""
    test.assertRegex(text, r"\s+".join(re.escape(w) for w in pattern.split()))


def ok(test, *argv, stdin=None, code=0):
    c, o, e = run(*argv, stdin=stdin)
    test.assertEqual(c, code, f"{argv}: exit {c}\nstdout:\n{o}\nstderr:\n{e}")
    return o


class Tmp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def file(self, name, text):
        p = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(text)
        return p


# ---------------------------------------------------------------- data

class Data(Tmp):
    def test_json_fmt_min(self):
        o = ok(self, "json-fmt", "-s", stdin='{"b":1,"a":[1,2]}')
        self.assertTrue(o.index('"a"') < o.index('"b"'))
        self.assertEqual(ok(self, "json-min", stdin='{ "a" : [1, 2] }').strip(), '{"a":[1,2]}')
        c, _, e = run("json-fmt", stdin='{"a":}')
        self.assertEqual(c, 2)
        self.assertIn("line 1", e)

    def test_json_get_paths_diff(self):
        doc = '{"items":[{"name":"a","id":1},{"name":"b","id":2}],"meta":{"n":2}}'
        self.assertEqual(ok(self, "json-get", "items[*].name", "-r", stdin=doc).split(), ["a", "b"])
        self.assertEqual(ok(self, "json-get", "items[-1].id", stdin=doc).strip(), "2")
        ok(self, "json-get", "nope", stdin=doc, code=1)
        self.assertIn("meta.n = 2", ok(self, "json-paths", stdin=doc))
        a = self.file("a.json", '{"x":1,"y":2}')
        b = self.file("b.json", '{"x":1,"y":3,"z":4}')
        o = ok(self, "json-diff", a, b, code=1)
        self.assertIn("~ y: 2 -> 3", o)
        self.assertIn("+ z = 4", o)

    def test_yaml(self):
        y = "a: 1\nb:\n  - x\n  - y\n"
        self.assertEqual(json.loads(ok(self, "yaml2json", stdin=y)), {"a": 1, "b": ["x", "y"]})
        back = ok(self, "json2yaml", stdin='{"name":"web","ports":[80,443],"on":"yes","env":{"A":"1"}}')
        import yaml
        self.assertEqual(yaml.safe_load(back), {"name": "web", "ports": [80, 443], "on": "yes", "env": {"A": "1"}})
        good = self.file("g.yaml", "a: 1\n---\nb: 2\n")
        bad = self.file("b.yaml", "a: 1\na: 2\n")
        o = ok(self, "yaml-lint", good, bad, code=1)
        self.assertIn("ok   " + good, o)
        self.assertIn("duplicate key", o)

    def test_csv(self):
        data = json.loads(ok(self, "csv2json", "--numbers", stdin='host,port\nweb,"80"\ndb,5432\n'))
        self.assertEqual(data, [{"host": "web", "port": 80}, {"host": "db", "port": 5432}])
        self.assertEqual(json.loads(ok(self, "csv2json", stdin="a;b\n1;2\n")), [{"a": "1", "b": "2"}])
        o = ok(self, "json2csv", stdin='[{"a":1,"b":"x,y"},{"a":2,"c":true}]')
        self.assertEqual(o.strip().splitlines(), ["a,b,c", '1,"x,y",', "2,,True"])

    def test_encodings(self):
        self.assertEqual(ok(self, "b64", "héllo").strip(), "aMOpbGxv")
        self.assertEqual(ok(self, "b64", "-d", "aMOpbGxv").strip(), "héllo")
        self.assertEqual(ok(self, "url", "a b&c/d").strip(), "a%20b%26c%2Fd")
        self.assertEqual(ok(self, "url", "-d", "a%20b%26c").strip(), "a b&c")

    def test_jwt(self):
        tok = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiZXhwIjoxMDB9."
               "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c")
        o = ok(self, "jwt", tok)
        self.assertIn('"name": "John Doe"', o)
        self.assertIn("EXPIRED", o)

    def test_hash_uuid(self):
        o = ok(self, "hash", "", "-a", "md5")
        self.assertEqual(o.strip(), "d41d8cd98f00b204e9800998ecf8427e")
        self.assertIn("sha256", ok(self, "hash", "abc"))
        f = self.file("f.bin", "abc")
        self.assertEqual(ok(self, "hash", "-f", f, "-a", "sha1").strip(), "a9993e364706816aba3e25717850c26c9cd0d89d")
        ids = ok(self, "uuid", "-n", "3").split()
        self.assertEqual(len(set(ids)), 3)
        self.assertEqual(ok(self, "uuid", "-v", "5", "--name", "example.com").strip(),
                         "cfbff0d1-9375-5685-968c-48ce8b15ae17")

    def test_env_toml(self):
        env = 'export A=1\nB="two words"\n# c\nC=x # note\n'
        self.assertEqual(json.loads(ok(self, "env2json", stdin=env)), {"A": "1", "B": "two words", "C": "x"})
        o = ok(self, "json2env", stdin='{"A":"x y","B":2,"C":true}')
        self.assertEqual(o.split(), ['A="x', 'y"', "B=2", "C=true"])
        if sys.version_info >= (3, 11):
            self.assertEqual(json.loads(ok(self, "toml2json", stdin='[tool]\nname = "x"\n')), {"tool": {"name": "x"}})
        else:
            run("toml2json", stdin="a=1")


# ---------------------------------------------------------------- time

class Time(unittest.TestCase):
    def test_epoch(self):
        o = ok(self, "epoch", "1767225600", "-z", "Africa/Nairobi")
        self.assertIn("2026-01-01T00:00:00+00:00", o)
        self.assertIn("2026-01-01 03:00:00 EAT", o)
        self.assertIn("1767225600000", ok(self, "epoch", "2026-01-01T03:00:00+03:00"))

    def test_tz(self):
        o = ok(self, "tz", "2026-12-30 09:00", "-f", "Africa/Nairobi", "-t", "UTC", "Asia/Tokyo")
        self.assertIn("2026-12-30 06:00", o)
        self.assertIn("2026-12-30 15:00", o)
        run("tz", "now", "-t", "Mars/Base")

    def test_cron(self):
        o = ok(self, "cron", "30 2 * * 1-5")
        self.assertIn("At 02:30", o)
        self.assertIn("on Monday to Friday", o)
        self.assertEqual(len([x for x in o.splitlines() if x.startswith("  ")]), 5)
        from dtk.tools.timeutil import next_runs, parse_cron
        from datetime import datetime
        parts, sets = parse_cron("0 0 29 2 *")
        runs = next_runs(parts, sets, datetime(2026, 1, 1), 1)
        self.assertEqual(runs[0], datetime(2028, 2, 29))
        parts, sets = parse_cron("*/15 9-17 * * mon-fri")
        r = next_runs(parts, sets, datetime(2026, 12, 26, 12, 0), 2)  # Saturday
        self.assertEqual(r, [datetime(2026, 12, 28, 9, 0), datetime(2026, 12, 28, 9, 15)])
        c, _, e = run("cron", "61 * * * *")
        self.assertEqual(c, 2)
        self.assertIn("out of range", e)

    def test_duration(self):
        o = ok(self, "duration", "1h30m", "+", "2:15:00", "-", "45m")
        has(self, "Seconds   10800", o)
        self.assertIn("3h", o)

    def test_cron_gen(self):
        self.assertTrue(ok(self, "cron-gen", "weekdays", "at", "9:30").startswith("30 9 * * 1-5"))
        self.assertTrue(ok(self, "cron-gen", "every", "15", "minutes").startswith("*/15 * * * *"))
        self.assertTrue(ok(self, "cron-gen", "monthly", "on", "the", "1st", "at", "00:00").startswith("0 0 1 * *"))
        self.assertTrue(ok(self, "cron-gen", "every", "monday", "at", "8pm").startswith("0 20 * * 1"))


# ---------------------------------------------------------------- network

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"status: ok"
        self.send_response(200 if self.path != "/missing" else 404)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Net(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_cidr_tools(self):
        o = ok(self, "cidr", "10.0.12.34/20")
        self.assertIn("10.0.0.0/20", o)
        self.assertIn("10.0.15.255", o)
        self.assertIn("4,094", o)
        self.assertIn("255.255.240.0", ok(self, "cidr", "192.168.1.0 255.255.240.0"))
        o = ok(self, "subnet-split", "10.0.0.0/16", "-n", "6")
        self.assertIn("8 subnets of /19", o)
        self.assertIn("10.0.224.0/19", o)
        o = ok(self, "ip-info", "169.254.169.254")
        self.assertIn("link-local", o)
        self.assertIn("2852039166", o)
        self.assertIn("yes  10.1.0.0/16", ok(self, "cidr-contains", "10.1.4.20", "10.0.0.0/16", "10.1.0.0/16"))
        ok(self, "cidr-contains", "8.8.8.8", "10.0.0.0/8", code=1)
        o = ok(self, "cidr-overlap", "10.0.0.0/16", "10.0.128.0/20", "172.16.0.0/12", code=1)
        self.assertIn("10.0.0.0/16 contains 10.0.128.0/20", o)
        ok(self, "cidr-overlap", "10.0.0.0/24", "10.0.1.0/24")

    def test_ports_and_http(self):
        o = ok(self, "port-check", "127.0.0.1", str(self.port))
        self.assertIn("open", o)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            free = s.getsockname()[1]
        ok(self, "port-check", "127.0.0.1", f"{self.port},{free}", "-t", "0.5", code=1)
        url = f"http://127.0.0.1:{self.port}/health"
        has(self, "Status           200", ok(self, "http-check", url, "-e", "200", "-c", "ok"))
        ok(self, "http-check", f"http://127.0.0.1:{self.port}/missing", code=1)
        self.assertIn("Missing security headers", ok(self, "http-headers", url))
        self.assertIn("Median", ok(self, "latency", "127.0.0.1", str(self.port), "-n", "3"))
        self.assertIn("is up", ok(self, "wait-for", f"127.0.0.1:{self.port}", "-t", "3"))
        ok(self, "wait-for", f"127.0.0.1:{free}", "-t", "0.5", "-i", "0.2", code=1)

    def test_local(self):
        self.assertIn("A", ok(self, "dns", "localhost"))
        self.assertIn("Hostname", ok(self, "local-ip"))
        o = ok(self, "url-parse", "https://u@api.example.com:8443/v1/items?limit=10&tag=a&tag=b#top")
        self.assertIn("8443", o)
        self.assertEqual(o.count("?tag"), 2)
        self.assertIn("Redis", ok(self, "ports", "6379"))
        self.assertIn("Bad Gateway", ok(self, "http-status", "502"))

    @unittest.skipUnless(os.environ.get("DTK_NET") == "1", "set DTK_NET=1 to test against the internet")
    def test_internet(self):
        self.assertIn("days left", ok(self, "tls-cert", "github.com"))
        self.assertIn("OK", ok(self, "tls-expiry", "github.com", "-d", "1"))
        ok(self, "dns", "github.com")

    def test_tls_offline(self):
        # without the internet these must fail cleanly, not crash
        c, _, _ = run("tls-cert", f"127.0.0.1:{self.port}")
        self.assertIn(c, (0, 2))
        c, o, _ = run("tls-expiry", f"127.0.0.1:{self.port}")
        self.assertEqual(c, 1)
        self.assertIn("ERROR", o)


# ---------------------------------------------------------------- containers

class Containers(Tmp):
    def test_dockerfile_lint(self):
        bad = self.file("Dockerfile", "FROM ubuntu\nRUN apt-get update\nRUN apt-get install curl\n"
                        "ENV DB_PASSWORD=hunter2\nADD . /app\nCMD python app.py\n")
        o = ok(self, "dockerfile-lint", bad, code=1)
        for text in ("pin a tag", "needs -y", "same RUN", "secret", "COPY instead", "JSON form", "no USER"):
            self.assertIn(text, o)
        gen = self.file("gen/Dockerfile", ok(self, "dockerfile-gen", "python", "-p", "8000"))
        o = ok(self, "dockerfile-lint", gen)
        self.assertIn("No problems", o)

    def test_image_parse(self):
        o = ok(self, "image-parse", "nginx")
        self.assertIn("docker.io", o)
        self.assertIn("library/nginx", o)
        self.assertIn("ghcr.io", ok(self, "image-parse", "ghcr.io/org/api:1.4.2"))
        self.assertIn("localhost:5000", ok(self, "image-parse", "localhost:5000/app@sha256:" + "a" * 64))
        run("image-parse", "UPPER/Case")

    def test_compose(self):
        f = self.file("compose.yml", "services:\n  db:\n    image: postgres\n    ports: ['5432:5432']\n"
                      "    environment:\n      POSTGRES_PASSWORD: secret\n  web:\n    image: nginx:1.27\n"
                      "    restart: always\n    ports: ['5432:80']\n    healthcheck: {test: ['CMD','true']}\n")
        o = ok(self, "compose-lint", f, code=1)
        for text in ("no tag", "plain text", "127.0.0.1", "also used by db", "no restart"):
            self.assertIn(text, o)

    def test_run2compose(self):
        o = ok(self, "run2compose", "docker run -d --name web -p 8080:80 -e TZ=UTC -v data:/data "
                                    "--restart always nginx:1.27 nginx -g 'daemon off;'")
        import yaml
        d = yaml.safe_load(o)
        svc = d["services"]["web"]
        self.assertEqual(svc["image"], "nginx:1.27")
        self.assertEqual(svc["ports"], ["8080:80"])
        self.assertEqual(svc["environment"], {"TZ": "UTC"})
        self.assertEqual(svc["command"], ["nginx", "-g", "daemon off;"])
        self.assertIn("data", d["volumes"])

    def test_generators(self):
        self.assertIn("node_modules", ok(self, "dockerignore-gen", "node"))
        for lang in ("python", "node", "go", "static"):
            self.assertIn("FROM", ok(self, "dockerfile-gen", lang))
        self.assertIn("compose", ok(self, "docker-cheats", "compose"))

    def test_docker_clean(self):
        c, o, e = run("docker-clean")
        if c == 0:
            self.assertIn("Would remove", o)
        else:
            self.assertEqual(c, 2)  # no docker or no daemon here: clean error


# ---------------------------------------------------------------- kubernetes

DEPLOY = """apiVersion: apps/v1
kind: Deployment
metadata: {name: api}
spec:
  replicas: 3
  template:
    spec:
      containers:
        - name: api
          image: ghcr.io/me/api:1.0
          resources:
            requests: {cpu: 250m, memory: 256Mi}
            limits: {cpu: "1", memory: 512Mi}
        - name: proxy
          image: envoy
          env: [{name: API_TOKEN, value: abc}]
"""


class K8s(Tmp):
    def test_units_capacity(self):
        o = ok(self, "k8s-units", "-c", "250m", "-m", "768Mi", "-r", "6")
        self.assertIn("1.5 cores", o)
        self.assertIn("4.50 GiB", o)
        o = ok(self, "k8s-capacity", "--node-cpu", "4", "--node-memory", "16Gi", "--pod-cpu", "250m",
               "--pod-memory", "512Mi", "--nodes", "3")
        has(self, "Fit by CPU     14", o)
        self.assertIn("Pods on 3 nodes", o)

    def test_generators_parse(self):
        import yaml
        docs = list(yaml.safe_load_all(ok(self, "k8s-deploy-gen", "api", "ghcr.io/me/api:1.2.0", "-r", "3")))
        self.assertEqual([d["kind"] for d in docs], ["Deployment", "Service"])
        self.assertEqual(docs[0]["spec"]["replicas"], 3)
        gen = self.file("gen.yaml", ok(self, "k8s-deploy-gen", "api", "ghcr.io/me/api:1.2.0"))
        self.assertIn("No problems", ok(self, "k8s-lint", gen))
        for argv in (["k8s-cronjob-gen", "backup", "alpine:3.20", "0 2 * * *", "--cmd", "sh -c 'echo hi'"],
                     ["k8s-ingress-gen", "api", "api.example.com", "api-svc"],
                     ["k8s-hpa-gen", "api", "--min", "3", "--max", "20", "--memory", "80"],
                     ["k8s-configmap", "cfg", "A=1", "B=two"],
                     ["k8s-netpol-gen", "-n", "shop", "--allow", "web", "api", "8080"]):
            for d in yaml.safe_load_all(ok(self, *argv)):
                self.assertIn("kind", d)
        ok(self, "k8s-hpa-gen", "api", "--min", "5", "--max", "2", code=2)
        ok(self, "k8s-cronjob-gen", "x", "img:1", "bad cron", code=2)

    def test_secrets(self):
        import yaml
        sec = ok(self, "k8s-secret", "db", "USER=app", "PASS=s3cr=t")
        d = yaml.safe_load(sec)
        self.assertEqual(d["data"]["USER"], "YXBw")
        o = ok(self, "k8s-secret-decode", stdin=sec)
        self.assertIn("PASS=s3cr=t", o)
        js = json.dumps({"kind": "Secret", "metadata": {"name": "x"}, "data": {"K": "dg=="}})
        self.assertIn("K=v", ok(self, "k8s-secret-decode", stdin=js))

    def test_lint_resources_images(self):
        f = self.file("d.yaml", DEPLOY)
        o = ok(self, "k8s-lint", f, code=1)
        for text in ("pin an image tag (now 'envoy')", "no resource requests", "API_TOKEN", "runAsNonRoot",
                     "no readinessProbe"):
            self.assertIn(text, o)
        o = ok(self, "k8s-resources", f)
        self.assertIn("750m", o)  # 3 x 250m
        self.assertIn("1.50Gi", ok(self, "k8s-resources", f))
        o = ok(self, "k8s-images", f)
        self.assertIn("envoy", o)
        self.assertIn("rollout", ok(self, "kubectl-cheats", "rollout"))


# ---------------------------------------------------------------- git and CI

def _git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t"})


class Git(Tmp):
    def test_commit_lint_semver(self):
        ok(self, "commit-lint", "feat(api): add health endpoint")
        o = ok(self, "commit-lint", "Fixed stuff.", code=1)
        self.assertIn("type(scope)", o)
        self.assertEqual(ok(self, "semver", "1.4.2", "1.10.0").strip(), "1.4.2 < 1.10.0")
        self.assertEqual(ok(self, "semver", "2.0.0-rc.1", "2.0.0").strip(), "2.0.0-rc.1 < 2.0.0")
        self.assertEqual(ok(self, "semver", "1.10.0", "1.2.0", "1.2.0-beta").split(), ["1.2.0-beta", "1.2.0", "1.10.0"])
        has(self, "Next minor  v1.5.0", ok(self, "semver", "v1.4.2"))

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_repo_tools(self):
        d = self.dir
        _git(d, "init", "-q", "-b", "main")
        for i, msg in enumerate(["feat: first", "fix(api): bug", "chore: tidy", "feat!: drop v1"]):
            self.file(f"f{i}.txt", str(i))
            _git(d, "add", ".")
            _git(d, "commit", "-q", "-m", msg)
            if i == 0:
                _git(d, "tag", "v1.0.0")
        o = ok(self, "changelog", "-C", d)
        self.assertIn("since v1.0.0", o)
        self.assertIn("### Breaking changes", o)
        self.assertIn("- bug (api)", o)
        self.assertTrue(ok(self, "git-version", "-C", d).startswith("1.0.0-dev.3+"))
        self.assertIn("No branches older", ok(self, "stale-branches", "-C", d))
        cwd = os.getcwd()
        os.chdir(d)
        try:
            self.assertIn("ok", ok(self, "commit-lint", "--range", "v1.0.0..HEAD"))
        finally:
            os.chdir(cwd)

    def test_generators(self):
        self.assertIn(".terraform/", ok(self, "gitignore-gen", "python", "terraform"))
        import yaml
        for kind in ("python", "node", "docker", "terraform"):
            self.assertIn("jobs", yaml.safe_load(ok(self, "gha-gen", kind)))
        self.assertEqual(ok(self, "branch-name", "Fix: nginx 502 on /api upload", "-t", "fix", "-k", "ops-142").strip(),
                         "fix/OPS-142-fix-nginx-502-on-api-upload")
        self.assertIn("reflog", ok(self, "git-cheats", "lost"))

    def test_secret_scan(self):
        self.file("app/config.py", 'AWS_KEY = "AKIA' + "ABCDEFGHIJKLMNOP" + '"\npassword = "' + "correcthorse" + '"\n')
        self.file("app/ok.py", "print('hello')\n")
        o = ok(self, "secret-scan", self.dir, code=1)
        self.assertIn("AWS access key", o)
        self.assertIn("Assigned secret", o)
        self.assertNotIn("ABCDEFGHIJKLMNOP", o)  # masked
        os.remove(os.path.join(self.dir, "app/config.py"))
        ok(self, "secret-scan", self.dir)


# ---------------------------------------------------------------- linux

class Linux(Tmp):
    def test_chmod(self):
        o = ok(self, "chmod", "640")
        self.assertIn("rw-r-----", o)
        has(self, "Others    nothing", o)
        self.assertIn("2755", ok(self, "chmod", "rwxr-sr-x"))
        self.assertIn("1777", ok(self, "chmod", "rwxrwxrwt"))
        ok(self, "chmod", "999", code=2)

    def test_disk(self):
        self.file("a/big.bin", "x" * 5000)
        self.file("b/small.txt", "y")
        o = ok(self, "du-top", self.dir)
        self.assertLess(o.index(" a"), o.index(" b"))
        self.assertIn("big.bin", ok(self, "big-files", self.dir, "-n", "1"))

    def test_system(self):
        self.assertIn("CPUs", ok(self, "sysinfo"))
        if os.path.isdir("/proc"):
            self.assertIn("PID", ok(self, "proc-top", "-n", "3"))

    def test_logs(self):
        log = ("2026-12-29 10:00:01 ERROR db timeout after 3000 ms\n2026-12-29 10:00:05 ERROR db timeout after 3100 ms\n"
               "2026-12-29 10:00:09 WARN slow query\n2026-12-29 10:01:00 INFO ok\n")
        o = ok(self, "log-errors", "-", stdin=log)
        self.assertIn("2 ERROR", o)
        self.assertIn("     2  ERROR db timeout after # ms", o)
        acc = ('1.2.3.4 - - [29/Dec/2026:10:00:00 +0300] "GET /api/x?y=1 HTTP/1.1" 200 512 "-" "curl"\n'
               '1.2.3.4 - - [29/Dec/2026:10:00:01 +0300] "GET /api/x HTTP/1.1" 502 0 "-" "curl"\n'
               '5.6.7.8 - - [29/Dec/2026:10:00:02 +0300] "POST /login HTTP/1.1" 404 10 "-" "x"\n')
        o = ok(self, "access-log-stats", "-", stdin=acc)
        self.assertIn("3 requests", o)
        self.assertIn("502 /api/x", o)
        self.assertIn("33.33% server errors", o)

    def test_generators(self):
        self.assertIn("proxy_pass http://127.0.0.1:8000;", ok(self, "nginx-gen", "api.example.com", "127.0.0.1:8000"))
        self.assertIn("listen 443 ssl", ok(self, "nginx-gen", "a.b", "x:1"))
        self.assertNotIn("443", ok(self, "nginx-gen", "a.b", "x:1", "--no-tls"))
        self.assertIn("ExecStart=/opt/x/run --port 1", ok(self, "systemd-gen", "x", "/opt/x/run --port 1"))
        self.assertIn("ProxyJump bastion", ok(self, "ssh-config-gen", "db", "10.0.3.15", "-j", "bastion"))

    def test_password_bytes(self):
        pws = ok(self, "password", "-n", "5", "-l", "20").split()
        self.assertEqual(len(pws), 5)
        self.assertTrue(all(len(p) == 20 for p in pws))
        self.assertEqual(len(ok(self, "password", "-k", "hex", "-l", "64").strip()), 64)
        self.assertEqual(ok(self, "password", "-k", "words", "-l", "5").count("-"), 5)
        o = ok(self, "bytes", "1GiB")
        self.assertIn("1,073,741,824", o)
        has(self, "GB         1.074", o)
        ok(self, "bytes", "12 parsecs", code=2)

    def test_env_check(self):
        ex = self.file(".env.example", "DB_URL=\nAPI_KEY=\n")
        good = self.file(".env", "DB_URL=postgres://x\nAPI_KEY=abc\n")
        bad = self.file(".env.bad", "DB_URL=\n")
        self.assertIn("2 of 2 set", ok(self, "env-check", "-f", ex, "--env-file", good))
        o = ok(self, "env-check", "-f", ex, "--env-file", bad, code=1)
        self.assertIn("missing: API_KEY", o)
        self.assertIn("empty:   DB_URL", o)
        self.assertIn("journalctl", ok(self, "linux-cheats", "log"))


# ---------------------------------------------------------------- cloud

class Cloud(Tmp):
    def test_sla_budget(self):
        o = ok(self, "sla", "99.9")
        self.assertIn("43m 50s", o)  # per month
        self.assertIn("8h 45m 57s", o)  # per year
        self.assertIn("99.7003%", ok(self, "sla", "99.9", "--chain", "3"))
        self.assertIn("99.4524%", ok(self, "sla", "4h", "--downtime"))
        o = ok(self, "error-budget", "--slo", "99.9", "--total", "1000000", "--failed", "500", "--elapsed", "10")
        self.assertIn("50.0%", o)
        self.assertIn("0.50x", o)
        ok(self, "error-budget", "--slo", "99.9", "--total", "1000", "--failed", "5", code=1)

    def test_costs(self):
        o = ok(self, "cloud-cost", "--hourly", "0.1", "--count", "2", "--storage-gb", "100", "--egress-gb", "10")
        self.assertIn("146.00", o)
        self.assertIn("8.00", o)
        has(self, "Total / month       154.90", o)
        o = ok(self, "transfer-time", "1TB", "1Gbps", "--efficiency", "100")
        self.assertIn("2h 13m 20s", o)
        ok(self, "transfer-time", "1TB", "fast", code=2)

    def test_aws(self):
        o = ok(self, "aws-arn", "arn:aws:iam::123456789012:role/deploy")
        self.assertIn("(global)", o)
        self.assertIn("deploy", o)
        self.assertIn("Cape Town", ok(self, "aws-regions", "africa"))
        p = json.loads(ok(self, "iam-policy-gen", "my-backups", "-a", "write", "--prefix", "db/"))
        self.assertEqual(p["Statement"][1]["Resource"], "arn:aws:s3:::my-backups/db/*")
        self.assertIn("s3 sync", ok(self, "aws-cheats", "sync"))

    def test_terraform(self):
        self.file("infra/variables.tf", 'variable "region" {\n  type = string\n  default = "eu-west-1"\n}\n'
                  'variable "db_password" {\n  description = "DB password"\n  type = string\n  sensitive = true\n}\n')
        o = ok(self, "tf-vars-gen", os.path.join(self.dir, "infra"))
        self.assertIn('db_password = ""   # required', o)
        self.assertIn("# region = \"eu-west-1\"   # default", o)
        o = ok(self, "tf-module-gen", "vpc", "-o", self.dir)
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "vpc", "main.tf")))
        ok(self, "tf-module-gen", "vpc", "-o", self.dir, code=2)
        self.assertIn("state", ok(self, "tf-cheats", "state"))

    def test_math(self):
        o = ok(self, "backoff", "-b", "1", "-n", "4", "--jitter", "none")
        self.assertIn("8.00s", o)
        self.assertIn("15.00s", o)
        o = ok(self, "capacity", "--rps", "1200", "--latency", "85", "--per-instance", "40")
        self.assertIn("102.0 requests", o)
        has(self, "Instances needed   4", o)
        o = ok(self, "percentile", "-", stdin="\n".join(str(i) for i in range(1, 101)))
        has(self, "p50     50.5", o)
        has(self, "p99     99.01", o)


class Inputs(Tmp):
    def test_missing_files_are_errors_not_content(self):
        for argv in (["json-fmt", "missing.json"], ["yaml2json", "deploy.yaml"], ["env2json", ".env"],
                     ["k8s-lint", "k8s/none.yaml"], ["dockerfile-lint", os.path.join(self.dir, "Dockerfile")],
                     ["compose-lint", "nope.yml"], ["access-log-stats", "/no/such/access.log"]):
            c, _, e = run(*argv)
            self.assertEqual(c, 2, argv)
            self.assertIn("file not found", e)
        # literal values still work
        self.assertIn('"a": 1', ok(self, "json-fmt", '{"a":1}'))


class ZCoverage(unittest.TestCase):
    def test_zz_every_tool_is_tested_and_listed(self):
        self.assertEqual(len(TOOLS), 100)
        listing = io.StringIO()
        with contextlib.redirect_stdout(listing):
            main(["list"])
        self.assertTrue(listing.getvalue().startswith("100 tools"))
        missing = sorted(set(TOOLS) - TESTED - {"tls-cert", "tls-expiry"})
        self.assertEqual(missing, [], f"tools without a test: {missing}")
        for name in TOOLS:
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
                main([name, "-h"])
            self.assertEqual(cm.exception.code, 0, name)


if __name__ == "__main__":
    unittest.main()
