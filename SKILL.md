---
name: research-explainer-video
description: >-
  Turn any research work (paper PDF **or** LaTeX — either one is enough — plus project website + code repo/README) into a 2–3 minute, 1920×1080@60fps research promo / explainer video in the "dual-mode editorial" motion-graphics style (dark cinematic concept mode + light paper evidence mode, 9 shot templates, camera-whip/curtain/tunnel/flash transitions, neural TTS narration + evolving ambient bed + SFX, deterministic HTML timeline rendered frame by frame). Palette, typography, motif/mascot, props, copy and story spine are DERIVED FROM THE ACTUAL PAPER & SITE — never copied from any reference film. 触发词：论文视频、科研宣传片、项目宣传视频、论文讲解视频、科研视频、把论文做成视频、paper video、research promo video、paper explainer video、project launch video、视频分镜、storyboard、长片分段、style lock、分段渲染。
---

# Research Explainer Video — "dual-mode editorial" research promo

Give this skill a **research work** — paper **PDF or LaTeX (one of them is enough)**, plus its **README/repo** and **website** — and it produces a finished MP4: default 1920×1080, 60 fps, 2:00–2:30 (or 90/60/30 s cuts), H.264 **High** + AAC stereo, real paper pages, real numbers, QR codes, neural narration, evolving ambient bed and designed SFX.

Engine: `assets/template/` (theme-driven HTML timeline + 18 tools, one-command runner `tools/pipeline.py`). **One command from an authored storyboard to a delivered film:** `python tools/pipeline.py full --storyboard storyboard.json` (audio → TTS → auto-fit → mix → preflight gates → render (auto chunks) → qa → deliver). Grammar notes: `references/01-video-anatomy.md` — **grammar only**. Every new project derives its own identity (palette / type / motif / props / brand / chapter words / copy) from its own paper & site: `references/06-style-direction.md` and — **for arbitrary new papers** — `references/08-paper-agnostic-understanding.md` (digest → grounded ledger → motif cast from the paper's own mechanism → correctness gates, **zero reliance on any example's assets**).

## Hard rules (do not break)

