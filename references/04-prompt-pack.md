# 04 · Prompt pack (copy-paste)

Feed prompts **in order** with only the listed files as context. Ask the model to output files (JSON/Markdown), not prose. Replace `<...>` placeholders. P0 derives the *identity* (palette/type/motif/assets) from the actual paper; P1–P3 build the facts & timeline; P4–P5 create the motif art; P6 reviews. The reference film is a **grammar reference only** — never copy its mint palette, robot or copy unless the project is that project.

## P0 · Style direction brief (identity of THIS paper)

```
You are the art director for a 150 s research promo about THIS work. Inputs: <paper.pdf>, <teaser/fig1.png>, <site/index.html + CSS>, <logo>.
Borrow only the GRAMMAR of the dual-mode editorial style (dark cinematic concept mode + light paper evidence mode, big condensed-free display sans,
serif accent words, mono eyebrows, HUD geometry, 9 shot templates) — NEVER its palette, mascot or copy.
Return a Markdown style-brief.md with:
1) Pitch: one sentence (what changed vs prior work).
2) Dual-mode metaphor: what dark mode shows, what light mode shows for THIS work.
3) Palette anchors extracted from the actual figures/site CSS (list hex + where each comes from): 3 meaning-assigned accents (primary / secondary / contrast),
   dark background family (deep, glow), light paper family (bg, washes, ink). Check contrast: ink on dark ≥10:1, ink on paper ≥9:1, accents ≥4.5:1 on both.
4) Type pairing from one of: Editorial tech (Inter + Charter italic + IBM Plex Mono) / Humanist warm (Sora/Public Sans + Source Serif upright + mono) /
   Geometric bold (Space Grotesk/Outfit + Fraunces/Newsreader + JetBrains Mono) / Condensed editorial (Barlow Semi Condensed + Newsreader + mono).
5) Motif / visual cast derived from THIS paper's mechanism: 1 hero object or mascot + 3–4 props + ONE shared material/light/stage/camera sentence.
   Example: "a checkpoint decision" → robot at a gate; "depth uncertainty" → sensor cube + point-cloud slices; "retrieval" → index cards + magnifier.
6) Brand monogram (2–6 chars), chapter words taken from the paper's own sections, affiliations.
7) Forbidden leftovers list (must not appear: the reference film's mascot, its accent palette, its taglines, its brand mark — if you keep a private identity blocklist, point to it; otherwise write the list here).
8) Asset list with filenames (hero, 3 props, 2 real PDF pages, 2 QR PNGs) and, for generated art, the exact English prompt blocks.
```


## P1 · Evidence ledger (paper + site + repo → claims JSON)

```
You are a research-communication editor. Inputs: <paper-digest.md> (produced by tools/paper_digest.py — verbatim abstract, section list,
figure/table captions, candidate number sentences WITH PDF PAGE), <paper.pdf>, <main.tex>, <site/data/*.json>, <README>.
Extract every hard number, comparison and design claim that could be shown on screen as a 2–3 minute film.
For EVERY claim copy the supporting quote verbatim from paper-digest.md / a caption / the abstract (never paraphrase numbers).
Return JSON: {"claims":[{"id","value","unit","screen_copy","spoken","source_1","source_2","visual_kind","caution"}]}
Rules:
- visual_kind ∈ {stat3, matrix, bar_delta, gauge, fork, lanes, chain}.
- Every claim needs TWO independent sources (e.g., PDF page/table + main.tex line, or PDF + site/data JSON). If not → "verified": false and exclude it from screen_copy.
- Include the paper's own caveat in "caution" when the claim is causal or comparative.
- Pick at most 9 claims: one triple-stat, one matrix, one bar+delta pair, one paired gauge (ratio+mean+CI), plus qualitative design claims.
- Distinguish primary protocol vs exploratory / ablation numbers in `condition`; derived deltas get their OWN claim (value + "computed from Cn").
- Never invent, round, or convert units. Output JSON only.
```

## P2 · Story spine + narration + screen copy

