# 10 · Long films: segment (act) production, style lock & lossless stitch (v3.5)

> For a 150 s film (14–17 scenes) **authoring** in one pass is the weak point: copy drifts, chapter numbering slips, a palette or
> voice changes half-way, a scene starts 0.4 s late. **Rendering** in one pass is only slow (6–8 min). So we split at two
> different levels — and keep **one style source, one timeline, one audio mix**:
>
> - **Authoring segments = acts.** `acts.py split` → author each act (~30–40 s, 3–5 scenes) against ONE read-only
>   `acts/meta.json` → `acts.py merge` validates seams, ids, schema **and a `style_lock` hash** over every style-bearing field.
> - **Render segments = frame-aligned chunks.** `render.py --chunks N` renders chunks in parallel, concatenates them with a
>   stream copy and muxes the whole-film WAV once. Because the timeline is a pure function of absolute time, the chunked
>   film is the same film as a single render (verified below), so style cannot drift at a seam.
>
> Inputs are relaxed (PDF **or** LaTeX — one is enough — plus website/repo), so nothing here depends on how the paper arrived.

## 1. When to segment

| Film | Scenes | Acts | Render chunks (auto) |
|---|---|---|---|
| 30 s cut / blind-transfer film (≤ 45 s) | ≤ 6 | 1 (no split) | 1 |
| 60–90 s | 8–11 | 2–3 | 2–3 |
| 120–150 s | 13–17 | 4–5 | 4–5 (`ceil(dur/35)`, max 6) |

Rules of thumb:
- **Never split inside a scene.** Cut at a scene whose `trans` is `curtain` / `flash` / `whip` / `tunnel` (chapter or mode edge) — `acts.py split` does this automatically (greedy by `k·dur/n` over scene ends).
- Act length 25–50 s, 3–5 scenes, each act a complete beat (enter → turn → exit), not a random slice.
- Example (SoftLimb 150 s, 15 scenes, `--n 4`): act 1 = 0–46 s (s01–s06, dark 35 / light 11), act 2 = 46–84 s (s07–s09, flash in),
  act 3 = 84–116 s (s10–s12, curtain in), act 4 = 116–150 s (s13–s15, curtain in). Merge reproduces the original storyboard byte-for-byte (JSON-equal).

## 2. Style lock — `acts/meta.json` + `style_lock`

`meta.json` = the storyboard **minus `scenes`** (i.e. `meta` + `audio`). It is the single source of style; acts carry **only** scenes.

Covered by `style_lock = "v1:" + sha256(canonical_json)[:16]` — anything that changes how the film *looks or sounds*:

| Block | Fields |
|---|---|
| `meta` | `title, brand, brandSub, width, height, fps, theme, fonts, project, cast, referenceDemo` |
| `audio` (style only) | `edgeVoice, edgeRate, bed` (only when a wav path string), `bedGainDb, sfxGain, targetLufs, truePeakDb` |
| **not** covered | `duration` (derived), `cutsNote`, `themeNote` (notes), `audio.narration[]` and `audio.sfx[]` (content/cue timing), scene bodies |

```bash
python tools/acts.py split --storyboard storyboard.json --n 4 --out-dir acts      # writes meta.json + act01..04.json (each with style_lock)
python tools/acts.py lock  --meta acts/meta.json                                  # print current lock + covered fields
python tools/acts.py merge --meta acts/meta.json --acts acts/act01.json acts/act02.json acts/act03.json acts/act04.json --out storyboard.json
```

`acts.py merge` **refuses** (exit 1, all errors listed):
- any act whose `style_lock` ≠ `meta.json`'s lock (theme, fonts, brand, cast or voice/bed/master spec changed after split) — or missing `style_lock` (`--no-lock` drops this check only);
- an act carrying `meta` or `audio` (style must not be re-declared per act);
- duplicate / missing scene `id`, missing `type`, non-numeric `start`/`end`, `end ≤ start`;
- first scene not at 0.0, or a **seam gap / overlap > 1 ms** between consecutive scenes (within an act or across acts);
- a schema violation (`assets/storyboard.schema.json`, validated with `jsonschema`).

