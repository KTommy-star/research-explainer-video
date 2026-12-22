#!/usr/bin/env python3
"""Audio builder for research explainer videos (v2).

Layers
  1. Narration: one 48 kHz wav per sentence (draft via macOS `say`, production via tools/tts_edge.py or any TTS).
     Each cue is trimmed (head 20 ms / tail 40 ms), 80 Hz high-passed, 8 ms faded and RMS-matched.
  2. Ambient bed: evolving 4-chord pad (Dm9 -> Bbmaj9 -> Fmaj9 -> C6/9), equal-power crossfades (no dips),
     rich partials + airy noise (energy above 2 kHz), macro ride (intro dip, pre-cut breath, closing lift),
     sidechain-ducked under the voice, blackout under each SFX.
  3. SFX: tunnel (riser + impact + sub drop), curtain, flash, whoosh, riser, impact, pop, tick, subdrop.
  4. Master: 28 Hz HP -> soft limit -> ffmpeg ebur128 measured loudness normalised to targetLufs (-14.0),
     true peak capped at -1.5 dBTP; falls back to RMS/peak normalisation when ffmpeg is unavailable.

Usage:
  python tools/make_audio.py --storyboard storyboard.json --out audio/final_mix.wav [--resay] [--stems]
"""
import argparse, json, os, re, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np

SR = 48000
HERE = Path(__file__).resolve().parent
TPL = HERE.parent


def _ffmpeg():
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
    return None


def read_wav(path, keep_stereo=False):
    w = wave.open(str(path), "rb")
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n); w.close()
    if sw == 1:
        x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sw == 2:
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        x = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError("unsupported sample width")
    x = x.reshape(-1, ch)
    if sr != SR:
        n2 = int(round(len(x) * SR / sr))
        idx = np.linspace(0, len(x) - 1, n2)
        x = np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(ch)], axis=1).astype(np.float32)
    if keep_stereo and ch >= 2:
        return x[:, :2].astype(np.float32)
    return x.mean(axis=1).astype(np.float32)


def write_wav(path, stereo):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    data = np.clip(stereo, -1.0, 1.0)
    pcm = (data * 32767.0).astype(np.int16)
    w = wave.open(str(path), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes()); w.close()


def db(x):
    return 10 ** (x / 20.0)


def fft_filter(x, gain_fn):
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = gain_fn(f)
    if x.ndim == 1:
        return np.fft.irfft(np.fft.rfft(x) * g, n=n).astype(np.float32)
    return np.stack([np.fft.irfft(np.fft.rfft(x[:, c]) * g, n=n) for c in range(x.shape[1])], axis=1).astype(np.float32)


def moving_avg(x, win):
    win = max(1, int(win))
    k = np.ones(win, dtype=np.float32) / win
    return np.convolve(x, k, mode="same").astype(np.float32)


# ------------------------------------------------------------------ narration
def say_wav(text, out_path, voice="Samantha", rate=165):
    subprocess.run(["say", "-v", voice, "-r", str(rate), "--data-format=LEI16@48000", "-o", str(out_path), text], check=True, capture_output=True)


def prep_narration(x, target_rms_db=-18.0):
    thr = db(-45.0)
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx):
        a = max(0, idx[0] - int(0.020 * SR)); b = min(len(x), idx[-1] + int(0.040 * SR)); x = x[a:b]
    x = fft_filter(x, lambda f: (f ** 2) / (f ** 2 + 80.0 ** 2))
    n = len(x); fade = int(0.008 * SR)
    if n > 2 * fade:
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        x[:fade] *= ramp; x[-fade:] *= ramp[::-1]
    rms = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
    return (x * (db(target_rms_db) / rms)).astype(np.float32)


# ------------------------------------------------------------------ ambient bed
CHORDS = {
    "Dm9": [73.42, 146.83, 220.00, 329.63, 349.23, 523.25],
    "Bbmaj9": [58.27, 116.54, 174.61, 293.66, 440.00, 523.25],
    "Fmaj9": [43.65, 87.31, 130.81, 196.00, 329.63, 440.00],
    "C69": [65.41, 130.81, 196.00, 293.66, 329.63, 493.88],
    "Am9": [55.00, 110.00, 196.00, 261.63, 329.63, 493.88],
}
PROG = ["Dm9", "Bbmaj9", "Fmaj9", "C69"]


