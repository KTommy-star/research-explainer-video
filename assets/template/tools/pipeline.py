#!/usr/bin/env python3
"""One-command pipeline runner: chains the existing tools with clear stage banners and stops on first failure.

Stages
  audio      tts_edge (fills missing/stale narration wavs) → fit_narration (auto-schedules cue starts, auto-rate + re-voice
             only the cues that do not fit) → make_audio --stems (mix + ebur128)
  preflight  qa_script (mechanical rule-7 gate) · qa_layout · qa_semantics · qa_art (if image art)
  render     render.py → out/<name>.mp4 (default out/final.mp4; audio auto-muxed if audio/final_mix.wav exists).
             Long films (default --chunks 0 = auto: >45 s → ceil(duration/35) balanced, scene-aligned chunks, max 6)
             are rendered as parallel chunks and concatenated losslessly + audio muxed once (--jobs parallel jobs).
  qa         qa.py on the rendered video (container/loudness/motion/layout/semantics)
  deliver    qa/snap_all.jpg contact sheet · qa/review_packet.md · out/poster.jpg
  full       audio → preflight → render → qa → deliver

Usage:
  python tools/pipeline.py preflight --storyboard ../paperx/storyboard.json
  python tools/pipeline.py audio     --storyboard ../paperx/storyboard.json [--force-tts]
  python tools/pipeline.py render    --storyboard ../paperx/storyboard.json [--out out/final.mp4] [--fps 60] [--crf 14]
  python tools/pipeline.py qa        --storyboard ../paperx/storyboard.json --video out/final.mp4
  python tools/pipeline.py deliver   --storyboard ../paperx/storyboard.json --video out/final.mp4 [--poster-at 2.6]
  python tools/pipeline.py full      --storyboard ../paperx/storyboard.json [--out out/final.mp4] [--chunks 4 --jobs 3]
Notes: `--allow-reference-demo` only for the reference project the optional identity guards belong to. `--skip-audio` in full keeps an existing final_mix.wav.
`--chunks 1` forces a single-pass render; `--chunks N` splits into N chunks (auto by default).
`--merge-acts` first runs `acts.py merge` on <project>/acts/{meta.json,act*.json} → storyboard.json (segmented authoring, ref. 10).
"""
import argparse, json, math, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
PY = sys.executable