```
Using the verified claims JSON and style-brief.md, write the film script for a 150 s research promo (NOT a generic survey template).
First pick the spine by paper type and state why: A method/empirical (default) · B system/tool/dataset · C theory/position · D survey.
All spines share: hook 0–10 s (tension/question + 3 pillars or actions) → 3 pillars 10–25 s (5 s each) → identity + 3 scale numbers 25–36 s
(paper pages) → 2–3 mechanism shots 36–56 s (2-phase chapter / matrix / lanes / UI shot) → evaluation design 56–76 s (fork/lanes) →
results 76–123 s (bar+delta chart, gauge, ablation) → scope/limitations 123–134 s (lanes, in-shot swap allowed) → callback 134–142 s
(hero object returns, one-line takeaway) → CTA end card 142–150 s.
Alternate dark (concept/mechanism) and light (paper/data/result) shots; each shot ≤ 14 s; cuts on whole seconds; one idea per shot.
Deliver a Markdown file:
1) NARRATION: 350±25 words, each sentence ≤16 words on its own line, tension/question-first, concrete mechanism verbs, zero hype adjectives.
   Numbers appear in the same order they animate on screen; include the paper's own hedge. Spoken text must NOT be a verbatim copy of screen copy.
2) SCREEN COPY per shot: title runs (mark serif accent words with [SERIF] ... [/SERIF]), subtitle, bullets, caption bar (≤14 words,
   one design insight or hedge per shot); chapter words come from style-brief.md, not from another paper.
3) EVIDENCE TABLE: map every number in the script to claim id + source_1/source_2 (mark typeset-only sources).
4) TTS LIST: the narration split into single-sentence wav items with TTS voice/rate; do NOT estimate durations — synthesize with
   tools/tts_edge.py and schedule from measured wav durations (qa.py audio lint enforces the windows).
Quality gates before storyboard: ≤6 question-opener shots out of 17; no verbatim >4-word n-gram between voice and on-screen copy;
include one turn; one mechanism shot must show a concrete operation; hedges follow the ladder (seeds / n / CI / fairness / scope);
score against references/07-script-rubric.md (≥38/50) before P3.
```

## P3 · Storyboard JSON

```
Convert the approved script into storyboard JSON that validates against this schema: <paste assets/storyboard.schema.json>.
Rules:
- Start from meta: duration, brand + brandSub from style-brief.md, theme (tokens from style-brief / style_extract.py), themeNote (provenance).
- Use only types: hero, paper, chapter, matrix, chart, gauge, fork, lanes, outro.
- mode: dark for concepts/mechanisms/hero object, light for paper/matrix/chart/gauge/outro.
- trans: first scene "cut"; cross-mode change → "curtain"; same-mode change → "flash"; exactly ONE "tunnel" at the dark→light evidence chapter;
  any additional dark→light later uses "curtain". Cuts on whole seconds; durations ∈ {5,8,10,11,14}.
- Titles must NOT reuse the reference film's wording; chapter labels = this paper's own section words.
- Put animation timings ("at", "statsAt", "drawAt", "captionAt", item at times) so each element appears when its words are spoken.
- matrix: ≤19 rows, ≤7 columns, cells from {T,C,S,A,E,H,V,X} separated by spaces or "-"; adapt column names to this paper's taxonomy.
- chart: steps/passes are exact numbers from the ledger; set scaleMax; delta.values are exact strings with sign.
- hero may carry `phases` (2 copies, at 0 and ~6 s); 3-part series chapters add `series:{index,labels:["01","02","03"]}`;
  same-mode pillar transitions use `trans:"whip"` (with `whipDir`); `art` images accept `camPan:[dx,dy]`.
- matrix codes are free 1–2 letters — add `legend:[{code,label}]` whenever they are not self-explanatory.
- optional craft: hero phase 2 may use `wires:[{l,c}]` (branch connectors to labelled endpoints, replaces that phase's keyword row; needs art with the subject on the right) and any phase may carry a `subtitle`; paper may carry a `watermark` numeral; authors accept `"Name^{1,2}"` superscripts; gauge may carry `gauge.note`; fork / lanes accept `captions:[{at,text}]` for two-beat captions; lanes accepts `axis:{start,end}`; outro accepts `affiliations[]` + `legend[]`.
- audio: one narration cue per sentence with voice/rate; start times from measured TTS durations; sentence must end ≥0.15 s before the
  next transition pre-roll (curtain −0.32 s, tunnel −0.98 s, whip −0.18 s, flash −0.20 s).
- Return the JSON in a single code block. Do not append commentary to the JSON; if unsure about a field, still output valid JSON and list
  uncertainties in one separate sentence after the block.
```

## P3b · Act storyboard JSON (long films — one act at a time; full protocol in `references/10-segment-production.md`)

