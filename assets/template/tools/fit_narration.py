#!/usr/bin/env python3
"""Auto-schedule narration cues from measured TTS durations so the qa.py audio lint passes without hand-tuning starts.

For every cue in storyboard.audio.narration[] (in list order) the tool measures its wav duration and places its `start`:
  * 0.24 s (--min-offset) after the start of the scene it belongs to — or after the phase start it follows (`phases[].at`);
  * ending >= 0.20 s (--margin) before the pre-roll of the next transition (tunnel 0.98 / curtain 0.32 / whip 0.18 / flash 0.20);
  * >= 0.45 s (--gap) after the previous cue, >= 0.20 s (--min-gap) when tight; >= 0.20 s before the film end.
Scene membership is taken from each cue's CURRENT start, so write the intended order in the storyboard first.
If a cue still does not fit, --auto-rate (default) raises that cue's `rate` (relative to its current effective rate, capped at
--max-rate %) and re-synthesizes ONLY that cue (`tts_edge.py --only N --force`), then re-fits (up to --max-iters). Cues that
still overflow are reported with the exact overrun so the text can be shortened; if they land inside qa.py's WARN tolerance
(margin/gap 0.10–0.15 s) the lint passes with a WARN and the tool still exits 0. The final plan is re-checked with the same
rules as qa.py's audio lint; exit 1 only if a lint FAIL remains. Run `tts_edge.py` first (it fills missing/stale wavs).

Usage:
  python tools/fit_narration.py --storyboard storyboard.json [--dry-run] [--no-auto-rate] [--gap 0.45] [--min-offset 0.24]
                                [--margin 0.20] [--max-rate 20] [--max-iters 2]
"""
import argparse, json, math, re, subprocess, sys, wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRE = {"tunnel": 0.98, "curtain": 0.32, "whip": 0.18, "flash": 0.20, "cut": 0.0}


def wav_dur(p):
    w = wave.open(str(p), "rb"); d = w.getnframes() / w.getframerate(); w.close(); return d


def parse_rate(s):
    m = re.search(r"([+-]?\d+(?:\.\d+)?)\s*%", str(s if s is not None else "+0%"))
    return float(m.group(1)) if m else 0.0


def cue_files(sb, base):
    narr = (sb.get("audio") or {}).get("narration") or []
    out = []
    for i, n in enumerate(narr):
        fp = Path(n.get("file") or f"audio/narr_{i + 1:02d}.wav")
        out.append(fp if fp.is_absolute() else base / fp)
    return out


def cue_windows(sb):
    scs = sb["scenes"]; D = float(sb["meta"].get("duration") or scs[-1]["end"])
    narr = (sb.get("audio") or {}).get("narration") or []
    wins = []
    for i, n in enumerate(narr):
        s0 = float(n.get("start", 0))
        k = max([j for j, s in enumerate(scs) if s0 >= float(s["start"]) - 1e-6] or [0])
        sc = scs[k]; ref = float(sc["start"])
        for ph in sc.get("phases") or []:
            pa = float(sc["start"]) + float(ph.get("at", 0))
            if s0 >= pa - 0.02: ref = max(ref, pa)
        if k + 1 < len(scs):
            cut = float(scs[k + 1]["start"]); pre = PRE.get(scs[k + 1].get("trans", "cut"), 0.0)
        else:
            cut = D; pre = 0.0
        wins.append({"i": i, "k": k, "sc": sc.get("id", k + 1), "ref": ref, "cut": cut, "pre": pre})
    return wins, D


HARD_MARGIN = 0.18   # qa.py WARNs below 0.15 s margin before pre-roll / gap below 0.15 s (0.18 leaves rounding headroom)
HARD_GAP = 0.18


def schedule(wins, durs, args):
    """Three tiers per cue: desired (gap, margin) → min_gap at the same margin → hard tolerance (0.16 s)."""
    starts = [0.0] * len(wins); prev_end = None; bad = []
    for idx, w in enumerate(wins):
        d = durs[idx]; lo = w["ref"] + args.min_offset
        soft_dl = w["cut"] - w["pre"] - args.margin; hard_dl = w["cut"] - w["pre"] - HARD_MARGIN
        def at(g): return lo if prev_end is None else max(lo, prev_end + g)
        tiers = [(at(args.gap), soft_dl, None), (at(args.min_gap), soft_dl, args.min_gap), (at(HARD_GAP), hard_dl, HARD_GAP)]
        st = None; ok = False
        for cand, dl, need_gap in tiers:
            if cand + d <= dl + 1e-9 and (need_gap is None or prev_end is None or cand - prev_end >= need_gap - 1e-9):
                st = cand; ok = True; break
        if st is None:
            st = at(args.min_gap)                  # report against the lenient feasible position; later cues use its clamped end
            bad.append({"i": w["i"], "st": st, "d": d, "deadline": soft_dl, "avail": soft_dl - st, "over": st + d - soft_dl})
            prev_end = min(st + d, hard_dl)
        else:
            prev_end = st + d
        starts[idx] = st
    return starts, bad