0. **Paper-agnostic, zero seed dependence (v3).** Inputs are only the user's paper (PDF **or** LaTeX — whichever they have) + README/repo + site. `paper_digest.py` accepts pdf+tex, pdf-only or tex-only (`input_mode`), OCRs scanned PDFs (`--ocr auto`), and `init_project.py --repo <checkout>` discovers paper/README/site/figures in one flag. Do **not** reuse any example's or reference project's pictures, pages, QR, palette, phrases or brand. `tools/qa_semantics.py` FAILs on any SHA-256 / dHash match with the configured seed manifest, on configured identity leftovers, on un-ledgered numbers, on >4-word voice/screen overlap, and on cast entries without a verbatim grounding quote. Builtin theme-aware motifs (`builtin:motif:flow|branch|stack|grid|lens`, `builtin:cards`) give any paper a grounded visual cast **without** image generation; generated art is optional, not required.
1. **Borrow grammar, derive identity.** Never ship the reference film's mascot, its accent palette, its taglines or its brand mark — unless the project *is* that project. Palette, type pairing, motif/hero object, props, chapter words and brand mark come from actual paper figures, venue tone, site CSS/logo and the paper's own mechanism; record provenance in `style-brief.md` + `meta.themeNote` + `meta.cast[]`. Keep any private list of the reference project's words / colours / narration lines / image hashes in `assets/template/identity_blocklist.local.json` and `assets/template/seed_manifest.local.json` (git-ignored; both shipped empty).
2. **It is a research-work promo, not a survey template.** Pick the spine for the paper type from `references/02-material-to-story.md` §3: **A** method/empirical (default, full 17-shot table) · **B** system/tool/benchmark · **C** theory/position · **D** survey · **E** negative/null result · **F** HCI/qualitative · **G** resource. Honour the **depth contract**: after one watch a viewer must restate problem → named idea → one mechanism → headline number **with its condition** → next step.
3. **Length & beats**: 150 s (±10 s); cuts on whole seconds; shot lengths ∈ {3, 5, 6, 8, 10, 11, 14} s. Skeleton: hook (0–10 s, 2-phase hero at ~6 s) → 3 pillars/assumptions (10–25 s, 5 s each) → paper identity + **scope** numbers (25–36 s; never spend the main result here) → 2–3 mechanism shots → evaluation design → results (76–123 s) → scope/limitations → callback (134–142 s) → CTA end card (142–150 s). Plan 90/60/30 s variants in `meta.cutsNote`.
4. **Dual mode is semantic**: dark = concepts, mechanisms, experiments, hero object/motif; light = paper pages, matrices, charts, gauges, results, end card. ≈ 60–65% dark / 35–40% light; light paper colour is derived, not necessarily cream.
5. **Template economy**: only the 9 built-in shot types (`hero` with 1–2 phases, `paper`, `chapter` with 1–2 phases + optional `series` tabs + node-chain `items`, `matrix` with optional `legend`, `chart`, `gauge`, `fork`, `lanes`, `outro`) and 5 transitions (`cut`, `curtain`, `flash`, `tunnel`, `whip`). One idea per shot; ≤ 1 caption bar per shot; ≤ 3 title lines; never reuse the reference's copy or chapter names.
6. **Numbers are sacred**: every on-screen number/claim needs **two** sources (prefer different artifacts: PDF table + `site/data`; `.tex` is typeset, not independent), with comparator, n, condition, uncertainty, scope and the paper's caution in `evidence-ledger.json`. Unverified → cut. Never let an image model draw plots or numbers — quantitative visuals are drawn by the engine from the ledger.
7. **Narrative rules**: narration 350 ± 25 words, ≤ 16 words/sentence, 140–150 wpm; **measure real TTS durations — never estimate**; question-openers in ≤ 6 of 17 shots (use contrast/number/imperative elsewhere), one real turn; numbers spoken in screen order; **spoken ≠ screen copy is checkable** (no verbatim n-gram > 4 words between a narration sentence and its scene copy); hedge ladder (seeds / n / CI / fairness / scope); `say` spell-outs for metrics / model names / numbers TTS mangles. Score the script with `references/07-script-rubric.md` (≥ 38/50, cold-read 4/5) before storyboard.
7b. **Audio auto-fit**: after TTS, `tools/fit_narration.py` schedules every cue `start` from measured wav durations (offset 0.24 s after scene/phase start, ≥ 0.20 s before the next pre-roll, gaps ≥ 0.45 s), raises the `rate` of an overflowing cue (≤ +20 %, re-voices only that cue via `tts_edge --only`) and re-checks the qa audio lint — never hand-tune starts. `tts_edge.py` keeps a `<wav>.json` sidecar so edited text/voice/rate is detected and re-voiced automatically (`pipeline.py` runs tts → fit → mix for you).
8. **Transitions & camera grammar**: cross-mode → `curtain`; same-mode → `flash`; **one** `tunnel` in the film (dark→light evidence chapter); same-mode pillar chain → `whip` (camera whip ±0.18/0.34 s, `whipDir`); in-shot morph via `hero.phases` / chapter phases; slow art camera (`camPan`, hero sheen, grain re-seed every frame, HUD rotation) so no scene is frozen. New scene's first readable motion lands +0.15–0.4 s after the cut.
9. **Typography contrast**: display sans 800 at 88–124 px, serif accent (bold italic or upright per pairing), mono uppercase eyebrows 17–20 px (+0.17–0.20 em). One display + one serif + one mono from the chosen recipe; inject custom fonts via `theme.fonts.faces`.
10. **Audio**: production voice via `tools/tts_edge.py` (`en-US-AvaNeural`, per-cue `rate`, staleness sidecars; or bring any 48 kHz TTS wavs; `say` is draft only); cue starts come from `tools/fit_narration.py`. Narration starts 0.15–0.55 s after its scene/phase, ends ≥ 0.15 s before the next transition pre-roll (curtain −0.32, tunnel −0.98, whip −0.18, flash −0.20); gaps 0.3–2.2 s. Ambient bed = rotating 4-chord equal-power pad + air (>2 kHz ≈ 5%), macro ride, sidechain duck under voice, blackout under SFX; 9 SFX kinds at cut points & count-ups. Master: **−14.0 LUFS integrated**, true peak ≤ **−2.2 dBTP at wav** (AAC adds ≈0.5–0.9 dB → decoded MP4 ≤ −1.0 dBTP), LRA ≤ 8, 0.4–0.6 s tail silence; end card holds to the last frame.
11. **QA gate is mandatory** (all before delivery):
    - `tools/qa_script.py` → 0 FAIL (rule-7 mechanics: words vs duration·143 wpm, sentences ≤ 16 words (FAIL > 20), question share ≤ 35 %, overall pace 135–155, articulation 155–195 wpm, coverage/gaps).
    - `tools/qa_layout.py` → **0 issues** (schema, missing assets, broken images, title >3 lines, out-of-frame, clipped, text overlap).
    - `tools/qa.py --video out/final.mp4` → **0 FAIL** (schema, transitions, narration lint, assets, QR decode, h264 **High**, 1920×1080, fps, bt709, LUFS/TP/LRA, per-scene motion gate, layout gate).
    - `tools/qa_art.py` → 0 FAIL (art resolution, left safe-zone ≤ 0.55 luminance ratio, dominant colour ΔE to `bg0`, foreign hue) — when image art is used.
    - `tools/qa_semantics.py` → 0 FAIL (optional seed SHA + 16×16 dHash quarantine ≤24/256, optional palette & identity quarantine, overclaim & anonymized gates, signed number grounding to ledger **core** numbers, arithmetic in n, chart `claimId` binding (`ours_key`/`better`/`secondary_better`/`deltaSigns`), derived `for_scene` delta-origin + `recompute` expressions, `must_show`/`hedge_words`, digest cross-check of every non-derived value against the paper full-text excerpt, cast grounding as verbatim digest substring ≥8 words, n-gram ≤ 4, optional reference-narration reuse, pronunciation hints). **qa.py invokes it automatically**; the CLI flag `--allow-reference-demo` (on qa.py / qa_semantics.py) unlocks the optional reference-project guards for that project only — storyboard flags are ignored.
    - `tools/doctor.py` → environment self-check (packages, Chrome, ffmpeg/libx264, poppler, fonts, OCR, 18/18 tool scripts; `--net` for edge-tts).
    - `tools/review_packet.py` + `references/09-review-protocol.md` → cold-read packet (3–5 viewers), second-model audit checklist, 12-case sabotage battery.