On success it writes the merged storyboard, `qa/style_lock.json` (lock, covered payload, per-act table: scene ids, time range, entry
transition, dark/light seconds) and prints the dark/light share (rule 4: 60–65 % dark is the target band; warn outside 45–75 %).

**When the style legitimately changes after acts exist** (e.g. you refined `theme` in `meta.json`): run `acts.py lock --meta acts/meta.json`,
paste the new lock into every act's `style_lock` (or `acts.py split --force` again). Editing a scene body never changes the lock.

## 3. Act authoring protocol

1. `split` first (even before the film is "final" — start from the current storyboard or from a scene skeleton of the right durations).
2. Allocate to each act (shown in the act plan): scene ids + durations, the narration sentences (from `script.md`), the ledger claims,
   the entry transition, **the outgoing transition that the next act must expect** (so two acts never both emit a `flash` at the seam),
   and who owns the film's **single `tunnel`**.
3. Author one act at a time with the same prompt (P3) + these constraints: chapter numbers continue, cast ids spellings come from
   `meta.cast[]` verbatim, scene ids never collide, no `meta`/`audio` keys. The `audio.narration[]` and `audio.sfx[]` cue lists live in
   `meta.json` too (they are **not** in the lock) — finalize their `start` times there after measuring TTS durations, then re-merge;
   because only `meta.json` holds them, a re-merge never loses them (never edit cues only in the merged storyboard).
4. `merge` after every 1–2 acts — errors point at the exact act/seam. Then run the normal gates on the merged film.
5. Verify visually per act from the merged storyboard: `snap.py --times …` over the act's range, or
   `render.py --start A --end B --fps 30` for a quick motion preview (audio `-ss` follows `--start`).

## 4. Render chunks — parallel capture, lossless stitch, one mix

```bash
python tools/render.py --storyboard storyboard.json --out out/final.mp4 --audio audio/final_mix.wav --chunks 4 --jobs 3
# or through the runner (auto chunks: ≤45 s → 1, else ceil(dur/35) capped at 6; jobs default min(chunks, 3)):
python tools/pipeline.py render --storyboard storyboard.json --out out/final.mp4
```

How it works (`tools/render.py`):
1. `plan_chunks()` → frame-aligned boundaries (`round(scene.start*fps)` when within 1e-3 frame, else even split), preferring scene starts
   nearest to `k·dur/n`; every chunk ≥ 2 s, average ≥ 4 s. Plan is printed (chunk i: a→b, frames, scenes first..last).
2. Each chunk is a child `render.py --start a --end b` (no audio) with its own temp root + Chrome, same `--fps/--crf/--quality`,
   `-g fps*2 -keyint_min fps` → every chunk opens on an IDR. Up to `--jobs` children run at once.
3. Concat: `ffmpeg -f concat -safe 0 -i concat.txt -c copy` (chunks are byte-compatible: same encoder, profile High, yuv420p tv bt709),
   then the **whole-film WAV is muxed once** (`-c:v copy -c:a aac 192k 48k stereo`, `-ss t_start` when rendering a sub-window, `-t dur`, `+faststart`).
4. Verification before success: decoded video **frame count == round(dur·fps)** and container duration within 0.08 s; on failure the chunks are
   kept under `out/_chunks_<name>/` (`--keep-chunks` keeps them anyway).

**Why the style cannot drift between chunks** — the frame at time `t` is a pure function of the absolute `t`:
`setTime(t)` picks the scene by `t ≥ start`, calls its `update(t − start, t)` (all tweens are `seg/clamp` of local time), grain is
`fr = round(t·60)` (absolute), transitions are keyed to absolute scene boundaries (curtain `b±`, flash `b±0.2`, tunnel `b−0.98…b+0.42`,
whip `b±`), and the engine has **no CSS transitions/animations and no wall-clock timers in render mode** (the `requestAnimationFrame`
loop exists only in preview). Chrome flags `--disable-checker-imaging --disable-background-timer-throttling --disable-renderer-backgrounding`
remove the two known sources of timing-dependent pixels (low-res placeholder tiles, throttled workers).