def _chord_segment(freqs, n, rng, t0=0.0):
    t = (np.arange(n) / SR + t0).astype(np.float32)
    L = np.zeros(n, dtype=np.float32); R = np.zeros(n, dtype=np.float32)
    for k, f in enumerate(freqs):
        lfo = 0.55 + 0.45 * np.sin(2 * np.pi * (0.045 + 0.013 * k) * t + k * 1.7)
        det = 1.0 + 0.0014 * (k - 2)
        vib = 1.0 + 0.0009 * np.sin(2 * np.pi * (0.11 + 0.02 * k) * t + k)
        ph = 2 * np.pi * f * det * np.cumsum(vib) / SR
        tone = np.zeros(n, dtype=np.float32)
        for h, amp in ((1, 1.0), (2, 0.34), (3, 0.20), (4, 0.12), (5, 0.07), (6, 0.04)):
            tone += (amp * np.sin(h * ph + 0.3 * h)).astype(np.float32)
        amp = (0.52 if f < 140 else 0.34 if f < 300 else 0.24) * (0.75 + 0.25 * rng.random())
        pan = 0.5 + 0.30 * np.sin(k * 1.9 + 0.5)
        L += tone * lfo * amp * (1 - pan * 0.85)
        R += tone * lfo * amp * (pan * 0.85 + 0.15)
    return L, R


def synth_bed(D, boundaries=None, seed=7):
    """Evolving ambient pad covering [0, D] with equal-power crossfades at chord changes."""
    rng = np.random.default_rng(seed)
    n = int(round(D * SR)); xf = 0.9
    bs = []
    if boundaries:
        for b in boundaries:
            target = b - xf / 2
            if 3.5 < target < D - 3.0 and (not bs or target - bs[-1] > 4.5):
                bs.append(target)
    if not bs:
        k = 1
        while k * 8.5 < D - 2.0:
            bs.append(k * 8.5); k += 1
    filled = []; prev = 0.0
    for x in bs + [D]:
        while x - prev > 11.0:
            prev += 8.5; filled.append(prev)
        if x < D - 2.0 and x - prev > 2.0:
            filled.append(x)
        prev = x
    starts = [0.0] + filled
    ends = filled + [float(D)]
    L = np.zeros(n, dtype=np.float32); R = np.zeros(n, dtype=np.float32)
    for ci, (a, b) in enumerate(zip(starts, ends)):
        name = PROG[ci % len(PROG)]
        f0 = max(0, int(round((a - xf / 2) * SR))); f1 = min(n, int(round((b + xf / 2) * SR)))
        seg_n = f1 - f0
        if seg_n <= 0: continue
        cl, cr = _chord_segment(CHORDS[name], seg_n, rng, t0=a)
        env = np.ones(seg_n, dtype=np.float32)
        k = min(int(xf * SR), seg_n // 2)
        if ci > 0 and k > 0:
            env[:k] = np.sin(np.linspace(0, np.pi / 2, k, dtype=np.float32))
        if ci < len(starts) - 1 and k > 0:
            env[-k:] = np.cos(np.linspace(0, np.pi / 2, k, dtype=np.float32))
        L[f0:f1] += cl * env; R[f0:f1] += cr * env
    t = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    air = fft_filter(noise, lambda f: np.exp(-0.5 * ((np.log2(np.maximum(f, 10.0) / 6500.0)) / 0.75) ** 2))
    airL = air * (0.55 + 0.45 * np.sin(2 * np.pi * 0.06 * t + 0.4)).astype(np.float32)
    airR = np.roll(air, 211) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.055 * t + 1.2)).astype(np.float32)
    rms_core = float(np.sqrt(np.mean(L ** 2 + R ** 2) / 2) + 1e-9)
    rms_air = float(np.sqrt(np.mean(air ** 2)) + 1e-9)
    g_air = 0.62 * rms_core / rms_air
    L = L + airL * g_air; R = R + airR * g_air
    fade = np.clip(t / 1.0, 0, 1) * np.clip((D - t) / 1.2, 0, 1)
    L *= fade; R *= fade
    return np.stack([L, R], axis=1).astype(np.float32)


