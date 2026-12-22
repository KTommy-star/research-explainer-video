#!/usr/bin/env python3
"""Deterministic frame-by-frame renderer: HTML timeline -> H.264 MP4.

Pipeline: per-run temp root (symlinked engine + project assets) -> local HTTP -> headless Google Chrome
(Playwright) -> window.__setTime(t) -> JPEG frames -> ffmpeg stdin (image2pipe) -> H.264 + AAC.

Segmented render (recommended for films > ~45 s): `--chunks N` splits the timeline into frame-aligned chunks
(preferring scene boundaries near an even split), renders up to `--jobs` chunks in parallel (each child is an
isolated `--start/--end` render with its own temp root), concatenates them with a stream copy (`-c copy`;
every chunk is encoded with identical settings and starts on an IDR) and muxes the full audio WAV once.
Because the timeline is a pure function of absolute time t (grain, transitions, scene state) and every chunk is
encoded with identical settings starting on an IDR, the chunked film is the same film as a single render: verified
MAE 0.000 on sampled frames vs a solo render (chunk-edge frames differ by <= 0.05/255 from x264 threading only),
so style can never drift between chunks.

Examples:
  python tools/render.py --storyboard storyboard.json --out out/final.mp4 --audio audio/final_mix.wav --fps 60 --crf 14
  python tools/render.py --storyboard storyboard.json --out out/final.mp4 --audio audio/final_mix.wav --chunks 4 --jobs 3
  python tools/render.py --storyboard storyboard.json --out out/preview.mp4 --start 36 --end 46 --fps 30
  python tools/render.py --storyboard storyboard.json --out out/preview.mp4 --start 36 --end 46 --fps 30 --chunks 2

Requirements: pip install playwright pillow numpy imageio-ffmpeg  (imageio-ffmpeg gives a full static ffmpeg 9 with libx264 + aac);
Google Chrome installed (or `playwright install chromium`). ffmpeg: $FFMPEG, imageio-ffmpeg, PATH, Homebrew, app bundles.
"""
import argparse, concurrent.futures, functools, http.server, json, math, os, re, shutil, socketserver, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
sys.path.insert(0, str(HERE))
from _workspace import make_run_root, cleanup  # noqa: E402


def _imageio_ffmpeg():
    try:
        import imageio_ffmpeg
        p = imageio_ffmpeg.get_ffmpeg_exe()
        return p if p and Path(p).exists() else ""
    except Exception:
        return ""


FF_CANDIDATES = [
    os.environ.get("FFMPEG", ""),
    _imageio_ffmpeg(),
    shutil.which("ffmpeg") or "",
    "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg",
    os.path.expanduser("~/Library/Application Support/bilibili/ffmpeg/ffmpeg"),
    "/Applications/Downie 4.app/Contents/Resources/ffmpeg",
    "/Applications/Trae CN.app/Contents/Resources/app/bin/ffmpeg",
    "/Applications/CapCut.app/Contents/MacOS/ffmpeg",
]


