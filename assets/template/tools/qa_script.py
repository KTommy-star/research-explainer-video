#!/usr/bin/env python3
"""Mechanical script gate (rule 7): narration length, words/sentence, question ratio, measured pacing, silent stretches.

Works on storyboard.audio.narration[].text (+ wav durations when present, for measured wpm):
  1. word count      target = duration/60 × 143 wpm (150 s → ≈357 words); PASS within 0.85–1.12×, WARN outside, FAIL < 0.55× or > 1.25×
  2. sentences       split on . ! ? ; — WARN if any 17–20 words, FAIL if any > 20 words (rule: ≤ 16)
  3. questions       share of sentences that are questions: PASS ≤ 35 % (rule: ≤ 6 of 17), WARN above
  4. pacing          overall pace = words / duration × 60 (reference film 142.6 wpm; PASS 135–155, WARN outside)
                     articulation rate = words / speech seconds × 60 (calm neural TTS ≈ 165–185; PASS 155–195, WARN outside)
                     per-cue outlier WARN when > 230 or < 110 wpm (cues ≥ 5 words); speech share > 80% of the film → WARN
  5. coverage        scenes > 9 s with no cue starting inside, or a silent stretch > 8 s: WARN
Exit 1 only on FAIL (sentence > 20 words, or word count way off).

Usage:
  python tools/qa_script.py --storyboard storyboard.json
"""
import argparse, json, re, sys, wave
from pathlib import Path


def wav_dur(p):
    w = wave.open(str(p), "rb"); d = w.getnframes() / w.getframerate(); w.close(); return d


def words(s):
    return [w for w in re.findall(r"[A-Za-z0-9\u4e00-\u9fff][A-Za-z0-9'’\-.\u4e00-\u9fff]*", s) if re.search(r"[A-Za-z0-9\u4e00-\u9fff]", w)]


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", str(text)).strip())
    return [p.strip() for p in parts if p.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--wpm", type=float, default=143.0)
    args = ap.parse_args()
    sbp = Path(args.storyboard).resolve(); base = sbp.parent
    sb = json.loads(sbp.read_text(encoding="utf-8"))
    D = float(sb["meta"].get("duration") or max(s["end"] for s in sb["scenes"]))
    narr = sorted((sb.get("audio") or {}).get("narration") or [], key=lambda n: float(n.get("start", 0)))
    fails, warns, oks = [], [], []
    def ok(m): oks.append(m); print("PASS  " + m)
    def warn(m): warns.append(m); print("WARN  " + m)
    def fail(m): fails.append(m); print("FAIL  " + m)
    if not narr:
        fail("no narration cues in audio.narration[]"); print(f"\n==== QA-SCRIPT: {len(fails)} FAIL · {len(warns)} WARN · {len(oks)} PASS ===="); sys.exit(1)

    all_words = sum(len(words(n.get("text", ""))) for n in narr)
    target = D / 60.0 * args.wpm
    ratio = all_words / target if target else 0
    msg = f"word count: {all_words} words for {D:.1f}s (target {target:.0f} ±15%, ratio {ratio:.2f})"
    if ratio < 0.55 or ratio > 1.25: fail(msg)
    elif 0.85 <= ratio <= 1.12: ok(msg)
    else: warn(msg + " — outside 0.85–1.12×")

    sents = []
    for n in narr:
        for s in sentences(n.get("text", "")): sents.append(s)
    slens = [(len(words(s)), s) for s in sents]
    long20 = [x for x in slens if x[0] > 20]; long17 = [x for x in slens if 17 <= x[0] <= 20]
    if long20: fail(f"sentence length: {len(long20)} sentence(s) > 20 words (rule ≤ 16) — worst {max(long20)[0]}: \"{max(long20)[1][:70]}…\"")
    elif long17: warn(f"sentence length: {len(long17)} sentence(s) of 17–20 words — worst {max(long17)[0]}: \"{max(long17)[1][:70]}…\"")
    else: ok(f"sentence length: {len(sents)} sentence(s), longest {max(x[0] for x in slens) if slens else 0} words (≤ 16)")

    qs = sum(1 for _, s in slens if s.rstrip().endswith("?"))
    qshare = qs / max(1, len(sents))
    if qshare > 0.35: warn(f"questions: {qs}/{len(sents)} sentences are questions ({qshare * 100:.0f}%) — rule ≤ 35% (6 of 17)")
    else: ok(f"questions: {qs}/{len(sents)} sentences are questions ({qshare * 100:.0f}% ≤ 35%)")

    have_wav = True; speech = 0.0; rates = []
    for i, n in enumerate(narr, 1):
        fp = Path(n.get("file") or f"audio/narr_{i:02d}.wav")
        if not fp.is_absolute(): fp = base / fp
        if not fp.exists(): have_wav = False; continue
        d = wav_dur(fp); wc = len(words(n.get("text", "")))
        if d > 0 and wc >= 5:
            wpm = wc / d * 60.0; speech += d; rates.append((wpm, wc, i))
            if wpm > 230 or wpm < 110: warn(f"cue {i:02d}: {wpm:.0f} wpm (cue rate outlier, {wc} words in {d:.2f}s)")
        elif d > 0: speech += d
    if not have_wav:
        warn("measured pacing skipped — narration wavs missing (run tools/tts_edge.py first)")
    elif speech > 0:
        pace = all_words / D * 60.0
        if 135 <= pace <= 155: ok(f"overall pace: {pace:.0f} wpm (words ÷ film duration; reference film 142.6; target 135–155)")
        else: warn(f"overall pace: {pace:.0f} wpm (words ÷ film duration; reference film 142.6; target 135–155)")
        art = all_words / speech * 60.0
        if 155 <= art <= 195: ok(f"articulation rate: {art:.0f} wpm over {speech:.1f}s of speech (calm neural TTS ≈ 165–185)")
        else: warn(f"articulation rate: {art:.0f} wpm over {speech:.1f}s of speech (calm neural TTS ≈ 165–185; > 195 sounds rushed)")
        share = speech / D
        if share > 0.80: warn(f"speech occupies {share * 100:.0f}% of the film (> 80%) — little breathing room")
        else: ok(f"speech occupies {share * 100:.0f}% of the film (breathing room {100 - share * 100:.0f}%)")

    # coverage: long scenes without a cue / long silent stretch
    starts = [float(n.get("start", 0)) for n in narr]
    silent_sc = []
    for s in sb["scenes"]:
        if float(s["end"]) - float(s["start"]) > 9.0 and not any(float(s["start"]) <= st < float(s["end"]) for st in starts):
            silent_sc.append(s.get("id", "?"))
    if silent_sc: warn(f"scenes longer than 9 s with no narration: {silent_sc}")
    else: ok("coverage: every scene longer than 9 s has narration")
    pts = [0.0] + starts + [D]; gaps = [(pts[i + 1] - pts[i], pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    big = [g for g in gaps if g[0] > 8.0]
    if big and have_wav:
        # only count real silence (start-to-start distance), capped by wavs not measured here
        warn("silent stretch > 8 s at " + ", ".join(f"{a:.1f}–{b:.1f}s" for _, a, b in big[:3]))
    elif have_wav: ok(f"no start-to-start stretch longer than 8 s (max {max(g[0] for g in gaps):.1f} s)")

    print(f"\n==== QA-SCRIPT: {len(fails)} FAIL · {len(warns)} WARN · {len(oks)} PASS ====")
    for w in warns: print("  WARN:", w)
    for f in fails: print("  FAIL:", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
