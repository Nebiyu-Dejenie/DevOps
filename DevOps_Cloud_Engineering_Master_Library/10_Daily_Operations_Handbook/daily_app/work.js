// Planning and tracking. Pure functions without the page, tested by test_work.js.
const WORK = (() => {
const pad = n => String(n).padStart(2, "0"), key = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const at = k => { const [y, m, d] = k.split("-").map(Number); return new Date(y, m - 1, d); }, plus = (k, n) => { const d = at(k); return key(new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)); };
const days = (a, b) => Math.round((Date.UTC(...b.split("-").map((x, i) => i === 1 ? x - 1 : +x)) - Date.UTC(...a.split("-").map((x, i) => i === 1 ? x - 1 : +x))) / 864e5);
const DAY = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"], MONTH = "jan feb mar apr may jun jul aug sep oct nov dec".split(" ");
const real = (y, m, d) => { const x = new Date(y, m - 1, d); return x.getMonth() === m - 1 && x.getDate() === d ? key(x) : null; };

// ---------- 1. One line becomes a task ----------
// "Renew the test certificate friday 14:00 ~45m !1 @network #portal every month"
function parse(text, now = new Date()) {
  let t = " " + text.replace(/\s+/g, " ").trim() + " "; const o = {}, k = key(now);
  const take = (r, f) => { const m = t.match(r); if (!m) return false; const v = f(m); if (v === null || v === undefined) return false; t = t.replace(m[0], " "); return true; };
  take(/\s!([1-3])(?=\s)/, m => o.pr = +m[1]); if (/\b(urgent|asap|immediately)\b/i.test(t)) o.pr ??= 1;
  take(/\s~\s?(\d+(?:[.,]\d+)?)\s?(m|min|mins|minutes|h|hr|hours?|d|days?)(?:\s?(\d{1,2})\s?m?)?(?=\s)/i, m => { const n = parseFloat(m[1].replace(",", ".")), u = m[2][0].toLowerCase(); const v = Math.round(n * (u === "h" ? 60 : u === "d" ? 360 : 1)) + (u === "h" && m[3] ? +m[3] : 0); return v > 0 ? o.est = v : null; });
  take(/\s@([\p{L}\p{N}][\p{L}\p{N}._-]*)(?=\s)/u, m => o.who = m[1].replace(/_/g, " ")); take(/\s#([\p{L}][\p{L}\p{N}_-]*)(?=\s)/u, m => o.pj = m[1].toLowerCase());
  t = t.replace(/\((every [^)]*)\)/i, "$1"); take(/\s(daily|weekly|monthly|quarterly|yearly)(?=\s*$)/i, m => o.rep = m[1][0].toLowerCase());
  take(/\severy (day|week|month|quarter|3 months|6 months|half year|year)(?=\s)/i, m => o.rep = { day: "d", week: "w", month: "m", quarter: "q", "3 months": "q", "6 months": "h", "half year": "h", year: "y" }[m[1].toLowerCase()]);
  take(new RegExp(`\\severy (${DAY.join("|")})(?=\\s)`, "i"), m => { const w = DAY.indexOf(m[1].toLowerCase()); o.rep = "w"; return o.due = plus(k, (w - now.getDay() + 7) % 7 || 7); });
  const P = "(?:\\s(?:on|by|until|till|before|due|for))?";
  const dated = o.due || take(new RegExp(P + "\\s(\\d{1,2})\\.(\\d{1,2})\\.(\\d{4})(?=\\s)", "i"), m => { const d = real(+m[3], +m[2], +m[1]); return d ? o.due = d : null; }) || take(new RegExp(P + "\\s(\\d{4})-(\\d\\d)-(\\d\\d)(?=\\s)", "i"), m => { const d = real(+m[1], +m[2], +m[3]); return d ? o.due = d : null; })
    || take(new RegExp(P + `\\s(\\d{1,2})(?:st|nd|rd|th)? (${MONTH.join("|")})[a-z]*\\.?(?: (\\d{4}))?(?=\\s)`, "i"), m => near(+m[1], MONTH.indexOf(m[2].toLowerCase()) + 1, m[3]))
    || take(new RegExp(P + `\\s(${MONTH.join("|")})[a-z]*\\.? (\\d{1,2})(?:st|nd|rd|th)?(?:,? (\\d{4}))?(?=\\s)`, "i"), m => near(+m[2], MONTH.indexOf(m[1].toLowerCase()) + 1, m[3]))
    || take(new RegExp(P + "\\s(today|tonight|tomorrow)(?=\\s)", "i"), m => o.due = plus(k, /tom/i.test(m[1]) ? 1 : 0))
    || take(/\sin (\d{1,3}|a|one|two|three) (day|week|month)s?(?=\s)/i, m => { const n = { a: 1, one: 1, two: 2, three: 3 }[m[1].toLowerCase()] || +m[1]; return o.due = m[2].toLowerCase() === "month" ? month(k, n) : plus(k, n * (/week/i.test(m[2]) ? 7 : 1)); })
    || take(new RegExp(P + "\\s(?:the )?end of (?:the |this )?(week|month|year)(?=\\s)", "i"), m => o.due = /week/i.test(m[1]) ? plus(k, (5 - now.getDay() + 7) % 7) : /month/i.test(m[1]) ? key(new Date(now.getFullYear(), now.getMonth() + 1, 0)) : now.getFullYear() + "-12-31")
    || take(new RegExp(P + "\\snext week(?=\\s)", "i"), () => o.due = plus(k, (1 - now.getDay() + 7) % 7 || 7))
    || take(new RegExp(`\\s(?:on|by|until|till|before|due|next|this) (?:next |this )?(${DAY.map(d => d + "|" + d.slice(0, 3)).join("|")})(?=\\s)|(?<!\\b(?:of|since|from|last|the))\\s(${DAY.join("|")})(?=\\s*(?:(?:at )?\\d{1,2}(?::\\d\\d|\\s?[ap]m))?\\s*$)`, "i"), m => { const w = DAY.findIndex(d => d.startsWith((m[1] || m[2]).toLowerCase())); return o.due = plus(k, (w - now.getDay() + 7) % 7 || 7); });
  function near(d, m, y) { if (y) return o.due = real(+y, m, d); let v = real(now.getFullYear(), m, d); if (v && v < k) v = real(now.getFullYear() + 1, m, d); return v ? o.due = v : null; }
  const clock = (h, m, ap) => { h = +h; if (ap) { if (h < 1 || h > 12) return null; h = h % 12 + (/p/i.test(ap) ? 12 : 0); } return h < 24 && +(m || 0) < 60 ? pad(h) + ":" + pad(+(m || 0)) : null; };
  if (o.due || dated || /\s(at|by|until|before) \d{1,2}(:\d\d|\s?[ap]m)\b/i.test(t)) { if (take(/\s(?:at |from )?(\d{1,2}):(\d\d) ?(?:-|–|to) ?(\d{1,2}):(\d\d)(?=\s)/i, m => { const a = clock(m[1], m[2]), b = clock(m[3], m[4]); if (!a || !b || b <= a || /move|change|instead/i.test(t)) return null; o.est ??= m[3] * 60 + +m[4] - m[1] * 60 - m[2]; return o.time = a; }) || take(/\s(?:at |by |until |before )?(\d{1,2}):(\d\d)\s?([ap]m)?(?=\s)/i, m => { const v = clock(m[1], m[2], m[3]); return v ? o.time = v : null; }) || take(/\s(?:at |by |until |before )?(\d{1,2})\s?([ap]m)(?=\s)/i, m => { const v = clock(m[1], 0, m[2]); return v ? o.time = v : null; })) o.due ??= k; }
  if (o.due && !o.time) take(/\sat ([7-9]|1\d|2[0-3])(?=[\s,.]*(?:$|(?:with|in|for|to)\s))/i, m => o.time = pad(+m[1]) + ":00");
  if (o.rep && !o.due) o.due = k;
  o.t = t.replace(/\s+/g, " ").replace(/\s+([,.;:])/g, "$1").trim().replace(/[\s,;:-]+$/, "") || text.trim(); o.k = kindOf(o.t); if (o.rep && o.k !== "incident") o.k = "routine"; return o;
}
function kindOf(t) {
  if (/^(please )?(send|write|prepare|create|check|review|make|call|ask|tell|read|learn|plan|document|test|order|book|answer|explain|compare|export|find|collect|draw|meet|discuss|help|teach|update the (?:document|list|report|page|plan))\b/i.test(t)) return "request";
  if (/\b(is|are|was) (down|dead|slow|full|offline|unreachable|not (?:working|reachable|available))\b|\bdown$|shows? (?:an? )?error|\breports? (?:wrong|errors?|problems?)\b|\bslowly\b|\b(outage|incident|alarm|crash(?:ed|es)?|cannot|can't|does not (?:work|start|answer)|doesn't work|not working|fail(?:s|ing|ed)?(?![ -]?over)|timeouts?|errors? (?:in|on|since|from))\b/i.test(t)) return "incident";
  if (/^(please )?(close|upgrade|update|patch|deploy|migrate|restart|reboot|install|replace|switch|move|renew|change|enable|disable|open port|open the port|add|remove|extend|resize|increase|roll ?back(?! plan)|configure)\b.*\b(server|service|cluster|database|db|node|switch|router|firewall|port|rule|certificate|version|release|disk|volume|memory|vm|production|prod|nginx|postgres\w*|kernel|os|system|kubernetes|rout\w+|vlan|config\w*)\b/i.test(t)) return "change";
  return /\b(project|rollout|implementation|new (?:site|platform|data cent(?:er|re)))\b/i.test(t) ? "project" : "request";
}
function month(k, n) { const [y, m, d] = k.split("-").map(Number), last = new Date(y, m + n, 0).getDate(); return key(new Date(y, m - 1 + n, Math.min(d, last))); }
// A pasted list, meeting notes or rows from Excel
function list(text, now) {
  const L = text.replace(/\r/g, "").split("\n").map(x => x.trimEnd()).filter(x => x.trim()); if (!L.length) return [];
  if (L[0].includes("\t")) { const h = L[0].toLowerCase().split("\t").map(x => x.trim()), c = r => h.findIndex(x => r.test(x)), ti = c(/^(task|title|summary|subject|name|description|action|item)/); if (ti >= 0) { const du = c(/due|deadline|date|until/), wh = c(/owner|who|assign|responsible/), pr = c(/^prio/); return L.slice(1).map(l => { const f = l.split("\t"), o = parse(f[ti] || "", now); if (du >= 0 && /^\d{4}-\d\d-\d\d/.test(f[du]?.trim())) o.due = f[du].trim().slice(0, 10); if (wh >= 0 && f[wh]?.trim()) o.who = f[wh].trim(); if (pr >= 0) { const p = /^(1|p1|high|critical|urgent)/i.test(f[pr]) ? 1 : /^(3|p3|low)/i.test(f[pr]) ? 3 : 2; o.pr = p; } return o; }).filter(o => o.t); } }
  const mark = /^\s*(?:[-*•–]|\d+[.)]|\[[ x]?\]|(?:action|todo|to do|ai|task)\s*:)\s*/i, some = L.some(l => mark.test(l));
  return L.filter(l => !some || mark.test(l)).filter(l => !/^\s*(?:[-*•–]\s*)?\[x\]/i.test(l)).map(l => { let x = l; for (let i = 0; i < 3; i++) x = x.replace(mark, ""); return parse(x, now); }).filter(o => o.t.length > 2).slice(0, 100);
}

