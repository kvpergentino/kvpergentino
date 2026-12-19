"""Visual identity for github.com/kvpergentino.

One language everywhere: filled points and rings. Greys carry everything;
the gold ring marks the one point that matters (it comes from the logo).
Standard library only, so the GitHub Action needs no installs.
"""
import base64
import math
import random
from pathlib import Path

FONT_DIR = Path(__file__).parent / "fonts"

PALETTES = {
    "dark": dict(card="#181818", line="#2C2C2C", text="#E6E6E6", text2="#CACACA", mid="#8C8C8C",
                 dim="#4A4A4A", faint="#242424", teal="#D9A55A", teal_text="#E6BC7A", page="#0D1117"),
    "light": dict(card="#F4F3F1", line="#DCDAD6", text="#21201E", text2="#33312E", mid="#64615C",
                  dim="#B4B1AC", faint="#E9E7E4", teal="#A87728", teal_text="#855C17", page="#FFFFFF"),
}

FONTS = {  # css family name -> (weight, file)
    "Cond": [(400, "PlexCond-400.woff2"), (500, "PlexCond-500.woff2"), (600, "PlexCond-600.woff2")],
    "Sans": [(400, "PlexSans-400.woff2")],
    "Mono": [(400, "PlexMono-400.woff2")],
}


def _subset(file, chars):
    """Keep only the glyphs a small graphic needs (fontTools; used for badges)."""
    import io
    from fontTools import subset
    from fontTools.ttLib import TTFont
    f = TTFont(str(FONT_DIR / file))
    sub = subset.Subsetter(subset.Options(flavor="woff2"))
    sub.populate(text=chars)
    sub.subset(f)
    buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
    return buf.getvalue()


def font_css(families=("Cond", "Sans"), chars=None, weights=None):
    out = []
    for fam in families:
        for weight, file in FONTS[fam]:
            if weights and weight not in weights:
                continue
            raw = _subset(file, chars) if chars else (FONT_DIR / file).read_bytes()
            data = base64.b64encode(raw).decode()
            out.append(f"@font-face{{font-family:{fam};font-weight:{weight};"
                       f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(out)


_ADV = {}


def text_width(s, size, file="PlexSans-400.woff2"):
    """Advance width of a string, read from the font itself (fontTools only needed when building badges)."""
    if file not in _ADV:
        from fontTools.ttLib import TTFont
        f = TTFont(str(FONT_DIR / file))
        cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
        _ADV[file] = (cmap, hmtx, upm)
    cmap, hmtx, upm = _ADV[file]
    return sum(hmtx[cmap.get(ord(ch), cmap[32])][0] for ch in s) * size / upm


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def used_chars(body):
    import html, re
    return "".join(sorted(set(html.unescape("".join(re.findall(r">([^<>]+)</text>", body)))))) or " "


def svg(w, h, body, title, families=("Cond", "Sans"), chars=None, weights=None):
    """Fonts are embedded and cut down to the characters this graphic actually uses."""
    chars = chars or used_chars(body)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>'
            f'<style>{font_css(families, chars, weights)}text{{font-kerning:normal}}</style>{body}</svg>')


def text(x, y, s, size, fill, family="Cond", weight=400, anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-weight="{weight}" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>')


def circle(cx, cy, r, fill="none", stroke=None, sw=0, extra=""):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.2f}" fill="{fill}"{st} {extra}/>'


def frame(w, h, p, r=16):
    return f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="{p["card"]}" stroke="{p["line"]}" stroke-width="2"/>'


# ---------- the mark: ring (teal), large point, small point ----------
def mark(cx, cy, size, p, ring_w=None):
    s = size / 200
    rw = ring_w or 4.5 * s
    return (circle(cx + 12 * s, cy - 30 * s, 13.5 * s, stroke=p["teal"], sw=rw) +
            circle(cx - 13 * s, cy + 2 * s, 14.5 * s, fill=p["text"]) +
            circle(cx + 3 * s, cy + 25 * s, 8.5 * s, fill=p["mid"]))


