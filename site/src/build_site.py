#!/usr/bin/env python3
"""Build site/index.html from site/src/index.src.html: injects the hand-built hero SVG (inline, theme-aware).

Usage:
  python3 site/src/build_site.py           # write site/index.html
  python3 site/src/build_site.py --check   # verify site/index.html is up to date
"""
from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
SITE = SRC.parent
SRC_HTML = SRC / "index.src.html"
OUT_HTML = SITE / "index.html"

DUR = [10, 5, 5, 5, 5, 11, 10, 10, 10, 10, 14, 8, 8, 8, 9, 11, 8]
MARKS = {5: "arc", 7: "slash", 11: "band", 13: "star", 15: "band"}


def rr(x, y, w, h, r, fill, stroke=None, sw=1.0, op=None, extra=""):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    o = f' opacity="{op}"' if op is not None else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{s}{o}{extra}/>'


def hero_svg():
    """980x232 inline SVG: paper sheet -> 17-shot dark/light film strip -> film tile. Colours come from CSS variables."""
    b = []
    # paper sheet
    b.append('<g class="h-paper" transform="rotate(-4 84 112)">')
    b.append('<rect x="30" y="40" width="116" height="148" rx="8" fill="var(--line)" opacity=".5" transform="translate(4 6)"/>')
    b.append('<rect x="26" y="36" width="116" height="148" rx="8" fill="var(--paper-card)" stroke="var(--paper-edge)" stroke-width="1.4"/>')
    b.append('<rect x="40" y="52" width="50" height="9" rx="4.5" fill="var(--ink)"/>')
    for i in range(6):
        w = 88 if i not in (2, 5) else 66
        b.append(rr(40, 74 + i * 14, w, 5, 2.5, "var(--muted)", op=".55"))
    b.append(rr(40, 158, 58, 16, 8, "var(--sky)"))
    b.append("</g>")
    # dashed arrow
    b.append('<path class="h-flow" d="M160 112 H198" fill="none" stroke="var(--muted)" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="1 7"/>')
    b.append('<path d="M190 105 L200 112 L190 119" fill="none" stroke="var(--muted)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
    # film strip
    sx, sy, sw, sh = 214, 44, 636, 126
    b.append(f'<rect x="{sx - 8}" y="{sy}" width="{sw + 16}" height="{sh}" rx="14" fill="var(--navy)"/>')
    nh = int((sw + 16 - 24) // 24)
    for i in range(nh):
        hx = sx + 2 + i * 24
        b.append(rr(hx, sy + 6, 12, 7, 2, "var(--cream)", op=".82"))
        b.append(rr(hx, sy + sh - 13, 12, 7, 2, "var(--cream)", op=".82"))
    ix, iw = sx + 10, sw - 8
    tot = float(sum(DUR))
    cur = ix
    for i, d in enumerate(DUR):
        cw = iw * d / tot
        x0, y0, ch = cur, sy + 20, sh - 40
        if (i % 5) not in (2, 3):
            b.append(rr(x0 + 1.5, y0, cw - 3, ch, 4, "var(--navy2)"))
            b.append(rr(x0 + 8, y0 + 10, max(6, cw * 0.42), 6, 3, "var(--cream)", op=".92"))
            b.append(rr(x0 + 8, y0 + 21, max(5, cw * 0.30), 4, 2, "var(--sky)"))
            b.append(f'<circle cx="{x0 + cw - 12:.1f}" cy="{y0 + ch - 12:.1f}" r="3.2" fill="var(--{"amber" if i % 2 else "coral"})"/>')
        else:
            b.append(rr(x0 + 1.5, y0, cw - 3, ch, 4, "var(--paper-card)", "var(--paper-edge)", 0.8))
            b.append(rr(x0 + 8, y0 + 10, max(6, cw * 0.40), 6, 3, "var(--ink)"))
            for k in range(3):
                b.append(rr(x0 + 8, y0 + 22 + k * 8, max(5, cw * (0.50 - 0.06 * k)), 3.5, 1.7, "var(--muted)", op=".7"))
            b.append(f'<circle cx="{x0 + cw - 11:.1f}" cy="{y0 + 14:.1f}" r="4" fill="var(--sky)"/>')
        cur += cw
    cur = ix
    for i, d in enumerate(DUR + [0]):
        if i in MARKS:
            k = MARKS[i]; x = cur
            if k == "arc":
                b.append(f'<path class="h-mark" d="M{x - 20:.1f} {sy - 6} Q{x:.1f} {sy - 34} {x + 20:.1f} {sy - 6}" fill="none" stroke="var(--sky)" stroke-width="3" stroke-linecap="round"/>')
                b.append(f'<circle class="h-pulse" cx="{x:.1f}" cy="{sy - 24}" r="4.5" fill="var(--sky)"/>')
            elif k == "slash":
                b.append(f'<path d="M{x - 10:.1f} {sy - 12} L{x + 10:.1f} {sy - 32}" stroke="var(--amber)" stroke-width="3.4" stroke-linecap="round"/>')
                b.append(f'<path d="M{x - 1:.1f} {sy - 34} L{x + 12:.1f} {sy - 30}" stroke="var(--amber)" stroke-width="2.2" stroke-linecap="round" opacity=".6"/>')
            elif k == "band":
                b.append(f'<path d="M{x:.1f} {sy - 10} l9 -22 h9 l-9 22 z" fill="var(--coral)"/>')
            else:
                b.append(f'<path d="M{x:.1f} {sy - 32} l3.4 9.8 L{x + 13:.1f} {sy - 22.2} l-9.6 3.4 L{x:.1f} {sy - 9} l-3.4 -9.8 L{x - 13:.1f} {sy - 22.2} l9.6 3.4 z" fill="var(--amber)"/>')
        cur += iw * d / tot
    # ruler (ticks only; labels live in the HTML legend)
    ry = sy + sh + 16
    b.append(f'<path d="M{sx} {ry} H{sx + sw}" stroke="var(--line)" stroke-width="2"/>')
    for sec in range(0, 151, 12):
        x = sx + sw * sec / 150.0
        strong = sec % 30 == 0
        b.append(f'<path d="M{x:.1f} {ry - (6 if strong else 3.5)} V{ry + (6 if strong else 3.5)}" stroke="var(--muted)" stroke-width="{2 if strong else 1.4}" opacity="{1 if strong else .6}"/>')
    # film tile
    fx, fy, fw, fh = 884, 46, 78, 60
    b.append(rr(fx, fy, fw, fh, 10, "var(--navy)"))
    b.append(f'<circle cx="{fx + fw / 2}" cy="{fy + fh / 2}" r="15" fill="var(--cream)"/>')
    b.append(f'<path d="M{fx + fw / 2 - 4.5} {fy + fh / 2 - 7.5} L{fx + fw / 2 + 8} {fy + fh / 2} L{fx + fw / 2 - 4.5} {fy + fh / 2 + 7.5} Z" fill="var(--coral)"/>')
    for row in range(2):
        yy = fy + 6 + row * (fh - 17)
        for k in range(3):
            b.append(rr(fx + 6 + k * 23, yy, 17, 5, 2, "var(--cream)", op=".55"))
    # small h264 chip under tile
    b.append(rr(fx, fy + fh + 12, fw, 20, 10, "var(--chip)", "var(--line)"))
    b.append(f'<circle cx="{fx + 14}" cy="{fy + fh + 22}" r="4" fill="var(--teal)"/>')
    b.append(rr(fx + 24, fy + fh + 19, 42, 6, 3, "var(--muted)", op=".55"))
    return "\n".join(b)


def build() -> str:
    src = SRC_HTML.read_text(encoding="utf-8")
    assert "<!--HERO_SVG-->" in src, "placeholder missing in index.src.html"
    return src.replace("<!--HERO_SVG-->", hero_svg())


def main():
    html = build()
    if "--check" in sys.argv:
        cur = OUT_HTML.read_text(encoding="utf-8") if OUT_HTML.exists() else ""
        if cur != html:
            print("site/index.html is OUT OF DATE — run python3 site/src/build_site.py")
            sys.exit(1)
        print("site/index.html is up to date")
        return
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"wrote {OUT_HTML.relative_to(SITE.parent)} ({len(html.encode('utf-8')) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
