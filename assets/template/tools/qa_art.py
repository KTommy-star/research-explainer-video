#!/usr/bin/env python3
"""Asset QA for generated / photographed hero art (catches "half-themed" or unsafe-comp images).

Checks per image against the storyboard's dark theme tokens (meta.theme.dark):
  resolution  -> WARN if short side < 1080, FAIL if < 720
  safe zone   -> left 45% (text area) must be darker than right: mean luma(left) <= 0.55 * mean luma(right)  (WARN/FAIL)
  alpha       -> transparent pixels are ignored; reports opaque ratio
  theme match -> dominant colour ΔE (approx RGB Euclidean / 2.2) to dark.bg0: WARN if > 26, FAIL if > 48 (bitmap not re-themed)
  glow match  -> image mean hue should be near accent1 hue or neutral: WARN if the image carries a strong foreign hue (>25° off and saturation high)

Usage:
  python tools/qa_art.py --storyboard storyboard.json [--images assets/hero.png assets/prop.png] [--out qa/art.txt]
  (default images = every scene `art` that is not builtin:*)
"""
import argparse, colorsys, json, sys
from pathlib import Path
import numpy as np


def hex2rgb(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def load_rgb(path):
    from PIL import Image
    im = Image.open(path)
    w, h = im.size
    if im.mode in ("RGBA", "LA", "P"):
        rgba = np.asarray(im.convert("RGBA"), dtype=np.float32)
        a = rgba[:, :, 3:4] / 255.0
        rgb = rgba[:, :, :3]
        return rgb, a[:, :, 0], (w, h)
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    return rgb, np.ones(rgb.shape[:2], dtype=np.float32), (w, h)


def luma(rgb):
    return 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--images", nargs="*", default=[])
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    sbp = Path(args.storyboard).resolve(); base = sbp.parent
    sb = json.loads(sbp.read_text(encoding="utf-8"))
    th = (sb.get("meta", {}).get("theme") or {}).get("dark") or {"bg0": "#0f141b", "accent1": "#7cc4ff"}
    bg0 = hex2rgb(th.get("bg0", "#0f141b")); acc = hex2rgb(th.get("accent1", "#7cc4ff"))
    acc_h = colorsys.rgb_to_hsv(*(acc / 255.0))[0]
    imgs = args.images or sorted({s.get("art") for s in sb["scenes"] if isinstance(s.get("art"), str) and not s["art"].startswith("builtin:")})
    lines = []; fails = warns = 0
    for rel in imgs:
        p = Path(rel); p = p if p.is_absolute() else base / rel
        if not p.exists():
            lines.append(f"FAIL  {rel}: missing"); fails += 1; continue
        rgb, alpha, (w, h) = load_rgb(p)
        note = []
        short = min(w, h)
        if short < 720: note.append("FAIL res<720"); fails += 1
        elif short < 1080: note.append("WARN short side<1080"); warns += 1
        # downsample for stats
        step = max(1, w // 240)
        sm = rgb[::step, ::step]; sa = alpha[::step, ::step]
        op = sa > 0.5
        if op.sum() < 20: note.append("FAIL nearly transparent"); fails += 1; continue
        l = luma(sm); W = sm.shape[1]
        left_mask = np.zeros_like(op); left_mask[:, : int(W * 0.45)] = True
        lm = l[op & left_mask].mean(); rm = l[op & ~left_mask].mean() if (op & ~left_mask).any() else 0
        ratio = lm / max(rm, 1.0)
        if ratio > 0.75: note.append(f"FAIL safe-zone left/right luma {ratio:.2f} (text area too bright)"); fails += 1
        elif ratio > 0.55: note.append(f"WARN safe-zone left/right luma {ratio:.2f} (target <=0.55)"); warns += 1
        px = sm[op]
        # dominant colour (quantized 4-bit bin mode)
        q = (px // 16).astype(np.int32); key = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
        vals, counts = np.unique(key, return_counts=True); dom = vals[counts.argmax()]
        dom_rgb = np.array([(dom // 256) * 16 + 8, ((dom // 16) % 16) * 16 + 8, (dom % 16) * 16 + 8], dtype=np.float32)
        dE = float(np.linalg.norm(dom_rgb - bg0) / 2.2)
        if dE > 48: note.append(f"FAIL dominant colour ΔE {dE:.0f} from bg0 {th.get('bg0')} (bitmap not themed)"); fails += 1
        elif dE > 26: note.append(f"WARN dominant colour ΔE {dE:.0f} from bg0 {th.get('bg0')} (recolour or re-generate with theme palette)"); warns += 1
        # hue check on saturated bright pixels
        hsv = np.array([colorsys.rgb_to_hsv(*(c / 255.0)) for c in px[:: max(1, len(px) // 8000)]])
        sel = hsv[(hsv[:, 1] > 0.35) & (hsv[:, 2] > 0.35)]
        if len(sel) > 50:
            hd = np.minimum(np.abs(sel[:, 0] - acc_h), 1 - np.abs(sel[:, 0] - acc_h)) * 360
            med = float(np.median(hd))
            if med > 40: note.append(f"WARN strong pixels hue median {med:.0f}° away from accent1"); warns += 1
        ok = not any(n.startswith("FAIL") for n in note)
        lines.append(f"{'PASS' if ok else 'FAIL'}  {rel}  {w}x{h}  opaque={op.mean() * 100:.0f}%  left/right luma={ratio:.2f}  domΔE={dE:.0f}" + ("  | " + "; ".join(note) if note else ""))
    text = "\n".join(lines) + f"\n==== QA-ART: {fails} FAIL · {warns} WARN · {len(imgs)} assets ===="
    print(text)
    if args.out: Path(args.out).parent.mkdir(parents=True, exist_ok=True); Path(args.out).write_text(text + "\n", encoding="utf-8")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