def mark_svg(size, p, framed=True):
    c = size / 2
    body = ""
    if framed:
        body += circle(c, c, c - 1, fill=p["card"], stroke=p["line"], sw=2)
    body += mark(c, c, size, p)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 {size} {size}" role="img" aria-label="kat">{body}</svg>')


# ---------- graphic elements ----------
def dot_columns(x0, base, width, values, labels, p, step=8.0, r=3.3, label_dy=124):
    """One column per period, one point per 0.1 p.p.; filled = rise, ring = fall.
    The latest period is the only teal one."""
    cw = width / len(values)
    out = [f'<line x1="{x0}" x2="{x0+width}" y1="{base}" y2="{base}" stroke="{p["dim"]}" stroke-width="1.5"/>']
    for i, v in enumerate(values):
        n = max(1, round(abs(v) * 10)) if v != 0 else 0
        cx = x0 + i * cw + cw / 2
        last = i == len(values) - 1
        for k in range(n):
            cy = base - 11 - k * step if v > 0 else base + 11 + k * step
            if v > 0:
                out.append(circle(cx, cy, r, fill=p["teal"] if last else p["mid"]))
            else:
                out.append(circle(cx, cy, r - .6, stroke=p["teal"] if last else p["mid"], sw=1.8))
        if v == 0:
            out.append(circle(cx, base, 2, fill=p["mid"]))
        if last:
            top = base - 11 - (n - 1) * step if v > 0 else base + 11 + (n - 1) * step
            out.append(circle(cx, top, 11, stroke=p["teal"], sw=2.6))
        out.append(text(cx, base + label_dy, labels[i], 17, p["teal_text"] if last else p["mid"], anchor="middle",
                        weight=600 if last else 400))
    return "".join(out), cw


def dot_field(x0, y0, w, h, n, p, seed=7, flags=()):
    rnd = random.Random(seed)
    centers = [(.25, .4), (.6, .3), (.75, .7), (.4, .75)]
    out = []
    for _ in range(n):
        cx_, cy_ = rnd.choice(centers)
        x = x0 + min(w, max(0, (cx_ + rnd.gauss(0, .13)) * w))
        y = y0 + min(h, max(0, (cy_ + rnd.gauss(0, .16)) * h))
        out.append(circle(x, y, 2.2, fill=p["mid"], extra=f'opacity="{.35 + rnd.random()*.45:.2f}"'))
    for x, y in flags:
        out.append(circle(x, y, 3, fill=p["text"]) + circle(x, y, 10, stroke=p["teal"], sw=2.6))
    return "".join(out)


def motif_knn(x0, y0, w, h, p, seed=5):
    """A question (teal ring) linked to its three nearest passages: how retrieval works."""
    rnd = random.Random(seed)
    pts = [(x0 + rnd.random() * w, y0 + rnd.random() * h) for _ in range(46)]
    q = (x0 + w * .52, y0 + h * .5)
    near = sorted([t for t in pts if math.dist(t, q) > 30], key=lambda t: math.dist(t, q))[:3]
    out = [f'<line x1="{q[0]:.1f}" y1="{q[1]:.1f}" x2="{a:.1f}" y2="{b:.1f}" stroke="{p["teal"]}" stroke-width="2.4"/>' for a, b in near]
    out += [circle(a, b, 3, fill=p["dim"] if (a, b) not in near else p["text"]) for a, b in pts]
    out.append(circle(*q, 5.5, fill=p["teal"]) + circle(*q, 15, stroke=p["teal"], sw=2.6))
    return "".join(out)


