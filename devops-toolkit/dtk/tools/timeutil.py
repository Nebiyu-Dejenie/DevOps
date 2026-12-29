"""Time and scheduling tools (5)."""
import re
from datetime import datetime, timedelta, timezone

from ..core import ToolError, arg, human_seconds, kv, read_src, tool

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # Python 3.8
    ZoneInfo = None
    ZoneInfoNotFoundError = Exception


def zone(name):
    if name.upper() in ("UTC", "Z"):
        return timezone.utc
    if ZoneInfo is None:
        raise ToolError("time zones need Python 3.9 or newer")
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ToolError(f"unknown time zone '{name}' (use names like Africa/Nairobi or Europe/London)")


def parse_when(text, tz=None):
    text = text.strip()
    if text.lower() in ("now", ""):
        return datetime.now(timezone.utc)
    if re.fullmatch(r"-?\d+(\.\d+)?", text):
        v = float(text)
        if abs(v) > 1e14:
            v /= 1e6  # microseconds
        elif abs(v) > 1e11:
            v /= 1000  # milliseconds
        return datetime.fromtimestamp(v, timezone.utc)
    t = text.replace("Z", "+00:00")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{1,2}:\d{2}(:\d{2})?.*", t):
        t = t.replace(" ", "T", 1)
    try:
        d = datetime.fromisoformat(t)
    except ValueError:
        raise ToolError(f"cannot read '{text}' as a time (try 2026-12-29T14:30 or an epoch number)")
    if d.tzinfo is None:
        d = d.replace(tzinfo=tz or timezone.utc)
    return d


@tool("epoch", "time", "Convert between Unix timestamps and dates (seconds, ms or ISO 8601)",
      arg("value", nargs="?", default="now", help="epoch number, ISO date, or 'now' (default)"),
      arg("-z", "--zone", default="UTC", help="zone for dates without one, and for display"),
      example="dtk epoch 1767225600 -z Africa/Nairobi")
def epoch(a):
    z = zone(a.zone)
    d = parse_when(a.value, z)
    now = datetime.now(timezone.utc)
    diff = (d - now).total_seconds()
    rel = f"in {human_seconds(diff)}" if diff > 0 else f"{human_seconds(-diff)} ago"
    return kv([
        ("Seconds", int(d.timestamp())),
        ("Milliseconds", int(d.timestamp() * 1000)),
        ("UTC", d.astimezone(timezone.utc).isoformat()),
        (a.zone, d.astimezone(z).strftime("%Y-%m-%d %H:%M:%S %Z (%a)")),
        ("Relative", rel if abs(diff) >= 1 else "now"),
    ])


@tool("tz", "time", "Show one moment in several time zones",
      arg("when", nargs="?", default="now", help="time like '2026-12-30 09:00' or 'now'"),
      arg("-f", "--from", dest="src", default="UTC", help="zone the time is written in"),
      arg("-t", "--to", nargs="+",
          default=["UTC", "Africa/Nairobi", "Europe/London", "Europe/Berlin", "Asia/Dubai",
                   "Asia/Kolkata", "Asia/Singapore", "America/New_York", "America/Los_Angeles"],
          help="zones to show"),
      example="dtk tz '2026-12-30 09:00' -f Africa/Nairobi -t America/New_York Asia/Tokyo")
def tz(a):
    d = parse_when(a.when, zone(a.src))
    rows = []
    for name in a.to:
        local = d.astimezone(zone(name))
        off = local.strftime("%z")
        rows.append((name, local.strftime("%a %Y-%m-%d %H:%M"), f"UTC{off[:3]}:{off[3:]}"))
    w = max(len(r[0]) for r in rows)
    return "\n".join(f"{r[0].ljust(w)}  {r[1]}  {r[2]}" for r in rows)


# ------------------------------------------------------------------- cron

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DAYS = "sun mon tue wed thu fri sat".split()
DAY_NAMES = "Sunday Monday Tuesday Wednesday Thursday Friday Saturday".split()
MONTH_NAMES = "January February March April May June July August September October November December".split()
MACROS = {"@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *",
          "@weekly": "0 0 * * 0", "@daily": "0 0 * * *", "@midnight": "0 0 * * *", "@hourly": "0 * * * *"}
FIELDS = [("minute", 0, 59, None), ("hour", 0, 23, None), ("day of month", 1, 31, None),
          ("month", 1, 12, MONTHS), ("day of week", 0, 7, DAYS)]


def _val(s, lo, hi, names, fname):
    s = s.lower()
    if names and s[:3] in names and not s.isdigit():
        v = names.index(s[:3]) + (1 if names is MONTHS else 0)
    elif s.isdigit():
        v = int(s)
    else:
        raise ToolError(f"'{s}' is not valid in the {fname} field")
    if not lo <= v <= hi:
        raise ToolError(f"{v} is out of range {lo}-{hi} in the {fname} field")
    return v


