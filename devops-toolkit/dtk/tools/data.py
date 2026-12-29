"""Data and encoding tools (18)."""
import base64
import csv
import hashlib
import io
import json
import re
import urllib.parse
import uuid
from datetime import datetime, timezone

from ..core import (ToolError, arg, load_json, load_yaml_docs, read_file, read_src, to_yaml, tool, kv)

SRC = arg("src", nargs="?", help="text, a file path, or '-' for stdin (default: stdin)")


def _sort(o):
    if isinstance(o, dict):
        return {k: _sort(o[k]) for k in sorted(o)}
    if isinstance(o, list):
        return [_sort(x) for x in o]
    return o


@tool("json-fmt", "data", "Validate and pretty-print JSON", SRC,
      arg("-i", "--indent", type=int, default=2, help="spaces per level (default 2)"),
      arg("-s", "--sort-keys", action="store_true", help="sort object keys"),
      example="dtk json-fmt response.json --sort-keys")
def json_fmt(a):
    data = load_json(read_src(a.src))
    if a.sort_keys:
        data = _sort(data)
    return json.dumps(data, indent=a.indent, ensure_ascii=False)


@tool("json-min", "data", "Minify JSON onto one line", SRC, example="cat big.json | dtk json-min")
def json_min(a):
    return json.dumps(load_json(read_src(a.src)), separators=(",", ":"), ensure_ascii=False)


_PATH_TOKEN = re.compile(r"\.?([^.\[\]]+)|\[(-?\d+|\*)\]")


def get_path(data, path):
    results = [data]
    path = path.strip()
    if path in ("", ".", "$"):
        return results
    path = path.lstrip("$")
    pos = 0
    while pos < len(path):
        m = _PATH_TOKEN.match(path, pos)
        if not m:
            raise ToolError(f"cannot read the path near '{path[pos:]}'")
        pos = m.end()
        key, idx = m.group(1), m.group(2)
        nxt = []
        for r in results:
            if idx == "*" or key == "*":
                if isinstance(r, list):
                    nxt.extend(r)
                elif isinstance(r, dict):
                    nxt.extend(r.values())
            elif idx is not None:
                if isinstance(r, list) and -len(r) <= int(idx) < len(r):
                    nxt.append(r[int(idx)])
            elif isinstance(r, dict) and key in r:
                nxt.append(r[key])
        results = nxt
    return results


@tool("json-get", "data", "Get values from JSON by path, like items[0].name or items[*].id",
      arg("path", help="dot path; [n] for an index, [*] or * for every item"), SRC,
      arg("-r", "--raw", action="store_true", help="print strings without quotes"),
      example="kubectl get pods -o json | dtk json-get 'items[*].metadata.name' -r")
def json_get(a):
    found = get_path(load_json(read_src(a.src)), a.path)
    if not found:
        return ("", 1)
    out = []
    for v in found:
        if a.raw and isinstance(v, str):
            out.append(v)
        else:
            out.append(json.dumps(v, indent=2, ensure_ascii=False))
    return "\n".join(out)


def walk(o, prefix=""):
    if isinstance(o, dict):
        if not o:
            yield prefix or ".", "object", "{}"
        for k, v in o.items():
            key = k if re.match(r"^[A-Za-z_][A-Za-z0-9_-]*$", str(k)) else json.dumps(k)
            yield from walk(v, f"{prefix}.{key}" if prefix else key)
    elif isinstance(o, list):
        if not o:
            yield prefix or ".", "array", "[]"
        for i, v in enumerate(o):
            yield from walk(v, f"{prefix}[{i}]")
    else:
        t = {str: "string", bool: "boolean", type(None): "null"}.get(type(o), "number")
        yield prefix or ".", t, json.dumps(o, ensure_ascii=False)


@tool("json-paths", "data", "List every path, type and value in a JSON document", SRC,
      example="dtk json-paths config.json")
