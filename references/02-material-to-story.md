# 02 · Material → Story (a research-work promo, not a survey template)

The film is a **promo for a piece of research work** — method paper, system, benchmark/dataset, theory paper, HCI/qualitative study, resource report, or survey. The 150 s grammar stays; the **story spine changes with the paper type**, and every number/claim must come from the actual paper/site/repo.

> **Depth contract** — after watching once, a viewer must be able to restate: ① the problem in one sentence, ② the *named* idea, ③ **one mechanism** (how it works), ④ the headline number **with its condition** (dataset / budget / split), ⑤ what to do next. If the cut can't deliver ④, it is a trailer, not an explainer → give the mechanism block 10–20 extra seconds (deep tier: 2 mechanism shots → 3; scale block shrinks to 3 numbers only).

## 1. Intake checklist

| Source | Extract | Where it lands |
|---|---|---|
| `paper.pdf` | ① one-sentence contribution (what changed vs prior work); ② 3 headline numbers or 3 capability claims; ③ main result table/figure numbers (value + comparator + condition + uncertainty + page/table no.); ④ limitation/scope statement; ⑤ authors & affiliations; ⑥ 2–3 real pages as PNG (title page + teaser/Fig. 1 page); ⑦ the figure/table you will redraw | paper fan, stat counters, chart/gauge/matrix, caption-bar caveats, end card |
| `main.tex` / source | exact macros/table cells backing each number; terminology; figure/table labels | second source for the ledger; typo-proof labels |
| `site/` (`data/*.json`, CSS, hero copy) | interactive data, demo assets, URL for QR, brand colours & logo, exact tagline & feature words | matrix shot, "product shot", theme extraction, QR, title copy |
| repo / README | quickstart claim, headline benchmark numbers, repo URL, license, anonymity constraints | CTA, bottom numbers, policy gates |

Commands:
```bash
cp "<paper>.pdf" /tmp/build/paper.pdf
pdftotext -f 1 -l 3 -layout /tmp/build/paper.pdf - | sed -n '1,160p'
pdftoppm -f 1 -l 1 -r 150 -png /tmp/build/paper.pdf assets/paper_page1
pdftoppm -f 3 -l 3 -r 150 -png /tmp/build/paper.pdf assets/paper_page3
pdfimages -png /tmp/build/paper.pdf assets/fig
```

## 2. Evidence ledger (JSON contract — per-claim fields)

