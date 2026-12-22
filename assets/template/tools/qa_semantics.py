#!/usr/bin/env python3
"""Semantic & correctness gate v3.1 (hardened after the second review round).

The reference-project guards are OPTIONAL and data-driven: `assets/template/identity_blocklist.json` (shipped empty) and
`seed_manifest.json` (shipped empty) may be extended by a private `identity_blocklist.local.json` / `seed_manifest.local.json`
(git-ignored) that list the reference project's brand words, signature colours, banned phrases, narration lines and seed
image hashes. Only the explicit CLI flag --allow-reference-demo unlocks those guards for the reference project itself;
storyboard flags such as meta.referenceDemo are IGNORED (no self-declared bypass).

Checks
  1. SEED QUARANTINE   exact SHA-256 + perceptual dHash (Hamming <= 24/256) against seed_manifest*.json (reference seed art, pages, QR, posters).
  2. PALETTE QUARANTINE >= 3 signature colours of the reference project (from identity_blocklist*.json) => FAIL (re-extract from THIS paper).
  3. IDENTITY QUARANTINE unicode-normalised banned phrases, reference brand words, and >=5-word overlap of narration with the
     reference narration list (all from identity_blocklist*.json; skipped when the lists are empty).
  4. NUMBER GROUNDING  every numeric field and every standalone number in copy/narration must come from the CORE numbers
     of evidence-ledger claims: value / screen_copy / direction / n (NOT spoken / condition / unit / caution / comparator, which
     could smuggle invented numbers). Numbers embedded in names ("GPT-4V", "ResNet-50") are ignored.
  5. DIGEST CROSS-CHECK (digest required unless --allow-reference-demo): every core number of every non-derived claim must appear
     verbatim in paper-digest.json (abstract / number sentences / captions); claims with `derived_from` are exempt but must
     carry that field; missing digest => FAIL.
  6. SPOKEN != SCREEN  no contiguous verbatim word n-gram > 4 between a narration cue and its scene's copy.
  7. CAST GROUNDING    meta.cast[] entries: source in enum, asset exists, grounding quote shares >= 5-word n-gram with the
     digest text (paper_page / paper_figure entries may instead cite page / Fig. / Tab.).
  8. ART COVERAGE      WARN if a film has neither generated art nor paper figures/pages/screenshots (all-builtin).

Usage: python tools/qa_semantics.py --storyboard storyboard.json [--ledger evidence-ledger.json] [--digest paper-digest.json]
                                    [--allow-reference-demo]
"""
import argparse, colorsys, hashlib, json, re, sys, unicodedata
from pathlib import Path

SAFE_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.,])[-+−]?\d[\d,]*(?:\.\d+)?(?![A-Za-z0-9_])")
NUM_RE = re.compile(r"[-+−]?\d[\d,]*(?:\.\d+)?")
TPL_DIR = Path(__file__).resolve().parent.parent


def load_blocklist():
    """Merge the shipped empty blocklist with the optional private *.local.json (reference-project identity data)."""
    out = {"banned_phrases": [], "brand_words": [], "signature_colours": {}, "reference_narration": []}
    for nm in ("identity_blocklist.json", "identity_blocklist.local.json"):
        p = TPL_DIR / nm
        if not p.exists(): continue
        try: d = json.loads(p.read_text(encoding="utf-8"))
        except Exception: continue
        for k in out:
            if isinstance(out[k], dict): out[k].update(d.get(k) or {})
            else: out[k] += [x for x in (d.get(k) or []) if str(x) not in out[k]]
    return out


def norm_num(x):
    s = str(x).strip().replace("−", "-").replace(",", "").replace("+", "")
    try: return float(s)
    except Exception: return None


def nums_in(s, standalone=False):
    rx = SAFE_NUM_RE if standalone else NUM_RE
    out = []
    for m in rx.findall(str(s)):
        v = norm_num(m)
        if v is not None: out.append((m, v))
    return out


def norm_text(s):
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_words(s):
    return norm_text(s).split()


def hex2rgb(h):
    h = str(h).strip().lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    try: return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception: return None


