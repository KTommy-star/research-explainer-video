#!/usr/bin/env python3
"""Layout / asset / schema preflight for storyboards (hard gate before rendering).

Checks per sampled time (Playwright + headless Chrome, 1920x1080):
  schema (jsonschema, Draft 2020-12) · asset existence on disk · broken images · failed fonts
  text out of frame (>1920x1080) · clipped content · title blocks with >3 lines · pairwise overlap of visible text blocks
  forbidden leftovers (optional): reference-project brand / copy still present in brand/meta (only when an identity blocklist is configured)

Usage (CLI):
  python tools/qa_layout.py --storyboard storyboard.json [--every 1.0] [--times 2.6,8.6] [--out qa/layout.txt]
Importable: run_layout(storyboard_path, template_dir, every=1.0, times=None) -> list[(time, kind, msg)]
"""
import argparse, functools, http.server, json, socketserver, sys, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
sys.path.insert(0, str(HERE))
from _workspace import make_run_root, cleanup  # noqa: E402

JS = r"""
() => {
  const vw = 1920, vh = 1080, out = [];
  const vis = (el) => {
    let o = 1, n = el;
    while (n && n.nodeType === 1) { const cs = getComputedStyle(n); if (cs.display === "none" || cs.visibility === "hidden") return 0; o *= parseFloat(cs.opacity || "1"); n = n.parentElement; }
    return o;
  };
  const root = [...document.querySelectorAll("#scenes .scene")].find(s => s.style.display !== "none");
  if (!root) { out.push({k:"no-scene", m:"no .scene displayed"}); return out; }
  const thr = 0.12;
  document.querySelectorAll("img").forEach(im => { if (!im.complete || im.naturalWidth === 0) out.push({k:"broken-img", m: im.getAttribute("src")}); });
  root.querySelectorAll(".runs").forEach(tn => {
    const ws = [...tn.querySelectorAll(".w")];
    const tops = new Set(ws.map(w => Math.round(w.getBoundingClientRect().top / 4) * 4));
    const ys = [...tops].sort((a,b)=>a-b); const lines = [];
    ys.forEach(y => { if (!lines.length || y - lines[lines.length-1] > 18) lines.push(y); });
    if (lines.length > 3 && ws.length > 2) out.push({k:"title-lines", m: tn.className + " lines=" + lines.length, n: lines.length});
  });
  const SEL = ".eyebrow,.hero-title,.hero-kw,.hero-foot,.lt-title,.lt-authors,.lt-stats,.lt-stat,.ch-title,.ch-sub,.ch-eyebrow,.ch-items,.ch-item,.ch-caption,.ch-tabs,.mx-wrap,.mx-gridwrap,.mx-focus,.mx-note,.chart,.chart-head,.chart-title,.chart-meta,.chart-th,.crow,.delta,.g-wrap,.g-title,.g-stat,.g-big,.g-ci,.g-caption,.g-foot,.fk-title,.t1,.t2,.fk-label,.fk-eyebrow,.ln-title,.ln-sub,.ln-lbl,.ln-box,.ou-title,.ou-q,.ou-foot,.ou-sub,.ou-authors";
  const nodes = [...root.querySelectorAll(SEL)].concat([...document.querySelectorAll(".hdr .brandbox,.hdr .chapter")]);
  const boxes = [];
  nodes.forEach(el => {
    if (el.closest(".hudwrap")) return;
    const op = vis(el); if (op < thr) return;
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return;
    const cn = (typeof el.className === "string" ? el.className : "");
    if (!el.closest(".paperfan") && !el.closest(".cards3d") && (r.left < -2 || r.top < -2 || r.right > vw + 2 || r.bottom > vh + 2))
      out.push({k:"out-of-frame", m: cn.slice(0,40) + " [" + Math.round(r.left) + "," + Math.round(r.top) + "," + Math.round(r.right) + "," + Math.round(r.bottom) + "]"});
    if (((el.scrollWidth > el.clientWidth + 2) || (el.scrollHeight > el.clientHeight + 2)) && getComputedStyle(el).overflow !== "visible")
      out.push({k:"clipped", m: cn.slice(0,40) + " scroll " + el.scrollWidth + "x" + el.scrollHeight + " > client " + el.clientWidth + "x" + el.clientHeight});
    if (el.children.length === 0 && el.textContent.trim().length > 0 && el.scrollWidth > el.clientWidth + 6 && !el.closest(".runs") && !el.closest(".paperfan") && !el.closest(".cards3d"))
      out.push({k:"text-overflow", m: cn.slice(0,36) + " '" + el.textContent.trim().slice(0,26) + "' scrollW " + el.scrollWidth + " > clientW " + el.clientWidth});
    boxes.push({el, r, cn});
  });
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const A = boxes[i], B = boxes[j];
    if (A.el.contains(B.el) || B.el.contains(A.el)) continue;
    if (A.el.closest(".paperfan") || B.el.closest(".paperfan") || A.el.closest(".cards3d") || B.el.closest(".cards3d")) continue;
    const ix = Math.min(A.r.right, B.r.right) - Math.max(A.r.left, B.r.left);
    const iy = Math.min(A.r.bottom, B.r.bottom) - Math.max(A.r.top, B.r.top);
    if (ix > 6 && iy > 6) {
      const small = Math.min(A.r.width * A.r.height, B.r.width * B.r.height);
      if (ix * iy > 0.18 * small) out.push({k:"overlap", m: A.cn.slice(0,28) + " x " + B.cn.slice(0,28) + " " + Math.round(ix) + "x" + Math.round(iy) + "px"});
    }
  }
  if (document.fonts && document.fonts.status !== "loaded") out.push({k:"fonts", m:"document.fonts.status=" + document.fonts.status});
  return out;
}
"""