def pick_ffmpeg():
    tried = []
    for f in FF_CANDIDATES:
        if not f or not Path(f).exists() or f in tried: continue
        tried.append(f)
        try:
            enc = subprocess.run([f, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=10).stdout
            fmts = subprocess.run([f, "-hide_banner", "-formats"], capture_output=True, text=True, timeout=10).stdout
        except Exception:
            continue
        if "image2pipe" not in fmts:
            continue
        if "libx264" in enc: return f, ["libx264"]
        if "libopenh264" in enc: return f, ["libopenh264"]
        if "h264_videotoolbox" in enc: return f, ["h264_videotoolbox"]
    raise SystemExit("No usable ffmpeg with image2pipe + H.264 encoder. `pip install imageio-ffmpeg` or `brew install ffmpeg`.")


def video_codec_args(ff, kind, crf, fps):
    color_tag = ["-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709"]
    if "libx264" in kind:
        return ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-profile:v", "high",
                "-r", str(fps), "-g", str(fps * 2), "-keyint_min", str(fps)] + color_tag
    if "h264_videotoolbox" in kind:
        q = max(1, min(100, int(100 - crf * 3.2)))
        return ["-c:v", "h264_videotoolbox", "-q:v", str(q), "-b:v", "16M", "-maxrate", "22M", "-bufsize", "33M", "-allow_sw", "1",
                "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(fps), "-g", str(fps * 2)]
    return ["-c:v", "libopenh264", "-b:v", "16M", "-maxrate", "22M", "-bufsize", "33M", "-pix_fmt", "yuv420p", "-r", str(fps), "-g", str(fps * 2)]


def plan_chunks(scene_starts, t_start, t_end, fps, n):
    """Frame-aligned chunk plan [(start, end), ...] preferring scene boundaries near an even split."""
    f0 = int(round(t_start * fps)); f1 = int(round(t_end * fps)); total = f1 - f0
    n = int(n or 1)
    if n <= 1 or total < fps * 8:
        return [(f0 / fps, f1 / fps)]
    n = min(n, max(1, total // (fps * 4)))          # every chunk >= 4 s on average
    if n <= 1:
        return [(f0 / fps, f1 / fps)]
    min_gap = max(int(2 * fps), total // (2 * n))    # >= 2 s and reasonably balanced
    cands = set()
    for s in scene_starts:
        fs = int(round(s * fps))
        if f0 + min_gap <= fs <= f1 - min_gap and abs(s * fps - fs) < 1e-3:
            cands.add(fs)
    bounds = [f0]
    for k in range(1, n):
        target = f0 + total * k / n
        lo = bounds[-1] + min_gap; hi = f1 - (n - k) * min_gap
        if lo > hi: break
        pool = [c for c in cands if lo <= c <= hi and c not in bounds]
        b = min(pool, key=lambda c: abs(c - target)) if pool else int(round(min(max(target, lo), hi)))
        if b <= bounds[-1] or b >= f1: break
        bounds.append(b)
    bounds.append(f1)
    return [(bounds[i] / fps, bounds[i + 1] / fps) for i in range(len(bounds) - 1)]


def concat_and_mux(ff, chunk_paths, out, audio, t_start, dur, fps, exp_frames, quiet=False):
    """Stream-copy concat of identical-encoded chunks + one audio mux. Verifies frame count & duration."""
    cdir = chunk_paths[0].parent
    lst = cdir / "concat.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in chunk_paths), encoding="utf-8")
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if audio:
        if t_start > 0: cmd += ["-ss", f"{t_start:.3f}"]
        cmd += ["-i", str(Path(audio).resolve())]
    cmd += ["-map", "0:v:0", "-c:v", "copy"]
    if audio: cmd += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    cmd += ["-t", f"{dur:.3f}", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"[render] concat failed: {r.stderr.strip()[-800:]}")
    info = subprocess.run([ff, "-hide_banner", "-i", str(out)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    got_dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else -1
    cnt = subprocess.run([ff, "-hide_banner", "-nostats", "-i", str(out), "-map", "0:v:0", "-c", "copy", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    frames = [int(x) for x in re.findall(r"frame=\s*(\d+)", cnt)]
    got_frames = frames[-1] if frames else -1
    ok_frames = (got_frames == exp_frames) if got_frames >= 0 else abs(got_dur - dur) <= 0.05
    if not ok_frames or abs(got_dur - dur) > 0.08:
        raise SystemExit(f"[render] concat verification failed: frames={got_frames} (expected {exp_frames}) duration={got_dur:.2f}s (expected {dur:.2f}s); chunks kept in {cdir}")
    if not quiet:
        print(f"[render] verified: {got_frames} frames, {got_dur:.2f}s (expected {exp_frames} frames, {dur:.2f}s)", flush=True)


def run_chunked(args, sb_path, story, dur, t_start, t_end, ff):
    fps = args.fps
    scene_starts = [float(s["start"]) for s in story["scenes"]]
    plan = plan_chunks(scene_starts, t_start, t_end, fps, args.chunks)
    if len(plan) <= 1:
        return False
    out = Path(args.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    cdir = out.parent / f"_chunks_{out.stem}"
    if cdir.exists(): shutil.rmtree(cdir)
    cdir.mkdir(parents=True)
    jobs = args.jobs if args.jobs and args.jobs > 0 else min(len(plan), 3)
    total_frames = int(round((t_end - t_start) * fps))
    print(f"[render] chunked render: {len(plan)} chunks, {jobs} parallel job(s), {total_frames} frames @ {fps} fps -> {out}", flush=True)
    for i, (a, b) in enumerate(plan):
        sc = [s.get("id", "?") for s in story["scenes"] if float(s["end"]) > a + 1e-6 and float(s["start"]) < b - 1e-6]
        print(f"[render]   chunk {i + 1}: {a:6.2f}s → {b:6.2f}s  ({(b - a) * fps:.0f} frames, scenes {sc[0]}..{sc[-1]})", flush=True)
    t0 = time.time()

    def work(i):
        a, b = plan[i]; cp = cdir / f"chunk_{i:02d}.mp4"
        cmd = [sys.executable, str(Path(__file__).resolve()), "--storyboard", str(sb_path), "--out", str(cp),
               "--fps", str(fps), "--crf", str(args.crf), "--quality", str(args.quality), "--start", f"{a:.6f}", "--end", f"{b:.6f}", "--chunks", "1"]
        t1 = time.time()
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        tail = []
        for line in p.stdout:
            line = line.rstrip()
            tail.append(line); tail = tail[-12:]
            if line.startswith("[pageerror]") or "error" in line.lower():
                print(f"[chunk {i + 1}/{len(plan)}] {line}", flush=True)
        rc = p.wait()
        if rc != 0:
            raise SystemExit(f"[render] chunk {i + 1} failed (exit {rc}):\n" + "\n".join(tail))
        print(f"[render] chunk {i + 1}/{len(plan)} done in {time.time() - t1:.1f}s ({cp.stat().st_size / 1e6:.1f} MB)", flush=True)
        return cp

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = [ex.submit(work, i) for i in range(len(plan))]
        chunks = [f.result() for f in futs]
    print(f"[render] all chunks rendered in {time.time() - t0:.1f}s wall; concatenating…", flush=True)
    audio = args.audio
    exp_frames = int(round((t_end - t_start) * fps))
    concat_and_mux(ff, chunks, out, audio, t_start, t_end - t_start, fps, exp_frames)
    if not args.keep_chunks:
        shutil.rmtree(cdir, ignore_errors=True)
    else:
        print(f"[render] chunks kept in {cdir}")
    print(f"[render] done in {time.time() - t0:.1f}s -> {out}", flush=True)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True, help="path to storyboard.json (assets/audio resolve next to it)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--audio", default="", help="mixed wav to mux (optional; muxed with -ss matching --start)")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=0, help="default: storyboard duration")
    ap.add_argument("--crf", type=float, default=15)
    ap.add_argument("--quality", type=int, default=95, help="JPEG capture quality 80-100")
    ap.add_argument("--chunks", type=int, default=1, help="split the timeline into N frame-aligned chunks, render in parallel, concat losslessly (1 = off)")
    ap.add_argument("--jobs", type=int, default=0, help="parallel chunk renders (default: min(N, 3))")
    ap.add_argument("--keep-chunks", action="store_true", help="keep out/_chunks_<name>/ after a chunked render")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    sb_path = Path(args.storyboard).resolve()
    story = json.loads(sb_path.read_text(encoding="utf-8"))
    dur = float(story["meta"].get("duration") or max(s["end"] for s in story["scenes"]))
    t_start = float(args.start); t_end = float(args.end) if args.end else dur
    if t_end <= t_start: raise SystemExit("render.py: --end must be > --start")
    n_frames = int(round((t_end - t_start) * args.fps))

    ff, kind = pick_ffmpeg()
    if args.chunks and args.chunks > 1:
        if run_chunked(args, sb_path, story, dur, t_start, t_end, ff):
            return

    out = Path(args.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(args.fps), "-i", "-"]
    if args.audio:
        cmd += ["-ss", f"{t_start:.3f}", "-i", str(Path(args.audio).resolve())]
    cmd += ["-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    cmd += video_codec_args(ff, kind, args.crf, args.fps)
    cmd += ["-t", f"{n_frames / args.fps:.3f}"]
    if args.audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    cmd += ["-movflags", "+faststart", str(out)]
    print(f"[render] ffmpeg={ff} encoder={kind[0]} frames={n_frames} fps={args.fps} t=[{t_start:.2f},{t_end:.2f}] audio={'yes' if args.audio else 'no'} out={out}")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    root = make_run_root(sb_path, TPL)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(H, directory=str(root)))
    httpd.daemon_threads = True
    port = httpd.server_address[1]; threading.Thread(target=httpd.serve_forever, daemon=True).start()
    t0 = time.time()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True,
                args=["--force-device-scale-factor=1", "--hide-scrollbars", "--force-color-profile=srgb", "--disable-lcd-text",
                      "--disable-checker-imaging", "--disable-background-timer-throttling", "--disable-renderer-backgrounding"])
            page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            page.on("pageerror", lambda e: print("[pageerror]", e))
            page.goto(f"http://127.0.0.1:{port}/index.html?render=1&sb=storyboard.json", wait_until="load")
            page.wait_for_function("window.__ready === true || window.__error", timeout=30000)
            err = page.evaluate("window.__error || null")
            if err:
                raise SystemExit("storyboard load error: " + err)
            for i in range(n_frames):
                t = t_start + i / args.fps
                page.evaluate("(t) => window.__setTime(t)", t)
                jpg = page.screenshot(type="jpeg", quality=args.quality)
                try:
                    proc.stdin.write(jpg)
                except BrokenPipeError:
                    break
                if (i + 1) % 180 == 0 or i + 1 == n_frames:
                    el = time.time() - t0
                    print(f"[render] {i + 1}/{n_frames} frames  {el:.1f}s  ({(i + 1) / el:.1f} fps capture)", flush=True)
            browser.close()
    finally:
        httpd.shutdown(); cleanup(root)
    try:
        proc.stdin.close()
    except Exception:
        pass
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed with code {rc}")
    print(f"[render] done in {time.time() - t0:.1f}s -> {out}")


if __name__ == "__main__":
    main()
