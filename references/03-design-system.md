# 03 · Design system & motion spec

Everything here is already implemented in `assets/template/engine.css` + `engine.js`; this file is the reference for extending scenes and keeping every film in the same *grammar*.

## 0. Theme is data — neutral fallback tokens below, real palettes come from `meta.theme`

Every colour in the engine is a CSS variable fed from `storyboard.meta.theme` (schema: `$defs.theme`):

```json
"theme": {
  "dark":  { "bg0":"#0f141b","bg1":"#080c11","deep":"#141b25","mid":"#1b2532","glow":"#26384a","ink":"#f3f1ea",
             "accent1":"#7cc4ff","accent2":"#ffb27c","accent3":"#ff8a8a","muted":"#9aa7b8" },
  "light": { "bg":"#f4f2ec","wash1":"#e9eef5","wash2":"#f7ecdf","wash3":"#e8eef0","ink":"#141a24","inkSoft":"#46546a",
             "accent1":"#1f5f8b","accent2":"#b0622a","accent3":"#b0413e","navy":"#141d2c","track":"#dde1e8" },
  "chips": { "T":["#DDE1E5","#2E3A46"], "C":["#E6E8EA","#3E4A55"], "S":["#D6E7E3","#1F5F55"], "A":["#F4E4CC","#7E5620"],
             "E":["#F6DBD6","#8E3A2F"], "H":["#E5DEF0","#5E4A82"], "V":["#DCE2F4","#3B4FA8"], "X":["#ECE7C8","#635A20"] },
  "fx":    { "curtainDark":"#1b2634","curtainDark2":"#141d28","curtainLight":"#f4f2ec","curtainLight2":"#edeae2",
             "stripe":["#cfe2ff","#9fc4f5","#7fb0ea"], "tunnelBg":"12,18,26","tunnelGold":"255,210,160","tunnelCyan":"150,205,255",
             "flashDark":"#aab8c8","flashLight":"#FFFFFF","star":"205,220,240","starGlow":"140,190,245" },
  "fonts": { "sans":"...", "serif":"...", "mono":"...", "hud2":"#4f86b8" }
}
```

- Omitted keys fall back to the neutral engine defaults above (identical to `DEFAULT_THEME` in `engine.js` and to the `:root` block of `engine.css`; `storyboard.demo.json` passes them explicitly).
- `applyTheme()` maps tokens → CSS vars on `#stage` (`--dk-edge`, `--dk-glow`, `--ink-d`, `--mint/--amber/--coral`, `--paper`, `--lt-wash*`, `--ink-l`, `--green/--gold-d/--red-d`, `--navy-bar`, `--gauge-track`, `--chip-X-bg/fg`, `--font-*`).
- `tools/style_extract.py --images … --css …` derives a starter theme from the actual figures/site CSS and can inject it into the storyboard (`--apply`).
- **Do not ship the fallback theme as if it were the paper's identity** — derive tokens from THIS paper (see `06-style-direction.md`).

## 1. Colour tokens (neutral fallbacks shown; override via `meta.theme`)

