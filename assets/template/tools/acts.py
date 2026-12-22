#!/usr/bin/env python3
"""Segment ("act") authoring with a style lock: split a long storyboard into acts, author each act on its own, then merge back with checks.

Why: a 150 s film has 14-17 scenes — too much to author in one pass without drift. Split it into balanced acts of
~30-40 s (3-5 scenes). ONE shared `meta.json` holds every style-bearing field (theme, fonts, brand, cast, audio style);
acts only carry scenes and a `style_lock` hash (sha256 over those style fields). `merge` refuses a mismatched lock,
non-contiguous scene times, duplicate ids or a schema violation — so a stray palette / font / brand / cast / voice
change, or a timing gap at an act seam, cannot slip through. The merged film is ONE timeline, so rendering it
(optionally in parallel chunks: render.py --chunks) keeps every act pixel-consistent by construction.

Usage:
  python tools/acts.py lock  --meta acts/meta.json
  python tools/acts.py split --storyboard storyboard.json --n 4 [--out-dir acts] [--force]
  python tools/acts.py merge --meta acts/meta.json --acts acts/act01.json acts/act02.json acts/act03.json acts/act04.json \
      --out storyboard.json [--no-schema] [--no-lock]

act file: {"act": 1, "title": "...", "style_lock": "v1:<16 hex>", "scenes": [ ...storyboard scenes... ]}
"""
import argparse, hashlib, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = HERE.parent.parent / "storyboard.schema.json"
LOCK_META = ["title", "brand", "brandSub", "width", "height", "fps", "theme", "fonts", "project", "cast", "referenceDemo"]
LOCK_AUDIO = ["edgeVoice", "edgeRate", "bedGainDb", "sfxGain", "targetLufs", "truePeakDb"]


def lock_payload(doc):
    meta = doc.get("meta") or {}; audio = doc.get("audio") or {}
    p = {"meta": {k: meta[k] for k in LOCK_META if k in meta}}
    ap = {k: audio[k] for k in LOCK_AUDIO if k in audio}
    if isinstance(audio.get("bed"), str): ap["bed"] = audio["bed"]
    if ap: p["audio"] = ap
    return p