12. **Anonymity / embargo**: double-blind → strip URLs, QR codes, author names & institution marks; confirm with the user before rendering.
13. **Long films are authored in segments, rendered in chunks, stitched without style drift** (`references/10-segment-production.md`): ≥ 90 s / > 12 scenes → `acts.py split` into 4–5 acts (~30–40 s, cut at scene edges with a mode/chapter transition), author each act against ONE read-only `acts/meta.json` (theme/fonts/brand/cast/voice spec), `acts.py merge` (verifies the `style_lock` hash, seamless contiguous times, unique ids, schema) → one timeline. Render with `render.py --chunks N` (or `pipeline.py`, auto): frame-aligned chunks in parallel → `-c copy` concat → whole-film WAV muxed once (never per-chunk audio). Style is locked by the single theme object + single timeline, not by prompting.

## Deliverables layout (per video project)

```
<project>/
  style-brief.md          evidence-ledger.json      script.md
  storyboard.json         assets/ (hero, props, paper_page*, qr_*)
  audio/ (narr_XX.wav, final_mix.wav, stem_*.wav)   out/<name>.mp4  poster.jpg  qa/*.jpg|txt
```
All tools resolve `assets/` and `audio/` **next to storyboard.json** via an isolated per-run workspace (skill dir stays read-only; parallel segment renders are safe).

## Workflow (run in order; skip nothing)

### 0. Setup (once per machine)
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install playwright pillow numpy imageio-ffmpeg edge-tts jsonschema opencv-python-headless "qrcode[pil]"
# Chrome is used via channel="chrome"; imageio-ffmpeg ships a static ffmpeg 9 with libx264 + aac (H.264 High);
# optional: brew install ffmpeg
```

### 0b. Environment check (first run on a machine)
```bash
python tools/doctor.py            # packages / Chrome / ffmpeg(libx264) / poppler / fonts / OCR / tool scripts; add --net to test edge-tts
```
Missing item → install hint is printed (e.g. `pip install imageio-ffmpeg rapidocr_onnxruntime jsonschema opencv-python-headless "qrcode[pil]"`).

### 1. Intake — new-paper quickstart (no seed assets)
```bash
# A) you have the repo checkout (+ website) — one flag discovers paper (PDF or .tex), README, site css/html and figures:
python tools/init_project.py --dir ../paperx --short-name "PaperX" --repo ../PaperX-repo --brand PX --brand-sub "SHORT TAGLINE"
# B) explicit files — PDF or LaTeX, whichever you have (tex-only and pdf-only are both first-class; `--tex` accepts main.tex):
python tools/init_project.py --dir ../paperx --short-name "PaperX" --tex paper/main.tex --readme README.md \
    --site site/index.html --images figs/fig1.png --brand PX --brand-sub "SHORT TAGLINE"
