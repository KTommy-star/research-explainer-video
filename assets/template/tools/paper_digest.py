#!/usr/bin/env python3
"""Paper digest: mechanical extraction of the semantic evidence pack from a paper (PDF/LaTeX), README and site.

Outputs (to --out dir):
  paper-digest.json   structured digest: title, abstract, sections, captions, tables, mined number sentences with page,
                      links, site colours, latex newcommands, images
  paper-digest.md     human/LLM-readable version (the file you feed to P0/P1)

It does NOT interpret or rank claims for you — it gives grounded, quotable raw material with page/section provenance so the
LLM cannot invent numbers, and a fact-checker can locate every quote.

Usage:
  python tools/paper_digest.py --pdf paper.pdf --tex main.tex --readme README.md --site site/index.html --out digest/
  # PDF is copied to an ASCII temp path automatically (poppler CJK quirk).
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

NUM_RE = re.compile(r"(?<![\w.])[-−+]?\d[\d,]*(?:\.\d+)?\s?(?:%|×|x\b|ms\b|s\b|k\b|M\b|B\b|pts?\b|steps?\b|reports?\b|participants?\b)?")
TRICKY_WORDS = ["improve", "reduce", "lower", "achiev", "outperform", "beat", "gain", "drop", "faster", "higher", "better", "beyond", "vs", "compared", "over", "under", "from", "to"]


def run(cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)
    except Exception:
        return None


def _render_pages(pdf_path, npages, dpi=200):
    exe = shutil.which("pdftoppm") or "/opt/homebrew/bin/pdftoppm"
    outdir = Path(tempfile.mkdtemp(prefix="ocr_"))
    outs = []
    for i in range(1, npages + 1):
        pref = outdir / f"pg{i}"
        r = run([exe, "-f", str(i), "-l", str(i), "-r", str(dpi), "-png", str(pdf_path), str(pref)])
        cands = sorted(outdir.glob(f"pg{i}*.png"))
        if cands: outs.append(cands[0])
    return outs


def ocr_pdf_pages(pdf_path, npages):
    """Offline OCR fallback for scanned / image-only PDFs (RapidOCR on page renders; needs `pip install rapidocr_onnxruntime`)."""
    try:
        from rapidocr_onnxruntime import RapidOCR
    except Exception:
        print("[ocr] rapidocr_onnxruntime not installed — cannot OCR scanned pages (pip install rapidocr_onnxruntime)", file=sys.stderr)
        return []
    imgs = _render_pages(pdf_path, npages)
    if not imgs: return []
    ocr = RapidOCR(); pages = []
    for img in imgs:
        try:
            res, _ = ocr(str(img))
            items = []
            for it in (res or []):
                box = it[0]; xs = [pt[0] for pt in box]; ys = [pt[1] for pt in box]
                items.append({"text": it[1], "cx": sum(xs) / 4.0, "cy": min(ys), "x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys)})
            if not items: pages.append(""); continue
            W = max(i["x1"] for i in items)
            # two-column detection: lines whose x-range lies fully on one side of the page midline, both sides populated
            left = [i for i in items if i["x1"] < W * 0.52]; right = [i for i in items if i["x0"] > W * 0.48]
            if len(left) >= 0.25 * len(items) and len(right) >= 0.25 * len(items):
                mid = sorted(items, key=lambda i: i["cy"])
                L = sorted([i for i in mid if i["cx"] < W * 0.5], key=lambda i: i["cy"])
                R = sorted([i for i in mid if i["cx"] >= W * 0.5], key=lambda i: i["cy"])
                ordered = L + R
            else:
                ordered = sorted(items, key=lambda i: i["cy"])
            pages.append("\n".join(i["text"] for i in ordered))
        except Exception:
            pages.append("")
    return pages


def pdf_page_count(pdf_path):
    info = run([shutil.which("pdfinfo") or "/opt/homebrew/bin/pdfinfo", str(pdf_path)])
    if info and info.returncode == 0:
        m = re.search(r"Pages:\s+(\d+)", info.stdout)
        if m: return int(m.group(1))
    return 0


def pdf_text(path):
    """Robust page-by-page extraction: some ACM/anonymized PDFs make whole-document pdftotext return empty."""
    p = Path(path).resolve()
    tmp = Path(tempfile.mkdtemp(prefix="digest_")) / "paper.pdf"
    shutil.copyfile(p, tmp)
    exe = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    info = run([shutil.which("pdfinfo") or "/opt/homebrew/bin/pdfinfo", str(tmp)])
    npages = 0
    if info and info.returncode == 0:
        m = re.search(r"Pages:\s+(\d+)", info.stdout)
        if m: npages = int(m.group(1))
    pages = []
    if npages:
        for i in range(1, npages + 1):
            o = run([exe, "-layout", "-f", str(i), "-l", str(i), str(tmp), "-"])
            pages.append(o.stdout if (o and o.returncode == 0) else "")
    whole = run([exe, "-layout", str(tmp), "-"])
    if whole and whole.returncode == 0 and len(whole.stdout) > sum(len(x) for x in pages):
        pages = whole.stdout.split("\f")
    if not pages or sum(len(x) for x in pages) < 500:
        try:
            import fitz  # PyMuPDF fallback
            doc = fitz.open(str(tmp)); pages = [pg.get_text() for pg in doc]
        except Exception:
            pass
    return pages


def expand_macros(text, macros):
    if not macros: return text
    for _ in range(3):
        for k in sorted(macros.keys(), key=len, reverse=True):
            v = macros[k]
            text = re.sub(r"\\" + re.escape(k) + r"\s*\{\s*\}", lambda m, _v=v: _v, text)
            text = re.sub(r"\\" + re.escape(k) + r"(?![A-Za-z])", lambda m, _v=v: _v, text)
        # simple brace-wrapped macros: \cmd{inner} -> inner  (twice for nesting)
        text = re.sub(r"\\[a-zA-Z]+\{([^{}]*)\}", r"\1", text)
    return text


def clean_latex(text):
    text = re.sub(r"\\(?:textbf|emph|textit|texttt|textrm|textsc|mathrm|mathbf|text|mbox|textsf|underline|textquotesingle|textquotedblleft|textquotedblright)\s*\{([^{}]*)\}", r"\1", text)
    text = text.replace("{,}", ",")
    for k, v in (("pm", " ± "), ("mp", " ∓ "), ("times", "×"), ("leq", " ≤ "), ("geq", " ≥ "), ("approx", " ≈ "), ("sim", " ~ "), ("cdot", "·")):
        text = re.sub(r"\\" + k + r"(?![a-zA-Z])", v, text)
    text = text.replace("\\%", "%").replace("\\&", "&").replace("--", "–")
    text = re.sub(r"\\[a-zA-Z]+\s*", "", text)
    text = text.replace("{", "").replace("}", "").replace("$", "").replace("~", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def pdf_raw_pages(path, npages=None):
    """Reading-order text per page (pdftotext without -layout) — clean for two-column abstracts/captions."""
    p = Path(path).resolve()
    tmp = Path(tempfile.mkdtemp(prefix="digest_")) / "paper.pdf"
    shutil.copyfile(p, tmp)
    exe = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    info = run([shutil.which("pdfinfo") or "/opt/homebrew/bin/pdfinfo", str(tmp)])
    n = 0
    if info and info.returncode == 0:
        m = re.search(r"Pages:\s+(\d+)", info.stdout)
        if m: n = int(m.group(1))
    raw = []
    if npages:
        o = run([exe, "-f", "1", "-l", str(min(npages, max(1, n))), str(tmp), "-"])
        if o and o.returncode == 0: raw = o.stdout.split("\f")
    elif n:
        for i in range(1, n + 1):
            o = run([exe, "-f", str(i), "-l", str(i), str(tmp), "-"])
            raw.append(o.stdout if (o and o.returncode == 0) else "")
    return raw


def _read_braced(s, i):
    """Return (content, end_index) for the brace group starting at s[i] == '{' (handles nesting)."""
    depth = 0; j = i
    while j < len(s):
        if s[j] == "{": depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0: return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def parse_tex(path):
    s = Path(path).read_text(encoding="utf-8", errors="ignore")
    s = re.sub(r"(?<!\\)%.*", "", s)
    info = {"title": "", "abstract": "", "sections": [], "captions": [], "newcommand": {}, "graphics": [], "labels": [], "authors": [], "plain": ""}
    for m in re.finditer(r"\\newcommand\{?\\([A-Za-z]+)\}?\{((?:[^{}]|\{[^{}]*\})*)\}", s): info["newcommand"][m.group(1)] = m.group(2)
    mac = info["newcommand"]
    mt = re.search(r"\\title(?:\[[^\]]*\])?\s*\{", s)
    if mt:
        t_content, _ = _read_braced(s, mt.end() - 1)
        info["title"] = re.sub(r"\s+", " ", clean_latex(expand_macros(t_content, mac))).strip()
    # authors: \author[affil]{Name} (acmart / neurips / IEEE) — nested \textsuperscript / \thanks handled by brace matching.
    # An author block may carry several lines (`\\` line breaks): names first, affiliations below (often `{\normalsize ...}`).
    affil_re = re.compile(r"(?:universit|institut|department|school|college|laborator|\blab\b|academy|cent(?:er|re)|faculty|hospital|inc\.|corp\.|gmbh|research)", re.I)
    def _drop_cmd(s, name):
        out = []; i = 0; pat = re.compile(r"\\%s(?![A-Za-z])(?:\[[^\]]*\])?\s*\{" % name)
        while True:
            m = pat.search(s, i)
            if not m: out.append(s[i:]); break
            out.append(s[i:m.start()]); _, j = _read_braced(s, m.end() - 1); i = j
        return "".join(out)
    for am in re.finditer(r"\\author(?:\[[^\]]*\])?\s*\{", s):
        raw, _ = _read_braced(s, am.end() - 1)
        raw = _drop_cmd(raw, "thanks")
        lines = re.split(r"\\\\\*?(?:\[[^\]]*\])?", raw)   # line breaks inside author block
        for li, line in enumerate(lines):
            line = line.strip()
            if not line: continue
            nm = re.sub(r"\s+", " ", clean_latex(expand_macros(line.replace("\\and", ","), mac))).strip(" ,{}")
            is_affil = bool(affil_re.search(nm)) and not (li == 0 and not re.search(r"^\d|\\textsuperscript", line.strip()))
            if is_affil:
                a = nm.strip(" ,")
                if 4 < len(a) < 160 and a not in info.setdefault("affiliations", []): info["affiliations"].append(a)
                continue
            for part in re.split(r",|;|\band\b", nm):
                part = re.sub(r"[\d*∗†‡§¶✉]+$", "", part.strip(" ,")).strip(" ,")
                if 2 < len(part) < 70 and not part.lower().startswith(("equal contribution", "correspond", "project lead")):
                    info["authors"].append(part)
    # de-dup preserving order
    seen = set(); info["authors"] = [a for a in info["authors"] if not (a.lower() in seen or seen.add(a.lower()))][:12]
    # plain text body for LaTeX-only number mining / full_text_excerpt
    bm = re.search(r"\\begin\{document\}(.+?)\\end\{document\}", s, re.S)
    body = bm.group(1) if bm else s
    plain = clean_latex(expand_macros(body, mac))
    info["plain"] = re.sub(r"\s+", " ", plain)[:200000]
    m = re.search(r"\\begin\{abstract\}(.+?)\\end\{abstract\}", s, re.S)
    if m:
        ab = re.sub(r"\\color\{[^}]*\}|\\vspace\*?\{[^}]*\}|\\noindent\b|\\label\{[^}]*\}|\\setlength[^}]*\}", " ", m.group(1))
        info["abstract"] = re.sub(r"\s+", " ", clean_latex(expand_macros(ab, mac))).strip()
    for m in re.finditer(r"\\section\*?\{(.+?)\}", s): info["sections"].append(re.sub(r"\\[a-zA-Z]+\{?|\}?", "", m.group(1)).strip())
    for m in re.finditer(r"\\caption\{(.+?)\}\s*\\label\{([^}]+)\}", s, re.S):
        cap = clean_latex(expand_macros(m.group(1), mac))
        info["captions"].append({"label": m.group(2), "caption": re.sub(r"\s+", " ", cap).strip()[:700]})
    for m in re.finditer(r"\\caption\{(.+?)\}", s, re.S):
        cap = clean_latex(expand_macros(m.group(1), mac))
        cap = re.sub(r"\s+", " ", cap).strip()[:700]
        if not any(c["caption"] == cap for c in info["captions"]): info["captions"].append({"label": "", "caption": cap})
    for m in re.finditer(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", s): info["graphics"].append(m.group(1))
    for m in re.finditer(r"\\label\{([^}]+)\}", s): info["labels"].append(m.group(1))
    return info


def mine_numbers(pages):
    out = []
    for pi, txt in enumerate(pages):
        flat = re.sub(r"-\n", "", txt)
        flat = re.sub(r"\s+", " ", flat)
        # sentence-ish split
        flat_cjk = re.sub(r"\s+", " ", txt)
        sents = re.split(r"(?<=[.!?])\s+(?=[A-Z(])|(?<=[。！？])", flat_cjk) if re.search(r"[\u4e00-\u9fff]", txt) else re.split(r"(?<=[.!?])\s+(?=[A-Z(])", flat)
        for sent in sents:
            if len(sent) < 40 or len(sent) > 420: continue
            nums = NUM_RE.findall(sent)
            if not nums: continue
            has_pct = any("%" in n or "±" in sent or "×" in sent for n in nums) or "±" in sent
            has_cmp = any(w in sent.lower() for w in TRICKY_WORDS)
            has_tab = bool(re.search(r"\b(Table|Tab\.|Figure|Fig\.)\s*\d", sent))
            score = (2 if has_pct else 0) + (1 if has_cmp else 0) + (1 if has_tab else 0) + min(len(nums), 3) * 0.3
            if score >= 1.6:
                out.append({"page": pi + 1, "text": sent.strip()[:400], "numbers": [n.strip() for n in nums][:8], "score": round(score, 2)})
    out.sort(key=lambda x: -x["score"])
    # dedupe by text prefix
    seen = set(); uniq = []
    for x in out:
        k = x["text"][:80]
        if k in seen: continue
        seen.add(k); uniq.append(x)
    return uniq[:60]


def site_colors(paths):
    from collections import Counter
    c = Counter()
    for p in paths or []:
        txt = Path(p).read_text(encoding="utf-8", errors="ignore")[:600000]
        for h in re.findall(r"#([0-9a-fA-F]{6})\b", txt): c["#" + h.lower()] += 1
        for m in re.finditer(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", txt):
            c["#%02x%02x%02x" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))] += 1
    return [{"hex": k, "count": v} for k, v in c.most_common(24)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", default=""); ap.add_argument("--tex", default=""); ap.add_argument("--readme", default="")
    ap.add_argument("--site", nargs="*", default=[]); ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--ocr", choices=["auto", "off", "force"], default="auto", help="OCR fallback for scanned PDFs (auto=when text layer is nearly empty)")
    args = ap.parse_args()
    outp = Path(args.out); outp.mkdir(parents=True, exist_ok=True)
    if not args.pdf and not (args.tex and Path(args.tex).exists()):
        raise SystemExit("paper_digest: need --pdf and/or --tex (at least one of them)")
    if args.pdf and not Path(args.pdf).exists():
        raise SystemExit(f"paper_digest: PDF not found: {args.pdf}")
    if args.tex and not Path(args.tex).exists():
        print(f"[digest] WARN --tex not found: {args.tex} (continuing with PDF only)", file=sys.stderr)
        args.tex = ""
    pages = pdf_text(args.pdf) if args.pdf else []
    raw_pages = pdf_raw_pages(args.pdf) if args.pdf else []
    # OCR fallback for scanned / image-only PDFs (auto: triggered when text layer is nearly empty)
    if args.pdf and (args.ocr == "force" or (args.ocr == "auto" and (sum(len(x) for x in pages) < 200 * max(1, len(pages)) or sum(len(x) for x in raw_pages) < 200 * max(1, len(raw_pages))))):
        n_pg = pdf_page_count(args.pdf) or len(pages) or 1
        ocr_pages = ocr_pdf_pages(args.pdf, n_pg)
        if ocr_pages and sum(len(x) for x in ocr_pages) > 200:
            pages = ocr_pages; raw_pages = ocr_pages; ocr_used = True
            print(f"[ocr] OCR fallback used: {len(ocr_pages)} page(s), {sum(len(x) for x in ocr_pages)} chars", file=sys.stderr)
        elif args.ocr == "force":
            print("[ocr] OCR produced no text", file=sys.stderr)
    tex = parse_tex(args.tex) if args.tex and Path(args.tex).exists() else None
    full = "\n".join(pages)
    flat = re.sub(r"\s+", " ", full)
    # title / authors / abstract from PDF (reading-order text) if tex missing
    rp0 = raw_pages[0] if raw_pages and raw_pages[0] else (pages[0] if pages else "")
    title = args.title or (tex["title"] if tex and tex["title"] else "")
    if not title and rp0:
        lines = [l.strip() for l in rp0.splitlines() if l.strip() and not l.strip().lower().startswith("arxiv:")]
        if lines:
            title = lines[0]
            if len(lines) > 1 and len(lines[0]) < 65 and not re.search(r"(University|Institute|Department|@|Abstract)", lines[1]) and lines[0][:1].isupper():
                title = lines[0] + " " + lines[1]
    abstract = (tex["abstract"] if tex and tex["abstract"] else "")
    if not abstract and rp0:
        flat0 = re.sub(r"\s+", " ", rp0)
        m = re.search(r"Abstract\s*[—–\-:.]\s*(.+?)(?:\s*(?:Index Terms|Keywords|CCS Concepts|Additional Key Words|I\.\s+INTRODUCTION|1\s+Introduction|1\s+INTRODUCTION))", flat0, re.S)
        if not m:
            m = re.search(r"(?:Abstract\s*[.:]\s*)(.+?)(?:\s*(?:CCS Concepts|Additional Key Words|Index Terms|I\.\s+INTRODUCTION|1\s+Introduction))", flat0, re.S)
        if m: abstract = clean_latex(re.sub(r"\s+", " ", m.group(1))).strip()[:2200]
        if not abstract:
            # last resort: first 1600 chars after the author block / before Introduction
            idx = flat0.lower().find("abstract")
            if idx >= 0: abstract = flat0[idx:idx + 1800].strip()
    sections = (tex["sections"] if tex else [])
    if not sections and raw_pages:
        rfull = "\n".join(raw_pages)
        sections = [re.sub(r"\s+", " ", l).strip()[:90] for l in rfull.splitlines() if re.match(r"^\s*(?:[IVX]+|\d+(\.\d+)*)\.?\s+[A-Z][A-Za-z\- ]{3,60}$", l)][:24]
    # PDF-only captions (Fig. N. / TABLE N ...) when no .tex
    pdf_caps = []
    if not tex and raw_pages:
        rfull = "\n".join(raw_pages)
        for m in re.finditer(r"((?:Fig\.|Figure)\s*\d+\.[^\n]*(?:\n(?!\s*\n)[^\n]*){0,2})", rfull):
            c = re.sub(r"\s+", " ", m.group(1)).strip()
            if 25 < len(c) < 500: pdf_caps.append({"label": "", "caption": c})
        for m in re.finditer(r"(TABLE\s+[IVX0-9]+)\s*\n([^\n]+(?:\n(?!\s*\n)[^\n]*){0,2})", rfull):
            c = re.sub(r"\s+", " ", m.group(1) + " " + m.group(2)).strip()
            if 12 < len(c) < 600: pdf_caps.append({"label": m.group(1).lower().replace(" ", "_"), "caption": c})
    readme = ""
    if args.readme and Path(args.readme).exists():
        readme = re.sub(r"\s+", " ", Path(args.readme).read_text(encoding="utf-8", errors="ignore"))[:4000]
    links = sorted(set(re.findall(r"https?://[^\s)\"'>]+", (readme or "") + " " + " ".join(Path(p).read_text(encoding="utf-8", errors="ignore")[:200000] for p in args.site if Path(p).exists()))))[:20]
    has_pdf = bool(pages) and sum(len(x) for x in pages) > 100
    tex_plain = (tex["plain"] if tex and tex.get("plain") else "")
    if has_pdf:
        num_pages = [p for p in raw_pages if p] if raw_pages and sum(len(x) for x in raw_pages) > 200 else pages
        full_excerpt = ("\n".join(raw_pages) if raw_pages and sum(len(x) for x in raw_pages) > 200 else full)[:150000]
    else:
        num_pages = [tex_plain] if len(tex_plain) > 200 else []
        full_excerpt = tex_plain[:150000]
    digest = {
        "title": title, "abstract": abstract, "sections": sections,
        "authors": (tex["authors"] if tex else []),
        "affiliations": (tex.get("affiliations", []) if tex else []),
        "input_mode": ("pdf+tex" if (has_pdf and tex) else "pdf" if has_pdf else "tex"),
        "captions": ((tex["captions"] if tex else []) + pdf_caps)[:60],
        "newcommand": (tex["newcommand"] if tex else {}),
        "graphics": (tex["graphics"] if tex else []),
        "numbers": mine_numbers(num_pages) if num_pages else [],
        "readme_excerpt": readme, "links": links, "site_colors": site_colors(args.site),
        "full_text_excerpt": full_excerpt,
        "pages": len(pages),
    }
    (outp / "paper-digest.json").write_text(json.dumps(digest, indent=2, ensure_ascii=False), encoding="utf-8")
    md = [f"# Paper digest — {title or '(untitled)'}", f"_pages: {len(pages)} · captions: {len(digest['captions'])} · number sentences: {len(digest['numbers'])}_", ""]
    if digest["authors"] or digest["affiliations"]:
        md += ["**Authors:** " + (", ".join(digest["authors"]) or "-") + (("  \n**Affiliations:** " + "; ".join(digest["affiliations"])) if digest["affiliations"] else ""), ""]
    if abstract: md += ["## Abstract (verbatim)", abstract, ""]
    if sections: md += ["## Sections", "\n".join(f"- {s}" for s in sections), ""]
    if digest["captions"]: md += ["## Figure / table captions (verbatim)", "\n".join(f"- [{c.get('label') or '-'}] {c['caption']}" for c in digest["captions"][:30]), ""]
    if digest["numbers"]:
        md += ["## Candidate number sentences (verbatim, with PDF page — use these as source_1 quotes)", ""]
        for n in digest["numbers"][:36]: md.append(f"- p.{n['page']} · score {n['score']} · `{n['text']}`")
        md.append("")
    if digest["site_colors"]: md += ["## Site colour tokens (frequency)", ", ".join(f"{c['hex']}×{c['count']}" for c in digest["site_colors"][:16]), ""]
    if readme: md += ["## README excerpt", readme[:1500], ""]
    (outp / "paper-digest.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[digest] mode={digest['input_mode']} pages={len(pages)} authors={len(digest['authors'])} captions={len(digest['captions'])} number_sentences={len(digest['numbers'])} site_colors={len(digest['site_colors'])} -> {outp}/paper-digest.{{json,md}}")
    print(f"[digest] title: {title[:110]}")


if __name__ == "__main__":
    main()