def run(stage, cmd, allow_fail=False):
    print(f"\n===== [{stage}] " + " ".join(str(c) for c in cmd[1:]) + " =====", flush=True)
    t0 = time.time()
    r = subprocess.run(cmd)
    print(f"----- [{stage}] exit={r.returncode} ({time.time() - t0:.1f}s)", flush=True)
    if r.returncode != 0 and not allow_fail:
        raise SystemExit(f"pipeline stopped at stage: {stage}")
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["audio", "preflight", "render", "qa", "deliver", "full", "doctor"])
    ap.add_argument("--storyboard", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--video", default="")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=float, default=14)
    ap.add_argument("--chunks", type=int, default=0, help="render chunks (0 = auto: 1 up to 45 s, else ceil(dur/35) capped at 6; 1 = single pass)")
    ap.add_argument("--jobs", type=int, default=0, help="parallel chunk renders (default: min(chunks, 3))")
    ap.add_argument("--voice", default="")
    ap.add_argument("--force-tts", action="store_true")
    ap.add_argument("--skip-audio", action="store_true")
    ap.add_argument("--skip-art", action="store_true")
    ap.add_argument("--allow-reference-demo", action="store_true")
    ap.add_argument("--skip-deliver", action="store_true")
    ap.add_argument("--merge-acts", action="store_true", help="merge acts/meta.json + acts/act*.json into the storyboard before running stages")
    ap.add_argument("--poster-at", type=float, default=-1.0, help="poster timestamp seconds (default min(2.6, 0.3·duration))")
    args = ap.parse_args()

    def tool(name): return PY, str(HERE / name)

    if args.stage == "doctor":
        raise SystemExit(subprocess.run([PY, str(HERE / "doctor.py")]).returncode)
    if not args.storyboard:
        raise SystemExit("--storyboard is required")
    sb = Path(args.storyboard).resolve(); base = sb.parent
    out = Path(args.out).resolve() if args.out else base / "out" / "final.mp4"
    mix = base / "audio" / "final_mix.wav"
    if args.merge_acts:
        acts_dir = base / "acts"; meta = acts_dir / "meta.json"; act_files = sorted(acts_dir.glob("act*.json"))
        if not meta.exists() or not act_files:
            raise SystemExit(f"--merge-acts: expected {acts_dir}/meta.json and act*.json next to the storyboard")
        run("merge-acts", [PY, str(HERE / "acts.py"), "merge", "--meta", str(meta), "--acts", *[str(a) for a in act_files], "--out", str(sb)])

    def do_audio():
        if args.skip_audio and mix.exists():
            print(f"[audio] keep existing {mix}")
        else:
            cmd = [PY, str(HERE / "tts_edge.py"), "--storyboard", str(sb)]
            if args.voice: cmd += ["--voice", args.voice]
            if args.force_tts: cmd += ["--force"]
            run("tts", cmd)
            run("fit", [PY, str(HERE / "fit_narration.py"), "--storyboard", str(sb)])
            run("mix", [PY, str(HERE / "make_audio.py"), "--storyboard", str(sb), "--out", str(mix), "--stems"])

    def do_preflight():
        run("script", [PY, str(HERE / "qa_script.py"), "--storyboard", str(sb)], allow_fail=False)
        run("layout", [PY, str(HERE / "qa_layout.py"), "--storyboard", str(sb), "--every", "1.5"])
        cmd = [PY, str(HERE / "qa_semantics.py"), "--storyboard", str(sb)]
        if args.allow_reference_demo: cmd.append("--allow-reference-demo")
        run("semantics", cmd)
        if not args.skip_art:
            run("art", [PY, str(HERE / "qa_art.py"), "--storyboard", str(sb)], allow_fail=False)

    def do_render():
        out.parent.mkdir(parents=True, exist_ok=True)
        chunks = args.chunks
        if chunks <= 0:
            dur = float(json.loads(sb.read_text(encoding="utf-8"))["meta"].get("duration") or 0)
            chunks = 1 if dur <= 45 else min(6, max(2, math.ceil(dur / 35.0)))
        cmd = [PY, str(HERE / "render.py"), "--storyboard", str(sb), "--out", str(out), "--fps", str(args.fps), "--crf", str(args.crf), "--chunks", str(chunks)]
        if args.jobs: cmd += ["--jobs", str(args.jobs)]
        if mix.exists(): cmd += ["--audio", str(mix)]
        run("render", cmd)

    def do_qa():
        cmd = [PY, str(HERE / "qa.py"), "--storyboard", str(sb), "--video", str(out), "--fps", str(args.fps), "--layout-every", "2.0"]
        if args.allow_reference_demo: cmd.append("--allow-reference-demo")
        run("qa", cmd)

    def do_deliver():
        if args.skip_deliver: return
        qa_dir = base / "qa"; qa_dir.mkdir(parents=True, exist_ok=True)
        dur = float(json.loads(sb.read_text(encoding="utf-8"))["meta"].get("duration") or 0)
        every = max(1.0, round(dur / 60.0, 1))
        run("sheet", [PY, str(HERE / "snap.py"), "--storyboard", str(sb), "--every", str(every), "--cols", "6", "--width", "480", "--out", str(qa_dir / "snap_all.jpg")])
        try: vrel = str(out.relative_to(base))
        except ValueError: vrel = str(out)
        run("review", [PY, str(HERE / "review_packet.py"), "--storyboard", str(sb), "--sheet", "qa/snap_all.jpg", "--video", vrel, "--out", "qa/review_packet.md"])
        import importlib.util
        spec = importlib.util.spec_from_file_location("render_tool", HERE / "render.py"); rm = importlib.util.module_from_spec(spec); spec.loader.exec_module(rm)
        ff, _ = rm.pick_ffmpeg()
        poster = base / "out" / "poster.jpg"; poster.parent.mkdir(parents=True, exist_ok=True)
        pt = args.poster_at if args.poster_at >= 0 else min(2.6, max(0.0, dur * 0.3))
        run("poster", [ff, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{pt:.2f}", "-i", str(out), "-frames:v", "1", "-q:v", "2", str(poster)])

    if args.stage == "audio": do_audio()
    elif args.stage == "preflight": do_preflight()
    elif args.stage == "render": do_render()
    elif args.stage == "qa":
        if args.video: out = Path(args.video).resolve()
        do_qa()
    elif args.stage == "deliver":
        if args.video: out = Path(args.video).resolve()
        do_deliver()
    elif args.stage == "full":
        do_audio(); do_preflight(); do_render(); do_qa(); do_deliver()
        print(f"\nPIPELINE OK → {out}")


if __name__ == "__main__":
    main()
