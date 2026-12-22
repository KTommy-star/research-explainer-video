# 07 · Script & storyboard rubric (gate before rendering)

Score the script/storyboard (not the render) before spending render time. 10 items × 5 points = 50; **≥ 38 to proceed**, any item ≤ 2 → fix and re-score. Use the cold-read protocol with 3–5 people who have not read the paper.

## A. Rubric (5 = excellent · 3 = acceptable · 1 = missing)

| # | Item | 5 looks like | 1 looks like |
|---|---|---|---|
| 1 | **Hook** | names a concrete tension in ≤ 12 words, a non-expert feels the stake | abstract noun phrase ("A novel framework for…") |
| 2 | **One-line claim** | viewer can repeat it verbatim after one watch | claims stacked, no single thesis |
| 3 | **Named idea** | the method/idea has a short memorable name used consistently | generic "our approach" |
| 4 | **Mechanism depth** | ≥ 1 shot explains *how* with a concrete operation (copy state / fuse map / retrieve card) | only says "it works well" |
| 5 | **Headline number + condition** | number, comparator, dataset/budget, uncertainty all visible or spoken | naked number ("+3.4!") |
| 6 | **Hedge fidelity** | caveats match the paper's own language; no over-claim | "solves / proves / guarantees" |
| 7 | **Screen vs voice** | no verbatim n-gram > 4 words between VO and on-screen copy; each adds something | VO reads the slide |
| 8 | **Rhythm** | 17 shots ± 2, cuts on whole seconds, no two consecutive static shots, a turn at 55–80 s | 8 talking-head equivalents in a row |
| 9 | **Payoff & callback** | closing line restates the hook's answer; CTA is concrete | ends on "thank you" or a title card |
| 10 | **Identity** | palette / type / motif / copy trace to THIS paper (style-brief filled, none of the reference leftovers) | reference palette / mascot / wording on another paper |

## B. Cold-read protocol (5 min, 3–5 people)

1. Play the cut **once** (or read `script.md` at 143 wpm) without pausing; no handouts.
2. Ask each viewer, in this order, without prompting: ① What problem was this about? ② What is the idea called? ③ How does it work — one sentence? ④ What was the main number, and on what condition? ⑤ What would you do next?
3. Pass = ≥ 4/5 viewers answer ①–③ correctly and ≥ 3/5 give ④ **with its condition**.
4. Fail → do not tweak visuals; fix the script: add a mechanism shot, move the result later, simplify a pillar, rewrite the hook.

## C. Automatic checks (run before rendering)

```bash
python tools/qa_script.py --storyboard storyboard.json     # rule-7 mechanics: words vs duration·143, ≤16-word sentences, question share,
                                                           # overall pace (words/duration) vs articulation rate (words/speech s), coverage/gaps
python tools/qa.py --storyboard storyboard.json            # schema, transitions, narration lint, assets, QR, layout, (motion with --video)
python tools/qa_layout.py --storyboard storyboard.json --every 1.0   # 0 issues required (titles >3 lines, overflow, overlap, broken images)
python tools/qa_art.py --storyboard storyboard.json        # safe-zone luma, dominant colour vs bg0, foreign hue
```
- Timing: after `tts_edge.py`, run `python tools/fit_narration.py --storyboard storyboard.json` — it schedules every cue `start` from the measured wav durations (0.24 s after its scene/phase, ≥ 0.20 s before the next transition pre-roll, gaps ≥ 0.45 s), raises the `rate` of a cue that still overflows (re-voicing only that cue) and mirrors the qa audio lint. No hand-tuning of starts.
- `qa.py` audio lint fails on: narration before its scene, ending inside a transition pre-roll, gap < 0.05 s, end within 0.15 s of film end.
- Verbatim n-gram rule can be checked with a 10-line script: lower-case, strip punctuation, list 5-grams of each narration sentence and of its scene's screen strings; intersection must be empty (allow proper nouns).
- `meta.theme` must differ from the engine fallback unless the project is the reference project; `meta.brand` must not contain a word from a configured identity blocklist.

## D. Reviewer sign-off (record in `script.md`)

```
Rubric: 42/50 · Cold read: 4/5 (items ①②③), 3/5 (④ with condition)
QA: qa.py 0 FAIL 0 WARN · layout 0 issues / N samples · art 0 FAIL
Reviewer: <name / agent>   Date: <date>   Open risks: <…>
```
