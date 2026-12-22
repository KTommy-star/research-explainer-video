# 08 · Paper-agnostic understanding & asset generation (v3)

> **The one capability that matters:** a new paper arrives as PDF/LaTeX + README + website — *nothing* like the example film. The skill must **understand what the paper actually says**, then **produce a story, palette, motif cast and assets that are correct for THAT paper**, with **zero reliance on any example's pictures, colours, phrases or templates**. This file is the operating manual; `tools/paper_digest.py`, `tools/style_extract.py`, `tools/qa_semantics.py`, `tools/init_project.py`, `builtin:motif:*` and `references/02/06/07` implement it.

## 1. Inputs & the contract

| You get | You extract (mechanically, with provenance) | Never do |
|---|---|---|
| `paper.pdf` (any venue, maybe anonymized / two-column / scanned) | verbatim abstract, section list, figure/table captions, 60 candidate "number sentences" with PDF page | don't trust memory; don't paraphrase numbers |
| `main.tex` (alone is enough — `input_mode: tex`) | `\title`, authors + affiliations, `\abstract`, section names, captions+labels, table cells, `\newcommand` values, figure list, plain LaTeX body for number mining | don't strip the condition/hedge in the caption |
| `README.md` | tagline, links, counts | don't turn a README marketing line into an academic claim |
| `site/` (html/css/data) | brand colours, fonts, exact feature words, `data/*.json` numbers, URLs | don't copy site marketing prose as narration |
| *(optional)* figures / screenshots | palette anchors, real visuals for `paper` pages or UI "product shots" | never redraw a plot by hand with made-up numbers |

**Correctness contract** (checked by `tools/qa_semantics.py`):
1. every on-screen/spoken number exists in `evidence-ledger.json` (fields: `value, comparator, n, condition, direction, uncertainty, scope, spoken, say, source_1, source_2, source_2_kind, caution`);
2. **derived numbers must be ledgered as derived** (e.g. a difference `c = a − b` in its own claim with `claim_type: empirical`, `derived_from`, source "computed from C2" and a `recompute` expression);
3. every ledger claim's numbers must appear verbatim in `paper-digest.json` (abstract / number sentences / captions) — no number without a quotable location;
4. spoken vs screen copy: no verbatim n-gram > 4 words (`qa_semantics.py` enforces);
5. `meta.cast[]` documents every visual entity with `source ∈ {builtin, generated, paper_figure, paper_page, site_screenshot}` + a verbatim `grounding` quote (abstract/section/caption/page);
6. **optional guards**: if you configure a private seed manifest (`assets/template/seed_manifest.local.json`) or identity blocklist (`identity_blocklist.local.json`), no referenced file may SHA-256 / dHash-match a listed seed asset and no listed brand word, banned phrase, signature colour trio or narration line may appear — unless `--allow-reference-demo` is passed for that reference project. Both files ship empty.

## 2. Step 1 — understand the paper (paper_digest.py → digest → ledger)

```bash
# you have the repo checkout (+ site): one flag finds paper (PDF or .tex), README, site css/html, figures
python tools/init_project.py --dir ../myfilm --short-name "PaperX" --repo ../PaperX-repo --brand PX --brand-sub "PAPER TAGLINE"
# or explicit: PDF **or** LaTeX (either one works), README, site html/css, figures
python tools/init_project.py --dir ../myfilm --short-name "PaperX" \
    --tex paper/main.tex --readme README.md --site repo/site/index.html \
    --images fig-000.png assets/teaser.png --brand PX --brand-sub "PAPER TAGLINE"
# → scaffolds the whole project (no seed assets): inputs/ paper-digest.{json,md} (input_mode pdf+tex|pdf|tex) theme.extracted.json
#   style-brief.md evidence-ledger.json script.md storyboard.json (valid 8 s skeleton, builtin motif, renders as-is)
```
Read `paper-digest.md` in this order: **abstract → captions → candidate number sentences (by page) → sections**. Then fill the ledger:
- **Named idea** = the method/procedure name in the abstract (e.g. "Rollout-and-Gate" in a fictional paper); use it identically everywhere (title, narration, keywords).
- **The problem in one sentence** — usually the first 1–2 sentences of the abstract.
- **Mechanism** — the abstract's verbs: what is replayed / compared / gated / scored? One mechanism = one `chapter` shot with node-chain items or a builtin motif.
- **Headline numbers** — only from abstract / Table captions; keep `±`, `%`, "7 of 8", "0 of 12", "… when excluding" attached. Distinguish *primary protocol* numbers from *exploratory* ones; the film uses the primary protocol and says so.
- **Design facts** (no numbers) — build a `claim_type:"design"` entry with its quote (e.g. "no learned value critic").
- **Hedges** — scan the abstract/captions for scope words (pre-registered, frozen traces, matched controls, single seed, cross-protocol). Pick the highest rung your shot can carry → caption bar / footnote.
- **Numbers the TTS will mangle** → write `say` (acronyms spelled out, decimals in words).