| Token (CSS var) | Fallback value | Use |
|---|---|---|
| `--ink-d` | `#f3f1ea` | dark-mode primary text (warm white, never pure #FFF) |
| `--mint` | `#7cc4ff` | primary accent slot (`accent1`): positive / direct route / eyebrows on dark |
| `--amber` / `--coral` | `#ffb27c` / `#ff8a8a` | second / third accent slots (`accent2` / `accent3`): trade-off, risk, delta cues |
| dark bg | `#0f141b → #141b25` + radial `#26384a` glow | `#bg-dark` gradient (glow right-of-centre) |
| `--muted-d` | `#9aa7b8` | dark secondary labels / notes |
| `--paper` | `#f4f2ec` | light-mode background |
| paper washes | `#e9eef5` (top-left) · `#f7ecdf` (bottom-right) | `#bg-light` radial washes + 1 px dot grid at 26 px, mask-faded |
| `--ink-l` / `--ink-l-soft` | `#141a24` / `#46546a` | light-mode primary / secondary text |
| `--green` / `--gold-d` / `--red-d` | `#1f5f8b` / `#b0622a` / `#b0413e` | light accent trio (stats, rows, serif accents) |
| `--navy-bar` | `#141d2c` | result / caption bar on light scenes (height 78–84 px, radius 7 px) |
| matrix chips | T `#DDE1E5/#2E3A46` · C `#E6E8EA/#3E4A55` · S `#D6E7E3/#1F5F55` · A `#F4E4CC/#7E5620` · E `#F6DBD6/#8E3A2F` · H `#E5DEF0/#5E4A82` · V `#DCE2F4/#3B4FA8` · X `#ECE7C8/#635A20` | 30 px rounded-6 chips, 17 px bold letter |

Colour = meaning, never decoration: `accent1` = primary/positive/direct; `accent2` = trade-off/diagnose/paid branch; `accent3` = contrast/risk; the light-mode trio mirrors the same roles on paper.

## 2. Typography

| Role | Stack (in engine) | Weight / tracking | Sizes (1920×1080) |
|---|---|---|---|
| Display sans | `InterVar` (bundled variable Inter) → Inter Tight → Helvetica Neue | 800, letter-spacing −0.025…−0.034 em, `font-variation-settings:"opsz" 32` | hero 120 px (line-height 1.035), chapter 104 px, light titles 88–92 px, outro 82 px, stats 118 px, big stat 148 px |
| Serif accent | `Charter` → Iowan Old Style → Source Serif 4 → Georgia | 700 (upright) or 700 italic | ≈0.95–1.05× of parent size; classes `.serif` / `.serif-i` + colour class |
| Mono labels | `SF Mono` → IBM Plex Mono → JetBrains Mono → Menlo | 600, uppercase, tracking 0.14–0.20 em | 17–20 px eyebrows / header; 16–19 px meta & footnotes |
| Body | InterVar 400–500 | tracking −0.01 em | 44 px dark sub, 40 px list items, 27–34 px light text, 24–31 px captions |

Rules: max one display family; accent words only via runs class `serif`/`serif-i c-mint` etc.; never let a title exceed 3 lines (hero `max-width: 900px`, light titles 88–92 px); numerals use `font-variant-numeric: tabular-nums` so counting never jitters.

## 3. Grid & permanent chrome

- Stage 1920×1080; side margins **96 px**; top chrome line y≈58–112; bottom ruler bottom 26 px.
- **Header** (`.hdr`): left brand mark (46 px SVG ring sigil) + brand name 26 px 800 + 3 px bar + mono subtitle 18.5 px; right chapter label 19 px mono. Colour switches with mode (dark: `#FFF7E9`; light: `#1E2740`). Hidden on `hero` (`chrome:false`).
- **Ruler** (`.ruler`): 145 ticks across content width; every 12th tick 22 px tall/2 px wide; mint (dark) / deep green (light) fill = global progress; 3×30 px knob at progress. Visualises the 150 s "ruler" that unifies all cuts.
- Dark copy column: x=96, width 880; eyebrow y≈196 (46 px rule + 20 px mono); title from y≈250; sub 44 px; items 660 px wide; caption pill `left:96; bottom:92` (rgba(5,14,22,.72), 1.5 px border rgba(150,210,220,.2), radius 10, padding 18×28, 24 px text).
- Light copy column: x=96, top 170 (paper) / 146–158 (chart/gauge); eyebrow green; title 82–92 px; top-right meta right-aligned (27 px + mono 19 px second line); data area top ≈258–292; navy bar bottom 8–10 px.
- Backgrounds: `#bg-dark` radial gradient + `#stars` canvas (210 seeded stars, twinkle + 2 px/s drift) + vignette + 7% grain; `#bg-light` washes + dot grid + grain. HUD SVG (`hudSVG`) centred behind art: rings r=228/286/352/430/498, rotating tick groups (±1.4–2.2°/s), glowing arc r=306 (dash 440) with 7 px end dot rotating 6.5°/s.

## 4. Scene templates (what each is for)

| Type | Use when | Key elements & entrance order |
|---|---|---|
| `hero` | Opening only (0–5.2 s) | top logo row (or hidden) · art full-bleed right (object-positioned so copy has 55% empty) · eyebrow (0.08 s) · 3-line title words (0.18 s, 0.07 s/word) · 3 keyword blocks with breathing underline fill (0.95 s + 0.14 s) · footnote (1.25 s); art pushes 1.06→1.03 |
| `chapter` | Dark definition / mechanism shots; supports 2 `phases` for question→answer | optional `art` image or `builtin:cards`; eyebrow · title · (subtitle) · items (node-chain) per phase; phase 2 fades in at `phases[1].at` while phase 1 fades out 0.26 s earlier; optional caption pill at `captionAt` |
| `paper` | The real paper's cover shot | eyebrow · title words (line 3 serif green) · authors (0.85 s) · stats count-up from `statsAt` (+0.42 s each, 0.95 s count) · 2 real PDF pages slide in from right with rotation & ±7 px float |
| `matrix` | large classification / coverage tables | title top-left; columns + rows rise (0.085 s/row); chips pop with row; optional `focus` at `at`: other rows dim to 18%, target row gets gold wash, bottom-left focus block (`q` mono eyebrow, `title` 58 px, `sub` serif) |
| `chart` | 2–3 horizontal bars + delta bar | eyebrow + title + right meta + column heads; each row at `at`: row fades, bar grows over 1.05 s while steps & passes count; `delta` navy bar slides up at `delta.at` |
| `gauge` | Ratio + mean effect + CI | ring r=188 (track `#DFE5D7`, arc `#246E58` 16 px, round cap, −90°), number + `/ max`; right: label, +value (counts `stat.at`→2.2 s), unit, CI chips; navy caption bar + footnote |
| `fork` | "Before/after" or two-route comparisons | title + serif subtitle; trunk (x 250→700) → 2 cubic arms to x 1560 at y 470/706; dots; branch labels offset from endpoints; caption pill |
| `lanes` | 2-lane protocols / timelines | title + mono subtitle; two lanes at y 520/690, 4 stage slots x=480/860/1240/1620; line draws over 1.5 s, boxes fade up per step `at`, nodes light up; caption pill |
| `outro` | End card, held to last frame | title words · subtitle · authors · 2 QR cards (scale 0.96→1 + rise) · tri-color 4 px bar · navy footer band 112 px rising 0.3 s |

## 5. Motion formulas (implemented; reuse these curves)

```
clamp / seg(t,a,d) = clamp((t-a)/d,0,1)   easeOut(u)=1-(1-u)^3   easeInOut(u)=cubic
word rise:     p=seg(lt, t0 + k*stagger, 0.55); opacity=p_e; y=26*(1-p_e); blur=10*(1-p_e)   (stagger 0.065–0.075)
element rise:  p=seg(lt, t0, 0.45); opacity=easeOut(p); y=16*(1-easeOut(p))
count-up:      v = from + (to-from)*easeInOut(seg(lt, at, dur))     (bars 1.05 s, gauge 3.0–3.2 s, big stat 2.2 s)
ambient:       art scale 1.06-0.03*easeOut(seg(lt,0,0.8)) + 0.014*lt/dur ; pages/floats ±6–7 px sin(0.9·lt) ; glow pulse 0.75+0.2·sin(1.7·lt)
critical rule: every visual starts ≥0.05 s after the cut and finishes its first readable state by +0.6 s; long counters may run 2–3 s under narration.
```

## 6. Transition implementations

**Curtain (`trans:"curtain"`)** — window `b−0.32 … b+0.24`; one persistent `.curtain` element = `[stripe 64px][body][stripe 64px]`, width 2.55×W, height 1560 px, rotated **−12°**, z-index above scenes. Position `P(u) = −Cw + easeInOut(u)·(W+Cw)` → enters from left, full cover around the cut (~0.2 s), exits right. Body colour = target mode: dark `linear-gradient(#16293F,#14263B)`, light `linear-gradient(#F7F1E2,#F3EDDD)`; stripes `linear-gradient(90deg,#8CF0D2,#55DDB8 60%,#35C7A3)`. Scene swaps at `b`.

**Tunnel (`trans:"tunnel"`)** — canvas overlay, window `b−0.98 … b+0.42`. `p=(t−(b−0.98))/0.98`: dark bg fades in 0.14 s; 130 seeded rays (gold 55% / cyan 45%, 1.2–4.8 px, inner 60–140 px, outer = inner + 1150·(0.25+1.55·(1.15p)^1.6)·len); 4 cyan rings radius 70+(k+1)·80+900·(1.1p)^2.2·(0.65+0.2k); core radial gradient grows with `easeInCubic(seg(p,0.15,0.62))`; white-out `easeInCubic(seg(p,0.52,0.30))`; after `b`, white holds then fades over 0.34 s. Use once, for the "evidence chapter" dark→light.

**Flash (`trans:"flash"`)** — window `b±0.2`; radial glow veil (dark: `#A9C0CE`, light: `#FFFFFF`) opacity = `easeInOut(1−|t−b|/0.2)·0.92`; scene swaps at `b`; new title starts at +0.15 s.

**Whip / push (camera moves)** — only on scenes with 3D art: render as a short extra flash + a fast scale/opacity kick on the art (`scale 1.12→1.0` over 0.25 s), or bake a real whip clip via VideoGen.

## 7. Audio spec

| Layer | Level | Notes |
|---|---|---|
| Narration | full (peaks −3…−1 dBFS) | 48 kHz wav per sentence; start 0.25–0.5 s after cut; 0.4–0.8 s pauses; 140–155 wpm; calm female US (e.g., ElevenLabs "Rachel/aria"-class, Gemini "Kore/Charon"-class, OpenAI "nova"-class; draft = macOS `say -v Samantha -r 165`) |
| Ambient bed | −27 dBFS RMS default (`bedGainDb`) | `synth`: 3 overlapping pads (Dm9 → Bbmaj9 → Fmaj9) with slow LFOs, detuned, low-passed, airy noise; fades 1.2 s in/out. Or supply `audio/bed.wav` (looped/trimmed) |
| SFX | 0.5 gain default | `tunnel` = 0.95 s riser (band-pass 180→5380 Hz) + impact at 74%; `curtain` = 0.42 s descending swish + 78 Hz thump; `flash` = 0.36 s airy swell. Place `t` at the visual peak (tunnel: b−0.3; curtain: b−0.2) |
| Master | mean −16…−14 dBFS, peak ≤ −1.5 | 28 Hz high-pass, tanh soft limit (×1.05), peak normalise 0.86; keep 0.4–0.6 s silence at the end |

## 8. Extension recipe

1. Add `R.<newtype> = function(sc){...return {root, update(lt){...}}}` in `engine.js` using the helpers (`el`, `buildRuns`, `revealWords`, `revealEl`, `seg`, `easeOut`, `hudSVG`, `updateHud`).
2. Style with existing tokens/classes in `engine.css`; never hardcode new colours without adding them to `:root`.
3. Add a `$defs/newtype` and `if/then` branch in `assets/storyboard.schema.json`.
4. Add a snapshot time list and check via `tools/snap.py` before rendering.
Keep the total number of distinct layouts ≤ 10 — variety comes from data, colour roles and art, not new layouts.


---

## 9. Engine v2 additions (2026-12-19 review round)

| Feature | Storyboard field | Behaviour |
|---|---|---|
| **Hero two-phase morph** | `hero.phases:[{at,eyebrow,title,keywords,footnote}]` | copy fades/blurs out (0.26 s, y −18 px), art pulls back 3% & keeps swaying; new title rises; footnote swaps per phase; example: a two-phase hero where phase 2 swaps the question for the claim |
| **Camera whip** (same-mode) | `trans:"whip"`, `whipDir:"left"|"right"` | ±0.18/+0.34 s around the cut: old scene slides +660 px, scales 1.07, blurs to 11 px; new scene enters from −760 px, 1.08→1.0, blur 13→0; 0.15 s soft flash pulse; SFX `whoosh` at the boundary. Never use across modes. |
| **Art camera pan** | `chapter.camPan:[dx,dy]` | slow drift of the art image across the scene on top of the 1.06→1.03 push; default [56,−14] |
| **Hero light sweep** | automatic | diagonal sheen crosses the art at 1.05–3.35 s (screen blend, 0.1 alpha) |
| **Series tabs** | `chapter.series:{index,labels:["01","02","03"]}` | bottom-left mono tabs, active accent colour + 44 px bar, inactive 26 px; replaces the caption pill |
| **Node-chain items** | `chapter.phases[].items[]` | ring icon + inner dot + vertical connector rail in the item accent; text block right; use for 2-item mechanism chains |
| **Accent-aware cards** | `art:"builtin:cards"` + `accent` | card stack & glow use `--chap-accent` (mint/amber/coral) |
| **Matrix legend & free codes** | `matrix.legend:[{code,label}]` | any 1–2 letter codes allowed; unknown codes fall back to neutral chip style; legend row under the table |
| **Fonts via theme** | `theme.fonts.faces:[{family,url,weight,style}]` + `fonts.sans/serif/mono` | injects `@font-face` at init (awaits load) — bundle or point to OFL files to avoid silent system fallbacks |
| **Logos as images** | `topLogos[].img`, `footer[].logo` | real single-colour logos (footer auto-inverted to white); text-mark fallback stays |
| **Motion hygiene** | automatic | film grain re-seeded every frame (kills frozen frames), HUD tick rings 3.0/2.0 °/s + glow arc 10.5 °/s, light-mode wash drift 2.2 px/s, art sway ±7 px |
| **Hard error on bad type** | — | unknown `sc.type` sets `window.__error` (qa/snap/render stop instead of silently mis-indexing scenes) |
| **Ruler on outro** | — | hidden on `outro` so the navy footer never covers it |

### Audio v2 (see `tools/make_audio.py`)

- Narration: per-cue trim (−45 dB, 20 ms head / 40 ms tail), 80 Hz HP, 8 ms fades, RMS-matched −18 dBFS; production voices via `tools/tts_edge.py`
  (edge-tts, e.g. `en-US-AvaNeural`, per-cue `rate` like `+6%`); `say` only for drafts.
- Bed: 4-chord rotation Dm9 → Bbmaj9 → Fmaj9 → C6/9 (chord changes nudged to cut points, ≤ 11 s apart), equal-power 0.9 s crossfades
  (no dips), 6 partials per note, airy 4–11 kHz noise (≈5% energy > 2 kHz), macro ride (intro −2.8 dB, −5.5 dB breath 0.55 s before each
  cut + −3 dB recovery, closing lift +1.7 dB), sidechain duck −4.7 dB under voice, −6 dB blackout under every SFX; `audio.bed` stereo
  file is looped with tiling; `--stems` writes voice/bed/sfx wavs.
- SFX (9 kinds): `tunnel` (riser + 60 Hz impact + sub drop), `curtain`, `flash`, `whoosh`, `riser`, `impact`, `pop`, `tick`, `subdrop`;
  default gain 0.30; peak placement per kind; demo uses tunnel@b−0.25, curtain@b−0.15, whoosh@whip boundary, tick ×3 on stat count-ups.
- Master: 28 Hz HP → tanh drive ×1.9 (≈3–4 dB crest control) → ffmpeg `ebur128=peak=true` loop to **I = −14.0 LUFS** with **true-peak cap
  −2.2 dBTP at the wav stage** (AAC adds 0.5–0.9 dB; the decoded MP4 must stay ≤ −1.0 dBTP). QA thresholds: I ∈ [−15.5, −12.5], TP ≤ −1.0,
  LRA ≤ 8.


### Builtin motif library (`builtin:motif:<name>`, v3)

Theme-aware animated SVG casts for `chapter.art` and `hero.art` (zero assets; color = scene accent; `updateMotifs()` drives motion):
`flow` (4-node pipeline with travelling pulse), `branch` (root → two branches + rotating tick ring), `stack` (4 layered isometric plates + orbit), `grid` (5×6 tiles + scan ring + travelling highlights), `lens` (concentric rings + rotating sweep wedge). Use them for abstract mechanisms (see `08` §3 table) and to guarantee a new paper renders before any image generation.


### v3.3 additions (third-party PDF-only film + audit round)

- `chart.claimId` + ledger `ours_key / better / secondary_better / secondary_ours_key / deltaSigns / for_scene / recompute / must_show / hedge_words` (see `02` §2) — chart scenes accept `value/secondary` aliases, `decimals` & `passDecimals` for non-integer rows (e.g. 12.34, 48.9 kJ).
- `chart` layout hardened for long labels: c1 column 400 px (label 32 px, wraps), delta bar 84 px with 490 px right value (no wrap); `qa_layout.py` flags `text-overflow` on leaf blocks.
- `paper.stats[].d` (decimal places, e.g. 8.5) and `paper/outro.titlePx` (font-size override for long official titles; serif accent scales with `0.98em`).
- `builtin:motif:*` support `motifLabels:[{t,x,y,size}]` in SVG coordinates (e.g. branch: Pre-commitment/Commit/Defer; flow: State/Act/Defer/Gate).
- `render.py` preference: `$FFMPEG` → imageio-ffmpeg (libx264, H.264 High, bt709 x264 params) → PATH/Homebrew → bilibili → Downie → Trae; requires `image2pipe`; audio input gets `-ss` with `--start`.

## 10. Optional craft fields (v3.8 — observed in frame-level craft of the reference grammar)

All fields below are optional and back-compatible; the 9-template fixture (`storyboard.templates.test.json`) exercises every one.

| Field | Where | Effect |
|---|---|---|
| `phases[].subtitle` | hero | String or run list under the title, above the keyword row: 40 px / 1.26, max-width 780 px (revealed at +0.44 s after the phase starts). |
| `phases[].wires:[{l,c}]` | hero | 2–4 branch connectors drawn from the subject (origin 1118, 560) to labelled endpoints (x = 1584, 176 px apart) with a ring + dot and a 30 px mono label. Each wire draws in 0.7 s starting at 0.62 s, then +0.2 s per wire; when `wires` is present the phase's `keywords` row is not rendered. Designed for hero art whose subject sits on the right. |
| `"Name^{1,2}"` / `"Name^1"` | `paper.authors`, `outro.authors` | Superscript markers (0.5 em, raised). Authors sit in a flex gap (26 px paper / 24 px outro) — no slash separators. |
| `watermark` | paper | Big faint serif numeral bottom-left (300 px, 7 % ink, z behind the copy) — e.g. the chapter index `"02"`. |
| `gauge.note` | gauge | Short caption inside the ring under `n / max` (22 px, max 330 px wide). The unit of `stat` now sits inline to the right of the big value. |
| `captions:[{at,text}]` | fork, lanes | Sequence of caption bars: each fades in at `at`, the previous one fades out when the next arrives (single `caption` / `captionAt` still works). |
| `axis:{start,end}` | lanes | Thin vertical rules at the first and last step column, top mono labels (e.g. `"START CLOCK"` / `"DEADLINE"`) and ring end-points on every lane. |
| `affiliations[]`, `legend[]` | outro | Affiliation line (22 px, gaps 34 px) and footnote legend (22 px, `·` separated) under the authors. |