def json_paths(a):
    rows = []
    for p, t, v in walk(load_json(read_src(a.src))):
        if len(v) > 60:
            v = v[:57] + "..."
        rows.append(f"{p} = {v}  ({t})")
    return "\n".join(rows)


@tool("json-diff", "data", "Show what changed between two JSON files",
      arg("old", help="first JSON file"), arg("new", help="second JSON file"),
      example="dtk json-diff old.json new.json")
def json_diff(a):
    old = dict((p, v) for p, _, v in walk(load_json(read_file(a.old), a.old)))
    new = dict((p, v) for p, _, v in walk(load_json(read_file(a.new), a.new)))
    out = []
    for p in sorted(set(old) | set(new)):
        if p not in new:
            out.append(f"- {p} = {old[p]}")
        elif p not in old:
            out.append(f"+ {p} = {new[p]}")
        elif old[p] != new[p]:
            out.append(f"~ {p}: {old[p]} -> {new[p]}")
    if not out:
        return "No differences."
    return ("\n".join(out), 1)


@tool("yaml2json", "data", "Convert YAML (one or more documents) to JSON", SRC,
      arg("-c", "--compact", action="store_true", help="one line per document"),
      example="dtk yaml2json deployment.yaml")
def yaml2json(a):
    docs = load_yaml_docs(read_src(a.src))
    ind = None if a.compact else 2
    if len(docs) == 1:
        return json.dumps(docs[0], indent=ind, default=str, ensure_ascii=False)
    return json.dumps(docs, indent=ind, default=str, ensure_ascii=False)


@tool("json2yaml", "data", "Convert JSON to YAML (no PyYAML needed)", SRC,
      example="dtk json2yaml values.json > values.yaml")
def json2yaml(a):
    return to_yaml(load_json(read_src(a.src)))


@tool("yaml-lint", "data", "Check YAML files parse, and flag tabs, duplicate keys and trailing spaces",
      arg("files", nargs="+", help="YAML files"), example="dtk yaml-lint k8s/*.yaml")
def yaml_lint(a):
    from ..core import need_yaml
    yaml = need_yaml()

    class Strict(yaml.SafeLoader):
        pass

    def construct_mapping(loader, node, deep=False):
        seen = set()
        for k, _ in node.value:
            key = loader.construct_object(k, deep=deep)
            try:
                hash(key)
            except TypeError:
                continue
            if key in seen:
                raise yaml.constructor.ConstructorError(None, None, f"duplicate key '{key}'", k.start_mark)
            seen.add(key)
        return loader.construct_mapping(node, deep)

    Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping)
    out, bad = [], 0
    for f in a.files:
        text = read_file(f)
        problems = []
        for n, line in enumerate(text.split("\n"), 1):
            if "\t" in line[: len(line) - len(line.lstrip())]:
                problems.append(f"line {n}: tab used for indentation")
            if line.rstrip() != line and line.strip():
                problems.append(f"line {n}: trailing spaces")
        try:
            docs = list(yaml.load_all(text, Loader=Strict))
        except yaml.YAMLError as e:
            problems.insert(0, str(e).replace("\n", " "))
            docs = None
        if problems:
            bad += 1
            out.append(f"FAIL {f}")
            out.extend("  " + p for p in problems)
        else:
            out.append(f"ok   {f} ({len([d for d in docs if d is not None])} documents)")
    return ("\n".join(out), 1 if bad else 0)


DELIMS = {"comma": ",", "semicolon": ";", "tab": "\t", "pipe": "|"}


@tool("csv2json", "data", "Convert CSV with a header row to a JSON array of objects", SRC,
      arg("-d", "--delimiter", choices=list(DELIMS), help="default: detect"),
      arg("--numbers", action="store_true", help="turn numeric cells into numbers"),
      example="dtk csv2json servers.csv --numbers")