def _asset_refs(sb):
    refs = []
    def add(p):
        if isinstance(p, str) and p and not p.startswith(("http", "data:", "builtin:")) and not p.startswith("var("):
            refs.append(p)
    for sc in sb["scenes"]:
        add(sc.get("art"))
        for p in sc.get("pages") or []: add(p)
        for q in sc.get("qr") or []: add(q.get("img"))
        for l in sc.get("topLogos") or []: add(l.get("img"))
        for l in sc.get("footer") or []: add(l.get("logo"))
        for ph in sc.get("phases") or []:
            for it in ph.get("items") or []: add(it.get("icon"))
    au = sb.get("audio") or {}
    bed = au.get("bed")
    if bed and bed not in ("synth", "none"): add(bed)
    for n in au.get("narration") or []: add(n.get("file"))
    return sorted(set(refs))


def run_layout(storyboard_path, template_dir=None, every=1.0, times=None, schema_path=None):
    tpl = Path(template_dir or TPL).resolve()
    sbp = Path(storyboard_path).resolve()
    sb = json.loads(sbp.read_text(encoding="utf-8"))
    problems = []
    # schema
    sp = Path(schema_path) if schema_path else (tpl.parent / "storyboard.schema.json")
    if sp.exists():
        try:
            import jsonschema
            v = jsonschema.Draft202012Validator(json.loads(sp.read_text(encoding="utf-8")))
            for e in sorted(v.iter_errors(sb), key=lambda e: list(e.path)):
                problems.append(("-", "schema", "/".join(map(str, e.path)) + ": " + e.message[:160]))
        except ImportError:
            problems.append(("-", "schema", "jsonschema not installed: pip install jsonschema"))
    # assets
    for r in _asset_refs(sb):
        if not (sbp.parent / r).exists():
            problems.append(("-", "missing-asset", r))
    dur = float(sb["meta"].get("duration") or max(s["end"] for s in sb["scenes"]))
    cuts = sorted({round(s["start"], 3) for s in sb["scenes"]} | {round(s["end"], 3) for s in sb["scenes"]})
    if times:
        ts = [float(x) for x in times]
    else:
        ts = []
        t = 0.0
        while t <= dur + 1e-9:
            ts.append(round(t, 3)); t += max(0.2, every)
        for c in cuts:
            if 0.05 < c < dur: ts.append(round(c - 0.05, 3))
        # every scene's late state (0.82 of its duration) catches reveal-too-late problems
        for s in sb["scenes"]:
            ts.append(round(s["start"] + 0.82 * (s["end"] - s["start"]), 3))
        ts = sorted(set(ts))

    from playwright.sync_api import sync_playwright
    root = make_run_root(sbp, tpl)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(H, directory=str(root)))
    httpd.daemon_threads = True
    port = httpd.server_address[1]; threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True, args=["--force-device-scale-factor=1", "--hide-scrollbars", "--force-color-profile=srgb", "--disable-lcd-text"])
            pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            pg.on("pageerror", lambda e: problems.append(("-", "pageerror", str(e)[:200])))
            pg.goto(f"http://127.0.0.1:{port}/index.html?render=1&sb=storyboard.json", wait_until="load")
            pg.wait_for_function("window.__ready === true || window.__error", timeout=30000)
            err = pg.evaluate("window.__error || null")
            if err:
                problems.append(("-", "load-error", str(err)[:300]))
            else:
                for t in ts:
                    pg.evaluate("(t) => window.__setTime(t)", t)
                    for v in pg.evaluate(JS):
                        problems.append((f"{t:6.2f}s", v["k"], v.get("m", "")))
            b.close()
    finally:
        httpd.shutdown(); cleanup(root)
    # dedupe (kind,msg) keep first time
    seen = set(); uniq = []
    for t, k, m in problems:
        if (k, m) in seen: continue
        seen.add((k, m)); uniq.append((t, k, m))
    return uniq, len(ts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--every", type=float, default=1.0)
    ap.add_argument("--times", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--schema", default="")
    args = ap.parse_args()
    times = [float(x) for x in args.times.split(",")] if args.times else None
    issues, n = run_layout(args.storyboard, every=args.every, times=times, schema_path=args.schema or None)
    lines = [f"{t:>7}  {k:<14} {m}" for t, k, m in issues]
    lines.append(f"\n==== QA-LAYOUT: {len(issues)} issue(s) over {n} samples ====")
    text = "\n".join(lines); print(text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True); Path(args.out).write_text(text + "\n", encoding="utf-8")
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