**Misread checklist** (common LLM failures on arbitrary papers):
| Trap | Example shape | Guard |
|---|---|---|
| abstract says "improving 7 of 8 participants with 0 degraded" → write "8/8 improved" | wrong direction | copy the quote; number must match ledger text |
| primary protocol vs exploratory protocol | paper reports both | put the protocol name in `meta[]` / eyebrow |
| ± is SD or CI? seeds or participants? | "±4.51" over three seeds | `uncertainty` field + caption |
| derived vs measured | a difference of two reported means | own claim, note "derived", `recompute` |
| venue/author fabrication on an anonymized PDF | "Anonymous Author(s)" only | anonymized → no names/links/QR/logos |
| spine misuse | survey copy on a method paper | see `02` §3 A–G; pick the spine before writing copy |

## 3. Step 2 — from meaning to motif cast (asset decision procedure)

1. **Extract the manipulation triple** from the abstract: **E** = entity being manipulated; **O** = operation on E; **V** = evidence artifact. Example (fictional): E = a candidate answer at a checkpoint; O = fork between commit vs bounded deferral; V = a protocol grid + a paired bar chart.
2. **Pick cast slots** — 1 abstraction motif (`m1`, dark hero / mechanism), 0–2 supporting motifs or props, 1–2 real evidence artifacts (`p*`), optional generated hero only if a concrete physical thing exists and the authors' own figures confirm it.
3. **Prefer builtin motifs for abstract mechanisms** — they are theme-aware, text-free, animated, need no image generation, and cannot hallucinate a wrong object:

| Mechanism verb (from the abstract) | Builtin motif | Native pair |
|---|---|---|
| commit vs defer, branch, choice, search fork | `builtin:motif:branch` | hero |
| pipeline, rollout, encode→fuse→gate, multi-stage | `builtin:motif:flow` | chapter |
| layers, stack, iterative refinement, memory/slices | `builtin:motif:stack` | chapter |
| benchmark grid, dataset table, taxonomy | `builtin:motif:grid` | chapter |
| analysis, probe, measurement, verification, uncertainty | `builtin:motif:lens` | chapter |
| candidate generation / pool of items | `builtin:cards` (accent-coloured stack) | chapter |
| real evidence (title page, Fig. 1, UI screenshot) | `paper_page` / image | paper / chapter |

   `motifLabels:[{t,x,y,size}]` adds SVG text labels in motif coordinates (760×760) when the motif needs named steps.
   If the paper's core object is a concrete thing shown in its own figures (a robot, a chip, a molecule, a UI), you may generate a hero with prompt **P4** (`[LOCK]/[SUBJECT]/[SAFE ZONE]/[NEGATIVE]`), cast sheet first, then `qa_art.py`.
4. **Write `meta.cast`** with one line per entity: `{id, role, source, grounding: "<verbatim quote>", asset}`. `qa_semantics.py` FAILs on missing grounding or source.
5. **Theme**: from the paper's own figures/site tokens (`style_extract.py --images … --css …`), review the WCAG report, then set `meta.theme` + `themeNote`. Never keep the engine fallback palette as if it were the paper's identity. Builtin motifs, HUD, cards, curtain, tunnel, chips, gauge and tri-colour all follow the tokens.
6. **Anonymity**: anonymized manuscripts → `project.anonymized: true`, authors = "Anonymous Author(s)", no QR/links/logos; brand = method acronym or short project name only.

