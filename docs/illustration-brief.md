# Illustration brief — README editorial layer (v3.7.1 legibility pass)

**Legibility rule (why this was redone):** GitHub renders a 1200-wide image at ~880 px in the README column (×0.73). The first version used 11–13 px canvas labels → ~8–9 px on screen, unreadable. v3.7.1 fixes that: body labels ≥ 18 px on the canvas (≥ 13 px on screen), station names 27 px, tile labels 19.5 px, banner title 64 px, strokes ≥ 2.4 px, fewer tiny labels, every figure gets an HTML `<sub>` caption, and every asset ships a light and a `-dark` variant selected by `<picture media="(prefers-color-scheme: dark)">`.

| Asset | Canvas | Direction | Content mapped |
| --- | --- | --- | --- |
| `banner.svg` / `banner-dark.svg` | 1200×424 | "paper → timeline → film", editorial flat vector; palette = engine neutral defaults | title 64 px, subtitle 24 px ("Any paper (PDF or LaTeX) + repo + website → a 2–3 min research film at 1080p60"), version pill, paper sheet with `PDF / TeX` tag, 17-cell dark/light film strip with tunnel arc / whip slash / curtain / flash marks, 0–150 s ruler (19 px labels), `DARK MODE · …` / `LIGHT MODE · …` legend (19 px), film tile with `H.264 High / AAC 48 kHz / −14 LUFS` (20 / 16 px) |
| `strip.svg` / `strip-dark.svg` | 1200×212 | five circular stations on a dashed axis | 01 AUDIO (waveform) · 02 PREFLIGHT (checklist) · 03 RENDER (three chunk tiles + dashed concat) · 04 QA (magnifier + check) · 05 DELIVER (poster + film); names 27 px, sub-labels 18.5 px |
| `templates.svg` / `templates-dark.svg` | 1200×208 | nine wireframe tiles + legend | hero, paper, chapter, matrix, chart, gauge, fork, lanes, outro (labels 19.5 px); caption 19 px; legend tunnel (once) · whip · curtain / flash (17.5 px) |

**Colour & contrast (WCAG ratio vs the page background):**

| Role | Light (on `#ffffff`) | Ratio | Dark (on `#0d1117`) | Ratio |
| --- | --- | --- | --- | --- |
| ink / title | `#141a24` | 17.5 : 1 | `#f1f5fb` | 17.3 : 1 |
| ink2 / labels | `#2b3442` | 12.6 : 1 | `#dbe3ee` | 14.6 : 1 |
| muted / captions | `#4a5464` | 7.7 : 1 | `#a7b3c6` | 8.9 : 1 |
| sky / accent 1 | `#1b5c8c` | 7.1 : 1 | `#86ccff` | 10.9 : 1 |
| amber / accent 2 | `#a85a1f` | 5.1 : 1 | `#ffb884` | 11.2 : 1 |
| coral / accent 3 | `#a83a36` | 6.3 : 1 | `#ff9797` | 9.1 : 1 |

The "paper" (light-mode) objects stay cream in both themes (`#fbf8f1` / `#f5f0e3`) with dark ink on them, mirroring the engine's dual-mode rule; film-strip labels are cream on navy (11.4 : 1 light, 10.0 : 1 dark).

Constraints respected: transparent background (no board), all type outlined (0 `<text>`, 0 `font-family`), no external links/scripts, unique ids, light/dark pairs, hero 75.5 KB ≤ 180 KB, spots 31.7 / 45.8 KB ≤ 60 KB (`svg_check.py`: 6 files · 0 errors · 0 warnings). Rendered at 880 px in headless Chrome for both `prefers-color-scheme: light` and `dark`.