# ------------------------------------------------------------------ SFX
def svf_bandpass(x, cutoff_fn, q=1.2):
    out = np.zeros_like(x); low = 0.0; band = 0.0; nn = len(x)
    for i in range(nn):
        fc = cutoff_fn(i / max(1, nn - 1))
        f = 2.0 * np.sin(np.pi * fc / SR)
        high = x[i] - low - band / q
        band += f * high; low += f * band
        out[i] = band
    return out


def sfx_render(kind, dur, rng):
    n = max(8, int(round(dur * SR))); t = np.arange(n) / SR
    white = rng.standard_normal(n).astype(np.float32)
    if kind == "tunnel":
        sweep = svf_bandpass(white, lambda u: 180 + 5200 * (u ** 2.1), q=1.3)
        env = (t / dur) ** 2.0
        shim = np.sin(2 * np.pi * (380 + 1500 * (t / dur) ** 2) * t).astype(np.float32) * 0.22
        x = sweep * env * 0.85 + shim * env * 0.4
        hit = 0.74 * dur; th = np.maximum(t - hit, 0)
        imp = (t >= hit) * (np.exp(-th * 9.0) * np.sin(2 * np.pi * 60 * th) * 0.55 + np.exp(-th * 6.0) * np.sin(2 * np.pi * (70 * np.exp(-th * 3) + 30) * th) * 0.35)
        x = (x + imp.astype(np.float32)) * np.clip((dur - t) / 0.16, 0, 1)
        return np.stack([x, np.roll(x, 80)], axis=1)
    if kind == "curtain":
        sweep = svf_bandpass(white, lambda u: 3400 * (1 - 0.72 * u) + 520, q=1.05)
        env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.3
        thump = np.exp(-t * 15.0) * np.sin(2 * np.pi * 76 * t).astype(np.float32) * 0.42
        x = sweep * env * 0.8 + thump
        return np.stack([x, np.roll(x, 55)], axis=1)
    if kind == "flash":
        sweep = svf_bandpass(white, lambda u: 900 + 2600 * np.sin(np.pi * u), q=0.9)
        env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
        x = sweep * env * 0.7
        return np.stack([x, x], axis=1)
    if kind == "whoosh":
        sweep = svf_bandpass(white, lambda u: 3200 * (1 - 0.78 * u) + 650, q=1.0)
        env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
        x = sweep * env * 0.8
        return np.stack([x, np.roll(x, 45)], axis=1)
    if kind == "riser":
        sweep = svf_bandpass(white, lambda u: 200 + 4300 * (u ** 2.4), q=1.4)
        env = (t / dur) ** 3.0
        x = sweep * env * 0.8
        return np.stack([x, np.roll(x, 70)], axis=1)
    if kind == "impact":
        th = t
        sub = np.exp(-th * 7.0) * np.sin(2 * np.pi * (64 * np.exp(-th * 2.2) + 34) * th)
        click = np.exp(-th * 60.0) * rng.standard_normal(n).astype(np.float32) * 0.25
        x = (sub * 0.85 + click).astype(np.float32) * np.clip((dur - t) / 0.08, 0, 1)
        return np.stack([x, x], axis=1)
    if kind == "pop":
        f = 520 * np.exp(-t * 9.0) + 180
        x = np.exp(-t * 26.0) * np.sin(2 * np.pi * f * t).astype(np.float32) * 0.6
        return np.stack([x, x], axis=1)
    if kind == "tick":
        x = np.exp(-t * 130.0) * np.sin(2 * np.pi * 1250 * t).astype(np.float32) * 0.5 + np.exp(-t * 200.0) * white * 0.08
        return np.stack([x, x], axis=1)
    x = np.exp(-t * 6.5) * np.sin(2 * np.pi * (58 * np.exp(-t * 1.8) + 28) * t).astype(np.float32) * 0.65
    return np.stack([x, x], axis=1)


SFX_DUR = {"tunnel": 0.95, "curtain": 0.40, "flash": 0.34, "whoosh": 0.28, "riser": 0.55, "impact": 0.60, "pop": 0.16, "tick": 0.08, "subdrop": 0.60}
SFX_PEAK_FRAC = {"tunnel": 0.74, "curtain": 0.45, "flash": 0.45, "whoosh": 0.5, "riser": 0.9, "impact": 0.02, "pop": 0.1, "tick": 0.1, "subdrop": 0.05}