def csv2json(a):
    text = read_src(a.src)
    if a.delimiter:
        d = DELIMS[a.delimiter]
    else:
        first = text.split("\n", 1)[0]
        d = max(DELIMS.values(), key=first.count)
    rows = list(csv.reader(io.StringIO(text), delimiter=d))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        raise ToolError("no rows found")
    head = rows[0]
    out = []
    for r in rows[1:]:
        obj = {}
        for i, h in enumerate(head):
            v = r[i] if i < len(r) else ""
            if a.numbers and re.match(r"^-?\d+(\.\d+)?$", v.strip()):
                v = float(v) if "." in v else int(v)
            obj[h] = v
        out.append(obj)
    return json.dumps(out, indent=2, ensure_ascii=False)


@tool("json2csv", "data", "Convert a JSON array of objects to CSV", SRC,
      example="dtk json2csv users.json > users.csv")
def json2csv(a):
    data = load_json(read_src(a.src))
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
        raise ToolError("expected a JSON array of objects")
    keys = []
    for row in data:
        for k in row:
            if k not in keys:
                keys.append(k)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(keys)
    for row in data:
        w.writerow([json.dumps(row.get(k)) if isinstance(row.get(k), (dict, list))
                    else ("" if row.get(k) is None else row.get(k)) for k in keys])
    return buf.getvalue().rstrip("\n")


@tool("b64", "data", "Base64 encode or decode text (UTF-8 safe)", SRC,
      arg("-d", "--decode", action="store_true"),
      arg("-u", "--url-safe", action="store_true", help="use the URL-safe alphabet"),
      example="echo -n 'admin:secret' | dtk b64")
def b64(a):
    text = read_src(a.src)
    if a.decode:
        s = re.sub(r"\s", "", text).replace("-", "+").replace("_", "/")
        s += "=" * (-len(s) % 4)
        try:
            raw = base64.b64decode(s, validate=True)
        except Exception:
            raise ToolError("input is not valid base64")
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.hex()
    enc = (base64.urlsafe_b64encode if a.url_safe else base64.b64encode)(text.encode())
    return enc.decode()


@tool("url", "data", "URL-encode or decode text", SRC,
      arg("-d", "--decode", action="store_true"),
      arg("--keep-slashes", action="store_true", help="leave / unencoded"),
      example="dtk url 'name=a b&x=1/2'")
def url(a):
    text = read_src(a.src).rstrip("\n")
    if a.decode:
        return urllib.parse.unquote_plus(text) if "+" in text and "%20" not in text else urllib.parse.unquote(text)
    return urllib.parse.quote(text, safe="/" if a.keep_slashes else "")


def _b64json(part):
    s = part + "=" * (-len(part) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(s))
    except Exception:
        raise ToolError("this is not a valid JWT (a part did not decode to JSON)")


@tool("jwt", "data", "Decode a JWT's header and claims and show when it expires (no signature check)", SRC,
      example="dtk jwt eyJhbGciOi...")
def jwt(a):
    tok = read_src(a.src).strip()
    if tok.lower().startswith("bearer "):
        tok = tok[7:].strip()
    parts = tok.split(".")
    if len(parts) < 2:
        raise ToolError("a JWT has three parts separated by dots")
    head, body = _b64json(parts[0]), _b64json(parts[1])
    out = ["Header:", json.dumps(head, indent=2), "", "Claims:", json.dumps(body, indent=2), ""]
    now = datetime.now(timezone.utc).timestamp()
    for k, label in (("iat", "Issued"), ("nbf", "Not before"), ("exp", "Expires")):
        if isinstance(body.get(k), (int, float)):
            t = datetime.fromtimestamp(body[k], timezone.utc)
            rel = body[k] - now
            when = f"in {int(rel // 60)} min" if rel > 0 else f"{int(-rel // 60)} min ago"
            out.append(f"{label}: {t.isoformat()} ({when})")
    if isinstance(body.get("exp"), (int, float)):
        out.append("Status: EXPIRED" if body["exp"] < now else "Status: still valid by time")
    out.append("Signature: not verified")
    return "\n".join(out)