// ---------- 2. What first? The reasons are always shown ----------
function rank(t, k) {
  let n = 0; const w = [], add = (p, x) => { n += p; if (x) w.push(x); };
  if (t.top === k) add(200, "your choice"); if (t.k === "incident") add(100); if (t.run) add(60, "you work on it");
  if (t.due) { const d = days(k, t.due); if (d < 0) add(62 + Math.min(20, -d), `${-d} day${d < -1 ? "s" : ""} late`); else if (d === 0) add(60, t.time ? "today " + t.time : "today"); else if (d === 1) add(28, "tomorrow"); else if (d <= 7) add(18 - d, `in ${d} days`); }
  if (+t.pr === 1) add(35, "important"); if (+t.pr === 3) add(-10); const n0 = (t.steps || []).filter(s => s.d).length; if (n0 && n0 < t.steps.length) add(10, "already begun"); if (t.est && t.est <= 15) add(6, "short");
  const age = t.at ? days(key(new Date(t.at)), k) : 0; if (age > 14 && !t.due) add(Math.min(15, age / 7), `open for ${age} days`); if (t.s === "wait") add(-40); return { n, w };
}
const spent = (t, now = Date.now()) => (+t.sp || 0) + (t.run ? Math.max(0, (now - new Date(t.run)) / 6e4) : 0);
// How wrong are my estimates? Median of real time divided by estimate, from finished tasks
const med = a => { if (!a.length) return null; a = [...a].sort((x, y) => x - y); const i = a.length >> 1; return a.length % 2 ? a[i] : (a[i - 1] + a[i]) / 2; };
function factor(all, kind) { const f = all.filter(t => t.s === "done" && +t.est > 0 && +t.sp > 0), own = f.filter(t => t.k === kind), u = own.length >= 3 ? own : f; return u.length >= 3 ? { f: Math.min(5, Math.max(.3, med(u.map(t => t.sp / t.est)))), n: u.length, own: u === own } : { f: 1, n: u.length, own: false }; }
const GUESS = { request: 30, incident: 60, change: 90, routine: 20, project: 60 };
const need = (t, all) => { const e = +t.est || 0, left = Math.max(0, (e || GUESS[t.k] || 30) * (e ? factor(all, t.k).f : 1) - spent(t)); return Math.max(5, Math.round(left / 5) * 5); };
// Fill the hours of today, keep a reserve for interruptions
function plan(all, k, minutes, reserve = 30) {
  const room = Math.round(minutes * (1 - reserve / 100)), in_ = [], out = []; let used = 0;
  const c = all.filter(t => t.s === "open" && t.no !== k && !(t.k === "routine" && t.due > k)).map(t => ({ t, ...rank(t, k), min: need(t, all) })).sort((a, b) => b.n - a.n || a.min - b.min);
  const must = x => x.t.due && x.t.due <= k || x.t.k === "incident"; let full = false; // when a due task finds no place, no other task may take the rest
  for (const x of c) if (full && !must(x)) out.push(x); else if (used + x.min <= room || !in_.length) { in_.push(x); used += x.min; } else { out.push(x); full ||= must(x); }
  return { in: in_, out, used, room, must: out.filter(x => x.t.due && x.t.due <= k) };
}