# ------------------------------------------------------------------ loudness
def ebur128(path):
    ff = _ffmpeg()
    if not ff: return None
    out = subprocess.run([ff, "-hide_banner", "-nostats", "-i", str(path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?[\d.]+)\s+LUFS", out); TP = re.findall(r"Peak:\s+(-?[\d.]+)\s+dBFS", out); LRA = re.findall(r"LRA:\s+(-?[\d.]+)\s+LU", out)
    if not I: return None
    return {"I": float(I[-1]), "TP": float(TP[-1]) if TP else None, "LRA": float(LRA[-1]) if LRA else None}


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--resay", action="store_true", help="re-synthesize narration with macOS say (draft only)")
    ap.add_argument("--bed-gain", type=float, default=-27.0)
    ap.add_argument("--sfx-gain", type=float, default=0.30)
    ap.add_argument("--no-say", action="store_true")
    ap.add_argument("--stems", action="store_true")
    ap.add_argument("--no-normalize", action="store_true")
    args = ap.parse_args()

    sb_path = Path(args.storyboard).resolve(); base = sb_path.parent
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    au = sb.get("audio") or {}
    D = float(sb["meta"].get("duration") or max(s["end"] for s in sb["scenes"]))
    n = int(round(D * SR)); rng = np.random.default_rng(99)

    voice_track = np.zeros(n, dtype=np.float32)
    narr = au.get("narration") or []
    voice_dflt = au.get("sayVoice", "Samantha"); rate_dflt = int(au.get("sayRate", 165))
    speech_total = 0.0
    for i, item in enumerate(narr):
        fpath = Path(item.get("file") or f"audio/narr_{i + 1:02d}.wav")
        if not fpath.is_absolute(): fpath = base / fpath
        if args.resay or not fpath.exists():
            if args.no_say: raise SystemExit(f"missing narration file: {fpath}")
            text = item.get("text") or ""
            if not text: raise SystemExit(f"narration #{i + 1} has no text for say()")
            fpath.parent.mkdir(parents=True, exist_ok=True)
            say_wav(text, fpath, item.get("voice", voice_dflt), int(item.get("rate", rate_dflt)))
        x = prep_narration(read_wav(fpath))
        s = int(round(float(item["start"]) * SR)); e = min(n, s + len(x))
        if s < n: voice_track[s:e] += x[: e - s]
        speech_total += len(x) / SR
        end = float(item["start"]) + len(x) / SR
        flag = "  (!) ends after film" if end > D - 0.1 else ""
        print(f"[narr {i + 1:02d}] {float(item['start']):6.2f} -> {end:6.2f}  ({len(x) / SR:.2f}s) {fpath.name}{flag}")

    bed_gain = db(au.get("bedGainDb", args.bed_gain))
    bed_desc = au.get("bed", "synth"); bed = None
    if bed_desc and bed_desc != "none":
        if bed_desc == "synth":
            cuts = [s["start"] for s in sb["scenes"][1:] if (s.get("trans") or "cut") != "cut"]
            bed = synth_bed(D, boundaries=cuts)
            t = np.arange(n) / SR
            ride = np.ones(n, dtype=np.float32)
            ride *= 1.0 - 0.28 * np.clip((1.6 - t) / 1.6, 0, 1)
            for b in cuts:
                pre = np.exp(-0.5 * ((t - (b - 0.55)) / 0.22) ** 2).astype(np.float32)
                post = np.exp(-0.5 * ((t - (b + 0.28)) / 0.30) ** 2).astype(np.float32)
                ride *= (1.0 - 0.42 * np.clip(pre, 0, 1)) * (1.0 - 0.30 * np.clip(post, 0, 1))
            tail_start = max(0.0, D - 8.0)
            lift = np.clip((t - tail_start) / 2.5, 0, 1) * np.clip((D - 0.4 - t) / 2.2, 0, 1)
            ride *= 1.0 + 0.22 * lift.astype(np.float32)
            bed *= ride[:, None]
        else:
            bp = Path(bed_desc); bp = bp if bp.is_absolute() else base / bp
            b = read_wav(bp, keep_stereo=True)
            if len(b) < n:
                reps = int(np.ceil(n / len(b))); b = np.tile(b, (reps, 1))[:n]
            bed = b[:n].copy()
        rms = float(np.sqrt(np.mean(bed ** 2)) + 1e-9)
        bed *= (bed_gain / rms)

    sfx_track = np.zeros((n, 2), dtype=np.float32); sfx_events = []
    for ev in (au.get("sfx") or []):
        kind = ev.get("type", "curtain"); d = float(ev.get("dur", SFX_DUR.get(kind, 0.28)))
        x = sfx_render(kind, d, rng)
        frac = SFX_PEAK_FRAC.get(kind, 0.4)
        start = max(0, int(round((float(ev["t"]) - frac * d) * SR))); e = min(n, start + len(x))
        g = float(ev.get("gain", args.sfx_gain))
        if e > start: sfx_track[start:e] += x[: e - start] * g
        sfx_events.append((float(ev["t"]), kind))

    t = np.arange(n) / SR
    if bed is not None:
        bed_env = np.ones(n, dtype=np.float32)
        if narr:
            env = moving_avg(np.abs(voice_track), int(0.060 * SR))
            active = (env > db(-46.0)).astype(np.float32)
            act_s = moving_avg(active, int(0.045 * SR)); act_s = moving_avg(act_s, int(0.260 * SR))
            act_s = np.clip(act_s * 1.35, 0, 1)
            bed_env *= (1.0 - 0.42 * act_s).astype(np.float32)
        for (tt, kind) in sfx_events:
            w = ((t > tt - 0.45) & (t < tt - 0.04)).astype(np.float32)
            w = moving_avg(w, int(0.08 * SR))
            bed_env *= (1.0 - 0.50 * np.clip(w, 0, 1)).astype(np.float32)
        bed = bed * bed_env[:, None]

    mix = np.zeros((n, 2), dtype=np.float32)
    mix[:, 0] += voice_track; mix[:, 1] += voice_track
    if bed is not None: mix += bed[:n]
    mix += sfx_track
    mix = fft_filter(mix, lambda f: (f ** 2) / (f ** 2 + 28.0 ** 2))
    # soft compression: drive the sum into tanh (~3-4 dB peak reduction) so the ebur128 stage can reach target LUFS under the true-peak cap
    mix = (np.tanh(mix * 1.9) / 1.9).astype(np.float32)

    out_path = Path(args.out); out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.stems:
        write_wav(out_path.with_name("stem_voice.wav"), np.stack([voice_track, voice_track], axis=1))
        write_wav(out_path.with_name("stem_bed.wav"), bed if bed is not None else np.zeros((n, 2), dtype=np.float32))
        write_wav(out_path.with_name("stem_sfx.wav"), sfx_track)

    target_I = float(au.get("targetLufs", -14.0)); target_TP = float(au.get("truePeakDb", -2.2))  # AAC adds ~0.5–0.9 dB overshoot; QA checks the decoded MP4
    peak = float(np.max(np.abs(mix)) + 1e-9)
    if peak > 0.98: mix *= 0.98 / peak
    write_wav(out_path, mix)
    meas = None if args.no_normalize else ebur128(out_path)
    if meas:
        for _ in range(2):
            g = target_I - meas["I"]
            mix = (mix * db(g)).astype(np.float32)
            cur_tp = meas["TP"] if meas.get("TP") is not None else 20 * np.log10(float(np.max(np.abs(mix))) + 1e-9)
            new_tp = cur_tp + g
            if new_tp > target_TP: mix *= db(target_TP - new_tp)
            write_wav(out_path, mix)
            meas = ebur128(out_path) or meas
        print(f"[mix] {D:.2f}s  speech={speech_total:.2f}s  measured I={meas['I']:.1f} LUFS  TP={meas['TP']:.1f} dBTP  LRA={meas['LRA']:.1f} LU -> {out_path}")
    else:
        rms = float(np.sqrt(np.mean(mix ** 2)) + 1e-9)
        mix *= db(-16.0) / rms
        pk = float(np.max(np.abs(mix)) + 1e-9)
        if pk > db(-1.5): mix *= db(-1.5) / pk
        write_wav(out_path, mix)
        print(f"[mix] {D:.2f}s  speech={speech_total:.2f}s  peak-normalised (no ebur128) -> {out_path}")


if __name__ == "__main__":
    main()