def cron_field(spec, lo, hi, names, fname):
    out = set()
    for part in spec.split(","):
        rng, _, step = part.partition("/")
        step = int(step) if step else 1
        if step < 1:
            raise ToolError(f"bad step in '{part}'")
        if rng in ("*", "?"):
            a, b = lo, hi
        elif "-" in rng:
            x, y = rng.split("-", 1)
            a, b = _val(x, lo, hi, names, fname), _val(y, lo, hi, names, fname)
        else:
            a = _val(rng, lo, hi, names, fname)
            b = hi if "/" in part else a
        if a > b:
            raise ToolError(f"range '{rng}' runs backwards in the {fname} field")
        out.update(range(a, b + 1, step))
    if fname == "day of week" and 7 in out:
        out.discard(7)
        out.add(0)
    return out


def parse_cron(expr):
    expr = MACROS.get(expr.strip().lower(), expr.strip())
    parts = expr.split()
    if len(parts) == 6:
        raise ToolError("6 fields found: this tool reads standard 5-field cron (no seconds)")
    if len(parts) != 5:
        raise ToolError("a cron expression has 5 fields: minute hour day-of-month month day-of-week")
    sets = [cron_field(p, lo, hi, n, name) for p, (name, lo, hi, n) in zip(parts, FIELDS)]
    return parts, sets


def _list(nums, names=None, offset=0):
    nums = sorted(nums)
    name = (lambda n: names[n - offset]) if names else str
    groups, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            groups.append(f"{name(nums[i])} to {name(nums[j])}")
            i = j + 1
        else:
            groups.append(name(nums[i]))
            i += 1
    return groups[0] if len(groups) == 1 else ", ".join(groups[:-1]) + " and " + groups[-1]


def describe_cron(parts, sets):
    mi, hr, dom, mo, dw = parts
    smi, shr, sdom, smo, sdw = sets
    bits = []
    if mi.isdigit() and hr.isdigit():
        bits.append(f"At {int(hr):02d}:{int(mi):02d}")
    else:
        if mi == "*":
            bits.append("Every minute")
        elif re.fullmatch(r"\*/\d+", mi):
            bits.append(f"Every {mi[2:]} minutes")
        else:
            bits.append(f"At minute {_list(smi)}")
        if hr != "*":
            if re.fullmatch(r"\*/\d+", hr):
                bits.append(f"every {hr[2:]} hours")
            else:
                bits.append(f"during hour {_list(shr)}")
    if dom != "*":
        bits.append(f"on day {_list(sdom)} of the month")
    if dw not in ("*", "?"):
        bits.append(("or " if dom != "*" else "") + f"on {_list(sdw, DAY_NAMES)}")
    if mo != "*":
        bits.append(f"in {_list(smo, MONTH_NAMES, 1)}")
    return ", ".join(bits)


def next_runs(parts, sets, start, count):
    smi, shr, sdom, smo, sdw = sets
    dom_star, dow_star = parts[2] in ("*", "?"), parts[4] in ("*", "?")
    t = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    out = []
    guard = 0
    while len(out) < count and guard < 500000:
        guard += 1
        if t.month not in smo:
            t = (t.replace(day=1, hour=0, minute=0) + timedelta(days=32)).replace(day=1)
            continue
        dm, dw = t.day in sdom, (t.isoweekday() % 7) in sdw
        day_ok = (dm and dw) if (dom_star or dow_star) else (dm or dw)
        if not day_ok:
            t = t.replace(hour=0, minute=0) + timedelta(days=1)
            continue
        if t.hour not in shr:
            t = t.replace(minute=0) + timedelta(hours=1)
            continue
        if t.minute not in smi:
            t += timedelta(minutes=1)
            continue
        out.append(t)
        t += timedelta(minutes=1)
    return out


@tool("cron", "time", "Explain a cron expression in words and list its next run times",
      arg("expr", help="5-field cron expression or a macro like @daily (quote it)"),
      arg("-n", "--count", type=int, default=5, help="how many runs to list"),
      arg("-z", "--zone", default="UTC", help="zone the cron daemon runs in"),
      example="dtk cron '*/15 9-17 * * mon-fri' -z Africa/Nairobi")
def cron(a):
    parts, sets = parse_cron(a.expr)
    z = zone(a.zone)
    now = datetime.now(z).replace(tzinfo=None)
    runs = next_runs(parts, sets, now, max(1, min(a.count, 100)))
    lines = [describe_cron(parts, sets) + f" ({a.zone})", "", "Next runs:"]
    lines += [f"  {r.strftime('%a %Y-%m-%d %H:%M')}" for r in runs] or ["  none found in the next years"]
    return "\n".join(lines)


