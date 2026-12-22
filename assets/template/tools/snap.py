#!/usr/bin/env python3
"""Snapshot arbitrary timestamps of a storyboard into a labelled contact sheet (visual QA).

Uses an isolated per-run workspace (see _workspace.py), so storyboards living in any project directory work
and assets resolve next to the storyboard.

Usage:
  python tools/snap.py --storyboard storyboard.json --times 2.6,8.6,14.0 --cols 3 --width 640 --out qa/snap.jpg
  python tools/snap.py --storyboard storyboard.json --every 0.5 --start 0 --end 16 --cols 4 --out qa/sheet.jpg
  python tools/snap.py --storyboard storyboard.json --every 2.0 --cols 6 --width 480 --out qa/snap_all.jpg   # end defaults to duration
"""
import argparse, functools, http.server, socketserver, sys, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
sys.path.insert(0, str(HERE))
from _workspace import make_run_root, cleanup  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--times", default="")
    ap.add_argument("--every", type=float, default=0.0)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=0.0)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--width", type=int, default=384)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if args.times:
        times = [float(x) for x in args.times.split(",")]
    else:
        if args.every <= 0:
            raise SystemExit("snap.py: give --times a,b,c or --every > 0 (with --start/--end)")
        if args.end <= args.start:   # default: end = storyboard duration − 0.05 s
            try:
                import json
                sbj = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
                d = float(sbj["meta"].get("duration") or max(x["end"] for x in sbj["scenes"]))
                args.end = max(args.start + 1e-3, d - 0.05)
            except Exception:
                raise SystemExit("snap.py: --every requires --end > --start (or a readable storyboard with meta.duration)")
        times = []; t = args.start
        while t <= args.end + 1e-9:
            times.append(round(t, 3)); t += args.every

    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageDraw
    import tempfile

    root = make_run_root(args.storyboard, TPL)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(H, directory=str(root)))
    httpd.daemon_threads = True
    port = httpd.server_address[1]; threading.Thread(target=httpd.serve_forever, daemon=True).start()
    outdir = Path(tempfile.mkdtemp(prefix="rev_snap_"))
    shots = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True,
                args=["--force-device-scale-factor=1", "--hide-scrollbars", "--force-color-profile=srgb", "--disable-lcd-text"])
            page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            page.on("console", lambda m: print("[console]", m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: print("[pageerror]", e))
            page.goto(f"http://127.0.0.1:{port}/index.html?render=1&sb=storyboard.json", wait_until="load")
            page.wait_for_function("window.__ready === true || window.__error", timeout=30000)
            err = page.evaluate("window.__error || null")
            if err:
                print("storyboard error:", err); sys.exit(1)
            for i, t in enumerate(times):
                page.evaluate("(t) => window.__setTime(t)", t)
                page.wait_for_timeout(25)
                fp = outdir / f"s_{i:03d}.png"
                page.screenshot(path=str(fp), type="png")
                shots.append((t, fp))
            browser.close()
    finally:
        httpd.shutdown(); cleanup(root)

    cw = args.width; ch = int(cw * 1080 / 1920)
    rows = (len(shots) + args.cols - 1) // args.cols
    sheet = Image.new("RGB", (cw * args.cols, ch * rows), (8, 8, 8))
    d = ImageDraw.Draw(sheet)
    for i, (t, fp) in enumerate(shots):
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.LANCZOS)
        r, c = divmod(i, args.cols)
        sheet.paste(im, (c * cw, r * ch))
        d.rectangle([c * cw, r * ch, c * cw + 72, r * ch + 20], fill=(0, 0, 0))
        d.text((c * cw + 5, r * ch + 5), f"{t:.2f}s", fill=(255, 255, 255))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out, quality=88)
    import shutil as _sh; _sh.rmtree(outdir, ignore_errors=True)
    print("saved", args.out, sheet.size)


if __name__ == "__main__":
    main()
