# 06 · Style direction: derive palette, type, motif and assets from the actual paper

> **Rule zero — borrow the grammar, never the identity.** A reference film gives you *how* a research promo moves (pacing, dual-mode contrast, 9 templates, transition logic, audio structure, typographic hierarchy). Its **palette, its mascot, its copy, its chapter names and its brand belong to the project it was made for**. A video for another paper must look like *that paper's* project, not like a re-skin of the reference. If the user explicitly asks to reproduce the reference look for the reference project itself, fine — then (and only then) pass that project's own theme and pass `--allow-reference-demo` to the semantic gate. This repository ships neutral fallback tokens only; any private list of the reference project's words, colours, narration and asset hashes belongs in the git-ignored `*.local.json` overlays.

## 1. What is borrowed vs what is derived

| Borrowed (grammar) | Derived per project (identity) |
|---|---|
| 150 s beat map, whole-second cuts, shot lengths {5,8,10,11,14} s | Story spine chosen for the paper type (see `02-material-to-story.md`) |
| Dual-mode logic: dark = concept/mechanism, light = paper/evidence/results | What the two modes *look like*: palette, washes, texture, paper tone |
| 9 shot templates (`hero`, `chapter`, `paper`, `matrix`, `chart`, `gauge`, `fork`, `lanes`, `outro`) | The **motif system**: hero object / mascot, 3–4 props, backdrop, recurring diagram shapes |
| Transition grammar (curtain / flash / one tunnel / camera whip / in-shot morph) | Curtain stripe colour, flash tint, tunnel palette, camera style |
| Type hierarchy (display sans + serif accent + mono eyebrows) | Font families & pairing, weights, accent-word language |
| Audio structure (143 wpm voice, question-first, pad + SFX at cuts) | Voice gender/age/accent fitting the lab & audience, music key/mood |
| Chrome (header, ruler, caption bars) | Brand monogram, chapter names (from the paper's own sections), affiliations |

## 2. Inputs for the style brief (collect before designing)

1. **Paper visuals**: teaser figure, Fig. 1, system/method diagram, main result plot, any photos/renders/3D visuals the authors already made. Run `pdftoppm` on the pages holding them or extract images (`pdfimages -png`).
2. **Venue & tone**: conference/journal template (ACM/NeurIPS/CVPR/IEEE/CHI/Nature…), paper voice (formal theory vs systems vs HCI vs biology), title acronyms and naming.
3. **Project site**: CSS variables / hex colours, favicon/logo, hero illustration style, any 3D/lottie assets, screenshots of the live UI (for the "product shot" in `paper`/`chapter` scenes).
4. **Lab / institution identity**: logo marks, brand colours (footer, top logos).
5. **Topic metaphor**: what is the *one physical thing* the method manipulates? (a checkpoint, a candidate, a depth map, a token stream, a molecule, a cache line, a policy, a robot trajectory…). This becomes the hero object/mascot.

## 3. Seven steps

### S1 · Extract the visual DNA
- Images: `python tools/style_extract.py --images assets/teaser.png assets/fig1.png site_hero.png --out theme.extracted.json`
- Site CSS: add `--css site/src/*.css` or `--css site/index.html` (mines hex/rgb tokens by frequency).
- Read the clusters: keep the 2–4 colours that are *genuinely* the project's (from figures/teaser/site), drop PDF black/white/grey noise.
- Record 5–8 palette anchors + 2 type vibes + 1–2 shape cues (e.g., "rounded capsules, thin dashed rings", "hard pixel grid, monospace labels") in `style-brief.md`.

### S2 · Pick the dual-mode metaphor
- **Dark mode** = the conceptual world where the mechanism lives: the hero object/mascot on a stage, diagrams, trees, counters. Background is a deep tinted neutral derived from the palette (not necessarily navy — could be graphite, aubergine, forest, ink-blue).
- **Light mode** = the evidentiary world: the real paper pages, the matrix/table, the main chart, the gauge, the end card. Paper can be cream, cool white, or light grey — derived from the venue/site, low chroma, 2–3 soft washes from the accents.
- Keep the contrast between modes obvious at a glance; the curtain/tunnel/flash transitions depend on it.

### S3 · Define the visual cast (motif system)
Produce **1 hero asset + 3–4 props + 1 backdrop rule** — no more. The cast must visualise the paper's own mechanism:

| Paper type | Hero object / mascot (examples) | Props (examples) |
|---|---|---|
| Agent / search / RL | decision-loop figure with a gate | candidate cards, evidence ledger, branch switch, memory stack |
| Vision / 3D / multimodal | camera-rig or depth-frame cube / sensor pod | point-cloud slices, multi-view frustums, mask overlays, 3D boxes |
| NLP / LLM / reasoning | token-block character or prompt scroll | token tiles, attention arcs, chain-of-thought steps, verifier stamp |
| Systems / databases | server-stack or cache-layer tower | queues, shards, latency clocks, replication arrows |
| Biology / medicine | assay plate or cell capsule | microscope tiles, dose curves, cohort cards |
| Theory / optimization | landscape / contour plot object | potential wells, step vectors, game trees |
| Robotics / control | arm or drone on a stage | trajectories, force vectors, grippers, sim/real split panels |

Rules for consistency (a good mascot works because of this):
- One **material + lighting sentence** repeated verbatim in every asset prompt (e.g., "matte glazed ceramic + brushed warm metal, soft studio key light from upper left, gentle rim light, shallow depth of field, volumetric haze").
- One **stage rule** (glowing ring pedestal on dark; or flat isometric diorama) and one **camera rule** (slow push-in 1.06→1.03, slight orbit).
- Same colour family as the dark tokens (accents used as glow/label colours, not random).
- Left 45–55% of every 16:9 hero image stays dark & empty for copy.
- No text/letters/numbers/logos inside generated images — all typography is rendered by the HTML layer.

### S4 · Turn the palette into tokens
- Base: `tools/style_extract.py --apply storyboard.json --out-storyboard storyboard.json` (or hand-edit `meta.theme`; schema in `assets/storyboard.schema.json`).
- Assign meaning to the three accents: `accent1` primary (positive/continue/main), `accent2` secondary (investigate/paid/caveat), `accent3` contrast (redirect/risk/alternative). They must be distinguishable for colour-blind viewers by hue *and* lightness.
- Contrast targets: `ink` on `dark.bg0` ≥ 10:1; `light.ink` on `light.bg` ≥ 9:1; accents on dark ≥ 4.5:1; `light.accent*` on paper ≥ 4.5:1. If the extracted saturated colour fails on paper, use the darker sibling (`light.accent*`) as `style_extract.py` does.
- Chips: either keep derived default or supply `meta.theme.chips` (`T,C,S,A,E,H,V,X → [bg, fg]`). `TC` stay neutral grey/slate; `S/A/E/H/V/X` are tints of accents/blue/purple/olive, all with ≥4.5:1 text contrast.
- FX tokens (`meta.theme.fx`): curtain body = dark-deep / paper-white; stripe = three-step gradient of `accent1`; tunnel BG = darkest token, rays = `accent2`+`accent1`; flash dark = light tint of ink+accent; stars = light tint of ink. `style_extract.py` fills all of them.
- Optional `meta.theme.fonts` to change the font stacks, and `meta.themeNote` to record provenance ("palette from Fig. 1 + site CSS; mascot = the paper's own metaphor").

### S5 · Typography pairing (pick one recipe, then keep it)
| Personality | Sans (display/body) | Serif accent | Mono labels | Fits |
|---|---|---|---|---|
| **Editorial tech** (reference) | Inter / Inter Tight (bundled `fonts/Inter.ttf`) | Charter / Source Serif 4 / Newsreader (bold italic) | IBM Plex Mono / JetBrains Mono / Menlo | ML, agents, systems, vision |
| **Humanist warm** | Sora / Public Sans / Figtree | Source Serif 4 / Lora (upright) | IBM Plex Mono | HCI, biology, medicine, education |
| **Geometric bold** | Space Grotesk / Outfit / Manrope | Fraunces / Newsreader italic | JetBrains Mono | benchmarks, datasets, tooling |
| **Condensed editorial** | Barlow Semi Condensed / Archivo Narrow / Roboto Condensed | Newsreader / Playfair Display | SF Mono / Space Mono | theory, long words, multi-author surveys |

Rules: one display family only; serif only for accent words (never body); mono only for eyebrows/labels/meta; Chinese-language versions keep the same structure with a CJK sans (Source Han Sans / Noto Sans SC) + a Songti accent (Source Han Serif) — never mix three Latin families. Drop TTFs into `assets/template/fonts/` and reference via `@font-face` if the machine lacks them; otherwise rely on system fallbacks.

### S6 · Brand mark, chapter words, footer
- Brand mark: a 2–6 character monogram or tiny geometric glyph drawn from the paper's acronym/site favicon (replace `brandMarkSVG()` content in `engine.js` or keep the ring sigil and change the letters via `meta.brand`).
- Chapter labels: reuse the paper's own section words (`01 / MOTIVATION`, `02 / METHOD`, `03 / RESULTS`, `04 / ANALYSIS`, `05 / LIMITATIONS`) instead of the reference film's chapter names.
- Affiliations: copy verbatim from the title page; footer marks as typographic wordmarks unless official logos are available.

### S7 · Write `style-brief.md` before the storyboard
```markdown
# Style brief — <paper short name>
- One-line project pitch: ...
- Dual-mode metaphor: dark = ..., light = ...
- Palette anchors (source): accent1 #... (fig 1 / site css), accent2 #..., accent3 #..., dark bg #..., paper #...
- Type pairing: <recipe>, accent-word language: <italic serif / underline / colour>
- Motif / cast: hero <object>; props <3>; shared material+light sentence: "..."
- Stage/camera: ...
- Forbidden: <the reference film's mascot, its accent colours, its taglines, its monogram — keep the actual list in your private identity blocklist>
- Assets to produce: 1) hero.png 2) prop_a.png 3) prop_b.png 4) paper pages 1 & 3 5) QR ×2
```

## 4. Asset sourcing priority

1. **Real figures & pages** — paper Fig. 1 / teaser / main plot rendered from the PDF (`pdftoppm`, `pdfimages`), or redrawn as HTML/SVG when it is a chart (so numbers stay exact). Always label with the paper's own figure number (`FIG. 3`).
2. **Project site** — real UI screenshots in a subtle browser frame for tool/benchmark papers; site logo/favicon; site palette.
3. **Generated hero art** — ImageGen/VideoGen for abstract motifs & mascots (prompt P4 in `04-prompt-pack.md`), 1–3 images max; reuse via crops/zoom rather than generating a new look per shot.
4. **Procedural** — cards stack, HUD rings, charts, matrices, QR, text: all HTML/SVG/canvas (crisp at 1080p60, data-accurate).

Never generate pseudo-figures, fake plots or fake numbers with an image model: quantitative visuals are always drawn from the evidence ledger.

## 5. QA for style fidelity

- [ ] `meta.theme` present and differs from the engine fallback unless the project *is* the reference project. Open the film: nothing reads as a re-skin of the reference (no reference mascot, tagline, monogram or brand line).
- [ ] Contrast: measured or eyeballed on both modes; accents legible on paper and on dark; chips text unreadable? fix.
- [ ] Motif appears in ≥ 3 shots and is the *paper's* mechanism; asset count 4–7; same material/light/stage across generated images.
- [ ] Fonts: one display + one serif + one mono; no fallback tofu; titles ≤ 3 lines.
- [ ] Transition FX colours come from tokens (curtain stripe = accent1 family; tunnel/flash match mode) — verify frames at 4.6 s / 11.15 s style boundaries.
- [ ] `style-brief.md` filled and stored next to `storyboard.json`.


## 6. Asset engineering contract (v2 — from the art-director review)

A prompt alone is not an asset pipeline. Every generated hero/prop must pass this contract:

1. **Cast sheet first.** Generate one 16:9 frame containing the hero object + all props on the same stage with the same lighting; use it as the reference image (`images:[cast_sheet]`) for every individual asset. Keep the `[LOCK]` sentence (material, key light from upper-left, rim light, stage, haze, DOF, grain) **verbatim identical** across all calls.
2. **Safe zone.** Subject centroid at 64–72% of width and 22–80% of height; right 18% unoccupied; **left 45% empty and dark** (mean luma(left) ≤ 0.55 × mean luma(right)); `aspect_ratio:"16:9"`, `resolution:"2K"` or larger. Verify with `python tools/qa_art.py --storyboard storyboard.json` (it FAILs when the ratio > 0.75, WARNs above 0.55).
3. **No baked UI.** The prompt's `[NEGATIVE]` list must forbid text, letters, numbers, logos, watermarks, **HUD rings, UI frames, borders**. Rings/ticks/arcs are drawn by the engine (`hudSVG`) so they rotate, theme-switch and never double up.
4. **Theme lock.** Generate with `[THEME.dark.bg0]` / `[accent1]` in the prompt; afterwards `qa_art` compares the dominant colour with `bg0` (ΔE > 26 WARN, > 48 FAIL) and flags a foreign dominant hue. Reusing old art under a new theme → run prompt **P7** (re-grade shadows→bg0, glow→accent1) or regenerate.
5. **Transparent props (optional).** If you need a cut-out layer (`props[{img,x,y,w,float}]` style compositing), generate on a flat background and cut with `rembg`-class matting, then strip a 1 px halo before saving WebP/PNG; keep the engine's CSS stage glow instead of baked glow.
6. **Real figures / pages.** `pdftoppm -r 150`; tag figures with copy (`FIG. 3`, `TAB. 2`), never bake labels into the bitmap; screenshots get a 1 px border + soft shadow via CSS, not image filters.
7. **Motion life.** Static AI stills die on screen: rely on the engine's push-in (1.06→1.03), sway (±7 px), camPan, hero sheen, HUD rotation and per-frame grain — or supply a 5 s image-to-video loop (prompt P5) for hero/callback only.
8. **QA gate.** `tools/qa_art.py` must be 0 FAIL, and the video-level `qa.py` motion gate must show every scene alive before delivery.
