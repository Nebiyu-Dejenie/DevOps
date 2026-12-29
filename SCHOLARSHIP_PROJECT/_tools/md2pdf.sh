#!/bin/bash
# usage: md2pdf.sh file.md [landscape]  -> file.pdf next to the md (HTML via pandoc, printed by Chromium/Playwright)
# Fallback (Phase 9): if Chromium/Playwright is not available, LibreOffice prints the same HTML (same CSS, plain footer).
set -e
SPD="$(cd "$(dirname "$(realpath "$0")")" && pwd)"
md="$1"; base="${md%.md}"; tmp=$(mktemp -d)
pandoc "$md" -s --metadata lang=en --css "$SPD/doc.css" --embed-resources -o "$tmp/doc.html" 2>/dev/null || pandoc "$md" -s -c "$SPD/doc.css" --self-contained -o "$tmp/doc.html"
if ! node "$SPD/md2pdf.js" "$tmp/doc.html" "$(realpath "$base").pdf" "${2:-portrait}" 2>/dev/null; then
  if [ "${2:-portrait}" = "landscape" ]; then sed -i 's#</head>#<style>@page { size: A4 landscape; }</style></head>#' "$tmp/doc.html"; fi
  soffice --headless --convert-to pdf:writer_web_pdf_Export --outdir "$tmp" "$tmp/doc.html" >/dev/null 2>&1
  mv "$tmp/doc.pdf" "$(realpath "$base").pdf"
fi
rm -rf "$tmp"; echo "$(stat -c %s "$base.pdf") $base.pdf $(pdfinfo "$base.pdf" | grep Pages)"