## 4. Zero-asset quickstart for a brand-new paper (≈30–45 min of skilled work)

```bash
pip install playwright pillow numpy imageio-ffmpeg edge-tts jsonschema opencv-python-headless "qrcode[pil]"
cd "$SKILL/assets/template"
# 1) scaffold (runs digest + style_extract; starter storyboard renders immediately with a builtin motif)
python tools/init_project.py --dir ../paperx --short-name "PaperX" --pdf paper.pdf --tex main.tex --readme README.md --site site/index.html \
    --images figs/fig1.png --brand PX --brand-sub "SHORT TAGLINE"
# 2) read paperx/paper-digest.md → fill style-brief.md, evidence-ledger.json (P0/P1), script.md (P2, rubric 07), storyboard.json (P3; P3b for long films)
# 3) real pages for the paper fan (150 dpi) + optional cast images (P4, qa_art)
pdftoppm -f 1 -l 1 -r 150 -png paperx/inputs/paper.pdf paperx/assets/paper_page1
# 4) narration → audio (tts_edge fills/updates wavs → fit_narration schedules starts + auto-rates overflowing cues → make_audio)
python tools/pipeline.py audio --storyboard ../paperx/storyboard.json
# 5) everything else in one command: preflight gates → render (auto chunks) → qa → deliver
python tools/pipeline.py full --storyboard ../paperx/storyboard.json --out ../paperx/out/final.mp4
```
No step copies or references template `assets/*` — the starter uses `builtin:motif:*` so a new paper is visually complete before any image generation.

## 5. What the gates can and cannot catch

| Caught automatically | Still needs a human / second model |
|---|---|
| configured seed-asset reuse (SHA-256 + dHash); configured brand/copy leftovers | whether the **story spine** fits the paper type |
| numbers not in ledger; narration digits not in ledger | equal-number coincidence (e.g. "8" participants vs "8" something else) |
| n-gram > 4 between voice and scene copy | whether the hedge is *sufficient* (calibration of "primary protocol") |
| cast entries without source/grounding; missing assets | whether a generated picture is semantically right (object vs mechanism) |
| layout overflow/overlap/title lines; LUFS/TP; motion gate; QR decode | listening (pronunciation of names, prosody, pacing feel) and cold-read comprehension |

Sabotage checks to run when you change the tools (`cp storyboard.json /tmp/x; edit; rerun`): change a chart number; flip a sign; swap two bars' labels; delete a ledger claim; edit a narration digit; add an un-ledgered stat; reference a seed asset under a new name / resized copy; copy a configured signature palette; put a configured brand word into `brand`; add a URL to an anonymized film; write an overclaim ("guarantees"); reuse a narration sentence from the reference list. All should FAIL `qa_semantics.py` (see `09-review-protocol.md` §3).

## 6. Public proof — third-party, PDF-only 150 s film (SoftLimb, arXiv:2612.25893)