@tool("hash", "data", "Hash text or a file with md5, sha1, sha256 and sha512",
      SRC, arg("-a", "--algo", choices=["md5", "sha1", "sha256", "sha384", "sha512", "all"], default="all"),
      arg("-f", "--file", help="hash this file's bytes instead"),
      example="dtk hash -f release.tar.gz -a sha256")
def hash_(a):
    if a.file:
        try:
            with open(a.file, "rb") as fh:
                data = fh.read()
        except OSError as e:
            raise ToolError(str(e))
    else:
        data = read_src(a.src).encode()
    algos = ["md5", "sha1", "sha256", "sha384", "sha512"] if a.algo == "all" else [a.algo]
    if len(algos) == 1:
        return hashlib.new(algos[0], data).hexdigest()
    return kv((al, hashlib.new(al, data).hexdigest()) for al in algos)


@tool("uuid", "data", "Generate UUIDs (v4 random by default, or v1/v5)",
      arg("-n", "--count", type=int, default=1),
      arg("-v", "--version", type=int, choices=[1, 4, 5], default=4),
      arg("--name", help="name for v5 (uses the DNS namespace)"),
      arg("--upper", action="store_true"), arg("--no-dashes", action="store_true"),
      example="dtk uuid -n 5")
def uuid_(a):
    out = []
    for _ in range(max(1, min(a.count, 10000))):
        if a.version == 1:
            u = uuid.uuid1()
        elif a.version == 5:
            if not a.name:
                raise ToolError("v5 needs --name")
            u = uuid.uuid5(uuid.NAMESPACE_DNS, a.name)
        else:
            u = uuid.uuid4()
        s = u.hex if a.no_dashes else str(u)
        out.append(s.upper() if a.upper else s)
    return "\n".join(out)


def parse_env(text):
    env = {}
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            raise ToolError(f"line {n} has no '=': {line}")
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            q = v[0]
            v = v[1:-1]
            if q == '"':
                v = v.replace("\\n", "\n").replace('\\"', '"')
        else:
            v = re.sub(r"\s+#.*$", "", v)
        env[k] = v
    return env


@tool("env2json", "data", "Convert a .env file to JSON", SRC, example="dtk env2json .env")
def env2json(a):
    return json.dumps(parse_env(read_src(a.src)), indent=2, ensure_ascii=False)


@tool("json2env", "data", "Convert a flat JSON object to .env lines", SRC,
      arg("--export", action="store_true", help="prefix lines with export"),
      example="dtk json2env secrets.json --export")
def json2env(a):
    data = load_json(read_src(a.src))
    if not isinstance(data, dict):
        raise ToolError("expected a JSON object")
    out = []
    for k, v in data.items():
        if isinstance(v, (dict, list)):
            v = json.dumps(v)
        elif isinstance(v, bool):
            v = "true" if v else "false"
        elif v is None:
            v = ""
        v = str(v)
        if re.search(r"[\s#'\"$`\\]", v) or v == "":
            v = '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
        key = re.sub(r"[^A-Za-z0-9_]", "_", str(k))
        out.append(("export " if a.export else "") + f"{key}={v}")
    return "\n".join(out)


@tool("toml2json", "data", "Convert TOML (pyproject, Cargo, config files) to JSON (Python 3.11+)", SRC,
      example="dtk toml2json pyproject.toml")
def toml2json(a):
    try:
        import tomllib
    except ImportError:
        raise ToolError("needs Python 3.11 or newer (tomllib)")
    try:
        data = tomllib.loads(read_src(a.src))
    except tomllib.TOMLDecodeError as e:
        raise ToolError(f"input is not valid TOML: {e}")
    return json.dumps(data, indent=2, default=str, ensure_ascii=False)
