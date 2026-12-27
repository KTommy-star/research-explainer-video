# 05 · Pipeline, commands & QA (v2 — review-hardened)

## 1. Environment (macOS/Linux; Windows untested)

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install playwright pillow numpy imageio-ffmpeg edge-tts jsonschema opencv-python-headless "qrcode[pil]"
# Chrome is used via channel="chrome" (or playwright install chromium)
```
- **ffmpeg**: tools auto-pick `$FFMPEG` → **imageio-ffmpeg** (static ffmpeg 9 with libx264 + aac + image2pipe — recommended; `pip install imageio-ffmpeg`) → PATH/Homebrew → bilibili bundle → Downie → CapCut. Trae's bundle has libx264 but **no image2pipe** and is skipped automatically.
  - `libx264` output = H.264 **High**, yuv420p tv, bt709 primaries/transfer/matrix tags (`-x264-params colorprim=…`), CRF 14–15.
  - Fallback OpenH264 = Constrained Baseline (drafts only; `qa.py --allow-baseline`). Downie's `h264_videotoolbox` segfaulted in testing (not selected).
- **TTS**: `tools/tts_edge.py` (free Edge neural voices, e.g. `en-US-AvaNeural`, per-cue `rate:"+6%"`, `pitch:"-2Hz"`; 48 kHz wav). macOS `say` only for offline drafts (`--resay`); paid TTS (ElevenLabs / OpenAI / Gemini) wavs work the same way (`audio/narr_XX.wav`).
- **Path traps**: `pdftoppm`/`pdftotext` can fail on CJK paths → copy PDF to `/tmp/build/paper.pdf`. ffmpeg itself is fine with CJK paths.

## 2. Command sheet

```bash
# 0) style tokens from the actual paper / site
pdftoppm -f 1 -l 1 -r 150 -png /tmp/build/paper.pdf assets/paper_page1
pdftoppm -f 3 -l 3 -r 150 -png /tmp/build/paper.pdf assets/paper_page3
pdfimages -png /tmp/build/paper.pdf assets/fig
python tools/style_extract.py --images assets/fig-000.png assets/paper_page1-01.png --css ../site/index.html --out theme.extracted.json
#    review tokens + printed WCAG contrast; inject:
python tools/style_extract.py --images assets/fig-000.png --css ../site/index.html --apply storyboard.json --out-storyboard storyboard.json

# 1) assets: real pages / screenshots / P4 motif cast / QR
python - <<'PY'
import qrcode
for url, name in [("https://<site>", "qr_site"), ("https://github.com/<repo>", "qr_code")]:
    qrcode.make(url).save(f"assets/{name}.png")
PY
python tools/qa_art.py --storyboard storyboard.json            # safe-zone / ΔE to bg0 / resolution / foreign hue

# 2) narration + audio
python tools/tts_edge.py --storyboard storyboard.json --voice en-US-AvaNeural   # fills missing wavs; stale text/voice/rate re-voiced via sidecar (--force = all)
python tools/fit_narration.py --storyboard storyboard.json                      # schedules every cue start from measured durations (auto-rate ≤ +20 %, re-voices only that cue)
python tools/make_audio.py --storyboard storyboard.json --out audio/final_mix.wav --stems
#    (--resay = say draft; --stems writes stem_voice/bed/sfx.wav; --only 3,7 = re-voice single cues)

# 3) preflight + snapshots
python tools/qa_script.py --storyboard storyboard.json                                   # rule-7 mechanics (words, sentence length, pace, gaps)
python tools/qa_layout.py --storyboard storyboard.json --every 1.0 --out qa/layout.txt   # 0 issues
python tools/snap.py --storyboard storyboard.json --times 0.9,3.0,6.3,12.2,17.05,20.2,22.24,24.8,30.6 --cols 4 --width 480 --out qa/snap.jpg

