#!/usr/bin/env python3
"""QA gate v2 for research explainer videos (storyboard + audio lint + container + loudness + motion + layout + QR).

Checks
  A. storyboard schema (jsonschema), scene continuity, transition grammar
  B. audio lint: narration start offsets, end margin before transition pre-roll, inter-sentence gaps, asset existence
  C. container (ffmpeg -i parse, works with numeric-profile ffprobe builds): h264/profile/resolution/fps/pix_fmt/bt709/audio
  D. loudness via ffmpeg ebur128: integrated LUFS in range, true peak capped, LRA sane
  E. pixel scan (cv2 if installed): black samples, per-scene motion gate (static WARN / frozen FAIL), QR decode
  F. layout gate (Playwright via qa_layout.py): schema, missing assets, broken images, title >3 lines, out-of-frame, overlap

Usage:
  python tools/qa.py --storyboard storyboard.json --video out/final.mp4 [--fps 60] [--allow-baseline]
  python tools/qa.py --storyboard storyboard.json                 # storyboard + audio + layout only (pre-render)
"""
import argparse, json, os, re, shutil, subprocess, sys, wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
sys.path.insert(0, str(HERE))

PRE = {"tunnel": 0.98, "curtain": 0.32, "whip": 0.18, "flash": 0.20, "cut": 0.0}


def ffmpeg_bin():
    cands = [os.environ.get("FFMPEG", "")]
    try:
        import imageio_ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands += [shutil.which("ffmpeg") or "", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg",
              os.path.expanduser("~/Library/Application Support/bilibili/ffmpeg/ffmpeg"),
              "/Applications/Downie 4.app/Contents/Resources/ffmpeg", "/Applications/Trae CN.app/Contents/Resources/app/bin/ffmpeg"]
    for c in cands:
        if c and Path(c).exists():
            return c
    return None


def wav_dur(p):
    w = wave.open(str(p), "rb"); d = w.getnframes() / w.getframerate(); w.close(); return d


