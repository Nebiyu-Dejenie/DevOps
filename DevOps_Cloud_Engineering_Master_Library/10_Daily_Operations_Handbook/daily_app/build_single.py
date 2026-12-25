#!/usr/bin/env python3
"""Pack the app into ONE file that works without internet: daily_engineer_offline.html. Run it after each change."""
import re
from pathlib import Path
here = Path(__file__).resolve().parent
h = (here / "index.html").read_text(encoding="utf-8")
h = re.sub(r'<link rel="stylesheet" href="https://fonts[^>]*>\n?', "", h)
def put(m):
    code = (here / m[1]).read_text(encoding="utf-8"); assert "</script" not in code.lower(), m[1]
    return "<script>\n" + code + "</script>"
h = re.sub(r'<script src="([\w.]+)"></script>', put, h)
assert "src=" not in re.sub(r"<script>.*?</script>", "", h, flags=re.S)
out = here / "daily_engineer_offline.html"; out.write_text(h, encoding="utf-8"); print(out.name, len(h) // 1024, "KB")
