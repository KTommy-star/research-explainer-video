#!/usr/bin/env python3
"""Build the README editorial SVGs (light/dark pairs) for research-explainer-video.

Everything is hand-composed geometry; all typography is converted to outlined paths
(Inter variable font shipped in assets/template/fonts/Inter.ttf, SIL OFL) so the
exported files contain zero <text> nodes and no font dependency.

Legibility target: GitHub renders a 1200-wide image at ~880 px, so every label is sized
for that column — body labels >= 18 px on the canvas (>= 13 px on screen), titles 60 px+,
strokes >= 2.4 px — and each asset ships a light and a -dark variant with its own palette.

Run:  python3 assets/editorial/src/make_art.py        (needs fonttools)
Out:  assets/editorial/{banner,strip,templates}{,-dark}.svg
"""
from __future__ import annotations

import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[3]
FONT = ROOT / "assets" / "template" / "fonts" / "Inter.ttf"
OUT = ROOT / "assets" / "editorial"

LIGHT = dict(ink="#141a24", ink2="#2b3442", muted="#4a5464", line="#d5cdbd", card="#ffffff", paper="#fbf8f1",
             paper2="#efe8d8", edge="#b9af99", navy="#182231", navy2="#26364d", cream="#fff6e4",
             sky="#1b5c8c", amber="#a85a1f", coral="#a83a36", chip="#efeae0", teal="#1f6f6a")
DARK = dict(ink="#f1f5fb", ink2="#dbe3ee", muted="#a7b3c6", line="#2e394b", card="#161d29", paper="#f5f0e3",
            paper2="#e4dbc6", edge="#948a75", navy="#1b2637", navy2="#2b3d57", cream="#fff3dc",
            sky="#86ccff", amber="#ffb884", coral="#ff9797", chip="#1b2433", teal="#66d6c9")

_fonts: dict = {}


def _font(wght: int, opsz: int = 14):
    key = (wght, opsz)
    if key not in _fonts:
        f = TTFont(str(FONT))
        inst = instantiateVariableFont(f, {"wght": wght, "opsz": opsz}, inplace=False)
        _fonts[key] = (inst, inst.getGlyphSet(), inst["cmap"].getBestCmap(), inst["head"].unitsPerEm, inst["hmtx"])
    return _fonts[key]


def fmt(v: float) -> str:
    s = ("%.1f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def outline(text: str, size: float, x: float, y: float, fill: str, wght: int = 600, opsz: int = 14,
            track: float = 0.0, anchor: str = "start", opacity: float | None = None) -> tuple[str, float]:
    """Return (svg fragment, width). y is the text baseline."""
    font, gs, cmap, upem, hmtx = _font(wght, opsz)
    sc = size / upem
    adv = []
    for ch in text:
        g = cmap.get(ord(ch))
        adv.append((hmtx[g][0] * sc + track * size) if g else size * 0.32)
    width = sum(adv) - (track * size if text else 0)
    cur = x - (width if anchor == "end" else width / 2 if anchor == "middle" else 0)
    parts = []
    for ch, a in zip(text, adv):
        g = cmap.get(ord(ch))
        if g and ch != " ":
            pen = SVGPathPen(gs, ntos=lambda v: str(int(round(v))))
            tpen = TransformPen(pen, (sc, 0, 0, -sc, cur, y))
            gs[g].draw(tpen)
            d = pen.getCommands()
            if d:
                parts.append(d)
        cur += a
    op = "" if opacity is None else f' opacity="{opacity}"'
    return f'<path d="{" ".join(parts)}" fill="{fill}"{op}/>', width


def rrect(x, y, w, h, r, fill, stroke=None, sw=1.0, extra=""):
    st = f' stroke="{stroke}" stroke-width="{fmt(sw)}"' if stroke else ""
    return f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" rx="{fmt(r)}" fill="{fill}"{st}{extra}/>'


def circle(cx, cy, r, fill="none", stroke=None, sw=1.5, extra=""):
    st = f' stroke="{stroke}" stroke-width="{fmt(sw)}"' if stroke else ""
    return f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(r)}" fill="{fill}"{st}{extra}/>'


def svg_wrap(vb: str, title: str, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-labelledby="t">\n'
            f'<title id="t">{title}</title>\n{body}\n</svg>\n')


