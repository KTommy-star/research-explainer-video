#!/usr/bin/env python3
"""Derive a storyboard theme (dark + light tokens) from the ACTUAL paper / project visuals.

Inputs: figure PNGs/JPGs (rendered PDF pages, teaser, plots, screenshots, logos) and/or CSS/HTML files
from the project site. Outputs a ready-to-paste `meta.theme` JSON (and can inject it into a storyboard).

Usage:
  python tools/style_extract.py --images fig1.png teaser.jpg site.png --out theme.json
  python tools/style_extract.py --images fig1.png --css site/index.html --apply storyboard.json --out storyboard.themed.json
  python tools/style_extract.py --css site/src/rsi_site_css_v5.css --out theme.json

Heuristic starter, not an oracle: review the tokens, keep the genuine brand/figure colours, and make sure
the dark/light pair stays readable (accent1/2/3 must hold contrast on both backgrounds).
"""
import argparse, colorsys, json, re, sys
from pathlib import Path
import numpy as np

DEFAULT_CHIPS = {
    "T": ["#DCE2E6", "#2E3A46"], "C": ["#E6E8E2", "#3E4A55"], "S": ["#D4E8D8", "#1F6A50"], "A": ["#F4E3C4", "#8A5A1E"],
    "E": ["#F6D9D1", "#9A3A2F"], "H": ["#E7DCF2", "#6A4A8F"], "V": ["#DCE2F7", "#3B4FA8"], "X": ["#EDE8C4", "#6B5A18"]
}


def hex2rgb(h):
    h = h.lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def rgb2hex(c):
    c = np.clip(np.round(c), 0, 255).astype(int)
    return "#%02X%02X%02X" % (c[0], c[1], c[2])


def rgb2hsv(c):
    return colorsys.rgb_to_hsv(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)


def hsv2rgb(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, min(max(s, 0), 1), min(max(v, 0), 1))
    return np.array([r * 255, g * 255, b * 255], dtype=np.float32)