_DUR = re.compile(r"(\d+(?:\.\d+)?)\s*(ms|milliseconds?|s|secs?|seconds?|m|mins?|minutes?|h|hrs?|hours?|d|days?|w|weeks?)(?![a-z])", re.I)
_UNIT = {"ms": 0.001, "s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


def parse_duration(text):
    text = text.strip()
    if not text:
        raise ToolError("empty duration")
    sign = -1 if text.startswith("-") else 1
    text = text.lstrip("+-").strip()
    m = re.fullmatch(r"(\d+):(\d{1,2})(?::(\d{1,2}(?:\.\d+)?))?", text)
    if m:
        return sign * (int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3] or 0))
    if re.fullmatch(r"\d+(\.\d+)?", text):
        return sign * float(text)
    total, used = 0.0, 0
    for mm in _DUR.finditer(text):
        u = mm[2].lower()
        key = "ms" if u.startswith("milli") or u == "ms" else u[0]
        total += float(mm[1]) * _UNIT[key]
        used += len(mm[0])
    if not used or len(re.sub(r"\s", "", text)) > len(re.sub(r"\s", "", "".join(m[0] for m in _DUR.finditer(text)))):
        raise ToolError(f"cannot read '{text}' as a duration (try 1h30m, 90s or 1:30:00)")
    return sign * total


@tool("duration", "time", "Add up durations like 1h30m + 45m - 10s and convert to seconds",
      arg("parts", nargs="+", help="durations; plain numbers are seconds; use + or - between them"),
      example="dtk duration 1h30m + 2:15:00 - 45m")
def duration(a):
    total, sign = 0.0, 1
    for p in " ".join(a.parts).replace("+", " + ").replace(" - ", " -").split():
        if p == "+":
            continue
        total += parse_duration(p) * sign
    return kv([
        ("Human", human_seconds(total)),
        ("Seconds", f"{total:g}"),
        ("Minutes", f"{total / 60:g}"),
        ("Hours", f"{total / 3600:.4g}"),
        ("HH:MM:SS", f"{'-' if total < 0 else ''}{int(abs(total) // 3600):02d}:{int(abs(total) % 3600 // 60):02d}:{int(abs(total) % 60):02d}"),
        ("Go / k8s", _go(total)),
    ])


def _go(s):
    s = int(round(s))
    if s == 0:
        return "0s"
    out = "-" if s < 0 else ""
    s = abs(s)
    h, m, sec = s // 3600, s % 3600 // 60, s % 60
    return out + (f"{h}h" if h else "") + (f"{m}m" if m else "") + (f"{sec}s" if sec else "")


@tool("cron-gen", "time", "Write a cron expression from plain words",
      arg("words", nargs="+", help="e.g. 'every 15 minutes', 'daily at 02:30', 'weekdays at 9am', "
                                     "'every monday at 8:00', 'monthly on the 1st at 00:00', 'hourly'"),
      example="dtk cron-gen weekdays at 9:30")
def cron_gen(a):
    s = " ".join(a.words).lower().strip()
    tm = re.search(r"at (\d{1,2})(?::(\d{2}))?\s*(am|pm)?", s)
    hh, mm = 0, 0
    if tm:
        hh, mm = int(tm[1]), int(tm[2] or 0)
        if tm[3] == "pm" and hh < 12:
            hh += 12
        if tm[3] == "am" and hh == 12:
            hh = 0
        if hh > 23 or mm > 59:
            raise ToolError("time out of range")
    m = re.search(r"every (\d+) (minute|min|hour|day)s?", s)
    if m:
        n, u = int(m[1]), m[2]
        expr = {"minute": f"*/{n} * * * *", "min": f"*/{n} * * * *",
                "hour": f"0 */{n} * * *", "day": f"{mm} {hh} */{n} * *"}[u]
    elif re.search(r"every minute", s):
        expr = "* * * * *"
    elif "hourly" in s or "every hour" in s:
        expr = f"{mm if tm else 0} * * * *"
    elif "weekday" in s:
        expr = f"{mm} {hh} * * 1-5"
    elif "weekend" in s:
        expr = f"{mm} {hh} * * 0,6"
    elif any(d in s for d in DAY_NAMES_LOWER):
        days = [str(i) for i, d in enumerate(DAY_NAMES_LOWER) if d in s]
        expr = f"{mm} {hh} * * {','.join(days)}"
    elif "monthly" in s or "month" in s:
        dm = re.search(r"(\d{1,2})(st|nd|rd|th)?", s.replace(tm[0], "") if tm else s)
        expr = f"{mm} {hh} {int(dm[1]) if dm else 1} * *"
    elif "yearly" in s or "annually" in s:
        expr = f"{mm} {hh} 1 1 *"
    elif "daily" in s or "every day" in s or tm:
        expr = f"{mm} {hh} * * *"
    else:
        raise ToolError("could not understand that; try 'every 10 minutes' or 'daily at 02:00'")
    parts, sets = parse_cron(expr)
    return f"{expr}\n# {describe_cron(parts, sets)}"


DAY_NAMES_LOWER = [d.lower() for d in DAY_NAMES]