#    scanned PDF → paper_digest --ocr auto (RapidOCR fallback); double-blind → --anonymized scrubs links/handles/emails.
#    explicit flags override --repo discovery; authors + affiliations are parsed from \author blocks (LaTeX-only mode).
```
`init_project.py` copies inputs, runs `paper_digest.py` (PDF pages and/or LaTeX body → `paper-digest.json/md`: verbatim abstract, authors/affiliations, sections, 60 candidate number sentences with PDF page, captions, LaTeX newcommands, README excerpt, site colour tokens, `input_mode: pdf+tex|pdf|tex`) and `style_extract.py` (theme + WCAG contrast), then writes `style-brief.md`, `evidence-ledger.json` (empty), `script.md`, and a **valid 8 s starter `storyboard.json`** using a `builtin:motif` + extracted theme — it renders immediately without any image asset. Read `paper-digest.md` (abstract → captions → number sentences) and follow `references/08` §2–3. `pdftoppm -f 1 -l 1 -r 150 -png paperx/inputs/paper.pdf paperx/assets/paper_page1` for real pages (title + Fig. 1 page); `pdfimages -png` for figures; inspect site data/logo; screenshot the live UI if useful.

### 2. Evidence ledger → `evidence-ledger.json`
Prompt **P1**. 6–9 claims with `claim_type, value, unit, comparator, n, condition, direction, uncertainty, scope, screen_copy, spoken, say, source_1, source_2, source_2_kind, visual_kind, before_label/after_label, caution`.

### 3. Style direction → `style-brief.md` + `meta.theme`
Read `references/06-style-direction.md`, run prompt **P0**; extract colours from the actual visuals:
```bash
python tools/style_extract.py --images assets/fig-000.png assets/paper_page1-01.png --css ../site/index.html --out theme.extracted.json
#   review tokens + printed WCAG contrast report, edit style-brief.md, then inject:
python tools/style_extract.py --images assets/fig-000.png --css ../site/index.html --apply storyboard.json --out-storyboard storyboard.json
```
Decide dual-mode metaphor, **visual cast** (1 hero object/mascot + 3–4 props + one [LOCK] material/light/stage sentence), typography pairing, brand monogram, chapter words from the paper's own sections. Record forbidden leftover list in `style-brief.md` (or point to your private identity blocklist).

### 4. Story spine + narration → `script.md`
Pick spine A–G (`02` §3). Prompt **P2**. Honour narration rules (rule 7), the n-gram rule, hedge ladder, cuts variants. Score with `references/07-script-rubric.md` (≥ 38/50; cold-read protocol in §B).

### 5. Storyboard → `storyboard.json`
Schema: `assets/storyboard.schema.json`; working field reference: `assets/template/storyboard.demo.json` (21 s neutral starter: hero + 2 chapters + outro, builtin motifs, default theme, 3 cues) and `assets/template/storyboard.templates.test.json` (9-template regression fixture, 67 s: hero with subtitle + wires, paper with watermark + superscript authors, chapter with series tabs, matrix, chart, gauge with note, fork with captions[], lanes with axis, outro with affiliations + legend).
- `meta`: `duration`, `brand`, `brandSub`, `theme{dark,light,chips,fx,fonts{...,faces[]}}`, `themeNote`, `cutsNote`, `project{title,venue,anonymized}`, `cast[{id,role,source,grounding,asset}]`, `referenceDemo` (true ONLY for the reference project the optional private guards belong to).
- `hero`: `art`, `phases[{at,eyebrow,title,subtitle,keywords|wires,footnote}]` (2-phase morph) or `title/keywords/footnote`, `topLogos[{mark|img,name,sub}]`, `chrome:false`. `wires:[{l,c}]` (2–4 items) draws branch connectors from the subject to labelled endpoints on the right and replaces that phase's keyword row (use it for hero art with the subject on the right).
- `paper`: `eyebrow,title,authors[],stats[{v,l,c}],statsAt,pages[],pageLayout[{x,y,r,z}]`, optional `watermark` (big faint serif numeral, e.g. `"02"`). Author names in `paper.authors` / `outro.authors` accept superscript markers: `"Name^{1,2}"` → Name<sup>1,2</sup> (authors are laid out with gaps, no slashes).
- `chapter`: `accent`, `art` (image, `builtin:cards`, or `builtin:motif:flow|branch|stack|grid|lens`), `camPan:[dx,dy]`, `series{index,labels}`, `phases[{at,eyebrow,title,subtitle,subColor,items[{eyebrow,text,c}],itemsAt}]`, `caption`, `captionAt`.
- `matrix`: `columns[≤7]`, `rows[{label,cells}]` (free 1–2 letter codes or `"-"`), `legend[{code,label}]`, `focus{at,row,q,title,sub}`, `note`.
- `chart`: `rows[{key,label,sub,steps,passes,color,decimals,at}]` (set `decimals` for non-integer values), `scaleMax`, `delta{at,label,values[2]}`, `meta[]`, `headers[3]`.
- `gauge`: `gauge{from,to,max,at,dur,note}`, `stat{label,from,to,unit,at,dur}`, `ci{at,text,from,to}`, `caption`, `captionAt`, `footnote` (`note` = short caption inside the ring under the ratio; the unit renders inline with the big stat).
- `fork`: `title,subtitle,startLabel,startSub,branches[{label,sub,color}],drawAt,caption,captionAt` or `captions:[{at,text}]` for two beat captions (label field is **startLabel**, not `start`).
- `lanes`: `title,subtitle,lanes[{label,color,at,steps[{l,sub,at}]}],caption,captionAt` or `captions:[{at,text}]`; optional `axis:{start,end}` draws the start / deadline rules, their top labels and ring end-points.
- `outro`: `title,subtitle,authors[],qr[{img,label,sub}],footer[{mark|logo,name,sub}]`, optional `affiliations[]` + `legend[]` (e.g. `"Equal contribution"`, `"Corresponding author"`) under the authors (`qr` is required by the schema — generate a QR into `assets/` with `qrcode`).
- `audio`: `narration[{start,file,text,voice,rate,pitch}]`, `sfx[{t,type∈tunnel|curtain|flash|whoosh|riser|impact|pop|tick|subdrop,gain}]`, `bed` (`"synth"` or stereo wav), `bedGainDb`, `sfxGain`, `targetLufs:-14`, `truePeakDb:-2.2`, `edgeVoice`, `edgeRate`.
- Transitions: `trans ∈ cut|curtain|flash|tunnel|whip`, `whipDir:"left"|"right"`.

### 5b. Long films (≥ 90 s / > 12 scenes) — acts + style lock
Do not author 15 scenes in one pass. Split, author act by act, merge — `references/10-segment-production.md`:
```bash
python tools/acts.py split --storyboard storyboard.json --n 4 --out-dir acts      # meta.json + act01..04.json (style_lock inside each)
python tools/acts.py lock  --meta acts/meta.json                                  # current lock + covered fields
#   author actNN.json = {"act":N,"title":"…","style_lock":"v1:…","scenes":[…]} (+ P3b in references/04); never add meta/audio to an act
python tools/acts.py merge --meta acts/meta.json --acts acts/act*.json --out storyboard.json   # lock, seams (≤1 ms), ids, schema → qa/style_lock.json
```
The lock covers `meta` {title, brand, brandSub, width, height, fps, theme, fonts, project, cast, referenceDemo} + audio style
{edgeVoice, edgeRate, bed, bedGainDb, sfxGain, targetLufs, truePeakDb}. Split only at scene edges with a `curtain/flash/whip/tunnel`;
declare the seam transition and who owns the single `tunnel` in the act plan.

### 6. Assets (from the actual paper, in priority order)
1. Real paper pages & figures or site UI screenshots (redraw charts in HTML; label `FIG. N` / `TAB. N` in copy, never bake into pictures).
2. Generated **motif cast** via prompt **P4**: cast sheet first → hero + 3–4 props with the same `[LOCK]` sentence; `[SAFE ZONE]` left 45% dark & empty; `[NEGATIVE]` no text/letters/logos/HUD rings/UI/borders; `aspect_ratio:"16:9"`, `resolution:"2K"`. Run `python tools/qa_art.py --storyboard storyboard.json` (safe-zone ratio ≤ 0.55, dominant ΔE to `bg0`). Reusing art under a new theme → prompt **P7** re-grade or expect `qa_art` WARN/FAIL.
3. Procedural: `builtin:cards`, HUD, charts, matrix, QR (`qrcode`), all text.

### 7. TTS + audio
```bash
python tools/tts_edge.py --storyboard storyboard.json --voice en-US-AvaNeural            # fills missing wavs; re-voices stale text/voice/rate (sidecar); --force = all
python tools/fit_narration.py --storyboard storyboard.json                              # auto-schedules cue starts from measured durations; auto-rate + re-voice if over budget
python tools/make_audio.py --storyboard storyboard.json --out audio/final_mix.wav --stems
#   or one command for all three (and the rest of the pipeline): python tools/pipeline.py full --storyboard storyboard.json
```
`make_audio.py` v2: trims/HP/fades narration; 4-chord equal-power ambient bed with air + macro ride + sidechain duck + SFX blackout; 9 SFX; tanh crest control; measured `ebur128` loop to −14 LUFS with TP cap −2.2 dBTP (wav). `--resay` = macOS say draft only. `--stems` writes `stem_voice/bed/sfx.wav`.

### 8. Visual iteration, layout gate, render
```bash
python tools/snap.py --storyboard storyboard.json --times 2.5,8.0,12.2,16.0,19.5 --cols 5 --width 480 --out qa/snap.jpg
python tools/qa_layout.py --storyboard storyboard.json --every 1.0 --out qa/layout.txt        # must be 0 issues
python tools/render.py --storyboard storyboard.json --out out/final.mp4 --audio audio/final_mix.wav --fps 60 --crf 14
# long film → parallel chunks, lossless concat, whole-film audio muxed once (frame-identical to a single pass):
python tools/render.py --storyboard storyboard.json --out out/final.mp4 --audio audio/final_mix.wav --chunks 4 --jobs 3
# quick single-scene preview: --start 36 --end 46 --fps 30
```
Requires `playwright` + Chrome; `imageio-ffmpeg` gives libx264 → H.264 **High** with bt709 tags. Capture ≈ 24–27 fps per Chrome on an M-series Mac → 150 s ≈ 6–8 min single pass; chunked (`--chunks`/`--jobs`) ≈ 1.7–1.9× faster wall-clock (verified frame-identical). Audio `-ss` follows `--start` automatically.

### 9. QA + delivery
```bash
python tools/qa.py --storyboard storyboard.json --video out/final.mp4 --fps 60      # 0 FAIL required (lint, container, LUFS, motion, layout, QR)
ffmpeg -ss 2.6 -i out/final.mp4 -frames:v 1 poster.jpg                              # or use imageio-ffmpeg binary
# one-command runner (same tools, stage banners, stops on first failure):
python tools/pipeline.py full --storyboard storyboard.json --out out/final.mp4     # audio(tts→fit→mix) → preflight(script+layout+semantics+art) → render(auto chunks) → qa → deliver
python tools/pipeline.py preflight --storyboard storyboard.json                    # or single stages: audio | preflight | render | qa | deliver | doctor
python tools/pipeline.py full --storyboard storyboard.json --merge-acts           # long film: merge acts/ (style lock) first, then the same pipeline
```
Walk a 12–16 frame contact sheet; decode QR; confirm `style-brief.md`, rubric score, `meta.theme` is the paper's own (not the engine fallback / any reference palette); deliver `out/final.mp4`, `poster.jpg`, `storyboard.json`, `script.md`, `evidence-ledger.json`, `style-brief.md`, `qa/`.

## Reference cheat-sheet (grammar only — theme overrides every colour)

- Neutral engine defaults (fallback when `meta.theme` is absent): dark `#0f141b→#26384a` radial, ink `#f3f1ea`, accents `#7cc4ff/#ffb27c/#ff8a8a`, muted `#9aa7b8`; light paper `#f4f2ec` + washes, ink `#141a24`, accents `#1f5f8b/#b0622a/#b0413e`, navy bar `#141d2c`. Replace them via `meta.theme` with tokens extracted from THIS paper.
- Chrome: 96 px margins; header brand left + `NN / CHAPTER` right; bottom ruler progress bar (hidden on outro).
- Motion: word rise (0→1, y 26→0, blur 10→0; 0.55 s, stagger 0.065–0.075 s); bars/counters/arcs easeInOut; rows 0.085 s; ambient float ±6–7 px, HUD 3/2/10.5 °/s, push 1.06→1.03, grain re-seed per frame.
- Transitions: curtain `[b−0.32, b+0.24]` (2.55-screen band, −12°, full cover ≈0.2 s); flash `b±0.2`; tunnel `[b−0.98, b+0.42]`; whip `[b−0.18, b+0.34]`; hero phases morph.
- Sound: calm neural voice around 140–150 wpm overall, question-light copy, 0.3–2.2 s pauses, whoosh/tick at cuts & count-ups, −14 LUFS, −2.2 dBTP wav, holds to last frame.