```
You are authoring ONE act of a longer film. Inputs: acts/meta.json (READ-ONLY: theme, fonts, brand, cast, audio style — never repeat or change them),
the act plan row (scene ids, time window, entry transition, expected outgoing transition, narration sentences, ledger claims), the schema.
Return exactly one act file:
{"act": N, "title": "<time window · beat>", "style_lock": "<copy exactly from `acts.py lock --meta acts/meta.json`>", "scenes": [ ... ]}

Rules:
- No `meta` / `audio` keys and no style anywhere in the act. If the beat needs a different colour, font, cast entry or voice, say so in one
  sentence after the JSON — do not change it (merge rejects a mismatched style_lock anyway).
- First scene starts exactly at the act window start, last ends exactly at the window end; each following scene starts where the previous ends.
  Use the durations from the plan; chapter labels continue monotonically; scene ids never collide with other acts.
- Scene `trans` is what happens AT that scene's start. The first scene uses the entry transition fixed in the plan (cut for act 1);
  the last scene must leave the seam to the next act as planned (do not invent transitions after the last scene).
- Do NOT write narration or sfx cues in the act — they are scheduled once in meta.json after merge/TTS measurement.
- Same schema fields as P3 for every scene body (phases, items, series, chart rows, matrix cells, legend…); numbers only from the ledger claims given.
- After writing: `python tools/acts.py merge --meta acts/meta.json --acts acts/act01.json … --out storyboard.json` must pass with zero errors.
```

## P4 · Motif / hero art sheet (ImageGen / any still model) — subject from the paper, mood from the style brief

