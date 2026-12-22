#!/usr/bin/env python3
"""Production-voice adapter: synthesize storyboard narration with Microsoft Edge neural voices (edge-tts).

Free, no API key, 48 kHz ready after conversion. Output: one wav per narration cue at the path in
storyboard.audio.narration[i].file (default audio/narr_XX.wav), 48 kHz mono PCM — make_audio.py accepts it.

Staleness: next to every wav a sidecar `<wav>.json` stores {text, voice, rate, pitch, sha1}. A later run without --force
re-synthesizes a cue automatically when its text/voice/rate/pitch changed since the wav was made (legacy wavs without a
sidecar are adopted as-is and get a sidecar). `fit_narration.py` relies on --only/--force to re-voice single cues.

Usage:
  python tools/tts_edge.py --storyboard storyboard.json --voice en-US-AvaNeural --rate=+6% --force
  python tools/tts_edge.py --storyboard storyboard.json --list
  python tools/tts_edge.py --storyboard storyboard.json --only 3,7 --force     # re-synthesize only cues 3 and 7 (1-based)
Per-cue overrides inside storyboard.audio.narration[i]: {"voice": "...", "rate": "+0%", "pitch": "+0Hz"}.
Needs: pip install edge-tts imageio-ffmpeg (or any ffmpeg on PATH / app bundles); internet access to the Edge TTS endpoint.
Voice guide (calm research promo): en-US-AvaNeural (warm, expressive female — default), en-US-EmmaNeural (clear, bright),
en-US-AndrewNeural (warm male), en-US-BrianNeural (casual male); en-GB-SoniaNeural (British female).
Suggested rates: +0%…+8% for 135–150 wpm scripts; check the printed durations against your scene windows.
"""
import argparse, asyncio, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent


def pick_ffmpeg():
    cands = [os.environ.get("FFMPEG", "")]
    try:
        import imageio_ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands += [shutil.which("ffmpeg") or "", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg",
              "/Applications/Downie 4.app/Contents/Resources/ffmpeg", "/Applications/Trae CN.app/Contents/Resources/app/bin/ffmpeg"]
    for c in cands:
        if c and Path(c).exists():
            return c
    raise SystemExit("ffmpeg not found (pip install imageio-ffmpeg or brew install ffmpeg)")


async def synth_one(text, out_wav, voice, rate, pitch, ffmpeg):
    import edge_tts
    out_wav = Path(out_wav); out_wav.parent.mkdir(parents=True, exist_ok=True)
    mp3 = out_wav.with_suffix(".mp3.tmp")
    kw = {"rate": rate}
    if pitch: kw["pitch"] = pitch
    await edge_tts.Communicate(text, voice, **kw).save(str(mp3))
    # decode to 48 kHz mono wav; trim leading/trailing digital silence for tight cue timing
    cmd = [ffmpeg, "-y", "-v", "error", "-i", str(mp3), "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse",
           "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)]
    subprocess.run(cmd, check=True)
    try: mp3.unlink()
    except OSError: pass


def wav_dur(p):
    import wave
    w = wave.open(str(p), "rb"); d = w.getnframes() / w.getframerate(); w.close(); return d


def cue_key(text, voice, rate, pitch):
    return hashlib.sha1(json.dumps([text, voice, rate, pitch], ensure_ascii=False).encode("utf-8")).hexdigest()


def read_sidecar(wav_path):
    try:
        return json.loads(Path(str(wav_path) + ".json").read_text(encoding="utf-8"))
    except Exception:
        return None


async def main_async(args):
    sb_path = Path(args.storyboard).resolve(); base = sb_path.parent
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    au = sb.get("audio") or {}
    narr = au.get("narration") or []
    if args.list:
        for i, n in enumerate(narr, 1): print(f"{i:02d} start={n.get('start')} file={n.get('file')} :: {n.get('text')}")
        return
    if not narr: raise SystemExit("storyboard has no audio.narration[]")
    ffmpeg = pick_ffmpeg()
    voice0 = args.voice or au.get("edgeVoice") or "en-US-AvaNeural"
    rate0 = args.rate if args.rate is not None else (au.get("edgeRate") or "+0%")
    D = float(sb["meta"].get("duration") or 0)
    only = set()
    if args.only:
        try: only = {int(x) for x in args.only.replace(" ", ",").split(",") if x}
        except ValueError: raise SystemExit("--only expects 1-based cue indices, e.g. --only 3,7")
        bad = [x for x in only if x < 1 or x > len(narr)]
        if bad: raise SystemExit(f"--only indices out of range 1..{len(narr)}: {bad}")
    print(f"[tts] voice={voice0} rate={rate0} cues={len(narr)}" + (f" (only {sorted(only)})" if only else ""))
    for i, item in enumerate(narr, 1):
        if only and i not in only: continue
        fpath = Path(item.get("file") or f"audio/narr_{i:02d}.wav")
        if not fpath.is_absolute(): fpath = base / fpath
        text = item.get("text") or ""
        v = item.get("voice", voice0); r = item.get("rate", rate0); pch = item.get("pitch", "+0Hz")
        key = cue_key(text, v, r, pch); sc = read_sidecar(fpath)
        if fpath.exists() and not args.force:
            if sc is None:                                   # legacy wav: adopt as-is, record its parameters
                Path(str(fpath) + ".json").write_text(json.dumps({"text": text, "voice": v, "rate": r, "pitch": pch, "sha1": key}, ensure_ascii=False), encoding="utf-8")
                print(f"[tts {i:02d}] keep existing {fpath.name} ({wav_dur(fpath):.2f}s, adopted)")
                continue
            if sc.get("sha1") == key:
                print(f"[tts {i:02d}] keep existing {fpath.name} ({wav_dur(fpath):.2f}s)")
                continue
            print(f"[tts {i:02d}] stale {fpath.name}: text/voice/rate changed → re-synthesizing", flush=True)
        if not text: print(f"[tts {i:02d}] skip (no text)"); continue
        await synth_one(text, fpath, v, r, pch, ffmpeg)
        Path(str(fpath) + ".json").write_text(json.dumps({"text": text, "voice": v, "rate": r, "pitch": pch, "sha1": key}, ensure_ascii=False), encoding="utf-8")
        d = wav_dur(fpath); s = float(item.get("start", 0))
        flag = "  ! ends after film" if (D and s + d > D - 0.2) else ""
        print(f"[tts {i:02d}] {s:6.2f}s -> {s + d:6.2f}s  ({d:.2f}s)  {fpath.name}{flag}")
    print("[tts] done. Next: python tools/make_audio.py --storyboard " + str(sb_path) + " --out audio/final_mix.wav")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--voice", default="")
    ap.add_argument("--rate", default=None, help="e.g. +6%% or -4%%")
    ap.add_argument("--force", action="store_true", help="re-synthesize existing wavs")
    ap.add_argument("--only", default="", help="comma-separated 1-based cue indices to synthesize (others untouched)")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