# ----------------------------------------------------------------------------------------------
# Banner 1200x424 — "paper -> 17-shot timeline -> film"
# ----------------------------------------------------------------------------------------------
DUR = [10, 5, 5, 5, 5, 11, 10, 10, 10, 10, 14, 8, 8, 8, 9, 11, 8]
MARKS = {5: "arc", 7: "slash", 11: "band", 13: "star", 15: "band"}


def banner(p: dict, dark: bool) -> str:
    b = []
    # headline
    t, _ = outline("Research Explainer Video", 64, 44, 90, p["ink"], wght=800, opsz=32, track=-0.02)
    b.append(t)
    s, _ = outline("Any paper (PDF or LaTeX) + repo + website  →  a 2–3 min research film at 1080p60",
                   24, 46, 136, p["muted"], wght=500, opsz=14)
    b.append(s)
    # version pill (top right)
    b.append(rrect(944, 44, 220, 46, 23, p["chip"], p["line"], 1.6))
    c, _ = outline("AGENT SKILL · v3.7", 17, 1054, 74.5, p["ink"], wght=700, opsz=14, track=0.06, anchor="middle")
    b.append(c)

    # ---- paper sheet (left) ----
    px, py, pw, ph = 46, 182, 144, 186
    b.append(f'<g transform="rotate(-4 {px + pw / 2} {py + ph / 2})">')
    b.append(rrect(px + 5, py + 7, pw, ph, 10, p["line"], None, extra=' opacity=".6"'))
    b.append(rrect(px, py, pw, ph, 10, p["paper"], p["edge"], 1.8))
    b.append(rrect(px + 16, py + 18, 62, 11, 5.5, p["ink"]))
    for i in range(6):
        w = pw - 32 if i not in (2, 5) else pw - 58
        b.append(rrect(px + 16, py + 44 + i * 16, w, 6, 3, p["muted"], extra=' opacity=".55"'))
    b.append(rrect(px + 16, py + ph - 38, 82, 26, 13, p["sky"]))
    tag, _ = outline("PDF / TeX", 14.5, px + 57, py + ph - 19.5, "#ffffff", wght=700, track=0.04, anchor="middle")
    b.append(tag)
    b.append("</g>")
    # dotted arrow paper -> film
    ax0, ax1, ay = 206, 250, 272
    b.append(f'<path d="M{ax0} {ay} H{ax1}" stroke="{p["muted"]}" stroke-width="3.2" stroke-dasharray="1 9" stroke-linecap="round" fill="none"/>')
    b.append(f'<path d="M{ax1 - 10} {ay - 8} L{ax1 + 2} {ay} L{ax1 - 10} {ay + 8}" stroke="{p["muted"]}" stroke-width="3.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

    # ---- film strip (center) ----
    sx, sy, sw, sh = 262, 196, 762, 136
    b.append(rrect(sx - 8, sy, sw + 16, sh, 16, p["navy"]))
    holes = []
    nh = int((sw + 16 - 28) // 27)
    for i in range(nh):
        hx = sx + 4 + i * 27
        holes.append(rrect(hx, sy + 7, 14, 9, 2.6, p["cream"], extra=' opacity=".85"'))
        holes.append(rrect(hx, sy + sh - 16, 14, 9, 2.6, p["cream"], extra=' opacity=".85"'))
    b.append("".join(holes))
    ix, iw = sx + 12, sw - 10
    tot = float(sum(DUR))
    cur = ix
    for i, d in enumerate(DUR):
        cw = iw * d / tot
        x0, y0, ch = cur, sy + 24, sh - 48
        if (i % 5) not in (2, 3):
            b.append(rrect(x0 + 1.8, y0, cw - 3.6, ch, 5, p["navy2"]))
            b.append(rrect(x0 + 9, y0 + 11, max(8, cw * 0.44), 8, 4, p["cream"], extra=' opacity=".95"'))
            b.append(rrect(x0 + 9, y0 + 25, max(6, cw * 0.32), 6, 3, p["sky"]))
            b.append(circle(x0 + cw - 14, y0 + ch - 14, 4.2, p["amber"] if i % 2 else p["coral"]))
        else:
            b.append(rrect(x0 + 1.8, y0, cw - 3.6, ch, 5, p["paper"], p["edge"], 1.0))
            b.append(rrect(x0 + 9, y0 + 11, max(8, cw * 0.42), 8, 4, p["ink"]))
            for k in range(3):
                b.append(rrect(x0 + 9, y0 + 25 + k * 9, max(6, cw * (0.52 - 0.07 * k)), 5, 2.5, p["muted"], extra=' opacity=".65"'))
            b.append(circle(x0 + cw - 13, y0 + 16, 5, p["sky"]))
        cur += cw
    # transition marks above the strip
    cur = ix
    for i, d in enumerate(DUR + [0]):
        if i in MARKS:
            k = MARKS[i]; x = cur
            if k == "arc":
                b.append(f'<path d="M{x - 24:.1f} {sy - 10} Q{x:.1f} {sy - 46} {x + 24:.1f} {sy - 10}" fill="none" stroke="{p["sky"]}" stroke-width="4" stroke-linecap="round"/>')
                b.append(circle(x, sy - 34, 5.5, p["sky"]))
            elif k == "slash":
                b.append(f'<path d="M{x - 12:.1f} {sy - 14} L{x + 12:.1f} {sy - 42}" stroke="{p["amber"]}" stroke-width="4.4" stroke-linecap="round"/>')
                b.append(f'<path d="M{x - 2:.1f} {sy - 42} L{x + 14:.1f} {sy - 37}" stroke="{p["amber"]}" stroke-width="2.8" stroke-linecap="round" opacity=".65"/>')
            elif k == "band":
                b.append(f'<path d="M{x:.1f} {sy - 12} l11 -28 h12 l-11 28 z" fill="{p["coral"]}"/>')
            else:
                b.append(f'<path d="M{x:.1f} {sy - 42} l4.4 12.6 L{x + 17:.1f} {sy - 29.4} l-12.6 4.4 L{x:.1f} {sy - 12} l-4.4 -12.6 L{x - 17:.1f} {sy - 29.4} l12.6 4.4 z" fill="{p["amber"]}"/>')
        cur += iw * d / tot
    # ruler under strip
    ry = sy + sh + 22
    b.append(f'<path d="M{sx} {ry} H{sx + sw}" stroke="{p["line"]}" stroke-width="2.6"/>')
    for sec in (0, 25, 50, 75, 100, 125, 150):
        x = sx + sw * sec / 150.0
        strong = sec % 50 == 0
        b.append(f'<path d="M{x:.1f} {ry - 8} V{ry + 8}" stroke="{p["ink2"]}" stroke-width="{3.2 if strong else 2.2}" opacity="{1 if strong else .65}"/>')
        lab, _ = outline(f"{sec}s", 19, x, ry + 32, p["muted"], wght=600, anchor="middle")
        b.append(lab)

    # ---- film tile (right) ----
    fx, fy, fw, fh = 1050, 196, 104, 82
    b.append(rrect(fx, fy, fw, fh, 12, p["navy"]))
    b.append(circle(fx + fw / 2, fy + fh / 2, 18, p["cream"], None, extra=' opacity=".96"'))
    b.append(f'<path d="M{fx + fw / 2 - 5.5} {fy + fh / 2 - 9} L{fx + fw / 2 + 9} {fy + fh / 2} L{fx + fw / 2 - 5.5} {fy + fh / 2 + 9} Z" fill="{p["coral"]}"/>')
    for row in range(2):
        yy = fy + 7 + row * (fh - 22)
        for k in range(3):
            b.append(rrect(fx + 8 + k * 31, yy, 20, 7, 2.4, p["cream"], extra=' opacity=".55"'))
    t1, _ = outline("H.264 High", 20, fx + fw / 2, fy + fh + 32, p["ink"], wght=700, anchor="middle")
    b.append(t1)
    t2, _ = outline("AAC 48 kHz", 16, fx + fw / 2, fy + fh + 55, p["muted"], wght=500, anchor="middle")
    b.append(t2)
    t3, _ = outline("−14 LUFS", 16, fx + fw / 2, fy + fh + 76, p["muted"], wght=500, anchor="middle")
    b.append(t3)

    # mode legend (bottom, 19 px)
    d1, _ = outline("DARK MODE · concepts, mechanisms", 19, sx, 414, p["sky"], wght=700, track=0.01)
    b.append(d1)
    d2, _ = outline("LIGHT MODE · paper, tables, numbers", 19, sx + sw, 414, p["amber"], wght=700, track=0.01, anchor="end")
    b.append(d2)
    return "\n".join(b)


# ----------------------------------------------------------------------------------------------
# Strip 1200x212 — five stations: audio -> preflight -> render -> qa -> deliver
# ----------------------------------------------------------------------------------------------
STATIONS = [
    ("01", "AUDIO", "tts → fit → mix"),
    ("02", "PREFLIGHT", "4 gates"),
    ("03", "RENDER", "auto chunks · concat"),
    ("04", "QA", "0 FAIL gate"),
    ("05", "DELIVER", "three deliverables"),
]


def station_icon(kind: str, cx: float, cy: float, p: dict) -> str:
    ink, sky, amber, coral = p["ink"], p["sky"], p["amber"], p["coral"]
    g = []
    if kind == "01":
        hs = [12, 28, 18, 40, 26, 46, 22, 36, 14, 30, 16, 24, 11]
        for i, h in enumerate(hs):
            x = cx - 40 + i * 6.4
            col = sky if i % 3 else (amber if i % 3 == 1 else coral)
            g.append(rrect(x, cy - h / 2, 3.8, h, 1.9, col))
    elif kind == "02":
        for i, (w, col) in enumerate([(58, "ink"), (46, "sky"), (64, "amber"), (52, "coral")]):
            y = cy - 30 + i * 16
            g.append(rrect(cx - 38, y, 18, 11, 3, col))
            g.append(f'<path d="M{cx - 13} {fmt(y + 5.5)} l3.6 4 l7.2 -8.4" fill="none" stroke="{ink}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>')
            g.append(rrect(cx + 6, y + 2, w - 40, 7, 3.5, p["muted"], extra=' opacity=".55"'))
    elif kind == "03":
        for i in range(3):
            x = cx - 44 + i * 32
            g.append(rrect(x, cy - 28, 28, 36, 5, p["navy2"] if i != 1 else p["navy"]))
            g.append(rrect(x + 5, cy - 35, 18, 5, 2, p["cream"], extra=' opacity=".85"'))
            g.append(rrect(x + 5, cy + 11, 18, 5, 2, p["cream"], extra=' opacity=".85"'))
            g.append(circle(x + 14, cy - 10, 4.6, [sky, amber, coral][i]))
        g.append(f'<path d="M{cx - 52} {cy + 24} H{cx + 52}" stroke="{ink}" stroke-width="2.6" stroke-dasharray="4 5" stroke-linecap="round"/>')
    elif kind == "04":
        g.append(circle(cx - 7, cy - 5, 22, "none", ink, 3.4))
        g.append(f'<path d="M{cx + 9} {cy + 11} L{cx + 30} {cy + 32}" stroke="{ink}" stroke-width="4" stroke-linecap="round"/>')
        g.append(f'<path d="M{cx - 18} {cy - 5} l7.5 8 l15 -17" fill="none" stroke="{sky}" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/>')
    else:
        g.append(rrect(cx - 40, cy - 28, 34, 44, 5, p["paper"], p["edge"], 1.5))
        g.append(rrect(cx - 34, cy - 20, 22, 16, 3, p["sky"], extra=' opacity=".9"'))
        g.append(rrect(cx - 34, cy + 2, 22, 4, 2, p["muted"], extra=' opacity=".6"'))
        g.append(rrect(cx - 34, cy + 9, 16, 4, 2, p["muted"], extra=' opacity=".6"'))
        g.append(rrect(cx + 4, cy - 26, 38, 26, 4, p["navy2"]))
        g.append(f'<path d="M{cx + 17} {cy - 19} l10 6 l-10 6 z" fill="{p["cream"]}"/>')
        g.append(f'<path d="M{cx + 6} {cy + 9} l7 11 h20 l7 -11 z" fill="{p["amber"]}" opacity=".92"/>')
    return "".join(g)


def strip(p: dict, dark: bool) -> str:
    b = []
    xs = [120, 364, 608, 852, 1096]
    b.append(f'<path d="M52 82 H1148" stroke="{p["line"]}" stroke-width="2.6" stroke-dasharray="3 8" stroke-linecap="round"/>')
    for i, (num, name, sub) in enumerate(STATIONS):
        cx = xs[i]
        b.append(circle(cx, 82, 50, p["card"], p["line"], 1.8))
        b.append(station_icon(num, cx, 82, p))
        b.append(circle(cx - 42, 42, 17, p["ink"]))
        nb, _ = outline(num, 15.5, cx - 42, 47.5, p["card"], wght=800, anchor="middle")
        b.append(nb)
        nm, _ = outline(name, 27, cx, 166, p["ink"], wght=800, track=0.02, anchor="middle")
        b.append(nm)
        sb, _ = outline(sub, 18.5, cx, 196, p["muted"], wght=500, anchor="middle")
        b.append(sb)
    return "\n".join(b)


# ----------------------------------------------------------------------------------------------
# Templates 1200x210 — 9 shot templates
# ----------------------------------------------------------------------------------------------
def tile(kind: str, x: float, y: float, p: dict) -> str:
    w, h = 116, 72
    ink, sky, amber, coral, muted = p["ink"], p["sky"], p["amber"], p["coral"], p["muted"]
    g = [rrect(x, y, w, h, 9, p["card"], p["line"], 1.8)]
    if kind == "hero":
        g.append(circle(x + w * 0.72, y + h * 0.5, 19, p["navy2"]))
        g.append(circle(x + w * 0.72, y + h * 0.5, 7, amber))
        g.append(rrect(x + 13, y + 18, 44, 9, 4.5, ink))
        g.append(rrect(x + 13, y + 33, 54, 6, 3, coral))
        g.append(rrect(x + 13, y + 44, 34, 6, 3, muted, extra=' opacity=".55"'))
    elif kind == "paper":
        g.append(rrect(x + 50, y + 9, 32, 46, 3.5, p["paper"], p["edge"], 1.3))
        g.append(rrect(x + 36, y + 17, 32, 46, 3.5, p["paper"], p["edge"], 1.3))
        g.append(rrect(x + 42, y + 25, 20, 5, 2.5, ink))
        for k in range(4):
            g.append(rrect(x + 42, y + 34 + k * 6, 22, 2.8, 1.4, muted, extra=' opacity=".6"'))
        g.append(rrect(x + 11, y + 20, 20, 7, 3.5, amber))
        g.append(rrect(x + 11, y + 34, 24, 9, 4.5, ink))
    elif kind == "chapter":
        g.append(circle(x + 25, y + 36, 13, "none", amber, 3.2))
        g.append(f'<path d="M{x + 20} {y + 36} h10" stroke="{amber}" stroke-width="3.2" stroke-linecap="round"/>')
        g.append(rrect(x + 48, y + 20, 56, 11, 5.5, ink))
        g.append(rrect(x + 48, y + 36, 40, 7, 3.5, coral))
        for k, c in enumerate((sky, amber, coral)):
            g.append(rrect(x + 48 + k * 18, y + 48, 14, 5, 2.5, c))
    elif kind == "matrix":
        for r in range(4):
            for c in range(5):
                col = [muted, sky, amber, coral][(r * 2 + c) % 4]
                g.append(circle(x + 27 + c * 16, y + 20 + r * 10, 3.8, col, None, extra=' opacity=".85"'))
        g.append(rrect(x + 13, y + 58, 28, 5, 2.5, ink))
    elif kind == "chart":
        for k, (hh, c) in enumerate([(16, muted), (28, sky), (40, ink), (52, amber)]):
            g.append(rrect(x + 18 + k * 21, y + 58 - hh, 14, hh, 3, c))
        g.append(f'<path d="M{x + 14} {y + 14} l22 14 l17 -9 l17 8" fill="none" stroke="{coral}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == "gauge":
        g.append(f'<path d="M{x + 30} {y + 52} A 30 30 0 0 1 {x + 88} {y + 52}" fill="none" stroke="{p["line"]}" stroke-width="7" stroke-linecap="round"/>')
        g.append(f'<path d="M{x + 30} {y + 52} A 30 30 0 0 1 {x + 72} {y + 28}" fill="none" stroke="{amber}" stroke-width="7" stroke-linecap="round"/>')
        g.append(circle(x + 59, y + 52, 5.5, ink))
        g.append(rrect(x + 43, y + 59, 32, 5, 2.5, ink))
    elif kind == "fork":
        g.append(circle(x + 25, y + 36, 7, ink))
        g.append(f'<path d="M{x + 32} {y + 36} C {x + 52} {y + 36}, {x + 56} {y + 20}, {x + 80} {y + 20}" fill="none" stroke="{sky}" stroke-width="3.6" stroke-linecap="round"/>')
        g.append(f'<path d="M{x + 32} {y + 36} C {x + 52} {y + 36}, {x + 56} {y + 52}, {x + 80} {y + 52}" fill="none" stroke="{coral}" stroke-width="3.6" stroke-linecap="round"/>')
        g.append(circle(x + 85, y + 20, 6, sky))
        g.append(circle(x + 85, y + 52, 6, coral))
    elif kind == "lanes":
        for k, (c, ww) in enumerate([(sky, 38), (amber, 56), (coral, 26)]):
            yy = y + 18 + k * 15
            g.append(circle(x + 17, yy + 3.5, 4.6, c))
            g.append(f'<path d="M{x + 28} {yy + 3.5} H{x + 28 + ww}" stroke="{c}" stroke-width="3.6" stroke-linecap="round" opacity=".88"/>')
            g.append(circle(x + 33 + ww, yy + 3.5, 4.2, p["card"], c, 2.2))
        g.append(f'<path d="M{x + 15} {y + 64} H{x + 102}" stroke="{p["line"]}" stroke-width="2"/>')
    else:  # outro
        for r in range(3):
            for c in range(3):
                if (r + c) % 2 == 0 or (r == 1 and c == 1):
                    g.append(rrect(x + 72 + c * 9, y + 18 + r * 9, 7, 7, 1.4, ink))
        g.append(rrect(x + 13, y + 22, 48, 10, 5, ink))
        g.append(rrect(x + 13, y + 39, 36, 6, 3, muted, extra=' opacity=".55"'))
        g.append(rrect(x + 13, y + 50, 24, 6, 3, coral))
    return "".join(g)


TEMPLATES = [("hero", "HERO"), ("paper", "PAPER"), ("chapter", "CHAPTER"), ("matrix", "MATRIX"), ("chart", "CHART"),
             ("gauge", "GAUGE"), ("fork", "FORK"), ("lanes", "LANES"), ("outro", "OUTRO")]


def templates(p: dict, dark: bool) -> str:
    b = []
    for i, (kind, name) in enumerate(TEMPLATES):
        x = 20 + i * 130
        b.append(tile(kind, x, 16, p))
        lab, _ = outline(name, 19.5, x + 58, 116, p["ink2"], wght=700, track=0.04, anchor="middle")
        b.append(lab)
    cap, _ = outline("one idea per shot  ·  dark = concept  ·  light = paper evidence  ·  cuts on whole seconds",
                     19, 600, 152, p["muted"], wght=500, anchor="middle")
    b.append(cap)
    legend = [(p["sky"], "tunnel (once)"), (p["amber"], "whip"), (p["coral"], "curtain / flash")]
    parts = []
    for col, lab in legend:
        _, w = outline(lab, 17.5, 0, -100, p["muted"], wght=600)   # measure only
        parts.append((col, lab, w))
    total = sum(24 + w for _, _, w in parts) + 30 * (len(parts) - 1)
    x = 600 - total / 2
    for col, lab, w in parts:
        b.append(circle(x + 6, 183, 6.5, col))
        t, _ = outline(lab, 17.5, x + 20, 189.5, p["ink2"], wght=600)
        b.append(t)
        x += 20 + w + 30
    return "\n".join(b)


def build_one(name: str, vb: str, fn, title: str):
    OUT.mkdir(parents=True, exist_ok=True)
    for suffix, pal, dark in (("", LIGHT, False), ("-dark", DARK, True)):
        body = fn(pal, dark)
        path = OUT / f"{name}{suffix}.svg"
        path.write_text(svg_wrap(vb, title, body), encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size / 1024:.1f} KB)")


def main():
    build_one("banner", "0 0 1200 424", banner, "Research Explainer Video — any paper (PDF or LaTeX) plus repo and website becomes a 2-3 minute 1080p60 research film: a paper sheet, a 17-shot dark/light film strip with tunnel, whip, curtain and flash marks, a 0-150 s ruler, and a film frame tile.")
    build_one("strip", "0 0 1200 212", strip, "Five-station pipeline: 01 audio (waveform), 02 preflight (checklist), 03 render (film chunks), 04 QA (magnifier with check), 05 deliver (poster and film).")
    build_one("templates", "0 0 1200 208", templates, "Nine shot templates as wireframe tiles: hero, paper, chapter, matrix, chart, gauge, fork, lanes, outro, with a transition legend.")


if __name__ == "__main__":
    sys.exit(main())
