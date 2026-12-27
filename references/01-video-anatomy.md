# 01 · Reference grammar notes

> **Grammar only — the reference project's identity is deliberately not recorded here.** This file keeps the reusable numbers and rhythms that frame-level analysis of a 150 s research promo film yielded (pacing, transition envelopes, dual-mode share, loudness, render stack). No shots, copy, palette, mascot, chapter words or brand of that film are reproduced. Derive your own identity from your own paper (`06-style-direction.md`).

## 1. Output target card (what this engine aims for)

| Item | Target |
|---|---|
| Duration | 150 s (±10 s) = 9000 frames @ 60.000 fps; cuts on whole seconds; short cuts 90 / 60 / 30 s |
| Picture | 1920×1080, H.264 **High**@L4.2, yuv420p (tv), bt709 primaries/transfer/matrix, CRF 14–15, GOP = 2 s, no duplicated frames |
| Audio | AAC-LC 48 kHz stereo (192 kbps); integrated **−14.0 LUFS**, true peak ≤ −2.2 dBTP at wav (decoded MP4 ≤ −1.0 dBTP), LRA ≤ 8; 0.4–0.6 s tail; end card holds to the last frame |
| Motion | no frozen scene: grain re-seeded every frame, ambient float ±6–7 px, slow HUD rotation; new scene's first readable motion lands +0.15–0.4 s after the cut |

## 2. Rhythm

- 15–17 shots (17 ± 2); shot lengths drawn from {3, 5, 6, 8, 10, 11, 14} s.
- 150 s grid on whole seconds: 0 · 10 · 15 · 20 · 25 · 36 · 46 · 56 · 66 · 76 · 90 · 98 · 106 · 114 · 123 · 134 · 142 · 150.
- One real "turn" around 55–80 s (a counter-claim, a fork, a cost); never two consecutive static shots.
- Skeleton: hook (0–10 s, 2-phase hero at ~6 s) → 3 pillars (10–25 s) → paper identity + scope numbers (25–36 s) → 2–3 mechanism shots → evaluation design → results → scope/limitations → callback → end card.

## 3. Dual-mode share

- Dark ≈ 60–65 % (concepts, flows, mechanisms, proposed designs) · light ≈ 35–40 % (paper pages, matrices, charts, gauges, published results, end card).
- `tunnel` — exactly once, at the first dark→light evidence chapter; every later cross-mode change uses `curtain`.

## 4. Transition envelopes (seconds relative to the cut *b*)

| Transition | Envelope | Notes |
|---|---|---|
| `curtain` | [b − 0.32, b + 0.24] | 2.55-screen-wide band at −12°, full cover ≈ 0.2 s; cross-mode only |
| `flash` | [b − 0.20, b + 0.20] | same-mode emphasis |
| `tunnel` | [b − 0.98, b + 0.42] | once per film, dark→light |
| `whip` | [b − 0.18, b + 0.34] | same-mode pillar chain, `whipDir` left/right |
| in-shot morph | hero `phases[].at` (e.g. ≈6 s) | copy blurs out (0.26 s, y −18 px), art pulls back 3 %, new title rises |

## 5. Sound

- Calm narration for 150 s: 350 ± 25 words, ≤ 16 words/sentence, overall 140–150 wpm (words ÷ film duration), gaps 0.3–2.2 s, one question-light opener per few shots, numbers spoken in screen order.
- Bed: rotating 4-chord equal-power pad + air (> 2 kHz ≈ 5 %), macro ride, side-chain duck under voice, blackout under SFX; 9 SFX kinds fired at cuts and count-ups; master −14 LUFS / TP −2.2 dBTP.
- Narration ends ≥ 0.15 s before the next transition pre-roll (curtain −0.32, tunnel −0.98, whip −0.18, flash −0.20).

## 6. Render stack

Deterministic HTML timeline (theme-driven CSS variables, `window.__setTime(t)` pure in absolute t) → headless Chrome frame capture at 1920×1080 → ffmpeg `image2pipe` → libx264 H.264 High + AAC → MP4 (`+faststart`). Long films may be rendered as frame-aligned chunks in parallel and concatenated with a stream copy, because every frame is a pure function of t.

## 7. Borrow vs derive

| Borrow (grammar) | Derive from THIS paper (identity) |
|---|---|
| transition envelopes, shot-rhythm alphabet, dual-mode semantics, loudness & SFX craft, typographic hierarchy, motion rules | palette (paper figures / site CSS), type pairing, mascot / hero object, props, chapter words, story spine, copy, brand mark, QR targets |

If you want to guard against accidentally reproducing a reference film's identity, put its words / colours / narration lines / asset hashes into the git-ignored `assets/template/identity_blocklist.local.json` and `seed_manifest.local.json`; `qa_semantics.py` then enforces them.

## 8. Observed craft details (grammar, reusable for any paper)

- **Hero branch wires**: a second hero phase can replace the keyword row with 2–4 wires fanning from the subject to labelled endpoints (ring + dot + mono 30 px label); each wire draws over 0.7 s, staggered 0.2 s, labels land 0.55 s after their wire starts. Use when the art's subject sits on the right and the film wants to show "one checkpoint → three choices".
- **Hero subtitle**: one line (up to two) under a 2–3-line hero title, revealed just after the title words.
- **Paper identity scene**: eyebrow line, 2–3-line title with serif accent, superscript author markers, stats row with counters, and a big faint chapter numeral behind the copy (7 % ink) — the numeral ties the light scene back to the act index in the header.
- **Staged captions**: fork / lanes shots can swap their caption bar once mid-shot (first a framing line, then the caveat) instead of showing one caption.
- **Lane axis**: a start and deadline rule with top labels turn two horizontal lanes into a before/after comparison with a shared clock.
- **Outro**: superscript authors, a small affiliation line and a footnote legend (equal contribution / corresponding author) sit between the title block and the QR cards.
