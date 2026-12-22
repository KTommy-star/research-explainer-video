#!/usr/bin/env python3
"""One-command scaffold for a NEW paper project (zero reference-demo assets).

Creates <dir>/{assets,audio,qa,out,inputs}, copies the paper, runs paper_digest.py and style_extract.py, then writes
starter files: paper-digest.{json,md}, theme.extracted.json, style-brief.md (template), evidence-ledger.json (empty template),
script.md (rubric sign-off block), storyboard.json (valid 8 s skeleton with a builtin motif + extracted theme, renders as-is).

Usage:
  python tools/init_project.py --dir ../myfilm --short-name "PaperX" \
      --pdf paper.pdf --tex paper/main.tex --readme README.md --site repo/site/index.html \
      --brand PaperX --brand-sub "SHORT TAGLINE"
"""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
SKILL = TPL.parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--short-name", required=True)
    ap.add_argument("--pdf", default=""); ap.add_argument("--tex", default=""); ap.add_argument("--readme", default="")
    ap.add_argument("--site", nargs="*", default=[])
    ap.add_argument("--images", nargs="*", default=[], help="figures/teaser/screenshots for palette extraction")
    ap.add_argument("--brand", default=""); ap.add_argument("--brand-sub", default="")
    ap.add_argument("--voice", default="en-US-AvaNeural")
    ap.add_argument("--repo", default="", help="path to the GitHub repo checkout: auto-discovers PDF/TeX, README.md, site html/css and figure PNGs (any explicit flag overrides)")
    ap.add_argument("--anonymized", action="store_true", help="anonymized manuscript: scrub links/handles from digest + copied README; sets project.anonymized=true")
    args = ap.parse_args()

    # ---- repo auto-discovery (missing pieces only; explicit flags win) ----
    def first(*cands):
        for c in cands:
            if c and Path(c).exists(): return str(Path(c))
        return ""
    if args.repo:
        R = Path(args.repo).expanduser().resolve()
        if not R.exists():
            raise SystemExit(f"[init] --repo not found: {R}")
        if not args.pdf:
            pdfs = sorted(R.glob("paper/*.pdf")) + sorted(R.glob("*.pdf"))
            pdfs = [p for p in pdfs if p.stat().st_size > 50_000]
            args.pdf = first(*(str(p) for p in sorted(pdfs, key=lambda p: (0 if "main" in p.name.lower() else 1, len(p.name)))[:2]))
        if not args.tex:
            texs = sorted(R.glob("paper/*.tex")) + sorted(R.glob("*.tex"))
            good = []
            for t in texs:
                try:
                    head = t.read_text(encoding="utf-8", errors="ignore")[:20000]
                except Exception: continue
                if "\\begin{document}" in head or "\\documentclass" in head: good.append(t)
            args.tex = first(*(str(p) for p in sorted(good, key=lambda p: (0 if "main" in p.name.lower() else 1, len(p.name)))[:2]))
        if not args.readme:
            args.readme = first(R / "README.md", R / "readme.md", R / "README.rst")
        site_cands = []
        for pat in ("site/src/*.css", "site/*.css", "site/src/site_src.html", "site/index.html", "index.html", "*.css"):
            site_cands += [str(p) for p in sorted(R.glob(pat)) if p.is_file()]
        for c in site_cands:
            if c not in args.site: args.site.append(c)
        if not args.images:
            imgs = []
            for pat in ("assets/figures/*.png", "assets/teaser/*.png", "assets/figures/*.jpg", "figures/*.png", "paper/figures/*.png", "docs/screenshots/*.png"):
                imgs += [p for p in sorted(R.glob(pat)) if p.stat().st_size > 20_000]
            imgs = [p for p in imgs if not any(k in p.name.lower() for k in ("logo", "icon", "badge", "qr"))]
            args.images = [str(p) for p in imgs[:3]]
        print(f"[init] repo discovery ({R.name}): pdf={'yes' if args.pdf else 'no'} tex={'yes' if args.tex else 'no'} readme={'yes' if args.readme else 'no'} site={len(args.site)} file(s) images={len(args.images)}")
    if not args.pdf and not (args.tex and Path(args.tex).exists()):
        raise SystemExit("[init] need a paper: pass --pdf and/or --tex (or --repo pointing at a repo that contains paper/main.tex or a PDF)")
    args.site = [x for x in args.site if Path(x).exists()]

    d = Path(args.dir).resolve()
    for sub in ("assets", "audio", "qa", "out", "inputs"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    # copy inputs (keep provenance)
    if args.pdf and Path(args.pdf).exists(): shutil.copyfile(args.pdf, d / "inputs" / "paper.pdf")
    if args.tex and Path(args.tex).exists(): shutil.copyfile(args.tex, d / "inputs" / "main.tex")
    if args.readme and Path(args.readme).exists(): shutil.copyfile(args.readme, d / "inputs" / "README.md")
    site_copied = []
    for s in args.site:
        if Path(s).exists():
            dst = d / "inputs" / Path(s).name
            if dst.exists() and dst.resolve() != Path(s).resolve():
                dst = d / "inputs" / (Path(s).stem + "_" + str(abs(hash(str(Path(s).resolve()))) % 9999) + Path(s).suffix)
            shutil.copyfile(s, dst); site_copied.append(str(dst))

    # digest
    cmd = [sys.executable, str(HERE / "paper_digest.py"), "--out", str(d)]
    if args.pdf: cmd += ["--pdf", str(d / "inputs" / "paper.pdf")]
    if args.tex: cmd += ["--tex", str(d / "inputs" / "main.tex")]
    if args.readme: cmd += ["--readme", str(d / "inputs" / "README.md")]
    if site_copied: cmd += ["--site"] + site_copied
    subprocess.run(cmd, check=False)
    if args.anonymized:
        dj = d / "paper-digest.json"
        if dj.exists():
            dd = json.loads(dj.read_text(encoding="utf-8"))
            dd["links"] = []; dd["anonymized"] = True
            if dd.get("readme_excerpt"): dd["readme_excerpt"] = re.sub(r"https?://\S+|www\.\S+|github\.com/\S+|[\w.+-]+@[\w-]+\.[\w.]+", "[removed]", dd["readme_excerpt"])
            dj.write_text(json.dumps(dd, indent=2, ensure_ascii=False), encoding="utf-8")
            md = (d / "paper-digest.md").read_text(encoding="utf-8")
            md = re.sub(r"https?://\S+|github\.com/\S+", "[removed]", md); (d / "paper-digest.md").write_text(md, encoding="utf-8")
        rd = d / "inputs" / "README.md"
        if rd.exists():
            rt = re.sub(r"https?://\S+|www\.\S+", "[removed]", rd.read_text(encoding="utf-8", errors="ignore")); rd.write_text(rt, encoding="utf-8")
        print("[init] anonymized: links/handles scrubbed from digest + README")

    # theme extraction (images and/or site css/html)
    theme = None; ext = None
    imgs = [str(Path(i).resolve()) for i in args.images if Path(i).exists()]
    css = site_copied
    if imgs or css:
        cmd = [sys.executable, str(HERE / "style_extract.py"), "--out", str(d / "theme.extracted.json")]
        if imgs: cmd += ["--images"] + imgs
        if css: cmd += ["--css"] + css
        subprocess.run(cmd, check=False)
        if (d / "theme.extracted.json").exists():
            ext = json.loads((d / "theme.extracted.json").read_text(encoding="utf-8")).get("theme")

    brand = args.brand or args.short_name.replace(" ", "")[:10]
    # starter style brief
    (d / "style-brief.md").write_text(f"""# Style brief — {args.short_name}

## 1. One-line pitch (from the paper's abstract, verbatim or near-verbatim)
> <fill: paste the paper's own one-sentence contribution>

## 2. Dual-mode metaphor
- Dark mode shows: <the mechanism / object the paper manipulates>
- Light mode shows: <the paper's own figures, tables, headline numbers, limitations>

## 3. Palette anchors (provenance required — from figures / site CSS / logo, extracted by style_extract.py)
- theme.extracted.json generated: {"yes — review and edit meta.theme" if ext else "no — run tools/style_extract.py manually"}
- accent1 (primary / positive): <hex>  ← from <file/section>
- accent2 (secondary / trade-off): <hex>  ← from <file/section>
- accent3 (contrast / risk): <hex>  ← from <file/section>
- dark bg family: <bg0/mid/glow>;  light paper: <bg/washes>;  ink: <dark ink / light ink>
- contrast check: run `python tools/style_extract.py …` and keep WCAG notes (ink ≥9:1, accents ≥4.5:1)

## 4. Type pairing (choose ONE from references/06 §S5)
- Recipe: Editorial tech / Humanist warm / Geometric bold / Condensed editorial
- sans / serif accent / mono: <families> (add TTFs under assets/ + theme.fonts.faces if not installed)

## 5. Motif cast (grounded in THIS paper's mechanism; fill meta.cast[])
| id | role | source (builtin / generated / paper_figure / paper_page / site_screenshot) | grounding (quote / section / fig) | asset |
|---|---|---|---|---|
| m1 | hero object / abstraction | <…> | "<verbatim quote from abstract/§/caption>" | <assets/… or builtin:motif:flow> |
| m2 | supporting prop | <…> | "<…>" | <…> |

- [LOCK] sentence (identical in every generated prompt): "<material + key light + stage + haze + DOF>"
- [SAFE ZONE]: subject centroid 64–72% W, 22–80% H; left 45% empty & dark.
- [NEGATIVE]: no text, no letters, no numbers, no logos, no watermark, no HUD rings, no UI, no border, no flat lighting.
- Builtin motifs available (theme-aware, zero-asset): flow · branch · stack · grid · lens.

## 6. Brand & chapters
- brand: {brand}  · brandSub: {args.brand_sub or '<PROJECT TAGLINE>'}
- chapter words (from the paper's own sections): <e.g. PROBLEM / METHOD / MECHANISM / RESULTS / LIMITS>

## 7. Forbidden leftovers (must NOT appear — optional identity guards in qa_semantics.py enforce them)
<the reference film's mascot, its accent palette, its taglines, its brand mark and its seed assets — keep this list PRIVATE:
 put the words / colours / narration lines in assets/template/identity_blocklist.local.json and the image hashes in
 assets/template/seed_manifest.local.json (both git-ignored), never in public files>
""", encoding="utf-8")

    # starter ledger
    (d / "evidence-ledger.json").write_text(json.dumps({
        "_howto": "one entry per on-screen number/claim; fields per references/02 §2; qa_semantics.py checks every number against this file",
        "claims": []}, indent=2, ensure_ascii=False), encoding="utf-8")

    # script skeleton with rubric block
    (d / "script.md").write_text(f"""# Script — {args.short_name}

## Narration (≤ 350 words; ≤ 16 words/sentence; question-openers ≤ 6 of 17; no >4-word verbatim overlap with screen copy)
1. <sentence 1 — hook>
2. <sentence 2>

## Screen copy per shot
- S01 (hero): <title> / keywords: <k1, k2, k3>
- S02 …: <…>

## Evidence table
| # | on-screen | value | comparator | n | condition | source_1 | source_2 |

## Rubric (references/07-script-rubric.md) — fill before rendering
Rubric: __/50 · Cold read: __/5 (①②③), __/5 (④ with condition) · QA: qa.py __ FAIL __ WARN · layout 0 issues · semantics __ FAIL
""", encoding="utf-8")

    # starter storyboard (valid, renders as-is with a builtin motif; no seed assets)
    theme_use = ext or {"dark": {"bg0": "#0d1117", "bg1": "#070a0e", "deep": "#11161f", "mid": "#1a2230", "glow": "#243449", "ink": "#f5f2ea", "accent1": "#7cc4ff", "accent2": "#ffb27c", "accent3": "#ff8a8a", "muted": "#9aa7b8"},
                        "light": {"bg": "#f4f2ec", "wash1": "#e9eef5", "wash2": "#f7ecdf", "wash3": "#e8eef0", "ink": "#141a24", "inkSoft": "#46546a", "accent1": "#1f5f8b", "accent2": "#b0622a", "accent3": "#b0413e", "navy": "#141d2c", "track": "#dde1e8"}}
    sb = {
        "meta": {"title": f"{args.short_name} — starter skeleton (replace copy/theme/cast)", "width": 1920, "height": 1080, "fps": 60, "duration": 8.0,
                 "brand": brand, "brandSub": args.brand_sub or "", "theme": theme_use,
                 "project": {"title": args.short_name, "venue": "", "anonymized": bool(args.anonymized)},
                 "cast": [], "referenceDemo": False,
                 "themeNote": "starter theme from style_extract.py — review tokens + fill style-brief.md"},
        "audio": {"bed": "none", "narration": []},
        "scenes": [
            {"id": "s01", "type": "hero", "start": 0.0, "end": 4.0, "mode": "dark", "trans": "cut", "chrome": False,
             "art": "builtin:motif:flow",
             "phases": [{"at": 0.0, "eyebrow": "A RESEARCH PROMO", "title": [{"t": args.short_name + ".\n"}, {"t": "One mechanism.", "s": "serif-i c-mint"}],
                         "keywords": [{"l": "Problem", "c": "mint"}, {"l": "Method", "c": "amber"}, {"l": "Result", "c": "coral"}], "footnote": ""}]},
            {"id": "s02", "type": "chapter", "start": 4.0, "end": 8.0, "mode": "dark", "trans": "cut", "chapter": "02 / METHOD", "accent": "mint",
             "art": "builtin:motif:branch", "series": {"index": 1, "labels": ["01", "02", "03"]},
             "phases": [{"at": 0.0, "eyebrow": "01 / MECHANISM", "accent": "mint", "title": [{"t": "Mechanism", "s": "c-mint"}],
                         "subtitle": "Replace with a grounded one-line explanation from the paper."}]}
        ]}
    (d / "storyboard.json").write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[init] project scaffolded at {d}")
    print(" next: 1) read paper-digest.md  2) fill style-brief.md + meta.theme/cast  3) evidence-ledger.json  4) script.md + rubric  5) storyboard.json  6) tts_edge → make_audio → qa_layout → render → qa → qa_semantics")


if __name__ == "__main__":
    main()
