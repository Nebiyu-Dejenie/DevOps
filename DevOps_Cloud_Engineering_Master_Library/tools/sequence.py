"""Draws a sequence diagram as SVG.  seq(name, "A|B|C", one step per line: "A>B text", "= note", "= ! bad event")"""
import html
def seq(name, actors, steps, step=34):
    A = [a.strip() for a in actors.split("|")]; S = [s.strip() for s in steps.strip().split("\n") if s.strip()]; W = max(130, max(len(s) for s in S if s[0] != "=") * 6.4 / 1.6); W = min(W, 160); w = W * len(A) + 20; h = 70 + step * len(S) + 14
    x = {a: 20 + W * (i + .5) - 10 for i, a in enumerate(A)}; o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" font-family="Liberation Sans, Arial, sans-serif" font-size="12"><rect width="100%" height="100%" fill="white"/><defs><marker id="m" markerWidth="9" markerHeight="8" refX="8" refY="4" orient="auto"><path d="M0,0 L9,4 L0,8 z" fill="#1F4E79"/></marker></defs>']
    for a in A: o.append(f'<line x1="{x[a]:.0f}" y1="42" x2="{x[a]:.0f}" y2="{h-10:.0f}" stroke="#999" stroke-dasharray="3 3"/><rect x="{x[a]-W*.42:.0f}" y="10" width="{W*.84:.0f}" height="30" rx="5" fill="#E8F0FA" stroke="#1F4E79"/><text x="{x[a]:.0f}" y="30" text-anchor="middle" font-weight="bold">{html.escape(a)}</text>')
    y = 66
    for s in S:
        if s[0] == "=":
            t = s[1:].strip(); bad = t.startswith("!"); t = t.lstrip("! "); o.append(f'<rect x="14" y="{y-13}" width="{w-28:.0f}" height="20" rx="4" fill="{"#F9DDDD" if bad else "#FFF3DC"}"/><text x="{w/2:.0f}" y="{y+1}" text-anchor="middle" font-style="italic">{html.escape(t)}</text>')
        else:
            a, r = s.split(">", 1); b = next(z for z in sorted(A, key=len, reverse=True) if r.startswith(z)); t = r[len(b):].strip(); x1, x2 = x[a], x[b]; d = 2 if x2 > x1 else -2
            o.append(f'<line x1="{x1+d:.0f}" y1="{y+4}" x2="{x2-d:.0f}" y2="{y+4}" stroke="#1F4E79" stroke-width="1.4" marker-end="url(#m)"/>'); m = (x1 + x2) / 2; tw = len(t) * 6.1; m = max(tw/2 + 4, min(w - tw/2 - 4, m)); o.append(f'<rect x="{m-tw/2-2:.0f}" y="{y-12}" width="{tw+4:.0f}" height="13" fill="white" opacity=".9"/><text x="{m:.0f}" y="{y-1}" text-anchor="middle">{html.escape(t)}</text>')
        y += step
    open(f"assets/{name}.svg", "w").write("\n".join(o) + "\n</svg>\n")