Template (fill `[SUBJECT]` from the paper's mechanism, `[PALETTE]` from `meta.theme.dark`, `[SHARED]` identical across all calls):
```
[SHARED] Premium cinematic 3D render, 16:9 wide composition, subject on the right third of the frame standing on a glowing circular
stage; [PALETTE] deep dark background (same hue as the theme's dark bg) fading to near-black on the LEFT half (empty for text overlay);
tiny soft particles, thin concentric HUD rings and tick marks behind the subject, light volumetric haze, glow under the stage;
soft studio key light from upper-left, gentle rim light, shallow depth of field, crisp detail. No text, no letters, no numbers, no logos, no watermark.
[SUBJECT] [one concrete object or mascot that embodies THIS paper's mechanism — e.g. a cream ceramic robot at a checkpoint gate;
a glass sensor cube emitting layered depth-frame slices; a tray of index cards fanned by a retrieval arm; a brushed-metal cache tower on a platter]
```
Production prompt contract (use this order in every call):

```
[LOCK]      Premium cinematic 3D render, 16:9, subject on the right third standing on a glowing circular stage;
            deep dark background [THEME.dark.bg0] fading to near-black on the LEFT half (empty for text);
            tiny soft particles, light volumetric haze, glow under the stage; soft key light upper-left, rim light,
            shallow depth of field, crisp detail. One material family + one light direction across ALL assets.
[SUBJECT]   one concrete object/mascot from THIS paper's mechanism (hero) or a supporting prop (3–4 props).
[SAFE ZONE] subject centroid at 64–72% of width, 22–80% of height; right 18% unoccupied; left 45% empty (luminance ≤ 55% of right).
[NEGATIVE]  no text, no letters, no numbers, no logos, no watermark, no HUD rings, no UI, no border, no frame,
            no extra limbs, no bright left half, no flat lighting, no split-tone seam.
```
- **Do not bake HUD rings / UI frames into the image** — the engine draws vector HUD rings (`hudSVG`) that rotate and re-theme; baked
  rings create double-ring clashes and never follow `meta.theme`.
- **First ask whether generation is needed at all.** For abstract mechanisms (branch/commit, pipeline/rollout, layers, benchmark grid,
  probe/verify) use the theme-aware builtin motifs (`builtin:motif:flow|branch|stack|grid|lens`, `builtin:cards`) + real paper pages;
  zero assets, zero hallucination risk. Generate art only for a concrete object the paper itself shows/implements.
- Generate a **cast sheet first** (hero + props in one frame, same [LOCK]) and reuse it as reference image (`--ref`/`images:[cast_sheet]`)
  for every individual asset to keep the world coherent.
- Call 4–5 times with the same `[LOCK]`+`[PALETTE]`: `hero.*`, `prop_a.*`, `prop_b.*`, `prop_c.*`. `aspect_ratio:"16:9"`, `resolution:"2K"`
  (exact 1920×1080 may be rejected). Run `python tools/qa_art.py --storyboard storyboard.json` afterwards: it checks resolution,
  left-safe-zone luminance ratio (≤0.55), dominant-colour ΔE to `theme.dark.bg0`, and foreign-hue warnings.
- **Recolour for a new theme** (P7): if a theme is applied to existing art, run an edit/re-generate prompt — "re-grade the image so shadows
  become [bg0], mid-tones [mid], glow highlights [accent1]; keep composition, material, light direction; no new objects, no text" — or
  apply an accent-tint overlay in CSS. `qa_art.py` flags a bitmap that no longer matches `bg0` (ΔE > 26 WARN, > 48 FAIL).
- If the paper/site already owns strong visuals (teaser renders, UI screenshots), use those first — redraw charts in HTML, never let an
  image model draw plots or numbers.

## P5 · Optional motion / camera clip (VideoGen or image-to-video)

```
Animate <assets/hero.png>: the hero object idles gently (micro-motion consistent with its form — a mascot tilts its head/blinks, a cube slowly
rotates, a stack breathes); HUD rings rotate slowly; particles drift; subtle camera push-in. Keep composition, colours, text-free layout and
lighting identical; no new objects, no text, no logo, no morphing. Duration 5 s, seamless loop, 16:9.
```
Use sparingly (hero + callback). If video generation is unavailable, the engine's drift/float/HUD rotation already supplies ambient life.

## P6 · QA reviewer (paste video facts + contact sheet)

```
You are a strict video QA reviewer. Inputs: storyboard.json, evidence-ledger.json, the rendered contact sheet, QA output of tools/qa.py.
Check and report PASS/FAIL per item with evidence:
1) every on-screen number exists in the ledger with 2 sources; units/signs correct;
2) on-screen copy is not verbatim narration; each shot has one idea and ≤1 caption bar;
3) no text overflow / overlap / >3 title lines; margins ≥80 px to hero art;
4) transition grammar: one tunnel only; curtain only across modes; cuts on whole seconds;
5) audio: narration inside its scene, mean −16…−14 dBFS, peak ≤ −1.5 dBFS, tail silence 0.4–0.6 s;
6) end card holds to the last frame; QR codes decode.
7) style fidelity: meta.theme applied to both modes; accents/ink hold contrast; nothing left over from the reference film
   (the reference film's mascot, its colour trio, its taglines, its monogram, its chapter names) unless this IS the reference project;
   motif appears in ≥3 shots and matches the paper's mechanism; real figures/pages used (no fake plots);
   art passes qa_art (safe zone, dominant colour ≈ bg0) and has no baked HUD rings.
8) script rubric: score references/07-script-rubric.md (≥38/50) and simulate the cold-read questions (problem / named idea / mechanism /
   main number WITH its condition / next step). A first-time viewer who cannot restate the number with its condition = FAIL on depth.
Output a numbered fix list ordered by severity. Do not praise.
```

## P7 · Re-grade existing art to a new theme (only when reusing images across themes)

```
Edit <assets/hero.png>: re-grade colours only — deep shadows -> [theme.dark.bg0], mid-tones -> [theme.dark.mid],
glow/highlights -> [theme.dark.accent1], secondary warm accents -> [theme.dark.accent2]. Keep composition, subject geometry,
materials, light direction and the empty dark left half identical. No new objects, no text, no HUD rings, no watermark.
```

## One-shot mega prompt (for strong agents with file access)

```
You are the director-editor of a 150 s research promo in the dual-mode editorial style (dark cinematic concept mode + light paper evidence mode).
Inputs: <paper.pdf>, <main.tex>, <site/>, <repo>. Tools/template: <path to skill assets/template>.
Borrow only the GRAMMAR of the reference style — palette, typography pairing, motif/mascot, props, brand, chapter words and story spine must be
derived from THIS paper/site (never copy the reference film's palette, mascot or copy).
Steps: (0) P0 → style-brief.md; run tools/style_extract.py on real figures/site CSS, review tokens, inject meta.theme;
(1) run P1 → evidence-ledger.json; (2) pick the spine for the paper type and run P2 → script.md; (3) TTS each sentence and measure durations;
(4) P3 → storyboard.json (score script with 07-script-rubric first: ≥38/50); (5) generate the motif cast with P4 (cast sheet first, then
hero + 3 props; [LOCK]/[SUBJECT]/[SAFE ZONE]/[NEGATIVE]; no baked HUD rings; run qa_art.py), render 2 real PDF pages with pdftoppm (150 dpi),
generate QR pngs for the paper/site and repo;
(6) write narration cues, run python tools/tts_edge.py --storyboard storyboard.json --voice en-US-AvaNeural --force (or drop real TTS
wavs), adjust starts from measured durations, then python tools/make_audio.py --storyboard storyboard.json --out audio/final_mix.wav --stems;
(7) python tools/snap.py at 12–16 key times + python tools/qa_layout.py (0 issues), then python tools/render.py --storyboard storyboard.json
--out out/final.mp4 --audio audio/final_mix.wav --fps 60 --crf 14; (8) python tools/qa.py --storyboard storyboard.json --video out/final.mp4
until 0 FAIL 0 WARN; (9) deliver out/final.mp4, poster.jpg, script.md, evidence-ledger.json, storyboard.json, style-brief.md.
Hard rules: every number 2 sources; copy ≠ narration; 9 templates only; one tunnel; cuts on whole seconds; dark=concept light=data;
no fade-to-black on end card; no reference-project leftovers; if double-blind, remove repo/site QR and ask before rendering.
```
