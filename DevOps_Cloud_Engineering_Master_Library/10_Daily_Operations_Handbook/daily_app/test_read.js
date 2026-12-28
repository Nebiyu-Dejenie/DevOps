const R = require("./read.js"), W = require("./work.js"), B = require("./books.js"), C = require("./cases_read.json"), fs = require("fs"); let n = 0, bad = 0; const ok = (k, c, x) => { n++; if (!c) { bad++; console.log("FAIL", k, x === undefined ? "" : JSON.stringify(x).slice(0, 400)); } }, eq = (k, a, b) => ok(k, JSON.stringify(a) === JSON.stringify(b), a);
// plans from PostgreSQL 16
const want = [["Reads the whole table t and throws away 399,999 rows"], ["throws away 400,000 rows"], ["Sorts on disk: 15 MB"], ["Runs the inner step 100,000 times", "Index only, but 100,000 visits"], ["Expected 1 rows, came 4,001"], ["Only the plan, nothing was measured"], [], ["throws away 100,000 rows"], ["Expected 42 rows, came 4,000"], ["compares 29,999,975 pairs for nothing"]];
C.plans.forEach((t, i) => { const e = R.explain(t); ok("plan kind " + i, R.kind(t) === "explain"); ok("plan " + i, e && e.nodes.length > 0); for (const w of want[i]) ok(`plan ${i}: ${w}`, e.f.some(f => f.x.includes(w)), e.f.map(f => f.x)); if (e.exec) ok("shares " + i, e.nodes.reduce((a, x) => a + x.self, 0) <= e.exec * 1.1, e.nodes.map(x => x.self)); });
eq("no plan", R.explain("hello"), null); eq("broken plan", R.explain('[{"Plan":{'), null);
// server check: healthy from containers, then a server with everything wrong
for (const k in C.look) { const l = R.look(C.look[k]); ok("look " + k, l && !l.cut && l.f.some(f => /^Memory/.test(f.x)) && l.f.some(f => /^Load/.test(f.x)) && R.kind(C.look[k]) === "look"); }
const sick = `=== time
2026-12-28 10:00:00 UTC
=== up
1200.5 900.1
18.20 9.10 4.00 5/900 1234
=== cpus
4
=== mem
MemTotal:       16000000 kB
MemAvailable:     500000 kB
SwapTotal:       4000000 kB
SwapFree:         400000 kB
=== pressure
/proc/pressure/io:some avg10=55.00 avg60=44.10 avg300=20.00 total=1
/proc/pressure/cpu:some avg10=5.00 avg60=4.10 avg300=2.00 total=1
=== disk
Filesystem     Type 1024-blocks      Used Available Capacity Mounted on
/dev/sda1      ext4    50000000  48500000    900000      99% /
/dev/sdb1      xfs   1000000000 850000000 150000000      85% /data one
nas:/x         nfs4  1000000000 100000000 900000000      10% /mnt
=== inode
/dev/sdb1      1000000   970000     30000   97% /data one
=== readonly
/var/lib/app
=== failed
● nginx.service loaded failed failed A web server
=== stuck
      6 D backup
     40 Z worker
=== files
90000	0	100000
=== conntrack
250000
262144
=== tcp
ListenOverflows 12
ListenDrops 12
=== oom
2026-12-27T10:00:00 host kernel: Out of memory: Killed process 1 (java)
=== errors
     90 disk I/O error
      2 other
=== clock
NTPSynchronized=no
=== reboot
/var/run/reboot-required`;
const l = R.look(sick), has = (k, v) => ok(k, l.f.some(f => f.l === v && f.x.includes(k)), l.f.map(f => [f.l, f.x])); for (const k of ["Load 18.2 on 4 CPUs", "Restarted 20 minutes ago", "(3%)", "Waiting for io: 44.10%", "Disk /: 99% full", "/data one: 97% of the file numbers", "/var/lib/app is read-only", "Service failed: nginx.service", "6 × backup", "Open files: 90000 of 100000", "firewall 95% full", "The kernel stopped a program"]) has(k, 2); for (const k of ["The load is rising", "Swap 90%", "Disk /data one: 85%", "40 dead children", "12 connections were refused", "92 error messages", "The clock is not", "A restart is necessary"]) has(k, 1); has("Fullest other disk /mnt: 10%", 0); ok("cut", l.cut); eq("not a check", R.look("hello"), null); ok("cpu wait is normal", !l.f.some(f => /Waiting for cpu/.test(f.x)));
ok("script only reads", !/\b(rm|mv|dd|kill|sudo|tee|sed -i|mkfs|mount|chmod)\b|>\s*(?!\/dev\/null)[\w\/]/.test(R.LOOK.replace(/2>\/dev\/null|oom-kill/g, ""))); eq("script file", fs.readFileSync(__dirname + "/../ops_tool/look.sh", "utf8"), "#!/bin/sh\n# Reads the state of a Linux server. It changes nothing and needs no root. Paste the output into the page Desk of the app.\n" + R.LOOK + "\n");
// certificates
const now = new Date("2027-01-01T00:00:00Z"), ct = k => R.cert(C.certs[k]).c[0]; eq("rsa", [ct("a").key, ct("b").key, ct("c").key, ct("e").key, ct("l").key], ["RSA 2048 bit", "RSA 1024 bit", "RSA 3072 bit", "EC P-256", "Ed25519"]); eq("san", ct("a").san, ["a.example.com", "*.lab.test", "10.0.0.5", "fd00:0000:0000:0000:0000:0000:0000:0005"]); const ad = (t, d = now) => R.certAdvice(R.cert(t).c, d).map(x => x[1]).join("\n"); ok("days", /a\.example\.com: 26 days left/.test(ad(C.certs.a)), ad(C.certs.a)); ok("short key", /1024 bit is too short/.test(ad(C.certs.b))); ok("expired", /expired/.test(ad(C.certs.a, new Date("2028-01-01")))); ok("early", /not valid yet/.test(ad(C.certs.a, new Date("2026-01-01")))); ok("no san", /Subject Alternative/.test(ad(C.certs.l))); ok("chain good", !/did not sign/.test(ad(C.certs.l + C.certs.e))); ok("chain bad", /did not sign/.test(ad(C.certs.l + C.certs.a))); ok("private", /PRIVATE KEY/.test(R.cert("-----BEGIN PRIVATE " + "KEY-----\nx").bad)); ok("cut cert", R.cert(C.certs.a.replace(/.{300}\n?-----END/s, "\n-----END")).c[0].bad); eq("openssl text", R.cert("subject=CN = x\nnotAfter=Jan  5 10:00:00 2027 GMT").c[0].to.toISOString(), "2027-01-05T10:00:00.000Z");
// lists and money
const M = s => { const v = R.money(s); return v === null ? null : R.show(v); }; eq("money", ["1,234.50", "1.234,50", "1 234,5", "(5.00)", "ETB 20", "20 ETB", "-3", "TX001", "12,345", "1.5.2", "$9.99", "12abc", "0.1"].map(M), ["1,234.50", "1,234.50", "1,234.50", "-5.00", "20.00", "20.00", "-3.00", null, "12,345.00", null, "9.99", null, "0.10"]);
let r = R.compare("ref,amount\nA1,10.00\nA2,5.50\nA2,5.50\nA3,7\n,3\nA9,x", "amount;id\n10,00;A1\n5,50;A2\n8,00;A4"); eq("compare", [r.onlyA.map(x => x[0]), r.onlyB.map(x => x[0]), r.diff.map(x => x[0]), r.dupA, r.badA, r.ok], [["A3", "A9"], ["A4"], ["A2"], [["A2", 2]], [" | 3", "A9: x"], true]); r = R.compare("web-01\ndb-01\nold-9", "db-01\nweb-01\nnew-1"); eq("names", [r.onlyA.map(x => x[0]), r.onlyB.map(x => x[0]), r.amount], [["old-9"], ["new-1"], false]); eq("cents", R.show(R.compare("id,amount\n" + [...Array(1000)].map((_, i) => i + "x,0.10").join("\n"), "id,amount\n1x,0.1").sa), "100.00");
// commands and runbooks
eq("quote", ["ok/a", "a b", "it's", "-rf", "$(id)"].map(R.Q), ["ok/a", "'a b'", "'it'\\''s'", "'-rf'", "'$(id)'"]); for (const k in R.BUILD) ok("build " + k, R.BUILD[k][2](Object.fromEntries(R.BUILD[k][1].map(f => [f[0], f[2]]))).length > 10);
for (const b of B) { const o = W.book(b); ok(o.t, o.when && o.steps.length > 5); for (const s of o.steps) if (s.c) { const f = W.fill(s.c, {}); ok(s.c, !f.bad.length && !f.miss.length, f); } }
eq("fill", [W.fill("df {{P}}", { P: "/a;id" }).bad, W.fill("df {{P}}", { P: "-x" }).bad, W.fill("j '{{P}}'", { P: "1 hour ago" }).x, W.fill("j '{{P}}'", { P: "a' ; id" }).bad, W.fill("df {{P}}", {}).miss, W.fill("docker ps --format '{{.Names}}'", {}).x], [["P"], ["P"], "j '1 hour ago'", ["P"], ["P"], "docker ps --format '{{.Names}}'"]); eq("book", W.book("# T\nwhen: x\n1. a\n$ c\n$ d {{H=1}}\n= e\n= f"), { t: "T", when: "x", steps: [{ x: "a", c: "c" }, { x: "", c: "d {{H=1}}", e: "e f" }], vars: { H: "1" } });
// decode
const d = s => Object.fromEntries(R.decode(s)); ok("jwt", /EXPIRED/.test(d("eyJhbGciOiJub25lIn0.eyJleHAiOjE3MDAwMDAwMDB9.")["Valid until"])); eq("b64", d("aGVsbG8gd29ybGQ=")["Base64, decoded (this is no encryption)"], "hello world"); eq("url", d("a%20b%C3%A9")["Web address, decoded"], "a bé"); eq("hex", d("0A000005")["Hexadecimal as address"], "10.0.0.5");
// long input must not block the page
for (const [k, f, x] of [["look", R.look, "=== disk\n" + "a ".repeat(2e5)], ["explain", R.explain, "Seq Scan on t  (cost=0.00..1.00 rows=1 width=1)\n" + "  ->  x ".repeat(6e4)], ["cert", R.cert, "-----BEGIN CERTIFICATE-----" + "A".repeat(4e5)], ["decode", R.decode, "a".repeat(2e5)], ["two", x => R.compare(x, x), "a,b\n" + "1,2\n".repeat(8e4)], ["capture", x => W.parse(x), "every ".repeat(3e4)], ["money", R.money, "1,".repeat(1e5)], ["kind", R.kind, "(cost=1..".repeat(4e4)]]) { const t = Date.now(); f(x); ok("speed " + k, Date.now() - t < 1500, Date.now() - t); }
console.log(`${n - bad} of ${n} passed`); process.exit(bad ? 1 : 0);