def mix(a, b, w):
    return a * (1 - w) + b * w


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def kmeans(samples, k=8, iters=25, seed=3):
    rng = np.random.default_rng(seed)
    samples = samples.astype(np.float32)
    if len(samples) > 24000:
        idx = rng.choice(len(samples), 24000, replace=False); samples = samples[idx]
    centers = samples[rng.choice(len(samples), k, replace=False)].copy()
    for _ in range(iters):
        d = ((samples[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        labels = d.argmin(axis=1)
        for j in range(k):
            m = labels == j
            if m.any(): centers[j] = samples[m].mean(axis=0)
    shares = np.array([(labels == j).mean() for j in range(k)])
    order = np.argsort(-shares)
    return centers[order], shares[order]


def colors_from_images(paths):
    from PIL import Image
    pix = []
    for p in paths:
        im = Image.open(p)
        w, h = im.size
        sc = 220.0 / max(w, h)
        if sc < 1: im = im.resize((max(1, int(w * sc)), max(1, int(h * sc))))
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            rgba = np.asarray(im.convert("RGBA"), dtype=np.float32)
            a = rgba.reshape(-1, 4)
            a = a[a[:, 3] >= 250][:, :3]          # ignore transparent regions (logos / cutouts)
        else:
            a = np.asarray(im.convert("RGB"), dtype=np.float32).reshape(-1, 3)
        pix.append(a)
        print(f"[img] {Path(p).name}: {w}x{h} mode={im.mode} -> {len(a)} opaque px", file=sys.stderr)
    return np.concatenate(pix, axis=0)


def colors_from_css(paths):
    cols = []
    for p in paths:
        txt = Path(p).read_text(encoding="utf-8", errors="ignore")[:400000]
        txt = re.sub(r"/\*.*?\*/", " ", txt, flags=re.S)
        hexes = re.findall(r"#([0-9a-fA-F]{6})\b", txt)
        for h in hexes: cols.append(hex2rgb("#" + h))
        for m in re.finditer(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", txt):
            cols.append(np.array([int(m.group(1)), int(m.group(2)), int(m.group(3))], dtype=np.float32))
        print(f"[css] {Path(p).name}: {len(cols)} colour tokens so far", file=sys.stderr)
    return np.array(cols, dtype=np.float32) if cols else np.zeros((0, 3), dtype=np.float32)


def derive(centers, shares):
    cs = [c for c in centers]
    hs = [rgb2hsv(c) for c in cs]
    ls = [lum(c) for c in cs]

    def pick(score_fn, used, thresh=0.12):
        best, bi = -1e9, -1
        for i, c in enumerate(cs):
            if i in used: continue
            s = score_fn(i)
            if s > best: best, bi = s, i
        return bi

    # accents: high saturation * share, hue-diverse
    acc_idx = []
    for i in sorted(range(len(cs)), key=lambda i: -(hs[i][1] * (0.25 + shares[i]))):
        if hs[i][1] < 0.18: continue
        if all(min(abs(hs[i][0] - hs[j][0]), 1 - abs(hs[i][0] - hs[j][0])) > 0.07 for j in acc_idx):
            acc_idx.append(i)
        if len(acc_idx) == 3: break
    if len(acc_idx) < 3:
        for i in sorted(range(len(cs)), key=lambda i: -(hs[i][1] * (0.25 + shares[i]))):
            if i not in acc_idx:
                acc_idx.append(i)
            if len(acc_idx) == 3: break
    while len(acc_idx) < 3: acc_idx.append(acc_idx[-1] if acc_idx else 0)

    # dark accents: vivid versions (V≈0.86, S≥0.5)
    dark_acc = []
    for i in acc_idx:
        h, s, v = hs[i]
        dark_acc.append(hsv2rgb(h, max(s, 0.52), 0.88 if v < 0.8 else 0.82))
    # light accents: deeper versions that hold on paper
    light_acc = []
    for i in acc_idx:
        h, s, v = hs[i]
        light_acc.append(hsv2rgb(h, max(min(s * 0.95, 0.82), 0.5), 0.46))

    # neutral roles
    dark_i = int(np.argmin(ls)); light_i = int(np.argmax(ls))
    deep_col = cs[dark_i]
    bg0 = hsv2rgb(rgb2hsv(deep_col)[0] if rgb2hsv(deep_col)[1] > 0.35 else rgb2hsv(dark_acc[0])[0], 0.55, 0.085)
    edge2 = mix(bg0, np.zeros(3, dtype=np.float32), 0.35)
    mid = mix(bg0, dark_acc[0], 0.22); mid = hsv2rgb(rgb2hsv(mid)[0], rgb2hsv(mid)[1], 0.19)
    glow = hsv2rgb(rgb2hsv(mix(bg0, dark_acc[0], 0.55))[0], 0.58, 0.27)
    ink = mix(np.array([255, 246, 232], dtype=np.float32), cs[light_i], 0.12)

    paper = hsv2rgb(rgb2hsv(cs[light_i])[0] if hs[light_i][1] > 0.06 else rgb2hsv(bg0)[0], hs[light_i][1] * 0.38, 0.958)
    ink_l = hsv2rgb(rgb2hsv(deep_col)[0], 0.42, 0.17)
    ink_l_soft = mix(ink_l, paper, 0.36)
    navy = hsv2rgb(rgb2hsv(glow)[0], 0.65, 0.16)
    track = mix(paper, ink_l, 0.11)
    wash1 = mix(paper, light_acc[0], 0.10)
    wash2 = mix(paper, light_acc[1], 0.09)
    wash3 = mix(paper, mix(light_acc[0], light_acc[2], 0.5), 0.08)

    chips = {}
    seeds = {"T": ink_l, "C": ink_l, "S": light_acc[0], "A": light_acc[1], "E": light_acc[2],
             "H": mix(light_acc[0], light_acc[2], 0.5), "V": mix(light_acc[0], light_acc[1], 0.5), "X": mix(light_acc[1], light_acc[2], 0.5)}
    for k, seed in seeds.items():
        h, s, v = rgb2hsv(seed)
        s = max(s, 0.10 if k in "TC" else 0.42)
        fg = hsv2rgb(h, min(s, 0.62), 0.38 if k not in "TC" else 0.30)
        bgc = mix(paper, hsv2rgb(h, min(s, 0.55), 0.75), 0.22 if k in "TC" else 0.24)
        chips[k] = [rgb2hex(bgc), rgb2hex(fg)]

    a1, a2, a3 = dark_acc
    theme = {
        "dark": {"bg0": rgb2hex(bg0), "bg1": rgb2hex(edge2), "deep": rgb2hex(mix(bg0, dark_acc[0], 0.10)), "mid": rgb2hex(mid),
                 "glow": rgb2hex(glow), "ink": rgb2hex(ink), "accent1": rgb2hex(a1), "accent2": rgb2hex(a2), "accent3": rgb2hex(a3),
                 "muted": rgb2hex(mix(ink, bg0, 0.42))},
        "light": {"bg": rgb2hex(paper), "wash1": rgb2hex(wash1), "wash2": rgb2hex(wash2), "wash3": rgb2hex(wash3), "ink": rgb2hex(ink_l),
                  "inkSoft": rgb2hex(ink_l_soft), "accent1": rgb2hex(light_acc[0]), "accent2": rgb2hex(light_acc[1]), "accent3": rgb2hex(light_acc[2]),
                  "navy": rgb2hex(navy), "track": rgb2hex(track)},
        "chips": chips,
        "fx": {"curtainDark": rgb2hex(mix(bg0, dark_acc[0], 0.20)), "curtainDark2": rgb2hex(mix(bg0, dark_acc[0], 0.14)),
               "curtainLight": rgb2hex(mix(paper, np.ones(3, dtype=np.float32) * 255, 0.25)), "curtainLight2": rgb2hex(mix(paper, np.ones(3, dtype=np.float32) * 255, 0.15)),
               "stripe": [rgb2hex(hsv2rgb(rgb2hsv(a1)[0], 0.42, 0.95)), rgb2hex(hsv2rgb(rgb2hsv(a1)[0], 0.62, 0.86)), rgb2hex(hsv2rgb(rgb2hsv(a1)[0], 0.72, 0.74))],
               "tunnelBg": "%d,%d,%d" % tuple(int(x) for x in mix(bg0, np.zeros(3, dtype=np.float32), 0.3)),
               "tunnelGold": "%d,%d,%d" % tuple(int(x) for x in mix(a2, np.ones(3, dtype=np.float32) * 255, 0.15)),
               "tunnelCyan": "%d,%d,%d" % tuple(int(x) for x in a1),
               "flashDark": rgb2hex(mix(ink, a1, 0.25)), "flashLight": "#FFFFFF",
               "star": "%d,%d,%d" % tuple(int(x) for x in mix(ink, np.ones(3, dtype=np.float32) * 255, 0.3)),
               "starGlow": "%d,%d,%d" % tuple(int(x) for x in a1)}
    }
    return theme


def _rel_lum(c):
    c = np.asarray(c, dtype=np.float32) / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def contrast_report(theme):
    def cr(a, b):
        la, lb = _rel_lum(hex2rgb(a)), _rel_lum(hex2rgb(b))
        hi, lo = max(la, lb), min(la, lb)
        return round((hi + 0.05) / (lo + 0.05), 2)
    d, l = theme["dark"], theme["light"]
    pairs = {
        "dark ink/bg": cr(d["ink"], d["bg0"]), "dark accent1/bg": cr(d["accent1"], d["bg0"]),
        "dark accent2/bg": cr(d["accent2"], d["bg0"]), "dark accent3/bg": cr(d["accent3"], d["bg0"]),
        "light ink/bg": cr(l["ink"], l["bg"]), "light accent1/bg": cr(l["accent1"], l["bg"]),
        "light accent2/bg": cr(l["accent2"], l["bg"]), "light accent3/bg": cr(l["accent3"], l["bg"]),
        "light inkSoft/bg": cr(l["inkSoft"], l["bg"]),
    }
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", nargs="*", default=[], help="figures / PDF page renders / screenshots / logos")
    ap.add_argument("--css", nargs="*", default=[], help="site CSS/HTML files to mine brand colours")
    ap.add_argument("--out", default="", help="write theme JSON to this path")
    ap.add_argument("--apply", default="", help="inject meta.theme into this storyboard.json")
    ap.add_argument("--out-storyboard", default="", help="write the themed storyboard here (with --apply)")
    ap.add_argument("--k", type=int, default=8)
    args = ap.parse_args()
    if not args.images and not args.css:
        raise SystemExit("provide --images and/or --css")

    chunks = []
    if args.images: chunks.append(colors_from_images(args.images))
    if args.css: chunks.append(colors_from_css(args.css))
    pix = np.concatenate([c for c in chunks if len(c)], axis=0)
    if args.css and not args.images:
        # for pure CSS colours, de-duplicate so the most frequent tokens dominate
        centers, shares = kmeans(pix, k=args.k)
    elif len(pix) > 5000:
        centers, shares = kmeans(pix, k=args.k)
    else:
        centers, shares = kmeans(pix, k=min(args.k, max(2, len(pix))))
    theme = derive(centers, shares)
    raw = [{"hex": rgb2hex(c), "share": round(float(s), 3)} for c, s in zip(centers, shares)]
    ctr = contrast_report(theme)
    result = {"_sources": {"images": args.images, "css": args.css, "clusters": raw}, "contrast_wcag": ctr, "theme": theme}
    for k, v in ctr.items():
        flag = "" if (v >= 4.5 if "accent" in k or "Soft" in k else v >= 9.0) else "  <-- below target (accent>=4.5, ink>=9)"
        print(f"[contrast] {k:22s} {v:5.2f}:1{flag}", file=sys.stderr)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.out:
        Path(args.out).write_text(json.dumps({"theme": theme, "_sources": result["_sources"], "contrast_wcag": ctr}, indent=2, ensure_ascii=False), encoding="utf-8")
        print("saved", args.out, file=sys.stderr)
    if args.apply:
        sb = json.loads(Path(args.apply).read_text(encoding="utf-8"))
        sb.setdefault("meta", {})["theme"] = theme
        outp = args.out_storyboard or args.apply
        Path(outp).write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
        print("applied theme ->", outp, file=sys.stderr)


if __name__ == "__main__":
    main()