def compute_lock(doc):
    raw = json.dumps(lock_payload(doc), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "v1:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def mode_split(args):
    sb = read_json(args.storyboard)
    scenes = sb.get("scenes") or []
    n = max(1, int(args.n))
    if len(scenes) < n:
        raise SystemExit(f"[acts] split: storyboard has {len(scenes)} scenes, cannot split into {n} acts")
    dur = float(sb["meta"].get("duration") or scenes[-1]["end"])
    out_dir = Path(args.out_dir).resolve()
    if out_dir.exists() and any(out_dir.glob("act*.json")) and not args.force:
        raise SystemExit(f"[acts] {out_dir} already has act files — pass --force to overwrite")
    out_dir.mkdir(parents=True, exist_ok=True)
    # greedy cut: close act k at the first scene whose end reaches k*dur/n
    groups = []; cur = []
    for i, s in enumerate(scenes):
        cur.append(s)
        k = len(groups) + 1
        remaining_acts = n - k
        remaining_scenes = len(scenes) - i - 1
        if k < n and float(s["end"]) >= k * dur / n - 1e-6 and remaining_scenes >= remaining_acts:
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    if len(groups) != n:
        raise SystemExit(f"[acts] split: produced {len(groups)} groups instead of {n}; adjust --n")
    meta_doc = {k: v for k, v in sb.items() if k != "scenes"}
    (out_dir / "meta.json").write_text(json.dumps(meta_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    lock = compute_lock(meta_doc)
    print(f"[acts] style_lock {lock}")
    for i, g in enumerate(groups, 1):
        a0, a1 = float(g[0]["start"]), float(g[-1]["end"])
        act = {"act": i, "title": f"{a0:.0f}–{a1:.0f}s · {g[0].get('chapter') or g[0].get('id')}", "style_lock": lock, "scenes": g}
        (out_dir / f"act{i:02d}.json").write_text(json.dumps(act, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[acts]   act{i:02d}.json  {a0:6.1f}–{a1:6.1f}s  {len(g)} scene(s)  {g[0].get('id')}..{g[-1].get('id')}")
    print(f"[acts] wrote meta.json + {len(groups)} act file(s) → {out_dir}")


def mode_lock(args):
    doc = read_json(args.meta)
    p = lock_payload(doc)
    print(f"style_lock: {compute_lock(doc)}")
    print("covered fields: " + ", ".join(p["meta"].keys()) + (" | audio: " + ", ".join(p.get("audio", {}).keys()) if p.get("audio") else ""))


def mode_merge(args):
    meta_doc = read_json(args.meta)
    if not isinstance(meta_doc.get("meta"), dict):
        raise SystemExit("[acts] merge: --meta file has no `meta` object")
    acts = []
    for p in args.acts:
        a = read_json(p)
        if not isinstance(a, dict) or not isinstance(a.get("scenes"), list) or not a["scenes"]:
            raise SystemExit(f"[acts] merge: {p} is not an act file (needs non-empty `scenes`)")
        acts.append((a.get("act", len(acts) + 1), str(p), a))
    if any(isinstance(x[0], (int, float)) for x in acts):
        acts.sort(key=lambda x: (x[0] if isinstance(x[0], (int, float)) else 1e9))
    lock = compute_lock(meta_doc)
    errors = []; warnings = []
    for num, path, a in acts:
        if "meta" in a or "audio" in a:
            errors.append(f"{path}: carries `meta`/`audio` — style must live only in {Path(args.meta).name}")
        if not args.no_lock:
            sl = a.get("style_lock", "")
            if not sl:
                errors.append(f"{path}: missing `style_lock` (expected {lock}) — add it or run `acts.py lock --meta {args.meta}`")
            elif sl != lock:
                errors.append(f"{path}: style_lock {sl} != meta style_lock {lock} — this act was authored against a different theme/fonts/brand/cast/voice spec")
    scenes = []; seen = set(); prev_end = None; prev_id = None
    act_info = []
    for num, path, a in acts:
        sc = a["scenes"]; dk = lt = 0.0
        for s in sc:
            sid = s.get("id") or f"(no id in act {num})"
            if not s.get("id"): errors.append(f"act {num}: scene without id at {s.get('start')}s")
            if sid in seen: errors.append(f"act {num}: duplicate scene id {sid}")
            seen.add(sid)
            if not s.get("type"): errors.append(f"act {num} / {sid}: missing type")
            try: st = float(s["start"]); en = float(s["end"])
            except Exception: errors.append(f"act {num} / {sid}: non-numeric start/end"); continue
            if en <= st: errors.append(f"act {num} / {sid}: end {en} <= start {st}")
            if prev_end is None:
                if abs(st) > 1e-6: errors.append(f"act {num} / {sid}: film must start at 0.0 (starts at {st})")
            elif abs(st - prev_end) > 1e-3:
                kind = "gap" if st > prev_end else "overlap"
                errors.append(f"act {num} / {sid}: {kind} at seam — previous scene {prev_id} ends {prev_end:.3f}, this starts {st:.3f}")
            prev_end = en; prev_id = sid; scenes.append(s)
            if s.get("mode") == "light": lt += en - st
            else: dk += en - st
        act_info.append({"act": num, "title": a.get("title", ""), "scenes": [s.get("id") for s in sc],
                         "start": float(sc[0].get("start", 0)), "end": float(sc[-1].get("end", 0)), "trans_in": sc[0].get("trans", "cut"),
                         "dark_s": round(dk, 2), "light_s": round(lt, 2), "file": Path(path).name})
    if errors:
        print("[acts] merge FAILED:", file=sys.stderr)
        for e in errors: print("  - " + e, file=sys.stderr)
        raise SystemExit(1)
    total = prev_end or 0.0
    out = dict(meta_doc)
    out["scenes"] = scenes
    out["meta"] = dict(out["meta"]); old_dur = out["meta"].get("duration")
    out["meta"]["duration"] = total
    if old_dur is not None and abs(float(old_dur) - total) > 1e-6:
        warnings.append(f"meta.duration {old_dur} → {total} (sum of acts)")
    schema_ok = None
    if not args.no_schema and SCHEMA.exists():
        try:
            import jsonschema
            jsonschema.validate(out, read_json(SCHEMA))
            schema_ok = True
        except ImportError:
            warnings.append("jsonschema not installed — schema check skipped")
        except Exception as e:
            print("[acts] merge FAILED: schema violation — " + str(e).splitlines()[0], file=sys.stderr)
            raise SystemExit(1)
    outp = Path(args.out).resolve(); outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    dark_all = sum(x["dark_s"] for x in act_info); light_all = sum(x["light_s"] for x in act_info)
    qa = outp.parent / "qa"; qa.mkdir(parents=True, exist_ok=True)
    (qa / "style_lock.json").write_text(json.dumps({
        "style_lock": lock, "covered": lock_payload(out), "acts": act_info, "duration": total,
        "scenes": len(scenes), "dark_s": round(dark_all, 2), "light_s": round(light_all, 2)}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[acts] style_lock {lock} verified on {len(acts)} act(s) (theme/fonts/brand/cast/voice/cast spec from {Path(args.meta).name})")
    for x in act_info:
        print(f"[acts]   act {x['act']}: {x['start']:6.1f}–{x['end']:6.1f}s  {len(x['scenes']):2d} scenes ({x['scenes'][0]}..{x['scenes'][-1]})  dark {x['dark_s']:.1f}s / light {x['light_s']:.1f}s  in={x['trans_in']}")
    pct = (100.0 * dark_all / total) if total else 0.0
    print(f"[acts] film {total:.1f}s · {len(scenes)} scene(s) · dark {dark_all:.1f}s ({pct:.0f}%) / light {light_all:.1f}s ({100 - pct:.0f}%) · schema {'OK' if schema_ok else 'skipped'}")
    if total and not (45.0 <= pct <= 75.0): warnings.append(f"dark share {pct:.0f}% outside the usual 60–65% (rule 4)")
    for w in warnings: print("[acts] WARN: " + w)
    print(f"[acts] wrote {outp}")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("split"); sp.add_argument("--storyboard", required=True); sp.add_argument("--n", type=int, default=4)
    sp.add_argument("--out-dir", default="acts"); sp.add_argument("--force", action="store_true")
    lk = sub.add_parser("lock"); lk.add_argument("--meta", required=True)
    mg = sub.add_parser("merge"); mg.add_argument("--meta", required=True); mg.add_argument("--acts", nargs="+", required=True)
    mg.add_argument("--out", required=True); mg.add_argument("--no-schema", action="store_true"); mg.add_argument("--no-lock", action="store_true")
    args = ap.parse_args()
    if args.cmd == "split": mode_split(args)
    elif args.cmd == "lock": mode_lock(args)
    else: mode_merge(args)


if __name__ == "__main__":
    main()