def ebur128(ff, path):
    out = subprocess.run([ff, "-hide_banner", "-nostats", "-i", str(path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?[\d.]+)\s+LUFS", out); TP = re.findall(r"Peak:\s+(-?[\d.]+)\s+dBFS", out); LRA = re.findall(r"LRA:\s+(-?[\d.]+)\s+LU", out)
    if not I: return None
    return float(I[-1]), (float(TP[-1]) if TP else None), (float(LRA[-1]) if LRA else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--video", default="")
    ap.add_argument("--fps", type=float, default=60)
    ap.add_argument("--allow-baseline", action="store_true")
    ap.add_argument("--skip-layout", action="store_true")
    ap.add_argument("--skip-semantics", action="store_true")
    ap.add_argument("--allow-reference-demo", action="store_true", help="unlock the optional reference-project guards (seed manifest / identity blocklist / narration reuse); reference project only")
    ap.add_argument("--layout-every", type=float, default=1.0)
    ap.add_argument("--skip-motion", action="store_true")
    args = ap.parse_args()

    fails, warns, oks = [], [], []
    def ok(m): oks.append(m); print("PASS  " + m)
    def warn(m): warns.append(m); print("WARN  " + m)
    def fail(m): fails.append(m); print("FAIL  " + m)

    sbp = Path(args.storyboard).resolve(); base = sbp.parent
    sb = json.loads(sbp.read_text(encoding="utf-8"))
    meta = sb["meta"]; scs = sb["scenes"]
    D = float(meta.get("duration") or max(s["end"] for s in scs))

    # ---------------- A. storyboard ----------------
    schema_p = TPL.parent / "storyboard.schema.json"
    try:
        import jsonschema
        v = jsonschema.Draft202012Validator(json.loads(schema_p.read_text(encoding="utf-8")))
        errs = sorted(v.iter_errors(sb), key=lambda e: list(e.path))
        if errs: fail(f"schema: {len(errs)} error(s) — first: {'/'.join(map(str, errs[0].path))}: {errs[0].message[:120]}")
        else: ok("schema valid (storyboard.schema.json)")
    except ImportError:
        warn("jsonschema not installed — schema validation skipped (pip install jsonschema)")

    if abs(max(s["end"] for s in scs) - D) > 0.02: fail(f"last scene end != meta.duration ({max(s['end'] for s in scs)} vs {D})")
    else: ok(f"storyboard duration consistent: {D:.2f}s, {len(scs)} scenes")
    bad_seq = False
    for i, s in enumerate(scs):
        if s["end"] <= s["start"]: fail(f"scene {i} end<=start"); bad_seq = True
        if abs(s["start"] - (scs[i - 1]["end"] if i else 0.0)) > 1e-6: fail(f"gap/overlap before scene {i} ({s.get('id')})"); bad_seq = True
        if abs(s["start"] - round(s["start"], 1)) > 1e-6 or abs(s["end"] - round(s["end"], 1)) > 1e-6:
            warn(f"scene {i} boundary not on 0.1 s grid ({s['start']}–{s['end']})")
    if not bad_seq: ok("scenes contiguous, no gaps/overlaps")
    modes = [s.get("mode", "dark") for s in scs]
    n_tun = sum(1 for s in scs if s.get("trans") == "tunnel")
    if n_tun > 1: fail(f"{n_tun} tunnel transitions (reference grammar: exactly one)")
    for j, s in enumerate(scs):
        tr = s.get("trans", "cut")
        if tr == "curtain" and j and modes[j] == modes[j - 1]: warn(f"curtain without mode change at {s['start']}s")
        if tr == "flash" and j and modes[j] != modes[j - 1]: warn(f"flash across mode change at {s['start']}s (prefer curtain)")
        if tr == "whip" and j and modes[j] != modes[j - 1]: warn(f"whip across mode change at {s['start']}s (whip is same-mode only)")
    # chapter numbers monotonic (WARN only — remixed cuts may intentionally reorder)
    nums = []
    for s in scs:
        m = re.match(r"\s*(\d+)\s*/", str(s.get("chapter", "")))
        if m: nums.append(int(m.group(1)))
    if any(nums[i] > nums[i + 1] for i in range(len(nums) - 1)):
        warn(f"chapter numbers not monotonic across scenes: {nums}")
    elif nums:
        ok(f"chapter numbers monotonic: {nums}")
    ok(f"modes dark={modes.count('dark')} light={modes.count('light')}; transitions: " + ", ".join(f"{t}x{sum(1 for s in scs if s.get('trans') == t)}" for t in ("cut", "curtain", "flash", "tunnel", "whip") if any(s.get("trans") == t for s in scs)))

    # ---------------- B. audio lint ----------------
    au = sb.get("audio") or {}
    narr = sorted(au.get("narration") or [], key=lambda n: n["start"])
    cuts = [(s["start"], s.get("trans", "cut")) for s in scs[1:]]
    prev_end = None; audio_ok = True
    for i, n in enumerate(narr):
        st = float(n["start"]); fp = Path(n.get("file") or f"audio/narr_{i + 1:02d}.wav")
        if not fp.is_absolute(): fp = base / fp
        if not fp.exists():
            fail(f"narration {i + 1} missing file {fp.name}"); audio_ok = False; continue
        d = wav_dur(fp); en = st + d
        # active scene at start
        sc_i = max([k for k, s in enumerate(scs) if st >= s["start"]] or [0])
        active_sc = scs[sc_i]
        ref_start = active_sc["start"]
        for ph in active_sc.get("phases") or []:          # hero two-phase / chapter phases: narration may follow a phase start
            if st >= active_sc["start"] + float(ph.get("at", 0)) - 0.02:
                ref_start = max(ref_start, active_sc["start"] + float(ph.get("at", 0)))
        off = st - ref_start
        first_in_scene = not any(float(x["start"]) >= scs[sc_i]["start"] and float(x["start"]) < st for x in narr)
        if off < 0.02:
            fail(f"narration {i + 1} starts before its scene ({st:.2f}s, offset {off:+.2f}s)"); audio_ok = False
        elif first_in_scene and (off < 0.10 or off > 0.65):
            warn(f"narration {i + 1} offset {off:+.2f}s from scene start (target 0.15–0.55s)")
        # next transition pre-roll after start
        nxt = min([c for c in cuts if c[0] > st + 0.01] or [(D, "end")], key=lambda c: c[0])
        pre = PRE.get(nxt[1], 0.0) if nxt[1] != "end" else 0.0
        margin = (nxt[0] - pre) - en
        if margin < 0.0:
            fail(f"narration {i + 1} ends {en:.2f}s, after pre-roll of {nxt[1]} at {nxt[0]:.2f}s (margin {margin:+.2f}s)"); audio_ok = False
        elif margin < 0.15:
            warn(f"narration {i + 1} only {margin:.2f}s before {nxt[1]} pre-roll")
        if en > D - 0.15:
            fail(f"narration {i + 1} ends {en:.2f}s too close to film end ({D:.2f}s)"); audio_ok = False
        if prev_end is not None:
            gap = st - prev_end
            prev_sc = max([k for k, sc2 in enumerate(scs) if float(narr[i - 1]["start"]) >= sc2["start"]] or [0]) if i > 0 else sc_i
            cross = prev_sc != sc_i
            if gap < 0.05: fail(f"narration {i}->{i + 1} gap {gap:.2f}s too tight"); audio_ok = False
            elif gap < 0.15: warn(f"narration {i}->{i + 1} gap {gap:.2f}s < 0.15s")
            elif gap > (3.8 if cross else 3.0): warn(f"narration {i}->{i + 1} gap {gap:.2f}s > {'3.8' if cross else '3'}s")
        prev_end = en
    if audio_ok and narr: ok(f"audio lint: {len(narr)} narration cues sit inside their scenes with pre-roll margins")

    # asset existence
    refs = []
    def addref(p):
        if isinstance(p, str) and p and not p.startswith(("http", "data:", "builtin:", "var(")):
            refs.append(p)
    for sc in scs:
        addref(sc.get("art"))
        for p in sc.get("pages") or []: addref(p)
        for q in sc.get("qr") or []: addref(q.get("img"))
        for l in sc.get("topLogos") or []: addref(l.get("img"))
        for l in sc.get("footer") or []: addref(l.get("logo"))
    bed = au.get("bed")
    if bed and bed not in ("synth", "none"): addref(bed)
    for n in narr: addref(n.get("file"))
    missing = sorted({r for r in refs if not (base / r).exists()})
    if missing: fail(f"missing assets: {missing[:5]}{'…' if len(missing) > 5 else ''}")
    else: ok(f"assets on disk: {len(set(refs))} referenced files found")

    ff = ffmpeg_bin()

    # QR decode from asset files
    qrs = [q.get("img") for sc in scs if sc.get("type") == "outro" for q in (sc.get("qr") or [])]
    if qrs:
        try:
            import cv2
            for q in qrs:
                img = cv2.imread(str(base / q))
                val, _, _ = cv2.QRCodeDetector().detectAndDecode(img) if img is not None else ("", None, None)
                if val: ok(f"QR decodes: {q} -> {val[:70]}")
                else: fail(f"QR does not decode: {q}")
        except ImportError:
            warn("cv2 not installed — QR decode skipped")

    # ---------------- C/D. containers + loudness ----------------
    if args.video:
        vp = Path(args.video).resolve()
        if not vp.exists(): fail(f"missing video {vp}")
        elif ff:
            info = subprocess.run([ff, "-hide_banner", "-i", str(vp)], capture_output=True, text=True).stderr
            m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", info)
            if m:
                vd = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                if abs(vd - D) > 0.08: fail(f"video duration {vd:.3f}s != storyboard {D:.2f}s")
                else: ok(f"video duration {vd:.3f}s matches storyboard")
            vline = next((ln for ln in info.splitlines() if "Video:" in ln), "")
            vm = re.search(r"Video:\s*(\w+)(?:\s*\(([^)]+)\))?(?:\s*\([^)]*\))?,\s*(.*?),\s*(\d+)x(\d+)", vline)
            if vm:
                codec, prof, fmt, w, h = vm.group(1), (vm.group(2) or ""), vm.group(3).strip(), int(vm.group(4)), int(vm.group(5))
                fm = re.search(r",\s*([\d.]+)\s*fps", vline)
                fps = float(fm.group(1)) if fm else 0
                if codec != "h264": fail(f"video codec {codec} (expected h264)")
                else: ok(f"video codec h264 ({prof or '?'})")
                if prof == "High": ok("H.264 profile High")
                elif args.allow_baseline: warn(f"H.264 profile {prof} (allowed for draft; use libx264/High for final)")
                else: fail(f"H.264 profile {prof} (expected High; pass --allow-baseline for OpenH264 drafts)")
                if (w, h) == (1920, 1080): ok("resolution 1920x1080")
                else: fail(f"resolution {w}x{h}")
                if abs(fps - args.fps) < 0.01: ok(f"fps {fps:.3f}")
                else: fail(f"fps {fps:.3f} != {args.fps}")
                if fmt.startswith("yuv420p"): ok(f"pixel format {fmt[:40]}")
                else: warn(f"pixel format {fmt[:40]}")
                if "bt709" in fmt and "unknown" not in fmt: ok(f"colour tags bt709 ({fmt})")
                elif "bt709" in fmt: warn("colour tags partially bt709 (some fields unknown — add x264 color params)")
                else: warn(f"colour tags missing bt709 ({fmt})")
            am = re.search(r"Audio:\s*(\w+).*?,\s*(\d+)\s*Hz,\s*(\w+)", info)
            if am: ok(f"audio {am.group(1)} {am.group(2)} Hz {am.group(3)}")
            else: fail("no audio stream")
            lm = ebur128(ff, vp)
            if lm:
                I, TP, LRA = lm
                if -15.5 <= I <= -12.5: ok(f"integrated loudness {I:.1f} LUFS (target −14)")
                else: fail(f"integrated loudness {I:.1f} LUFS outside [−15.5, −12.5]")
                if TP is not None and TP <= -1.0: ok(f"true peak {TP:.1f} dBTP (≤ −1.0)")
                else: fail(f"true peak {TP} dBTP too hot")
                if LRA is not None and LRA <= 8: ok(f"LRA {LRA:.1f} LU")
                elif LRA is not None: warn(f"LRA {LRA:.1f} LU > 8")
        else:
            warn("ffmpeg not found — container/loudness checks skipped")

    # ---------------- E. pixel / motion scan ----------------
    if args.video and not args.skip_motion and Path(args.video).exists():
        try:
            import cv2, numpy as np
            cap = cv2.VideoCapture(str(Path(args.video).resolve()))
            fpsc = cap.get(cv2.CAP_PROP_FPS) or 60
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            step = max(1, int(round(fpsc / 6)))
            prev = None; samples = []   # (t, mean, diff)
            for i in range(0, n, step):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i); okf, fr = cap.read()
                if not okf: break
                g = cv2.cvtColor(cv2.resize(fr, (160, 90)), cv2.COLOR_BGR2GRAY).astype(np.float32)
                m = float(g.mean()); d = float(np.abs(g - prev).mean()) if prev is not None else 0.0
                samples.append((i / fpsc, m, d)); prev = g
            cap.release()
            black = sum(1 for _, m, _ in samples if m < 6)
            if black > len(samples) * 0.03: fail(f"frame scan: {black}/{len(samples)} near-black samples")
            else: ok(f"frame scan: {len(samples)} samples, {black} near-black")
            static_scenes, frozen = [], []
            for si, s in enumerate(scs):
                ds = [d for (t, m, d) in samples if s["start"] + 0.25 <= t <= s["end"] - 0.25]
                if len(ds) < 3: continue
                med = float(np.median(ds)); mx = float(np.max(ds))
                if mx < 0.01: frozen.append(si)
                elif med < 0.015 and mx < 0.08: static_scenes.append((si, med, mx))
            if frozen: fail(f"motion gate: frozen scene(s) {frozen} (max frame diff < 0.01)")
            elif static_scenes: warn("motion gate: near-static scene(s) " + ", ".join(f"#{i} med={m:.3f}" for i, m, x in static_scenes))
            else: ok("motion gate: every scene has visible motion")
        except ImportError:
            warn("cv2 not installed — pixel/motion scan skipped (pip install opencv-python-headless)")

    # ---------------- F. layout gate ----------------
    if not args.skip_layout:
        try:
            from qa_layout import run_layout
            issues, ns = run_layout(sbp, TPL, every=args.layout_every)
            hard = [x for x in issues if x[1] in ("schema", "missing-asset", "broken-img", "out-of-frame", "overlap", "title-lines", "clipped", "no-scene", "load-error", "pageerror", "fonts")]
            soft = [x for x in issues if x not in hard]
            if hard:
                fail(f"layout gate: {len(hard)} issue(s) over {ns} samples — e.g. {hard[0][1]} @ {hard[0][0]}: {hard[0][2][:80]}")
            else:
                ok(f"layout gate: 0 issues over {ns} samples (no overflow/overlap/>3-line titles/broken assets)")
            for x in soft[:3]: warn(f"layout soft: {x[1]} @ {x[0]}: {x[2][:80]}")
        except ImportError as e:
            warn(f"layout gate skipped (missing dependency: {e}); pip install playwright pillow numpy jsonschema")

    # ---------------- G. semantic / correctness gate ----------------
    if not args.skip_semantics:
        sem = HERE / "qa_semantics.py"
        if sem.exists():
            cmd = [sys.executable, str(sem), "--storyboard", str(sbp)]
            if args.allow_reference_demo: cmd.append("--allow-reference-demo")
            r = subprocess.run(cmd, capture_output=True, text=True)
            tail = [ln for ln in r.stdout.splitlines() if ln.strip()]
            summ = next((ln for ln in reversed(tail) if ln.startswith("==== QA-SEMANTICS")), "no summary")
            if r.returncode == 0:
                wl = [ln.strip() for ln in tail if ln.startswith("WARN")]
                ok("semantics gate: " + summ.strip("= "))
                for w in wl: warn("semantics " + w.strip())
            else:
                fl = [ln.strip() for ln in tail if ln.startswith("FAIL")][:3]
                fail("semantics gate: " + summ.strip("= ") + " — " + " | ".join(fl))
        else:
            warn("qa_semantics.py not found — semantics gate skipped")

    print(f"\n==== QA SUMMARY: {len(fails)} FAIL · {len(warns)} WARN · {len(oks)} PASS ====")
    for w in warns: print("  WARN:", w)
    for f in fails: print("  FAIL:", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