## Files in this skill
- `references/01-video-anatomy.md` — reference grammar notes: transition timings, shot-rhythm alphabet, dual-mode share, sound & loudness spec, deterministic-render stack.
- `references/02-material-to-story.md` — intake, ledger fields, spines A–G tables, depth contract, narration/copy rules, cut variants.
- `references/03-design-system.md` — tokens, `meta.theme` mapping, typography, grid, 9 templates, motion, transitions, audio spec.
- `references/04-prompt-pack.md` — P0 style brief · P1 ledger · P2 script (+rubric gates) · P3 storyboard JSON · P3b act storyboard · P4 motif cast `[LOCK]/[SUBJECT]/[SAFE ZONE]/[NEGATIVE]` · P5 motion · P6 QA reviewer (+cold read) · P7 re-grade · mega prompt.
- `references/05-pipeline-and-qa.md` — setup, commands, TTS/ffmpeg notes, layout traps, QA checklist, validation logs.
- `references/06-style-direction.md` — deriving palette/type/motif/assets from the actual paper/site (borrow grammar, never identity).
- `references/07-script-rubric.md` — 10-item rubric (≥38/50), cold-read protocol, auto-checks, sign-off block.
- `assets/storyboard.schema.json` — full JSON schema (phases, whip, series, legend, fonts.faces, audio v2).
- `assets/template/` — `index.html`, `engine.css`, `engine.js`, `fonts/Inter.ttf`, `storyboard.demo.json` (21 s neutral starter demo), `storyboard.templates.test.json` (9-template regression fixture, 67 s), `assets/fixture_page.png` (dummy page for that fixture), `evidence-ledger.json` (demo ledger), `seed_manifest.json` + `identity_blocklist.json` (empty optional guards; optional `.local.json` overlays are git-ignored), `assets/qr_repo.png` (demo QR), `tools/` (18 scripts).
- `references/08-paper-agnostic-understanding.md` — **new paper, zero seed assets**: digest → ledger → motif cast from the paper's mechanism, builtin motif table, correctness contract, zero-asset quickstart, gates vs human review, third-party PDF-only 150 s proof.
- `references/09-review-protocol.md` — cold-read protocol (LLM-proxy vs human labels), second-model audit checklist, 12-case sabotage battery, sign-off block; log for the SoftLimb film.
- `references/10-segment-production.md` — **long films**: when to split, act plan, `style_lock` fields & merge gates, act authoring protocol, chunked render (`--chunks/--jobs`, plan, concat, verification, determinism flags), measured numbers, failure playbook, limits.
- `assets/template/tools/` — `paper_digest` · `init_project` · `style_extract` · `tts_edge` · `fit_narration` · `make_audio` · `qa_script` · `qa_layout` · `qa_semantics` · `qa_art` · `qa` · `snap` · `review_packet` · `render` (chunks) · `acts` (split/lock/merge) · `pipeline` (audio|preflight|render|qa|deliver|full|doctor) · `doctor` · `_workspace`.
- `examples/softlimb-150s/` — **third-party PDF-only 150 s proof** (arXiv:2612.25893; not the author's own work; 15 scenes, 30 cues, generated hero + motifs + real pages/figures, palette from the paper's figures; final file produced by `pipeline.py full` with auto 5 chunks: 179.9 s wall vs 350 s, qa 0 FAIL 1 WARN 23 PASS): `storyboard.json`, `acts/` (meta.json + act01–04.json, style_lock `v1:3a26ef81410a5ce0`), `qa/style_lock.json`, `qa/pipeline_full_chunked.log`, `evidence-ledger.json`, `paper-digest.md`, `style-brief.md`, `script.md`, `out/softlimb_150s.mp4` (High, 60 fps, −14 LUFS), `poster.jpg`, `snap_all.jpg`. Third-party paper inputs/figures are not redistributed.
