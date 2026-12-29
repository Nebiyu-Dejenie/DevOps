"""Command-line entry point: dtk <tool> [options]."""
import argparse
import sys

from . import __version__
from .core import CATEGORIES, TOOLS, ToolError
from . import tools  # noqa: F401  (registers every tool)


def build_parser():
    p = argparse.ArgumentParser(
        prog="dtk",
        description="DevOps toolkit: 100 small tools for daily DevOps and cloud work.",
        epilog="Run 'dtk list' to see every tool, or 'dtk <tool> -h' for one tool's options.",
    )
    p.add_argument("--version", action="version", version=f"dtk {__version__}")
    sub = p.add_subparsers(dest="tool", metavar="<tool>")
    lp = sub.add_parser("list", help="list all tools")
    lp.add_argument("query", nargs="?", help="only tools whose name or help contains this")
    for t in TOOLS.values():
        sp = sub.add_parser(t.name, help=t.help, description=t.help,
                            epilog=f"example: {t.example}" if t.example else None)
        for flags, kwargs in t.args:
            sp.add_argument(*flags, **kwargs)
    return p


def list_tools(query=None):
    lines = []
    total = 0
    q = (query or "").lower()
    for key, title in CATEGORIES:
        items = [t for t in TOOLS.values() if t.category == key
                 and (not q or q in t.name or q in t.help.lower())]
        if not items:
            continue
        lines.append(f"\n{title} ({len(items)})")
        w = max(len(t.name) for t in items)
        for t in items:
            lines.append(f"  {t.name.ljust(w)}  {t.help}")
        total += len(items)
    lines.insert(0, f"{total} tools")
    return "\n".join(lines)


def main(argv=None):
    parser = build_parser()
    ns = parser.parse_args(argv)
    if not ns.tool:
        parser.print_help()
        return 0
    if ns.tool == "list":
        print(list_tools(ns.query))
        return 0
    t = TOOLS[ns.tool]
    try:
        result = t.fn(ns)
    except ToolError as e:
        print(f"dtk {t.name}: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    code = 0
    if isinstance(result, tuple):
        result, code = result
    if result is not None and result != "":
        print(result)
    return code


if __name__ == "__main__":
    sys.exit(main())