`examples/softlimb-150s/` — a public third-party paper (*Buoyancy-Assisted Phase-Change Actuation of a Soft Robotic Limb Using Ambient Thermal Stimuli*, Kanazawa University; **not the author's own work**) given to the pipeline as **one PDF only** — no TeX, no website, no repo, no site colours, no video-friendly claim list beyond the abstract.

- 15 scenes / 150.0 s / 30 cues / 328 words; hero generated from scratch (P4: pouch-limb prototype under a warm lamp; `qa_art` 0 FAIL); 2 builtin motifs (stack, flow); 2 real paper pages + 3 ingested real figures; palette derived from the paper's FLIR / prototype figures.
- Gates: `qa.py` 0 FAIL · 1 WARN (second source is the paper itself — PDF-only) · 23 PASS; `qa_semantics.py` 0 FAIL · 1 WARN · 20 PASS; `qa_layout.py` 0/130; audio lint 0/0.
- Cold read (3 LLM-proxy readers): Q1–Q3 **3/3**, Q4-with-condition **3/3**; trust 7.5–8, pacing 6.5–7, clarity 7–7.5 — criticisms recorded in `09` §1.
- Independent audit: zero hard numeric errors; six honesty/copy fixes landed in v2 (`09` §2, `05` §6 [c]).
- One-command run: `pipeline.py full --skip-audio` → auto 5 scene-aligned chunks (3 jobs) **179.9 s wall vs 350 s single pass**; 9000 frames / 150.00 s verified; `qa.py` 0 FAIL 1 WARN 23 PASS; deliver (contact sheet, review packet, poster). Log: `examples/softlimb-150s/qa/pipeline_full_chunked.log`. Third-party paper inputs/figures are not redistributed.
- Tools exercised: `paper_digest.py --ocr auto` (offline RapidOCR fallback for scanned PDFs, two-column ordering), `doctor.py`, `review_packet.py`, chart binding (`claimId`, `ours_key`, `better`, `secondary_better`, `deltaSigns`, `for_scene`, `recompute`, `must_show`, `hedge_words`), `stat.d` / `titlePx` / `passDecimals`, 16×16 dHash seed quarantine, palette / overclaim / anonymized gates, `acts.py` (style lock `v1:3a26ef81410a5ce0`), `fit_narration.py`.

## 7. Hardening log (what the second review round fixed)

| Finding | Fix landed |
|---|---|
| a self-declared storyboard flag bypassed the reference guards | bypass is **CLI-only** (`--allow-reference-demo`); storyboard flags ignored |
| a resized/JPEG copy slipped past SHA | seed manifest stores **dHash16** too; Hamming ≤ 24/256 → FAIL; exact SHA match still FAILs |
| copying the reference palette verbatim passed | optional **palette quarantine** (≥ 3 configured signature colours within ΔE < 12 → FAIL); engine default theme is now **neutral** |
| brand word / tagline / narration variants slipped past string match | unicode-normalised banned phrases + brand-word rule + ≥ 5-word overlap with the configured reference narration list |
| numbers accepted from `condition/unit/caution/spoken` and `abs()` ignored signs | allowed set narrowed to **core** numbers (value / screen_copy / direction / n), **signed** comparison, numbers embedded in names ignored (e.g. "GPT-4V", "ResNet-50") |
| a fabricated number passed because *any* number matched | digest cross-check is **all() per value**; digest missing → FAIL; `derived_from` claims exempt but must be marked; arithmetic `a × b = c` in `n` verified; `tab:/fig:` labels must exist in the digest |
| narration reversed, bars swapped, header lies | direction binding: lower-is-better claim ⇒ row1 > row2 & negative delta; narration order of the two headline numbers must match the ledger; contradictory verb FAIL |
| invented cast quotes; anonymized film with URLs/QR; overclaim wording; chapters out of order | cast grounding must be a **verbatim digest substring** (≥ 8 words) or a page/Fig. citation; anonymized gate rejects URLs/handles/QR/digest links (`init_project --anonymized` scrubs); overclaim watchdog with `overclaimApproved` quotes; chapter monotonicity check |
| digest corruption (abstract decimals merged, raw LaTeX captions, nested macros) | `expand_macros` (brace-aware, safe lambda replacement) + `clean_latex` + captions 700 chars; page-by-page PDF fallback kept |
| motif semantics empty; chapter tabs on single-phase shot | `motifLabels[]` (SVG text labels in motif coordinates); single-phase chapters drop `series` tabs |
| starter failed its own gates | starter has empty narration, runs `init_project --anonymized` cleanly; qa.py (schema + layout + semantics) = 0 FAIL |
| misleading "validated" claims | `05` logs distinguish automated gates from human steps; limits are listed in each log entry and in `README.md` |

## 8. Honest limits

- One public third-party 150 s proof (SoftLimb); a wider 6–10-paper suite is still the next step.
- Cold reads are LLM proxies (3 readers), not humans.
- Semantic-equivalence errors, label-only swaps and insufficient hedges still need a second-model audit or a person.
- OCR two-column ordering is imperfect; Windows / Linux are untested (macOS + Chrome 159 measured).
