#!/usr/bin/env python3
"""Build DOCX and PDF from every document .md in the library. Usage: build_docs.py [file.md ...]"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parent.parent
BLUE = RGBColor(0x1F, 0x4E, 0x79)


def shade_element(color):
    e = OxmlElement("w:shd")
    e.set(qn("w:val"), "clear"); e.set(qn("w:color"), "auto"); e.set(qn("w:fill"), color)
    return e


def column_widths(table, total=17.0):
    """Share the page width by content, so a '#' column stays narrow."""
    need = []
    for col in table.columns:
        texts = [c.text for c in col.cells]
        word = max((len(w) for t in texts for w in t.split()), default=1)
        need.append((min(word, 24) * 0.17 + 0.45, sum(len(t) for t in texts) / len(texts) + 1))
    low = sum(n[0] for n in need); scale = min(1, total / low); spare = max(0, total - low)
    area = sum(n[1] for n in need)
    return [Cm(n[0] * scale + spare * n[1] / area) for n in need]


def style(path):
    d = Document(path)
    for s in d.sections:
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(2)
    for s in d.styles:
        if s.type == 1:
            s.font.name = "Arial"
            fonts = s.element.get_or_add_rPr().get_or_add_rFonts()
            for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
                fonts.attrib.pop(qn(f"w:{a}"), None)
            if re.match(r"Heading|Title|Subtitle", s.name): s.font.color.rgb = BLUE
    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        if name in d.styles: d.styles[name].font.size = Pt(10.5)
    if "Verbatim Char" in d.styles:
        d.styles["Verbatim Char"].font.name = "Liberation Mono"; d.styles["Verbatim Char"].font.size = Pt(9)
    code = d.styles["Source Code"] if "Source Code" in d.styles else d.styles.add_style("Source Code", 1)
    code.paragraph_format.space_before = code.paragraph_format.space_after = Pt(6)
    for p in d.paragraphs:
        ps = p._p.pPr.pStyle if p._p.pPr is not None else None
        if ps is not None and ps.val == "SourceCode":
            p.style = code
            longest = max((len(x) for x in p.text.split("\n")), default=0)
            size = 8 if longest <= 100 else max(7, 8 * 100 / longest)
            p.paragraph_format.left_indent = Cm(0.1)
            shd = shade_element("F3F5F7"); p._p.pPr.find(qn("w:ind")).addprevious(shd)
            for r in p.runs: r.font.size = Pt(size)
    for w in d.element.body.iter(qn("w:t")):                         # pandoc keeps the backslash of "\\|" inside code in tables
        if w.text and "\\|" in w.text: w.text = w.text.replace("\\|", "|")
    for t in d.tables:
        t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        b = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{side}")
            for k, v in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", "BFC7D1")): e.set(qn(f"w:{k}"), v)
            b.append(e)
        t._tbl.tblPr.find(qn("w:tblLayout")).addprevious(b)          # the schema fixes the order of these elements
        widths = column_widths(t)
        for col, w in zip(t.columns, widths): col.width = w
        for i, row in enumerate(t.rows):
            for c, w in zip(row.cells, widths):
                c.width = w
                if i == 0: c._tc.get_or_add_tcPr().append(shade_element("DCE6F1"))
                for p in c.paragraphs:
                    if i == 0: p.paragraph_format.keep_with_next = True
                    for r in p.runs:
                        r.font.size = Pt(8 if len(t.columns) > 5 else 9)
                        if i == 0: r.font.bold = True
        after = t._tbl.getnext()                                     # space between a table and the next text
        if after is not None and after.tag == qn("w:p"):
            Paragraph(after, None).paragraph_format.space_before = Pt(9)
    d.save(path)


def main():
    files = [Path(a).resolve() for a in sys.argv[1:]] or sorted(p for p in ROOT.glob("[0-9][0-9]_*/*.md"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for f in (ROOT / "assets/src").glob("*.dot"):
            subprocess.run(["dot", "-Tpng", "-Gdpi=170", str(f), "-o", str(tmp / f"{f.stem}.png")], check=True)
        for f in (ROOT / "assets").glob("flow_*.svg"):      # sequence diagrams have no .dot source, see tools/sequence.py
            if f"/{f.name})" in "".join(m.read_text() for m in files):
                import cairosvg; cairosvg.svg2png(url=str(f), write_to=str(tmp / f"{f.stem}.png"), scale=2)
        out = []
        for md in files:
            # Word and LibreOffice show PNG reliably, so the SVG links are replaced for these formats
            text = re.sub(r"\(\.\./assets/(\w+)\.svg\)", lambda m: f"({tmp / (m[1] + '.png')})" + image_width(tmp / f"{m[1]}.png"), md.read_text())
            text = re.sub(r"\(\.\./assets/(\w+)\.png\)", lambda m: f"({ROOT / "assets" / (m[1] + '.png')})" + image_width(ROOT / "assets" / f"{m[1]}.png"), text)
            text = add_contents(text)
            docx = md.with_suffix(".docx")
            subprocess.run(["pandoc", "-f", "markdown-implicit_figures-yaml_metadata_block+yaml_metadata_block", "--syntax-highlighting=none" if modern() else "--no-highlight", "-o", str(docx)], input=text, text=True, check=True)
            style(docx); out.append(str(docx)); print("docx", docx.relative_to(ROOT))
        by_dir = {}
        for o in out: by_dir.setdefault(str(Path(o).parent), []).append(o)
        for d, fs in by_dir.items():
            subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", d, *fs], check=True, capture_output=True)
        for o in out: check(o)
        print("pdf ", len(out), "files, table check passed")


def add_contents(text):
    """Clickable chapter list. (A Word TOC field would stay empty until the reader updates it.)"""
    head, body = re.match(r"(---\n.*?\n---\n)(.*)", text, re.S).groups()
    items, fenced, n, lines = [], False, 0, []
    for line in body.split("\n"):
        if line.startswith("```"): fenced = not fenced
        m = None if fenced else re.match(r"(#{1,2}) (.+)", line)
        if m:
            n += 1; items.append("    " * (len(m[1]) - 1) + f"- [{m[2]}](#c{n})"); line += f" {{#c{n}}}"
        lines.append(line)
    if items and items[0].startswith(" "): items = [i.strip() for i in items]
    return head + "\n**Contents**\n\n" + "\n".join(items) + "\n\n" + "\n".join(lines)


def check(docx):
    """Every table cell of the DOCX must be readable in the PDF."""
    pdf = subprocess.run(["pdftotext", "-layout", str(Path(docx).with_suffix(".pdf")), "-"], capture_output=True, text=True, check=True).stdout
    words = set(re.findall(r"\w{4,}", pdf)); squeezed = re.sub(r"\W", "", pdf)
    missing = [c.text for t in Document(docx).tables for r in t.rows for c in r.cells
               if (w := re.findall(r"\w{4,12}", c.text)) and sum(x in words or x in squeezed for x in w) < 0.6 * len(w)]
    if missing: raise SystemExit(f"{docx}: table text missing in the PDF: {missing[:3]}")


def modern():
    v = subprocess.run(["pandoc", "--version"], capture_output=True, text=True).stdout.split()[1].split(".")
    return (int(v[0]), int(v[1])) >= (3, 8)


def image_width(png):
    from PIL import Image
    w, h = Image.open(png).size
    cm = min(16.5, w / 170 * 2.54, 11 * w / h)
    return f"{{width={cm:.1f}cm}}"


if __name__ == "__main__":
    main()