def col_dist(a, b):
    ra, rb = hex2rgb(a), hex2rgb(b)
    if not ra or not rb: return 999.0
    return (sum((x - y) ** 2 for x, y in zip(ra, rb)) ** 0.5) * 0.6   # ≈ΔE-ish scale (0..~100)


def dhash_img(p, size=16):
    """16x16 dHash (256-bit): resized/JPEG copies land within ~1-6 bits; unrelated dark images are >100 bits apart."""
    from PIL import Image
    import numpy as _np
    im = Image.open(p).convert("L").resize((size + 1, size), Image.LANCZOS)
    px = _np.asarray(im, dtype=_np.float32)
    bits = (px[:, 1:] > px[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def collect_strs(node, out=None):
    if out is None: out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("theme", "grounding", "source_1", "source_2", "say", "file", "art"): continue
            collect_strs(v, out)
    elif isinstance(node, list):
        for x in node: collect_strs(x, out)
    elif isinstance(node, str): out.append(node)
    return out


def collect_strings(node, keys, out):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in keys and isinstance(v, str): out.append(v)
            elif k in ("runs", "title", "subtitle") and isinstance(v, list):
                for r in v:
                    if isinstance(r, dict) and isinstance(r.get("t"), str): out.append(r["t"])
                    elif isinstance(r, str): out.append(r)
            else: collect_strings(v, keys, out)
    elif isinstance(node, list):
        for x in node: collect_strings(x, keys, out)


def longest_overlap(a_words, b_words, maxn=12):
    bs = set()
    for L in range(min(maxn, len(b_words)), 3, -1):
        bs = {" ".join(b_words[i:i + L]) for i in range(len(b_words) - L + 1)}
        for i in range(len(a_words) - L + 1):
            g = " ".join(a_words[i:i + L])
            if g in bs: return L, g
    return 0, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True); ap.add_argument("--ledger", default=""); ap.add_argument("--digest", default="")
    ap.add_argument("--allow-reference-demo", action="store_true", help="explicit human override: unlock the reference-project seeds / identity / narration guards (reference project only)")
    args = ap.parse_args()
    sbp = Path(args.storyboard).resolve(); base = sbp.parent
    sb = json.loads(sbp.read_text(encoding="utf-8")); meta = sb.get("meta", {})
    fails, warns, oks = [], [], []
    def ok(m): oks.append(m); print("PASS  " + m)
    def warn(m): warns.append(m); print("WARN  " + m)
    def fail(m): fails.append(m); print("FAIL  " + m)
    ref = bool(args.allow_reference_demo)
    block = load_blocklist()

    lp = Path(args.ledger) if args.ledger else base / "evidence-ledger.json"
    ledger = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else None
    dp = Path(args.digest) if args.digest else base / "paper-digest.json"
    digest = json.loads(dp.read_text(encoding="utf-8")) if dp.exists() else None
    digest_text = ""
    if digest:
        parts = [digest.get("abstract", "")] + [c.get("caption", "") for c in digest.get("captions", [])] + [n.get("text", "") for n in digest.get("numbers", [])] + [digest.get("readme_excerpt", "")] + [digest.get("full_text_excerpt", "")]
        digest_text = norm_text(" ".join(parts))
    digest_words = digest_text.split()

    # ---------------- 1. seed quarantine (SHA + dHash) ----------------
    seed = {}
    for nm in ("seed_manifest.json", "seed_manifest.local.json"):
        smf = TPL_DIR / nm
        if smf.exists():
            try: seed.update(json.loads(smf.read_text(encoding="utf-8")).get("assets") or {})
            except Exception: pass
    seed_dh = {v.get("dhash16"): v["name"] for v in seed.values() if v.get("dhash16")}
    refs = []
    for sc in sb["scenes"]:
        if isinstance(sc.get("art"), str) and not sc["art"].startswith("builtin:"): refs.append(sc["art"])
        refs += [p for p in sc.get("pages") or []]
        refs += [q.get("img") for q in sc.get("qr") or [] if q.get("img")]
        refs += [l.get("img") for l in sc.get("topLogos") or [] if l.get("img")]
        refs += [l.get("logo") for l in sc.get("footer") or [] if l.get("logo")]
    hits = []
    for r in sorted(set(refs)):
        p = base / r
        if not p.exists(): continue
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h in seed: hits.append((r, "exact:" + seed[h]["name"])); continue
        try:
            dh = dhash_img(p)
            for sh, nm in seed_dh.items():
                if bin(dh ^ int(sh, 16)).count("1") <= 24: hits.append((r, "dhash16≈" + nm)); break
        except Exception: pass
    if hits and not ref:
        fail(f"seed-asset quarantine: {len(hits)} reference seed image(s) reused — {hits[:3]} (resize/JPEG copies caught by dHash)")
    else:
        if not seed: ok(f"seed-asset quarantine: manifest empty — {len(set(refs))} referenced files checked (SHA + dHash n/a)")
        else: ok(("reference-demo override: " + str(len(hits)) + " seed file(s) allowed") if hits else f"seed-asset quarantine: 0 reference seed images among {len(set(refs))} referenced files (SHA + dHash)")

    # ---------------- 2. palette quarantine ----------------
    th = meta.get("theme") or {}
    sig_map = block["signature_colours"]; sig_hits = []
    for k, sig in sig_map.items():
        sec, key = k.split(".", 1)
        cur = ((th.get(sec) or {}).get(key)) if th else None
        if cur and col_dist(cur, sig) < 12: sig_hits.append(f"{k}={cur}")
    if sig_map and sig_hits and not ref:
        if len(sig_hits) >= 3: fail(f"palette quarantine: {len(sig_hits)}/{len(sig_map)} reference signature colours in meta.theme ({', '.join(sig_hits[:4])}) — re-extract palette from THIS paper")
        else: warn(f"palette: {len(sig_hits)} colour(s) close to the reference palette ({', '.join(sig_hits)})")
    elif sig_map and sig_hits and ref:
        ok(f"palette quarantine skipped for the reference project ({len(sig_hits)} signature colour(s))")
    elif not th: warn("meta.theme missing — relying on neutral defaults; extract tokens from this paper")

    # ---------------- 3. identity quarantine ----------------
    if not ref:
        all_norm = " " + norm_text(json.dumps(sb, ensure_ascii=False)) + " "
        banned = [norm_text(b) for b in block["banned_phrases"]]
        brands = [norm_text(b) for b in block["brand_words"]]
        leaks = sorted({b for b in banned if b and f" {b} " in all_norm})
        brand_n = norm_text(meta.get("brand", "")); sub_n = norm_text(meta.get("brandSub", ""))
        if brand_n and any(brand_n == w or brand_n.startswith(w + " ") or f" {w} " in f" {brand_n} {sub_n} " for w in brands):
            leaks.append(f"brand={meta.get('brand')!r}")
        if leaks: fail(f"identity quarantine: reference-film identity found: {leaks[:5]}")
        elif not banned and not brands: ok("identity quarantine: blocklist empty — no reference identity configured")
        else: ok("identity quarantine: no reference-film brand / copy variants (unicode-normalised)")
    else:
        ok("identity quarantine skipped (explicit --allow-reference-demo)")

    # ---------------- 3a. overclaim watchdog ----------------
    if not ref:
        ov_raw = " ".join(collect_strs(sb))
        ov = norm_text(ov_raw)
        pats = ["guarantees", "guaranteed", "proves that", "always works", "eliminates inaccuracy", "never fails", "100 percent accurate", "state of the art", "first ever"]
        hit_ov = [w for w in pats if f" {w} " in f" {ov} "]
        approved = {norm_text(x) for x in (meta.get("overclaimApproved") or [])}
        hit_ov = [w for w in hit_ov if w not in approved]
        if hit_ov: fail(f"overclaim watchdog: absolute wording without an approved paper quote: {hit_ov}")
        else: ok("overclaim watchdog: no absolute/overclaim wording in copy or narration")

    # ---------------- 3b. anonymized gate ----------------
    anon = bool((meta.get("project") or {}).get("anonymized"))
    if anon and not ref:
        raw = json.dumps(sb, ensure_ascii=False)
        leaks_a = []
        if re.search(r"https?://|github\.com|github\.io|\.io/\S|ktommy", raw, re.I): leaks_a.append("URL/handle in storyboard")
        if any((q.get("img") or "") for sc in sb["scenes"] for q in sc.get("qr") or []): leaks_a.append("QR card in anonymized film")
        if digest:
            dl = [l for l in digest.get("links", []) if l] if digest.get("links") else []
            if dl: leaks_a.append(f"paper-digest.json links ({dl[:2]})")
            if digest.get("anonymized") is False: leaks_a.append("digest marked anonymized=false")
        if leaks_a: fail(f"anonymized gate: {leaks_a} — anonymized projects must carry no URLs/QR/handles (re-run init_project --anonymized or scrub digest)")
        else: ok("anonymized gate: no URLs / QR / handles in storyboard or digest")

    # ---------------- 4-6. numbers / n-gram ----------------
    narr = (sb.get("audio") or {}).get("narration") or []
    if not ledger:
        if ref: warn("reference demo without ledger — number grounding skipped")
        else: fail(f"no evidence ledger at {lp.name} — number grounding cannot run (required for non-reference films)")
    else:
        claims = ledger.get("claims") if isinstance(ledger, dict) else ledger
        core_s, core_f = set(), []
        for c in claims:
            for k in ("value", "direction", "n"):
                for m, v in nums_in(c.get(k, "")): core_s.add(m); core_s.add(f"{v}"); core_f.append(v)
            for scv in c.get("screen_copy") or []:
                for m, v in nums_in(scv, standalone=True): core_s.add(m); core_s.add(f"{v}"); core_f.append(v)
        onscreen = []
        for sc in sb["scenes"]:
            for s in sc.get("stats") or []: onscreen.append((sc.get("id"), str(s.get("v"))))
            for r in sc.get("rows") or []:
                for fld in ("steps", "passes", "value", "secondary"):
                    if fld in r and isinstance(r[fld], (int, float)): onscreen.append((sc.get("id") + ":" + fld, str(r[fld])))
            if sc.get("delta"):
                for v in sc["delta"].get("values") or []: onscreen += [(sc.get("id"), m) for m, _ in nums_in(v, standalone=True)]
            for v in sc.get("meta") or []: onscreen += [(sc.get("id"), m) for m, _ in nums_in(v, standalone=True)]
            g = sc.get("gauge"); st = sc.get("stat"); ci = sc.get("ci")
            if g:
                for k in ("from", "to", "max"): onscreen.append((sc.get("id") + ":" + k, str(g.get(k))))
            if st:
                for k in ("from", "to"): onscreen.append((sc.get("id") + ":stat." + k, str(st.get(k))))
            if ci:
                for k in ("from", "to"): onscreen += [(sc.get("id") + ":ci", m) for m, _ in nums_in(ci.get(k), standalone=True)]
            strs = []
            collect_strings(sc, ("t", "subtitle", "caption", "text", "label", "l", "footnote", "note", "title"), strs)
            for s in strs: onscreen += [(sc.get("id"), m) for m, _ in nums_in(s, standalone=True)]
        for n in narr: onscreen += [("narr", m) for m, _ in nums_in(n.get("text", ""), standalone=True)]
        bad = []
        for where, raw in onscreen:
            v = norm_num(raw)
            if v is None: continue
            if raw in core_s or str(v) in core_s or any(abs(v - a) < 0.011 for a in core_f): continue
            bad.append((where, raw))
        if bad: fail(f"number grounding: {len(bad)} number(s) not traceable to ledger value/screen_copy/direction/n — e.g. {bad[:6]}")
        else: ok(f"number grounding: all {len(onscreen)} numeric tokens trace to core ledger numbers ({len(claims)} claims)")
        # 4b. arithmetic in claim.n (e.g. "19 conditions x 200 events = 3,800")
        arith_bad = []
        for c in claims:
            for m in re.finditer(r"([\d,]+(?:\.\d+)?)\s*[×x]\s*([\d,]+(?:\.\d+)?)\s*=\s*([\d,]+(?:\.\d+)?)", str(c.get("n", ""))):
                a1, a2, a3 = [float(x.replace(",", "")) for x in m.groups()]
                if abs(a1 * a2 - a3) > 0.01 * max(1.0, a3): arith_bad.append((c.get("id"), m.group(0)))
        if arith_bad: fail(f"arithmetic in claim.n: {arith_bad[:4]}")
        elif any("=" in str(c.get("n", "")) for c in claims): ok("arithmetic in claim.n: all 'a × b = c' expressions check out")

        # 4b2. source labels must exist in digest captions + all-typeset warning + caution presence
        if digest:
            cap_labels = {c.get("label") for c in digest.get("captions", []) if c.get("label")}
            if cap_labels:
                bad_lbl = []
                for c in claims:
                    for fld in ("source_1", "source_2"):
                        for lb in re.findall(r"(?:tab|fig):[A-Za-z0-9_\-]+", str(c.get(fld, ""))):
                            if lb not in cap_labels: bad_lbl.append((c.get("id"), fld, lb))
                if bad_lbl: fail(f"source labels: referenced but absent from digest captions — {bad_lbl[:4]}")
                elif any(re.search(r"(?:tab|fig):", str(c.get("source_2", ""))) for c in claims): ok("source labels: every tab:/fig: reference exists in the paper digest captions")
        if claims and all(c.get("source_2_kind") == "typeset" for c in claims) and not ref:
            warn("second source: all claims rely on typeset (main.tex) sources — no independent site/repo data yet; add site/data when available")
        if claims and any(c.get("caution") for c in claims):
            sc_text = " ".join(str(cc.get("caption") or "") + " " + " ".join(sc.get("meta") or []) + " " + str(cc.get("footnote") or "") for sc in sb["scenes"] for cc in [sc] + (sc.get("phases") or []))
            if len(sc_text.strip()) < 12:
                warn("cautions: ledger carries caveats but no caption / footnote / meta line carries a caveat on screen")

        # 4b3. derived claims: recompute expressions & delta-origin binding
        for c in claims:
            rec = c.get("recompute") or []
            for r in rec:
                expr = str(r.get("expr", "")); exp = r.get("expect")
                m = re.match(r"^\s*(-?[\d.]+)\s*([-+*/])\s*(-?[\d.]+)\s*$", expr)
                if m and exp is not None:
                    a1, op, b1 = float(m.group(1)), m.group(2), float(m.group(3))
                    val = a1 + b1 if op == "+" else a1 - b1 if op == "-" else a1 * b1 if op == "*" else (a1 / b1 if b1 else float("nan"))
                    tol = float(r.get("tol", 0.011))
                    if abs(val - float(exp)) > tol + 1e-9:
                        fail(f"recompute: claim {c.get('id')} {expr} = {val:.4f} != expect {exp}")
                    else:
                        ok(f"recompute: {c.get('id')} {expr} = {val:.4g} ✓")
                else:
                    warn(f"recompute: claim {c.get('id')} unparsable expr '{expr}'")
        for sc in sb["scenes"]:
            d = sc.get("delta") or {}
            if not d: continue
            dc = [c for c in claims if c.get("for_scene") == sc.get("id")]
            if not dc: continue
            dv_vals = [v for x in (d.get("values") or []) for _, v in nums_in(x, standalone=True)]
            core_dc = [v for c in dc for k in ("value", "screen_copy") for _, v in nums_in(c.get(k, "") if isinstance(c.get(k), str) else " ".join(c.get(k) or []))]
            core_dc += [v for c in dc for k in ("direction", "n") for _, v in nums_in(c.get(k, ""))]
            miss = [v for v in dv_vals if not any(abs(v - a) < 0.006 for a in core_dc)]
            if miss: fail(f"delta-origin @ {sc.get('id')}: delta number(s) {miss} do not belong to derived claim(s) {[c.get('id') for c in dc]} (swapped delta?)")
            else: ok(f"delta-origin @ {sc.get('id')}: delta values trace to derived claim {[c.get('id') for c in dc]}")

        # 4b4. must_show terms & hedge words
        sb_text_norm = norm_text(json.dumps(sb, ensure_ascii=False))
        for c in claims:
            ms = c.get("must_show") or []
            missing_ms = [x for x in ms if norm_text(x) not in sb_text_norm]
            if missing_ms: fail(f"must_show: claim {c.get('id')} requires on-screen/spoken term(s) {missing_ms}")
            hw = c.get("hedge_words") or []
            if hw:
                c_nums = [v for k in ("value",) for _, v in nums_in(c.get(k, ""))]
                scopes = []
                for sc in sb["scenes"]:
                    txt = norm_text(json.dumps(sc, ensure_ascii=False))
                    if any(str(int(v)) in txt or str(v) in txt for v in c_nums[:2]): scopes.append(sc)
                scope_text = norm_text(" ".join(json.dumps(sc, ensure_ascii=False) for sc in scopes) + " " + " ".join(n.get("text", "") for n in narr if any(sc["start"] <= float(n.get("start", 0)) < sc["end"] for sc in scopes)))
                if hw and not any(norm_text(w) in scope_text for w in hw):
                    fail(f"hedge_words: claim {c.get('id')} requires one of {hw} near its numbers (qualifier removed?)")

        # 4c. direction / order binding for charts (claimId-aware; falls back to first bar_delta claim)
        bar_claims = [c for c in claims if c.get("visual_kind") == "bar_delta"]
        for sc in sb["scenes"]:
            rows = sc.get("rows") or []
            d = sc.get("delta") or {}
            if not (d and len(rows) >= 2 and bar_claims): continue
            cv = next((c for c in claims if sc.get("claimId") and c.get("id") == sc.get("claimId")), bar_claims[0])
            vals = [v for _, v in nums_in(cv.get("value", "")) if v > 0]
            dir_txt = str(cv.get("direction", ""))
            neg = dir_txt.strip().startswith(("−", "-")) or "lower" in dir_txt.lower() or "reduc" in dir_txt.lower()
            v0, v1 = float(rows[0].get("steps") or 0), float(rows[1].get("steps") or 0)
            dvs = [str(x) for x in (d.get("values") or [""])]
            dv0 = dvs[0]
            if cv.get("ours_key") and cv.get("better") in ("higher", "lower"):
                ours = next((r for r in rows if str(r.get("key")) == str(cv.get("ours_key"))), None)
                base_row = next((r for r in rows if r is not ours), None)
                if ours and base_row:
                    vo, vb = float(ours.get("steps") or 0), float(base_row.get("steps") or 0)
                    if cv.get("better") == "higher" and not (vo > vb): fail(f"direction binding @ {sc.get('id')}: claim says higher-is-better but ours ({vo}) <= baseline ({vb})")
                    if cv.get("better") == "lower" and not (vo < vb): fail(f"direction binding @ {sc.get('id')}: claim says lower-is-better but ours ({vo}) >= baseline ({vb})")
            elif neg:
                if v0 <= v1: fail(f"direction binding @ {sc.get('id')}: claim says improvement (lower is better) but row1 ({v0}) <= row2 ({v1}) — bars swapped?")
                if dv0.strip().startswith("+"): fail(f"direction binding @ {sc.get('id')}: delta shows '{dv0}' but ledger direction is negative")
            if cv.get("secondary_ours_key") and cv.get("secondary_better") in ("higher", "lower"):
                so = next((r for r in rows if str(r.get("key")) == str(cv.get("secondary_ours_key"))), None)
                sb_row = next((r for r in rows if r is not so), None)
                if so and sb_row and so.get("passes") is not None and sb_row.get("passes") is not None:
                    po, pb = float(so.get("passes") or 0), float(sb_row.get("passes") or 0)
                    if cv.get("secondary_better") == "higher" and not (po > pb): fail(f"secondary binding @ {sc.get('id')}: claim says ours higher on secondary metric but {po} <= {pb}")
                    if cv.get("secondary_better") == "lower" and not (po < pb): fail(f"secondary binding @ {sc.get('id')}: claim says ours lower on secondary metric but {po} >= {pb}")
            if isinstance(cv.get("deltaSigns"), list) and len(cv["deltaSigns"]) >= len(dvs):
                for dv, sg in zip(dvs, cv["deltaSigns"]):
                    ds = dv.strip()[:1]
                    if ds in ("+", "−", "-"):
                        want = "−" if sg.strip().startswith(("−", "-")) else "+"
                        got = "−" if ds in ("−", "-") else "+"
                        if want != got: fail(f"delta sign @ {sc.get('id')}: '{dv}' expected sign '{sg}' (claim {cv.get('id')})")
                    elif sg.strip() in ("+", "−", "-"):
                        fail(f"delta sign @ {sc.get('id')}: '{dv}' has no sign but claim expects '{sg}'")
            # narration order for the two headline values of the first bar claim
            if len(vals) >= 2:
                nar_all = " ".join(n.get("text", "") for n in narr if sc["start"] <= float(n.get("start", 0)) < sc["end"])
                pos = [(nar_all.find(str(int(v)) if v == int(v) else str(v)), v) for v in vals[:2]]
                pos = [(i, v) for i, v in pos if i >= 0]
                if len(pos) == 2 and pos[1][0] < pos[0][0]:
                    fail(f"narration order @ {sc.get('id')}: narration mentions {pos[1][1]} before {pos[0][1]} (ledger order is {vals[0]} -> {vals[1]})")
                if neg:
                    rise = re.search(r"\b(climbs?|increases?|rises?|grows?|higher|up to|worse)\b", nar_all.lower())
                    fall = re.search(r"\b(drops?|falls?|falls to|reduc\w*|lower\w*|cuts?|fewer|less|improv\w*)\b", nar_all.lower())
                    if rise and not fall:
                        fail(f"narration verb @ {sc.get('id')}: '{rise.group(0)}' contradicts a lower-is-better ledger direction")
            else:
                ok(f"direction/order binding @ {sc.get('id')}: bars, delta signs and narration order agree with ledger ({cv.get('id')})")

        # 5. digest cross-check
        if not digest and not ref:
            fail(f"digest cross-check: {dp.name} missing — numbers are not verified against the paper text")
        elif digest:
            dn = [v for _, v in nums_in(" ".join([digest.get("abstract", "")] + [n["text"] for n in digest.get("numbers", [])] + [c["caption"] for c in digest.get("captions", [])] + [digest.get("full_text_excerpt", "")]))]
            missing = []
            for c in claims:
                if c.get("derived_from"): continue
                vals = [v for _, v in nums_in(c.get("value", ""))]
                for v in vals:
                    if not any(abs(v - dv) < 0.011 for dv in dn): missing.append((c.get("id", "?"), v))
            if missing: fail(f"digest cross-check: claim number(s) not found verbatim in paper-digest — {missing[:6]} (or mark claim derived_from)")
            else: ok(f"digest cross-check: every core value of {sum(1 for c in claims if not c.get('derived_from'))} non-derived claim(s) appears verbatim in the paper digest")
        # 8. art coverage
        art_scenes = [sc.get("id") for sc in sb["scenes"] if isinstance(sc.get("art"), str) and not sc["art"].startswith("builtin:")]
        ev = [sc for sc in sb["scenes"] if sc.get("pages") or any((q.get("img") or "") for q in sc.get("qr") or [])]
        pages_n = sum(len(sc.get("pages") or []) for sc in sb["scenes"])
        if not art_scenes and not pages_n and not ref:
            warn("art coverage: every visual is a builtin motif — add >=1 real paper figure/page/screenshot or a generated hero (P4 + qa_art)")
        else:
            ok(f"art coverage: {len(art_scenes)} image-art scene(s), {pages_n} real paper page(s)/figure slot(s)")
        # 7. cast grounding
        cast = meta.get("cast") or []
        if cast and not ref:
            bad_c = []
            for c in cast:
                src = c.get("source"); g = str(c.get("grounding", ""))
                if src not in ("builtin", "generated", "paper_figure", "paper_page", "site_screenshot"): bad_c.append((c.get("id"), "source")); continue
                if len(g) < 12: bad_c.append((c.get("id"), "grounding short")); continue
                if c.get("asset") and src not in ("builtin",) and not (base / c["asset"]).exists(): bad_c.append((c.get("id"), "asset missing")); continue
                if digest_words:
                    gw = norm_words(g)
                    if src in ("paper_page", "paper_figure", "site_screenshot"):
                        if not re.search(r"(p\.|page|fig|tab|figure|table|§|sec)", g.lower()): bad_c.append((c.get("id"), "grounding needs page/fig/tab citation"))
                    else:
                        gn = norm_text(re.sub(r"^(abstract|introduction|sec\.?\s*\d+)\s*[:：]\s*", "", g, flags=re.I))
                        if len(gn) < 20 or (gn not in digest_text and longest_overlap(gw, digest_words, 12)[0] < 8):
                            bad_c.append((c.get("id"), "grounding quote is not a verbatim substring of the digest (>=8 words)"))
                elif not ref: bad_c.append((c.get("id"), "no digest to verify grounding"))
            if bad_c: fail(f"cast grounding: {bad_c[:5]}")
            else: ok(f"cast grounding: {len(cast)} entities have source + digest-verified quote")
        elif not ref:
            warn("meta.cast missing — document >=1 grounded visual entity in meta.cast[]")
        # pronunciation
        narr_all = " ".join(n.get("text", "") for n in narr)
        tricky = sorted(set(re.findall(r"\b[A-Z]{3,}\b|\d+×|×\d+|[\d.]+%", narr_all)))
        has_say = any(c.get("say") for c in claims)
        if tricky and not has_say: warn(f"pronunciation: tokens {tricky[:5]} in narration but no `say` spell-out in ledger")
        elif tricky: ok(f"pronunciation: tricky tokens {tricky[:5]} covered by ledger `say` entries")

    # 6. spoken vs screen (scene copy + reference narration reuse)
    worst = (0, "")
    for n in narr:
        st = float(n.get("start", 0)); idx = max([k for k, s in enumerate(sb["scenes"]) if st >= s["start"]] or [0]); sc = sb["scenes"][idx]
        strs = []
        def grab(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in ("eyebrow", "chapter", "subColor", "series", "id", "type", "art", "mode", "trans", "grounding", "asset", "topLogos", "footer", "qr", "authors"): continue
                    if k in ("t", "title", "subtitle", "caption", "footnote", "note", "text", "label", "l") and isinstance(v, str): strs.append(v)
                    else: grab(v)
            elif isinstance(node, list):
                for x in node: grab(x)
        grab(sc)
        L, g = longest_overlap(norm_words(n.get("text", "")), norm_words(" ".join(strs)))
        if L > worst[0]: worst = (L, g)
        if L >= 5: fail(f"spoken!=screen: '{g}' ({L}-word verbatim overlap) in narration @ {st:.2f}s")
    if worst[0] <= 4: ok(f"spoken vs screen: longest verbatim overlap = {worst[0]} word(s) ({worst[1] or 'n/a'}) <= 4")
    if not ref and block["reference_narration"]:
        rw = [norm_words(x) for x in block["reference_narration"]]; reused = []
        for n in narr:
            nw = norm_words(n.get("text", ""))
            for r in rw:
                L, g = longest_overlap(nw, r, 12)
                if L >= 5: reused.append(g)
        if reused: fail(f"reference narration reused: {reused[:3]}")
        else: ok("reference narration sentences: 0 reused (>=5-word overlap)")
    elif not ref:
        ok("reference narration reuse: no reference narration list configured")

    print(f"\n==== QA-SEMANTICS: {len(fails)} FAIL · {len(warns)} WARN · {len(oks)} PASS ====")
    for w in warns: print("  WARN:", w)
    for f in fails: print("  FAIL:", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