// ---------- 3. What do the numbers say? ----------
const same = s => s.toLowerCase().replace(/\d+/g, "#").replace(/[^\p{L}#]+/gu, " ").trim();
function insight(all, k, span = 91) {
  const from = plus(k, -span + 1), done = all.filter(t => t.s === "done" && t.closed && key(new Date(t.closed)) >= from), open = all.filter(t => t.s !== "done"), real = open.filter(t => t.k !== "routine");
  const weeks = [...Array(8)].map((_, i) => { const e = plus(k, -7 * (7 - i)), a = plus(e, -6), n = all.filter(t => t.s === "done" && t.closed && key(new Date(t.closed)) >= a && key(new Date(t.closed)) <= e); return { to: e, n: n.length, in: all.filter(t => t.at && key(new Date(t.at)) >= a && key(new Date(t.at)) <= e).length }; });
  const kinds = {}; for (const t of done) { const x = kinds[t.k] ??= { n: 0, min: 0, d: [] }; x.n++; x.min += +t.sp || 0; x.d.push(Math.max(0, (new Date(t.closed) - new Date(t.at)) / 864e5)); } for (const x in kinds) kinds[x].d = med(kinds[x].d);
  const g = {}; for (const t of done) (g[same(t.t)] ??= []).push(t); const again = Object.values(g).filter(a => a.length >= 3).map(a => { const m = med(a.filter(t => t.sp > 0).map(t => +t.sp)); return { t: a[a.length - 1].t, n: a.length, min: m, year: m ? Math.round(a.length * 365 / span * m / 60) : null }; }).sort((a, b) => (b.year || 0) - (a.year || 0) || b.n - a.n);
  const age = real.map(t => ({ t, d: days(key(new Date(t.at)), k) })).sort((a, b) => b.d - a.d), pj = {}; for (const t of all) if (t.pj) { const x = pj[t.pj] ??= { done: 0, all: 0, min: 0, late: 0 }; x.all++; x.min += +t.sp || 0; if (t.s === "done") x.done++; else if (t.due && t.due < k) x.late++; }
  const late = done.filter(t => t.due), ok = late.filter(t => key(new Date(t.closed)) <= t.due).length;
  return { done: done.length, open: real.length, weeks, kinds, again, age, pj, promise: late.length ? [ok, late.length] : null, fac: factor(all), spent: done.reduce((a, t) => a + (+t.sp || 0), 0) };
}
// Outages inside a period, overlapping times are counted once
function outage(list, from, to) { const r = list.map(([a, b]) => [Math.max(+a, +from), Math.min(+b, +to)]).filter(([a, b]) => b > a).sort((a, b) => a[0] - b[0]); let sum = 0, end = -Infinity; for (const [a, b] of r) { sum += Math.max(0, b - Math.max(a, end)); end = Math.max(end, b); } const all = to - from; return { min: sum / 6e4, pct: all > 0 ? 100 * (1 - sum / all) : null, n: r.length }; }

// ---------- 4. Calendar (RFC 5545), Excel ----------
const icsText = s => String(s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n").replace(/[\u0000-\u001f\u007f]/g, "");
function fold(l) { const out = []; let b = "", n = 0; for (const c of l) { const s = new TextEncoder().encode(c).length; if (n + s > 74) { out.push(b); b = " "; n = 1; } b += c; n += s; } out.push(b); return out.join("\r\n"); }
// ev: {id, t, day, time?, min?, start?, end?, rep?, note?, alarm? (minutes before)}
function ics(ev, now = new Date()) {
  const Z = now.toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z", D = s => s.replace(/-/g, ""), T = (d, h) => D(d) + "T" + h.replace(":", "") + "00", RR = { d: "DAILY", w: "WEEKLY", m: "MONTHLY", q: "MONTHLY;INTERVAL=3", h: "MONTHLY;INTERVAL=6", y: "YEARLY" };
  const L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Daily engineer//Work desk//EN", "CALSCALE:GREGORIAN"];
  for (const e of ev) {
    const day = e.start ? e.start.slice(0, 10) : e.day; if (!/^\d{4}-\d\d-\d\d$/.test(day || "")) continue; L.push("BEGIN:VEVENT", `UID:${e.id}@daily-engineer`, "DTSTAMP:" + Z);
    if (e.start && e.end && e.end > e.start) L.push("DTSTART:" + T(day, e.start.slice(11, 16)), "DTEND:" + T(e.end.slice(0, 10), e.end.slice(11, 16)));
    else if (e.time || e.start) { const h = e.time || e.start.slice(11, 16), [a, b] = h.split(":").map(Number), x = at(day), z = new Date(x.getFullYear(), x.getMonth(), x.getDate(), a, b + (e.min || 30)); L.push("DTSTART:" + T(day, h), "DTEND:" + T(key(z), pad(z.getHours()) + ":" + pad(z.getMinutes()))); }
    else L.push("DTSTART;VALUE=DATE:" + D(day), "DTEND;VALUE=DATE:" + D(plus(day, 1)), "TRANSP:TRANSPARENT");
    if (e.rep && RR[e.rep]) { const dd = +day.slice(8); L.push("RRULE:FREQ=" + RR[e.rep] + (dd > 28 && /^[mqhy]$/.test(e.rep) ? e.rep === "y" ? "" : `;BYMONTHDAY=${[28, 29, 30, 31].filter(x => x <= dd).join(",")};BYSETPOS=-1` : "")); }
    L.push("SUMMARY:" + icsText(e.t)); if (e.note) L.push("DESCRIPTION:" + icsText(e.note));
    const a = e.time || e.start ? e.alarm ?? 15 : e.alarm ?? -480; L.push("BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + icsText(e.t), `TRIGGER:${a > 0 ? "-" : ""}PT${Math.abs(a)}M`, "END:VALARM", "END:VEVENT");
  }
  L.push("END:VCALENDAR"); return L.map(fold).join("\r\n") + "\r\n";
}
// Excel runs a cell that begins with = + - @ as a formula: an apostrophe stops that
const safe = v => { v = String(v ?? "").replace(/[\r\n\t]+/g, " "); return /^[=+\-@]/.test(v) && !/^[+-]?\d+([.,]\d+)?$/.test(v) ? "'" + v : v; };
const csv = rows => "\ufeff" + rows.map(r => r.map(v => { v = safe(v); return /[",;]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(",")).join("\r\n") + "\r\n", tsv = rows => rows.map(r => r.map(safe).join("\t")).join("\n");
// Is it worth to automate? minutes per run, runs per month, hours to build, minutes per month to look after it
const payback = (min, runs, build, care = 0) => { const m = min * runs - care; return { month: m, after: m > 0 ? build * 60 / m : null, year: (m * 12 - build * 60) / 60 }; };
// ---------- 5. Runbooks: my own procedures ----------
// "# title", then steps. A step is a line of text, "$ command" with {{HOST}} or {{HOST=web-01}}, "= expected result"
function book(text) {
  const o = { t: "", when: "", steps: [], vars: {} }; let s = null;
  for (const l of text.replace(/\r/g, "").split("\n").map(x => x.trim())) {
    if (!l) continue; if (/^#\s*/.test(l) && !o.t) { o.t = l.replace(/^#\s*/, ""); continue; } if (/^when:/i.test(l) && !o.steps.length) { o.when = l.slice(5).trim(); continue; }
    if (/^\$\s/.test(l)) { if (!s || s.c || s.e) o.steps.push(s = { x: "" }); s.c = l.slice(1).trim(); } else if (/^=\s/.test(l)) { if (!s) o.steps.push(s = { x: "" }); s.e = (s.e ? s.e + " " : "") + l.slice(1).trim(); } else o.steps.push(s = { x: l.replace(/^(\d+[.)]|[-*•])\s*/, "") });
  }
  for (const m of text.matchAll(/\{\{([A-Z][A-Z0-9_]*)(?:=([^}]*))?\}\}/g)) if (!o.vars[m[1]]) o.vars[m[1]] = m[2] || ""; return o;
}
// A value may not change the command. Inside '…' spaces are allowed, nowhere else
function fill(c, vals) {
  const bad = [], miss = [];
  const x = c.replace(/\{\{([A-Z][A-Z0-9_]*)(?:=([^}]*))?\}\}/g, (m, n, d, i) => { const v = String(vals[n] ?? "").trim() || d || ""; if (!v) { miss.push(n); return `{{${n}}}`; } const q = (c.slice(0, i).split("'").length - 1) % 2 === 1; if (q ? /['\n\r]/.test(v) : !/^[\w@%+=:,.\/][\w@%+=:,.\/-]*$/.test(v)) { bad.push(n); return `{{${n}}}`; } return v; });
  return { x, bad, miss };
}
return { book, fill, parse, list, kindOf, rank, plan, need, factor, spent, insight, outage, ics, csv, tsv, payback, days, plus, key, month, med };
})();
if (typeof module !== "undefined") module.exports = WORK;