def bump_rates(sb, bad, args):
    narr = sb["audio"]["narration"]; base0 = sb["audio"].get("edgeRate") or "+0%"
    changed = []
    for f in bad:
        avail = f["deadline"] - f["st"]
        if avail < 0.6: continue                    # window too small for any rate to help
        item = narr[f["i"]]
        ratio = f["d"] / avail
        cur = parse_rate(item.get("rate", base0))
        new_pct = math.ceil(((1 + cur / 100.0) * ratio * 1.02 - 1) * 100)
        new_pct = min(float(args.max_rate), max(new_pct, math.ceil(cur) + 1))
        if new_pct > cur + 0.01:
            item["rate"] = f"+{int(new_pct)}%"; changed.append((f["i"] + 1, cur, new_pct))
    return changed


def lint(sb, durs, base):
    """Same rules as qa.py section B (audio lint) — returns (fails, warns)."""
    scs = sb["scenes"]; D = float(sb["meta"].get("duration") or scs[-1]["end"])
    narr = sorted(((i, n) for i, n in enumerate((sb.get("audio") or {}).get("narration") or [])), key=lambda x: x[1]["start"])
    cuts = [(s["start"], s.get("trans", "cut")) for s in scs[1:]]
    fails, warns = [], []; prev_end = None
    for pos, (i, n) in enumerate(narr):
        st = float(n["start"]); d = durs[i]; en = st + d
        sc_i = max([k for k, s in enumerate(scs) if st >= s["start"]] or [0])
        active_sc = scs[sc_i]; ref_start = active_sc["start"]
        for ph in active_sc.get("phases") or []:
            if st >= active_sc["start"] + float(ph.get("at", 0)) - 0.02:
                ref_start = max(ref_start, active_sc["start"] + float(ph.get("at", 0)))
        off = st - ref_start
        first_in_scene = not any(float(x["start"]) >= scs[sc_i]["start"] and float(x["start"]) < st for _, x in narr)
        if off < 0.02: fails.append(f"narration {i + 1} starts before its scene ({st:.2f}s, offset {off:+.2f}s)")
        elif first_in_scene and (off < 0.10 or off > 0.65): warns.append(f"narration {i + 1} offset {off:+.2f}s from scene start (target 0.15–0.55s)")
        nxt = min([c for c in cuts if c[0] > st + 0.01] or [(D, "end")], key=lambda c: c[0])
        pre = PRE.get(nxt[1], 0.0) if nxt[1] != "end" else 0.0
        margin = (nxt[0] - pre) - en
        if margin < 0.0: fails.append(f"narration {i + 1} ends {en:.2f}s, after pre-roll of {nxt[1]} at {nxt[0]:.2f}s (margin {margin:+.2f}s)")
        elif margin < 0.15: warns.append(f"narration {i + 1} only {margin:.2f}s before {nxt[1]} pre-roll")
        if en > D - 0.15: fails.append(f"narration {i + 1} ends {en:.2f}s too close to film end ({D:.2f}s)")
        if prev_end is not None:
            gap = st - prev_end
            prev_sc = max([k for k, sc2 in enumerate(scs) if float(narr[pos - 1][1]["start"]) >= sc2["start"]] or [0]) if pos > 0 else sc_i
            cross = prev_sc != sc_i
            if gap < 0.05: fails.append(f"narration {pos}->{pos + 1} gap {gap:.2f}s too tight")
            elif gap < 0.15: warns.append(f"narration {pos}->{pos + 1} gap {gap:.2f}s < 0.15s")
            elif gap > (3.8 if cross else 3.0): warns.append(f"narration {pos}->{pos + 1} gap {gap:.2f}s > {'3.8' if cross else '3'}s")
        prev_end = en
    return fails, warns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-auto-rate", action="store_true")
    ap.add_argument("--gap", type=float, default=0.45)
    ap.add_argument("--min-gap", type=float, default=0.20)
    ap.add_argument("--min-offset", type=float, default=0.24)
    ap.add_argument("--margin", type=float, default=0.20)
    ap.add_argument("--max-rate", type=float, default=20.0)
    ap.add_argument("--max-iters", type=int, default=2)
    args = ap.parse_args()
    if args.min_offset < 0.10: args.min_offset = 0.10
    sbp = Path(args.storyboard).resolve(); base = sbp.parent
    sb = json.loads(sbp.read_text(encoding="utf-8"))
    narr = (sb.get("audio") or {}).get("narration") or []
    if not narr: raise SystemExit("fit_narration: storyboard has no audio.narration[]")
    files = cue_files(sb, base)
    missing = [f.name for f in files if not f.exists()]
    if missing: raise SystemExit(f"fit_narration: missing narration wav(s) {missing[:5]} — run tts_edge.py first")
    wins, D = cue_windows(sb)
    old_starts = [float(n.get("start", 0)) for n in narr]
    bumps = []; it = 0
    while True:
        durs = [wav_dur(f) for f in files]
        starts, bad = schedule(wins, durs, args)
        if not bad or args.no_auto_rate or args.dry_run or it >= args.max_iters: break
        changed = bump_rates(sb, bad, args)
        if not changed: break
        it += 1; bumps += changed
        sbp.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")   # rates first so --only can read them
        only = ",".join(str(c[0]) for c in changed)
        print(f"[fit] pass {it}: re-synthesizing cue(s) {only} (+rate) — " + ", ".join(f"#{c[0]} {c[1]:+.0f}%→{c[2]:+.0f}%" for c in changed), flush=True)
        r = subprocess.run([sys.executable, str(HERE / "tts_edge.py"), "--storyboard", str(sbp), "--force", "--only", only])
        if r.returncode != 0:
            raise SystemExit("[fit] tts_edge --only failed (network?) — storyboard left with updated rates; re-run fit_narration.py")
    # write final starts (0.01 s grid)
    for i, n in enumerate(narr):
        n["start"] = round(starts[i], 2)
    durs = [wav_dur(f) for f in files]
    fails, warns = lint(sb, durs, base)
    if not args.dry_run:
        sbp.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
    moved = sum(1 for i in range(len(narr)) if abs(narr[i]["start"] - old_starts[i]) > 0.005)
    print(f"[fit] {'(dry-run) ' if args.dry_run else ''}film {D:.2f}s · {len(narr)} cue(s) · moved {moved} · rate bumps {len(bumps)}")
    prev_end = None
    for i, n in enumerate(narr):
        st = n["start"]; d = durs[i]; w = wins[i]
        nxt_gap = (st - prev_end) if prev_end is not None else None
        margin = (w["cut"] - w["pre"]) - (st + d)
        rate = n.get("rate", sb["audio"].get("edgeRate") or "+0%")
        flag = ""
        if any(f"narration {i + 1} " in x for x in fails): flag = "  ← OVERFLOW"
        print(f"[fit] cue {i + 1:02d} {w['sc']:>4}  {old_starts[i]:6.2f} → {st:6.2f}s  dur {d:5.2f}  end {st + d:6.2f}  margin {margin:+.2f}  "
              + (f"gap {nxt_gap:.2f}" if nxt_gap is not None else "gap  —  ") + f"  rate {rate}{flag}")
        prev_end = st + d
    for b in bad:
        why = "window too small" if b["avail"] < 0.6 else f"needs rate > +{args.max_rate:.0f}% or shorter text"
        print(f"[fit] INFEASIBLE cue {b['i'] + 1}: needs {b['d']:.2f}s, window {max(0.0, b['avail']):.2f}s (over by {b['over']:.2f}s) — {why}", file=sys.stderr)
    for w in warns: print("[fit] WARN: " + w)
    for f in fails: print("[fit] FAIL: " + f, file=sys.stderr)
    if bad and not fails:
        print(f"[fit] note: {len(bad)} cue(s) fit only within WARN tolerance (see WARN lines) — shorten their text for a clean 0-WARN lint")
    print(f"==== FIT: {len(fails)} FAIL · {len(warns)} WARN · {len(narr)} cues · {len(bumps)} rate bump(s) ====")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