```json
{
  "claims": [{
    "id": "C1",
    "claim_type": "empirical | cited | design | definition | prediction",
    "value": "42.1 vs 38.7 mIoU (+3.4)",
    "unit": "mIoU, KITTI val, 1 seed",
    "comparator": "strongest reported baseline (SegFormer-B2, same budget)",
    "n": "3 runs / 1,000 val frames / 1,080 positions",
    "condition": "budget b = 1,080 positions, matched candidate budgets, ResNet-50 backbone",
    "direction": "+3.4 [95% CI +1.1, +5.2]",
    "uncertainty": "single seed, paired bootstrap CI",
    "scope": "val split only; no test-server submission",
    "screen_copy": ["42.1", "Ours", "38.7", "Baseline"],
    "spoken": "Our model reaches 42.1 mIoU, 3.4 points above the strongest baseline.",
    "say": "forty-two point one m-I-o-U",
    "source_1": "paper.pdf Table 2 / p.6",
    "source_2": "site/data/results.json",
    "visual_kind": "bar_delta",
    "before_label": "", "after_label": "",
    "caution": "single-seed comparison on the val split"
  }]
}
```
- **Two independent sources** — prefer *different artifacts* (PDF table + site JSON / repo data). PDF text + `main.tex` guards against typos but is **not independent** for factuality; mark `source_2_kind` (`independent` | `typeset`) and flag `typeset`-only claims.
- Add `say` whenever a token is ambiguous for TTS (metric names, benchmark names, model names, numbers with units).
- `visual_kind ∈ {stat3, matrix, bar_delta, gauge, fork, lanes, chain}` — 1:1 to shot templates. For `gauge`, fill `before_label` / `after_label` (what the ratio and the mean are measured against).
- **Chart binding fields** (qa_semantics): chart scenes carry `claimId`; the claim carries `ours_key`, `better: higher|lower` (primary metric), optional `secondary_better`/`secondary_ours_key` (secondary column), `deltaSigns: ["+","−"]`; derived claims carry `derived_from`, `for_scene` (so the scene's delta values must trace to them) and `recompute: [{expr:"8.5-5.8", expect:2.7, tol:0.001}]`; optional `must_show` (terms that must survive on screen/voice, e.g. `["25","55","90","33"]`) and `hedge_words` (e.g. `["slightly","a touch"]` — removing the qualifier fails the gate).
- 6–9 claims total: 3 headline stats, 1–2 result charts (with delta), 1 ratio/CI gauge if available, 1 design/comparison matrix or protocol, qualitative mechanism points.
- Keep the paper's **caution**; it often becomes the caption bar.

## 3. Pick the story spine (by paper type)

Common skeleton: **hook → 3 pillars/assumptions → identity + scope numbers → how it works (2–3 mechanism shots) → evaluation design → results → scope/limitations → callback → CTA**. Durations sum to 150 s; cuts on whole seconds; shot lengths ∈ {3, 5, 6, 8, 10, 11, 14} s (5/8/10/14 dominate).

### Spine A · Method / empirical paper (default: ML, vision, NLP, speech, bio-ML) — full 17-shot table
| # | Time | Shot type | Visual event / camera | Content |
|---|---|---|---|---|
| 1 | 0–10 | `hero` (2 phases, morph at ~6 s) | art pushes, light sweep; phase 2 title rises as art pulls back 3% | Problem in one sentence + the claim; 3 keywords = 3 contributions/pillars |
| 2 | 10–15 | `chapter` A (mint, `builtin:cards` or prop) | prop drops/lands, tabs 01/02/03 | Pillar 1: named idea + ≤ 8-word definition |
| 3 | 15–20 | `chapter` A (amber, prop, `whip` in) | camera whip L→R, prop swings in | Pillar 2 |
| 4 | 20–25 | `chapter` A (coral, prop, `whip` in) | camera whip, prop slides in | Pillar 3 |
| 5 | 25–36 | `paper` (`tunnel` in) | ray tunnel → white-out → paper fan floats in; stats count 0→v | Title, authors, **scope numbers only** (params / data size / tasks / speedup), not the main result |
| 6 | 36–46 | `chapter` 2-phase | phase 1 question → phase 2 named mechanism + node chain (2 items) | How it works #1: the core mechanism |
| 7 | 46–56 | `matrix` (+ `legend`) / `chapter` + UI screenshot | rows rise; focus row at mid-shot | Design space / architecture comparison / taxonomy |
| 8 | 56–66 | `fork` or `chapter` tree | trunk → fork grows, labels appear | Key experimental idea: what is held fixed (counterfactual / ablation) |
| 9 | 66–76 | `lanes` or `fork` | lanes grow, nodes light up | Evaluation protocol / data pipeline / two conditions |
| 10 | 76–90 | `chart` (14 s) | bars grow with count-ups, delta bar slides in | **Main result**: ours vs strongest baseline + delta with unit |
| 11 | 90–98 | `chart` (short) or `chapter` | flash cut; 2nd dataset / efficiency / scaling | 2nd result or cost dimension |
| 12 | 98–106 | `chapter` (flash) | prop + caption bar | Limitation / scope / failure mode (what does NOT work) |
| 13 | 106–114 | `chapter` 2-phase | phase 2 named insight + node chain | Analysis: why it works (probe, scaling, qualitative zoom) |
| 14 | 114–123 | `gauge` | arc sweeps with count-up; CI chips; navy bar rises | Robustness / win-rate / efficiency + CI + one caption question |
| 15 | 123–134 | `lanes` (2 phases via in-shot swap) or `matrix` focus | fog swap at mid-shot | Deployment / cost / what to match when comparing |
| 16 | 134–142 | callback (`hero`-style or `chapter` + `whip`) | hero object returns close, pulls back | Restate the lesson in one line ("Where did the paths first diverge?") |
| 17 | 142–150 | `outro` | title words, QR cards, tri-colour bar, footer; static hold | Title, authors, QR (paper/site, code), affiliations |

### Spine B · System / tool / benchmark / dataset — 15-shot table
| # | Time | Shot | Content |
|---|---|---|---|
| 1 | 0–10 | `hero` 2-phase | pain point as a question + 3 capability keywords |
| 2–4 | 10–25 | 3 × `chapter` (tabs 01–03) | capability 1/2/3 (+ real UI screenshot as `art` for one of them) |
| 5 | 25–36 | `paper` | title + 3 **scale** numbers (data size / speedup / tasks) |
| 6 | 36–46 | `chapter` 2-phase | how it works: pipeline overview (node chain) |
| 7 | 46–56 | `lanes` (or `chapter` + UI shot) | end-to-end pipeline / architecture lanes |
| 8 | 56–66 | `matrix` (+ `legend`) | features vs baselines / task taxonomy, focus one row |
| 9 | 66–76 | `fork` | benchmark protocol: splits, budgets, metrics held fixed |
| 10 | 76–90 | `chart` | headline comparison table as bars + delta |
| 11 | 90–98 | `gauge` | success rate / win-rate + CI |
| 12 | 98–106 | `chart` or `lanes` | efficiency / cost / scaling (2nd axis) |
| 13 | 106–123 | `chapter` 2-phase (→ in-shot swap `lanes`) | failure modes & maintenance; what to match |
| 14 | 123–134 | `chapter` / `lanes` | adoption: API / demo flow / quickstart |
| 15 | 134–150 | callback + `outro` | lesson line; QR: site + code (+ demo) |

### Spine C · Theory / position — 14-shot table
| # | Time | Shot | Content |
|---|---|---|---|
| 1 | 0–10 | `hero` 2-phase | paradox / claim + 3 assumption keywords |
| 2–4 | 10–25 | 3 × `chapter` | assumptions / definitions 1–3 |
| 5 | 25–36 | `paper` | title + scope numbers (theorems, domains, examples) or "3 propositions" as stats |
| 6 | 36–46 | `chapter` 2-phase | construction / reduction #1 (node chain) |
| 7 | 46–56 | `fork` | the proof split / decision tree (case A vs case B) |
| 8 | 56–66 | `lanes` | reduction / protocol lanes |
| 9 | 66–76 | `matrix` (+ `legend`) | positions vs regimes; focus one cell |
| 10 | 76–90 | `fork` or `chapter` | boundary condition / counterexample |
| 11 | 90–106 | `chart` or `gauge` **only if empirical check exists**; else `chapter` 2-phase | prediction check / sanity experiment |
| 12 | 106–123 | `chapter` → in-shot swap `lanes` | implications & limitations |
| 13 | 123–134 | `chapter` 2-phase | open problems (2 nodes) |
| 14 | 134–150 | callback + `outro` | takeaway; QR (arXiv/PDF, code if any) |

### Spine D · Survey / review
0–25 hook question + 3 decision pillars (5 s each) → 25–36 evidence scale (corpus counts on the `paper` fan) → 36–56 two reading examples (a dependency chain; a coverage `matrix` with focus) → 56–76 two conceptual shots (a taxonomy tree; a counterfactual `fork`) → 76–90 bar+delta → 90–106 before/after `fork`s → 106–123 mechanism + `gauge` (estimate with interval) → 123–134 two lane protocols (in-shot swap) → 134–142 callback → 142–150 outro. Adapt the counts to your own survey; never import another project's numbers.

### Spines E–G (short addenda)
- **E · Negative / null result**: A's skeleton but hook = "the effect everyone expects"; pillar 3 becomes "what we could not show"; results `chart` shows the null delta prominently (delta bar = "−0.4 pts, CI crosses 0"); limitation shot moves earlier (98–123); caption bars carry the hedges.
- **F · HCI / qualitative**: replace gauge with a `matrix` of themes × participants or a 3-case `lanes`; use 2 UI/screenshot `chapter` shots; numbers = participant counts, task time, SUS/NPS with CI.
- **G · Resource / benchmark**: Spine B, with `matrix` for dataset composition, `chart` for coverage vs existing, `lanes` for collection + QC pipeline, and license/ethics caption bars.

**Choosing**: new method + experiments → A. Users run it → B. No data / formal → C. Reviewing an area → D. Null result → E. Interviews/themes → F. Data resource → G.

## 4. Narration rules (spoken layer)

- 350 ± 25 words for 150 s (~140–150 wpm incl. pauses, active speech ≈ 105–115 s). **Never estimate durations as words/2.4 s** — synthesize each sentence and measure; schedule from real durations.
- One sentence ≤ 16 words; one sentence = one visual beat (a TTS cue is an edit point).
- **Open shots with tension** — but do NOT make every shot a question: question-openers in ≤ 6 of 17 shots; others start with a contrast ("Before: …"), a number, or an imperative ("Start before payment."). Use one true turn (56–66 or 76 s) where the obvious answer is wrong.
- **Order = screen order**: say numbers in the order they count; say bar A then bar B; say the delta when the delta bar lands.
- **Spoken ≠ screen copy — checkable rule**: the narration sentence and the on-screen copy for the same element must not share a verbatim n-gram longer than 4 words (after lower-casing / stripping punctuation). Example pair: screen "Generate another candidate with the same approach." / voice "Continue. Give the current approach one more chance to produce a better candidate." (no 5-word overlap).
- **Concrete mechanism talk, zero hype**: verbs and nouns from the paper; no "revolutionary / game-changing / state-of-the-art" adjectives.
- **Hedge ladder** (say it like the paper): seeds/runs (single-seed?), n (how many pairs/positions/datasets), CI / variance, run-correlation ("pairs nested in streams"), baseline fairness (same budget/backbone/tuning), metric choice, scope ("val split", "in the evidence reviewed"). Pick the highest rung the paper supports; put it in the caption bar or a footnote, not buried.
- **Pronunciation**: give `say` spell-outs in the ledger for tokens the TTS will mangle (metric names, model names, numbers with units, acronyms).
- **Timing loop**: TTS each sentence separately → measure → `start` 0.15–0.55 s after the scene (or phase) start, end ≥ 0.15 s before the next transition pre-roll (curtain −0.32 s, tunnel −0.98 s, whip −0.18 s, flash −0.20 s). Inter-sentence gaps 0.3–2.2 s (≥ 0.15 s, ≤ 3 s). `qa.py` enforces all of this.

## 5. On-screen copy rules (written layer)

- **Hero title**: 2-part line, sans 800 warm-ink clauses + key clause in serif bold italic accent; ≤ 3 lines, ≤ 20 chars/line at 120 px. Phase 2 (morph at ~6 s) restates the decision + 3 keywords/choices.
- **Chapter titles**: 1–2 words, accent-coloured (your method's named components or the paper's own section words). Series of three → add `series:{index,labels:["01","02","03"]}` tabs.
- **Light titles**: question/claim split between ink sans and deep-accent serif ("Who gets" + "to decide?"). For journal feel, an all-serif run (`"s":"serif"`) is allowed.
- **Eyebrows**: mono uppercase provenance (`03 / RESULTS`, `TAB. 2 / MAIN RESULT`).
- **Caption bars**: exactly one per shot, ≤ 14 words, a *design insight* or a *hedge*, not a number summary.
- **Matrix legend**: whenever cell codes are not self-explanatory, supply `legend:[{code,label}]` (any 1–2 letter codes allowed; `T/C/S/A/E/H/V/X` are just the engine's pre-styled chip classes).
- **Outro**: title + subtitle + authors + one ≤ 10-word takeaway (optional `subtitle` second line) + 2 QR cards + affiliations footer.

## 6. Fact-check & policy gates

1. Every on-screen number → ledger with 2 sources (prefer different artifacts) + comparator + n + condition; paste the appendix table into `script.md`.
2. Put the paper's own caveat on screen (caption bar or footnote).
3. **Anonymity**: double-blind → no repo/site URLs, no QR, no author names or institution logos; use "Paper (anonymized)" or drop the outro QR cards; confirm with the user before rendering.
4. Logos: official marks only when permitted; otherwise typographic wordmarks.
5. Music/SFX: synthesized bed or licensed; record licence. TTS: don't clone a real person without consent.
6. Figures: never let an image model draw plots/numbers; quantitative visuals come from the ledger via the HTML engine.

## 7. Cut variants (plan them in `meta.cutsNote` while scripting)

| Cut | Keep | Drop / compress |
|---|---|---|
| **90 s** | hook (8 s) → 3 pillars (12 s) → paper+3 stats (9 s) → mechanism #1 (12 s) → main chart + delta (14 s) → gauge (9 s) → limitation (9 s) → callback (7 s) → outro (10 s) | 2nd mechanism, protocol fork, 2nd result |
| **60 s** | hero phase 1 only (6 s) → 3 pillars (9 s) → paper stats (8 s) → one mechanism (11 s) → main chart + delta (12 s) → callback (6 s) → outro (8 s) | everything else; caption bars carry hedges |
| **30 s** (social) | hook (5 s) → one mechanism (7 s) → main result (8 s) → callback + CTA card (10 s) | all setup; QR replaced by one URL card |

## 8. Worked examples

**Survey paper (Spine D, shape only)** — hook question → 3 decision pillars → corpus scale (reports N, contrasts M, families K — from your own abstract) → one coverage matrix with a focus row → a bar+delta result → a gauge with interval → two protocol lanes → callback → outro.

**Hypothetical vision method (Spine A)** — hero (2 phases): "One depth map. Which pixels can you trust?" → "Three promises. One network."; 3 pillar chapters (Geometry / Uncertainty / Fusion) with prop images on the same stage; paper fan + stats "42.1 mIoU · 3.4 pts · 1/3 params"; mechanism chapter 2-phase ("Query features" → "Geometry-aware fusion"); matrix of 6 baselines × 4 properties with legend; protocol fork (matched budget/backbone); main chart 42.1 vs 38.7, delta "+3.4 mIoU · 62% fewer params"; gauge win-rate 8/10, CI [+1.1, +5.2]; lanes train/infer; callback with the depth cube returning; outro QR (paper, code). All numbers from that paper's Table 2 + site/data.
