"""Shared pieces for every tool: the registry, input helpers and a small YAML writer."""
import json
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple

TOOLS: Dict[str, "Tool"] = {}

CATEGORIES = [
    ("data", "Data and encoding"),
    ("time", "Time and scheduling"),
    ("net", "Network and HTTP"),
    ("container", "Docker and containers"),
    ("k8s", "Kubernetes"),
    ("git", "Git and CI"),
    ("linux", "Linux and servers"),
    ("cloud", "Cloud, Terraform and reliability"),
    ("obs", "Monitoring and logs"),
    ("sec", "Security"),
    ("iac", "Terraform, Ansible and Helm"),
    ("db", "Databases"),
    ("cicd", "CI/CD and release"),
]


class ToolError(Exception):
    """A problem with the input that the user can fix. Printed without a traceback."""


@dataclass
class Tool:
    name: str
    category: str
    help: str
    args: List[Tuple[tuple, dict]] = field(default_factory=list)
    fn: Callable = None
    example: str = ""


def arg(*flags, **kwargs):
    return (flags, kwargs)


def tool(name, category, help, *args, example=""):
    """Register a function as a dtk sub-command.

    The function receives the parsed argparse namespace and returns either a
    string, or a (string, exit_code) tuple for checks that can fail.
    """
    def deco(fn):
        if name in TOOLS:
            raise RuntimeError(f"duplicate tool name {name}")
        TOOLS[name] = Tool(name, category, help, list(args), fn, example)
        return fn
    return deco


# ---------------------------------------------------------------- input helpers

_PATHLIKE = re.compile(r"^(\.{0,2}/|~/|\.env)|\.(json|ya?ml|csv|tsv|env|toml|txt|log|tf|tfvars|conf|cfg|ini|xml|md|pem|crt)$",
                       re.I)


def _stdin():
    if sys.stdin is None or sys.stdin.isatty():
        raise ToolError("no input: pass a value or a file, or pipe text in")
    return sys.stdin.read()


def read_src(src):
    """Read text from a file path, '-' / None for stdin, or use the value itself.

    A value that looks like a file name but does not exist is an error, so a typo
    in a path is never read as if it were the content.
    """
    if src is None or src == "-":
        return _stdin()
    if len(src) < 4096 and "\n" not in src:
        if os.path.isfile(src):
            with open(src, encoding="utf-8", errors="replace") as fh:
                return fh.read()
        if not any(c.isspace() for c in src) and _PATHLIKE.search(src) and not src.lstrip().startswith(("{", "[")):
            raise ToolError(f"file not found: {src}")
    return src


def read_path(path):
    """Read a file that must exist, or stdin for '-' / None."""
    if path is None or path == "-":
        return _stdin()
    return read_file(path)


def read_file(path):
    if not os.path.isfile(path):
        raise ToolError(f"file not found: {path}")
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def load_json(text, what="input"):
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise ToolError(f"{what} is not valid JSON: {e.msg} at line {e.lineno}, column {e.colno}")


def need_yaml():
    try:
        import yaml  # noqa: F401
        return yaml
    except ImportError:
        raise ToolError("this tool needs PyYAML: pip install pyyaml")


def load_yaml_docs(text, what="input"):
    yaml = need_yaml()
    try:
        return [d for d in yaml.safe_load_all(text) if d is not None]
    except yaml.YAMLError as e:
        raise ToolError(f"{what} is not valid YAML: {e}")


# ---------------------------------------------------------------- output helpers

_PLAIN = re.compile(r"^[A-Za-z0-9_./@-][A-Za-z0-9_ ./@:-]*$")
_RESERVED = {"true", "false", "yes", "no", "on", "off", "null", "~", "y", "n"}


def _yscalar(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return json.dumps(v)
    s = str(v)
    if "\n" in s:
        return None  # caller writes a block scalar
    if (s and _PLAIN.match(s) and s.lower() not in _RESERVED and not s.endswith(":")
            and ":" not in s and not s.endswith(" ") and not re.match(r"^[-+.\d][\d_.eE+-]*$", s)):
        return s
    return json.dumps(s, ensure_ascii=False)


def to_yaml(obj, indent=0):
    """Write plain data as block-style YAML without needing PyYAML."""
    pad = "  " * indent
    out = []
    if isinstance(obj, dict):
        if not obj:
            return pad + "{}"
        for k, v in obj.items():
            key = _yscalar(k) or json.dumps(str(k))
            if isinstance(v, (dict, list)) and v:
                out.append(f"{pad}{key}:")
                out.append(to_yaml(v, indent + 1))
            else:
                sv = _yscalar(v) if not isinstance(v, (dict, list)) else ("{}" if isinstance(v, dict) else "[]")
                if sv is None:
                    out.append(f"{pad}{key}: |")
                    out.extend(pad + "  " + line for line in str(v).rstrip("\n").split("\n"))
                else:
                    out.append(f"{pad}{key}: {sv}")
        return "\n".join(out)
    if isinstance(obj, list):
        if not obj:
            return pad + "[]"
        for v in obj:
            if isinstance(v, (dict, list)) and v:
                inner = to_yaml(v, indent + 1).split("\n")
                first = inner[0][len(pad) + 2:]
                out.append(f"{pad}- {first}")
                out.extend(inner[1:])
            else:
                sv = _yscalar(v) if not isinstance(v, (dict, list)) else ("{}" if isinstance(v, dict) else "[]")
                if sv is None:
                    sv = json.dumps(str(v))
                out.append(f"{pad}- {sv}")
        return "\n".join(out)
    sv = _yscalar(obj)
    return pad + (sv if sv is not None else json.dumps(str(obj)))


def table(rows, headers=None):
    """Align rows of text into columns."""
    rows = [[str(c) for c in r] for r in rows]
    if headers:
        rows = [list(headers)] + rows
    if not rows:
        return ""
    widths = [max(len(r[i]) if i < len(r) else 0 for r in rows) for i in range(max(len(r) for r in rows))]
    lines = []
    for n, r in enumerate(rows):
        lines.append("  ".join(c.ljust(widths[i]) for i, c in enumerate(r)).rstrip())
        if headers and n == 0:
            lines.append("  ".join("-" * w for w in widths))
    return "\n".join(lines)


def kv(pairs):
    """Format label/value pairs as an aligned list."""
    pairs = [(str(a), str(b)) for a, b in pairs]
    w = max((len(a) for a, _ in pairs), default=0)
    return "\n".join(f"{a.ljust(w)}  {b}" for a, b in pairs)


def num(x, digits=2):
    if isinstance(x, int):
        return f"{x:,}"
    if x == int(x) and abs(x) < 1e15:
        return f"{int(x):,}"
    return f"{x:,.{digits}f}"


def human_bytes(n, binary=True):
    base = 1024 if binary else 1000
    units = ["B", "KiB", "MiB", "GiB", "TiB", "PiB"] if binary else ["B", "KB", "MB", "GB", "TB", "PB"]
    n = float(n)
    for u in units:
        if abs(n) < base or u == units[-1]:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.2f} {u}"
        n /= base


def human_seconds(s):
    s = float(s)
    neg = s < 0
    s = abs(s)
    parts = []
    for name, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if s >= size:
            parts.append(f"{int(s // size)}{name}")
            s %= size
    if s or not parts:
        parts.append(f"{s:.3f}".rstrip("0").rstrip(".") + "s")
    return ("-" if neg else "") + " ".join(parts)


def parse_bool_flag(v):
    return str(v).lower() in ("1", "true", "yes", "y", "on")