# 4) render
python tools/render.py --storyboard storyboard.json --out out/preview.mp4 --start 0 --end 16 --fps 30
python tools/render.py --storyboard storyboard.json --out out/final.mp4 --audio audio/final_mix.wav --fps 60 --crf 14
#    parallel segments (each uses its own temp root): render --start/--end without --audio, then:
#    ffmpeg -f concat -safe 0 -i list.txt -c copy seg_all.mp4 && ffmpeg -i seg_all.mp4 -i audio/final_mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart out/final.mp4

# 5) QA gate (0 FAIL) + poster
python tools/qa.py --storyboard storyboard.json --video out/final.mp4 --fps 60
FF=$(python -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"); "$FF" -ss 2.6 -i out/final.mp4 -frames:v 1 -q:v 2 out/poster.jpg

# --- long films: acts + style lock (references/10) and one-command runner ---
python tools/acts.py split --storyboard storyboard.json --n 4 --out-dir acts     # meta.json + actNN.json (style_lock each)
python tools/acts.py merge --meta acts/meta.json --acts acts/act*.json --out storyboard.json   # lock + seams + ids + schema
python tools/render.py --storyboard storyboard.json --out out/final.mp4 --audio audio/final_mix.wav --chunks 4 --jobs 3
python tools/pipeline.py full --storyboard storyboard.json --out out/final.mp4   # audio → preflight → render(auto chunks) → qa
python tools/pipeline.py preflight --storyboard storyboard.json                  # layout + semantics + art only
```
Every tool builds an **isolated temp root** (`tools/_workspace.py`): symlinks engine + fonts, symlinks `assets/` + `audio/` from the storyboard's folder, copies `storyboard.json`. → external project dirs work, the skill dir is never written, concurrent segments are safe.

Capture speed ≈ 24–27 fps per Chrome on an M-series Mac → 150 s@60 ≈ 6–8 min single pass; `--chunks 4 --jobs 3` on a 24 s window: 31.5 s wall vs 53.7 s single (verified frame-identical); the 21 s neutral starter demo renders in about a minute.

## 3. What `qa.py` actually enforces

| Section | FAIL conditions | WARN conditions |
|---|---|---|
| Schema | jsonschema Draft 2020-12 errors | missing jsonschema |
| Continuity/grammar | gaps/overlaps; >1 tunnel | boundary not 0.1 s grid; curtain without mode change; flash/whip across modes |
| Audio lint | narration before its scene/phase; ends after pre-roll (tunnel −0.98 / curtain −0.32 / whip −0.18 / flash −0.20); gap < 0.05 s; end < 0.15 s of film end | offset outside 0.15–0.55 s; pre-roll margin < 0.15 s; gap < 0.15 s or > 3 s |
| Assets / QR | missing files; QR not decoding | cv2 absent |
| Container | not h264; profile not High (unless `--allow-baseline`); not 1920×1080; fps mismatch; duration mismatch; no audio | non-yuv420p; colour tags not bt709 |
| Loudness (ebur128) | I outside [−15.5, −12.5] LUFS; TP > −1.0 dBTP | LRA > 8 |
| Motion / pixels | near-black frames > 3%; frozen scene (max frame diff < 0.01) | near-static scene (median < 0.015, max < 0.08) |
| Layout gate | schema/missing-asset/broken-img/out-of-frame/clipped/title>3 lines/overlap/pageerror | soft issues |

`qa_layout.py` samples every `--every` seconds + 0.05 s before every cut + 82% of every scene; `qa_art.py` checks generated art; `qa_script.py` enforces the mechanical parts of rule 7 (word budget vs duration·143 wpm, ≤16-word sentences (FAIL > 20), question share, overall pace vs articulation rate, coverage/gaps); `07-script-rubric.md` gates the judgement parts.

## 4. Layout traps & fixes (learned in review round)

| Symptom | Cause | Fix |
|---|---|---|
| External storyboard: hero/paper images 404, snap still "saved" | tools copied sb into template dir and served template | `_workspace.make_run_root` temp root with symlinked project `assets/` / `audio/` |
| `snap.py` hangs with no `--times` | `--every` default 0 → infinite list | explicit validation error |
| Typo scene type renders shifted scenes silently | renderer missing → array index mismatch | unknown type sets `window.__error` + throws; qa reports load-error |
| Segment preview has wrong audio | audio input ignored `--start` | `-ss t_start` before audio input |
| qa rejects libx264 High output | ffprobe numeric profile (`100`) / ffmpeg `-i` text formats | qa parses `ffmpeg -i` line (`h264 (High)`, `yuv420p(tv, bt709, …)`) |
| AAC overshoot: wav TP −1.5 dBTP → mp4 TP −0.6 | AAC encoder adds 0.5–0.9 dB | master wav to −2.2 dBTP; loudness loop hits −14.0 LUFS under that cap; QA checks decoded MP4 ≤ −1.0 |
| LUFS stuck low at −15.0 while TP capped | high crest factor | tanh drive ×1.9 before ebur128 loop (≈3–4 dB peak reduction) |
| LRA / bed dips at cuts | 3-chord pad with 0.7 s overlap at 8 s boundaries | 4-chord rotation at cuts, equal-power 0.9 s crossfade, pre-cut breath is an intentional −5.5 dB dip + recovery |
| Bed too bass-heavy (0% > 2 kHz) | airy noise was low-passed difference | wide-band air noise 4–11 kHz at 0.62× core RMS → 4.8% (2–8 k) + 3.4% (8–20 k) |
| Chart row A covered the whole chart | `.val.bg` clashed with global `.bg{position:absolute;inset:0}` | renamed `.val.box` |
| Matrix title/table overlap | full-width table | table right column (1130 px), title left (560 px), focus bottom-left |
| Fork timing broke scene selection | fork label field named `start` clashed with scene timing | renamed `startLabel` (schema + engine) |
| Fork dots null | querying a moved SVG child on the old wrapper | query from scene root |
| Lanes 3-step spacing uneven | fixed slot indexes | even `stepX(si, n)` |
| Fork/lanes eyebrow invisible on dark | no accent class → inherited near-black | `c-${accent}` on `.fk-eyebrow` |
| Frozen frames in screenshots / low motion | static overlays, static grain | grain re-seed per frame, hero sheen, art sway, camPan, HUD speed-up; motion gate in qa |
| Hero headline overlaps art | fixed 2260 px art box + wide title | title max-width 900 px; QA layout overlap check; art safe zone in P4 + `qa_art` |
| Curtain stripes persist after cut | new curtain node per frame | single persistent `.curtain` element |
| H.264 looks washed / yuvj420p | OpenH264 kept JPEG full range | `-vf scale=…out_range=tv:out_color_matrix=bt709,format=yuv420p` + colour tags + x264 params |
| `#hero-title .c-mint` white | later `.hero-title{color}` overrode utility | colour utilities `!important` |
| PDF render fails on CJK path | poppler locale quirk | copy PDF to ASCII path |

## 5. Final QA checklist (sign off in `script.md`)

- [ ] `07-script-rubric.md`: ≥ 38/50 + cold read ≥ 4/5 on ①②③ and ≥ 3/5 on ④-with-condition.
- [ ] `qa_layout.py` 0 issues; `qa_art.py` 0 FAIL; `qa.py --video …` **0 FAIL 0 WARN** (High profile, 1920×1080, 60 fps, bt709, −14 LUFS ±0.5, TP ≤ −1.0, LRA ≤ 8, motion all scenes, 0 black, QR decodes).
- [ ] Evidence appendix in `script.md`: every on-screen number ↔ 2 sources (mark typeset-only), comparator, n, condition, caution.
- [ ] Style identity: `style-brief.md`; `meta.theme` ≠ engine fallback (tokens trace to THIS paper); no reference-project mascot / palette / tagline / brand; motif ≥ 3 shots; real figures/pages; art has no baked HUD rings.
- [ ] Audio: TTS voice consistent, numbers pronounced right (listen once!), no sentence crossing a transition pre-roll, tail 0.4–0.6 s, end card holds.
- [ ] Cut variants (`cutsNote`) + anonymity decision recorded; deliverables complete (`out/final.mp4`, `poster.jpg`, `storyboard.json`, `script.md`, `evidence-ledger.json`, `style-brief.md`, `qa/`).

## 6. Validation logs

Measured on macOS (Apple silicon, Chrome 159, imageio-ffmpeg 9 / libx264, Python 3.13). Re-run any line with the commands in §2.

**[a] Neutral starter demo** — `assets/template/storyboard.demo.json`: 21 s, 4 scenes (hero builtin:motif:flow, two chapters builtin:motif:stack / branch with node-chain items and series tabs, outro with QR), default theme, zero image assets, 3 neural cues (en-US-AvaNeural, +4 %).
- `pipeline.py preflight` → qa_script 0 FAIL / 1 WARN (overall pace below 135 wpm on a 21 s demo) / 7 PASS · qa_layout 0 issues / 43 samples · qa_semantics 0 FAIL / 3 WARN (all-builtin art, no cast, empty ledger — expected for a scaffold) / 6 PASS · qa_art 0 FAIL (no image art).
- `pipeline.py full` (single chunk) → 1260 frames @ 60 fps; `qa.py` 0 FAIL / 1 WARN / 26 PASS (H.264 High, 1920×1080, 60 fps, bt709, AAC 48 kHz stereo, integrated loudness −14.0 LUFS, true peak ≤ −2.2 dBTP, motion gate OK, layout gate OK, QR decodes).

**[b] Template regression fixture** — `assets/template/storyboard.templates.test.json`: 67 s, **all 9 templates** — hero (subtitle + `wires`, builtin motif) · paper (tunnel; `watermark` + superscript authors + stats + dummy page `assets/fixture_page.png`) · chapter (series tabs) · matrix (7×5 + legend + focus) · chart (+ delta) · gauge (`note` + inline unit + CI) · fork (`captions[]`) · lanes (`axis` start/deadline) · outro (superscript authors + `affiliations[]` + `legend[]`). `qa_layout.py --every 1.0` → 0 issues / 85 samples. Bugs found and fixed while building it (v2): chart `.val.bg` class clash with the global `.bg`, matrix title/table overlap, fork `start` field name collision (→ `startLabel`), uneven lane spacing (→ even `stepX`). Regression after the v3.8 additions: hero + paper + chapter + gauge + fork + lanes + outro all pass with 0 layout issues; a dense `--every 0.5` run gives 0 issues / 152 samples (this also flagged the outro footer poking out of frame mid-slide at +0.5 s, fixed by finishing the footer slide at 0.44 s); the 21 s starter demo (29 samples) and the 150 s SoftLimb example (105 samples at `--every 2.0`) stay clean.

**[c] Third-party PDF-only 150 s film — SoftLimb** (arXiv:2612.25893, a public third-party paper, not the author's own work; inputs = 1 PDF, no TeX, no website, no repo):
- `init_project.py` (PDF-only) → digest (7 pages, 10 PDF captions, 55 number sentences) → 12-claim ledger → 15 scenes / 150.0 s: hero (generated with prompt P4, `qa_art` 0 FAIL: 2688×1536, safe-zone luma ratio 0.30, dominant ΔE 3) → 3 pillar chapters (stack / flow motifs + hero image) → tunnel paper (real pp. 1 & 4) → 2-phase mechanism chapter → fork → three chart scenes with deltas → lanes → scope/limitations → callback → outro (arXiv QR decodes).
- Theme extracted from the paper's own figures (`style_extract`), no site colours exist. 30 TTS cues (en-US-EmmaNeural, 328 words), 4-chord pad + transition SFX + ticks; wav −14.0 LUFS / TP −3.2 dBTP.
- Gates: `qa_layout` 0 issues / 130 samples · audio lint 0 FAIL 0 WARN · `qa_semantics` 0 FAIL 1 WARN 20 PASS (WARN: all second sources are the paper itself — PDF-only has no independent data repo) · `qa_art` 0 FAIL 1 WARN (intentional warm-lamp hue) · `qa.py --video` 0 FAIL 1 WARN 23 PASS.
- Cold read (3 independent LLM-proxy readers, script + 30-frame sheet only): Q1–Q3 3/3 correct; Q4 with condition 3/3; trust 7.5–8 / pacing 6.5–7 / clarity 7–7.5. Independent audit: zero hard number errors; 6 medium fixes applied in v2 (unit rounding of a derived delta, “reported values” label + plateau caveat, kettle pre-heating disclosed on screen and in VO, geometry-vs-fill confound disclosed, temperature pair tied to its single-pouch test condition, unconditional degree figure removed from a subtitle).
- One-command run: `pipeline.py full --skip-audio` on 2026-12-20 → preflight qa_script 0F/6W/6P · layout 0/130 · semantics 0F/1W/20P · art 0F/1W → render **auto 5 scene-aligned chunks** (0–25 / 25–56 / 56–94 / 94–116 / 116–150 s), 3 jobs → all chunks in 179.9 s wall (slowest 110.7 s) vs 350 s single pass (1.9×); concat verified 9000 frames / 150.00 s; audio muxed once → `qa.py` 0 FAIL 1 WARN 23 PASS (44.2 s) → deliver (contact sheet 2880×2700, review packet, poster). Log: `examples/softlimb-150s/qa/pipeline_full_chunked.log`.
- Chunked vs single-pass single-window test (24 s window, 4 chunks / 3 jobs = 31.5 s wall vs 53.7 s single): 1440 frames / 24.00 s verified, sampled decoded frames MAE 0.000; 3 identical parallel renders → identical md5. Chrome flags `--disable-checker-imaging --disable-background-timer-throttling --disable-renderer-backgrounding` are required for frame-identical rasterisation under parallel load. Frames vs the earlier single-pass file at 20 sampled times incl. seam ±0.05 s: bit-identical up to 25.05 s, 44.6–62.6 dB PSNR elsewhere (x264 QP / mbtree context only).
- `acts.py split --n 4` on the 15-scene SoftLimb storyboard → 46 / 38 / 32 / 34 s acts; `merge` reproduces the original storyboard JSON exactly; 10-case sabotage battery (theme / voice / fonts / in-lock field changed, seam gap +0.5 s, duplicate id, act carrying meta, missing lock, wrong lock, bogus scene type) → 10/10 rejected with a named cause; `style_lock v1:3a26ef81410a5ce0`.

**[d] Tool regressions**
- `paper_digest.py`: pdf+tex, pdf-only and LaTeX-only (`input_mode: tex`, plain body → 60 number sentences, `\author{}` multi-line blocks parsed into authors + affiliations); scanned PDF via `--ocr auto` (RapidOCR, two-column ordering; synthetic 2-page scan → 10.8k chars, title/abstract recovered).
- `init_project.py --repo`: synthetic LaTeX-only repo → `input_mode: tex`, starter storyboard schema OK + layout 0/8; synthetic PDF-only repo → `input_mode: pdf`, 60 number sentences; repo without a paper → clear “need a paper” error.
- `fit_narration.py`: SoftLimb copy → 30 cues re-scheduled, 0 FAIL 0 WARN; constructed overlong cue (5.37 s in a 4.64 s window) → rate +20 %, re-voiced to 4.74 s → 0 FAIL 1 WARN (margin 0.10 s), exit 0; impossible cue (7.14 s) → INFEASIBLE + lint FAIL, exit 1, later cues stay in their windows. `tts_edge.py` sidecar: edited text or rate is detected as stale and re-voiced automatically; legacy wavs are adopted as-is.
- `qa_script.py`: SoftLimb 0F/6W/6P; neutral demo 0F/1W/7P. `qa_semantics.py` sabotage battery: 12 cases, 11 caught mechanically; the 3 un-catchable classes (equal-number coincidence, removed hedge, non-numeric factual error) are handled by cold read + second-model audit (`09-review-protocol.md`).
- `doctor.py`: 0 FAIL · 0 WARN · 16 PASS (18/18 tool scripts present).

**[e] Review history** — two expert review rounds of this skill (film direction / art direction / sound / pipeline engineering / science communication, then semantics auditing / scientific illustration / fact-checking / evaluation design) drove the v2 and v3 hardenings visible in this repository's code and handbooks. The remaining limits are listed in `README.md` and `references/09`.