def motif_pipeline(x0, y0, w, h, p, steps=("IBGE", "dbt", "DuckDB", "README")):
    """Source to published chart, each step a point; the output is the teal ring."""
    out = []
    n = len(steps)
    ys = [y0 + h * .45] * n
    xs = [x0 + i * w / (n - 1) for i in range(n)]
    for i in range(n - 1):
        out.append(f'<line x1="{xs[i]:.1f}" y1="{ys[i]:.1f}" x2="{xs[i+1]:.1f}" y2="{ys[i+1]:.1f}" stroke="{p["dim"]}" stroke-width="2.4"/>')
    for i, (x, y, s) in enumerate(zip(xs, ys, steps)):
        last = i == n - 1
        out.append(circle(x, y, 11, fill=p["card"], stroke=p["teal"] if last else p["mid"], sw=3))
        out.append(circle(x, y, 4.5, fill=p["teal"] if last else p["text"]))
        out.append(text(x, y + 38, s, 18, p["teal_text"] if last else p["mid"], anchor="middle", weight=500 if last else 400))
    return "".join(out)


def motif_pipeline_v(x0, y0, h, p, steps=("IBGE API", "Python", "GitHub Action", "README chart")):
    """Vertical pipeline: each step a ring with a point, data points travelling between steps.
    The published output is the teal ring."""
    n = len(steps)
    ys = [y0 + i * h / (n - 1) for i in range(n)]
    out = [f'<line x1="{x0}" y1="{ys[0]:.1f}" x2="{x0}" y2="{ys[-1]:.1f}" stroke="{p["dim"]}" stroke-width="2.4"/>']
    for i in range(n - 1):
        for k in range(1, 4):
            out.append(circle(x0, ys[i] + k * (ys[i + 1] - ys[i]) / 4, 3.2, fill=p["mid"]))
    for i, (y, s) in enumerate(zip(ys, steps)):
        last = i == n - 1
        out.append(circle(x0, y, 15, fill=p["card"], stroke=p["teal"] if last else p["mid"], sw=3))
        out.append(circle(x0, y, 6, fill=p["teal"] if last else p["text"]))
        out.append(text(x0 + 30, y + 7, s, 21, p["teal_text"] if last else p["text2"], weight=500 if last else 400))
    return "".join(out)


def motif_matrix(x0, y0, p, rows=7, cols=9, cell=19, gap=3, seed=9):
    """Organism x antibiotic matrix, one band flagged."""
    rnd = random.Random(seed)
    def mix(a, b, t):
        a = [int(a[i:i+2], 16) for i in (1, 3, 5)]; b = [int(b[i:i+2], 16) for i in (1, 3, 5)]
        return "#" + "".join(f"{round(a[k]+(b[k]-a[k])*t):02x}" for k in range(3))
    out = []
    for i in range(rows):
        for j in range(cols):
            v = min(1, .12 + .75 * abs(math.sin(i * 1.7 + j * .9)) * rnd.random() + (.4 if i == 2 and j > 5 else 0))
            out.append(f'<rect x="{x0+j*(cell+gap)}" y="{y0+i*(cell+gap)}" width="{cell}" height="{cell}" rx="3" fill="{mix(p["faint"], p["text2"], v)}"/>')
    out.append(f'<rect x="{x0+6*(cell+gap)-5}" y="{y0+2*(cell+gap)-5}" width="{3*(cell+gap)+7}" height="{cell+10}" rx="6" fill="none" stroke="{p["teal"]}" stroke-width="3"/>')
    return "".join(out)


def motif_document(x0, y0, p, seed=13):
    rnd = random.Random(seed)
    out = [f'<rect x="{x0}" y="{y0}" width="130" height="172" rx="5" fill="{p["card"]}" stroke="{p["dim"]}" stroke-width="2"/>',
           f'<rect x="{x0+16}" y="{y0+16}" width="62" height="8" rx="2" fill="{p["text"]}"/>']
    for i in range(11):
        hl = i == 4
        out.append(f'<rect x="{x0+16}" y="{y0+36+i*12}" width="{98 if hl else 70+rnd.random()*26:.0f}" height="4.5" rx="2" fill="{p["teal"] if hl else p["dim"]}"/>')
    return "".join(out)


def motif_bars(x0, y0, w, p, values=(.95, .7, .52, .38, .25, .16)):
    return "".join(f'<rect x="{x0}" y="{y0+k*24}" width="{w*v:.0f}" height="15" rx="3" fill="{p["teal"] if k == 0 else p["dim"]}"/>' for k, v in enumerate(values))