**Never synthesize audio per chunk**: per-segment TTS mixes drift in loudness and the pad phase would jump at every seam.
`make_audio.py` always renders the whole film; chunks only split the video.

### Measured (M-series Mac, 60 fps, CRF 14, softlimb_150s storyboard, 2026-12-20)

| Test | Result |
|---|---|
| 24 s window (30–54 s) single pass | 1440 frames, 53.7 s wall (27.1 fps capture) |
| same window `--chunks 4 --jobs 3` (plan 30–36 / 36–46 / 46–49 / 49–54) | 1440 frames, **31.5 s wall** (1.7×); concat verified 1440 frames / 24.00 s; H.264 High 1080p60 + AAC 48k |
| chunked vs solo decoded frames (0, 50, 100, 200, 351) | MAE 0.000 (pixel-identical) — with the determinism flags; first run without them had a localized sub-pixel difference (MAE 1.2) in Chrome's image raster for one chunk, gone after the flags |
| 3 identical renders in parallel | identical md5 |
| first run anomaly (before flags) | chunk 1 differed from solo by MAE 1.2 for frames 0–351 (scaled page image), matched from ~352; not reproducible after the flags |
| **full 150 s SoftLimb film**, `pipeline.py full --skip-audio` (auto `--chunks 5 --jobs 3`: 0–25 / 25–56 / 56–94 / 94–116 / 116–150 s, scene-aligned) | 9000 frames / 150.00 s verified; **179.9 s wall vs 350 s single pass (1.9×)**; `qa.py` 0 FAIL 1 WARN 23 PASS (High, −14.0 LUFS, −3.2 dBTP, LRA 2.7, motion OK, layout 0/105); vs the earlier single-pass v2 file at 20 sampled times incl. seam ±0.05 s: bit-identical 0.5–25.05 s, 44.6–62.6 dB PSNR elsewhere (x264 QP / mbtree context, no content drift) |

## 5. QA of a segmented film

All existing gates run on the **merged** storyboard + **final** MP4 — segmentation adds checks, it never replaces one:

```bash
python tools/acts.py merge --meta acts/meta.json --acts acts/act*.json --out storyboard.json   # lock + seams + schema
python tools/pipeline.py full --storyboard storyboard.json --out out/final.mp4               # audio → preflight → render (auto chunks) → qa
```

- `qa.py` validates the final container/duration/fps/loudness/motion/layout on the concatenated file — a dropped or duplicated frame at a
  seam fails the frame-count/duration/motion checks.
- `qa_layout.py`, `qa_semantics.py`, `qa_art.py` need only the merged storyboard.
- Cold read (`review_packet.py`) is done on the merged film; for long films give readers the act ranges so a weak act is localised.

### Failure playbook

| Symptom | Fix |
|---|---|
| `merge` lists `style_lock … != meta style_lock …` | a covered field in `meta.json` changed after split → `acts.py lock --meta acts/meta.json`, update the acts' `style_lock`, or revert the change |
| `gap/overlap at seam — previous scene … ends X, this starts Y` | set the first scene of the next act to `start = X` (and shift nothing else; durations are absolute) |
| `schema violation: 'bogus' is not one of […]` | unknown scene `type` in the named act |
| `concat verification failed: frames=… (expected …)` | inspect `out/_chunks_<name>/chunk_*.mp4` (each has the expected frame count?) and `ffmpeg -i` them; re-render the faulty chunk with `render.py --start/--end` |
| render slower than a single pass | fewer `--jobs` (3 is the default; each job is Chrome + x264 `slow`), or `--chunks 1` for ≤ 45 s films |

## 6. Limits (honest)

- Acts reduce **authoring** context per pass; they do not make the LLM's judgement per act automatically consistent — the act plan,
  the lock and the merge checks catch structural drift, not a weak idea in act 3 (cold read + rubric do that).
- Chunked rendering still renders every frame (no scene-level cache); its gain is wall-clock (parallel capture), not total CPU.
- Parallel capture is slower per chunk (≈ 16–17 fps each at 3 jobs vs ≈ 27 fps solo) and needs RAM for 3 Chromes.
- The determinism flags and chunk plan are tested on macOS + Chrome 159 only; Windows/Linux untested.
