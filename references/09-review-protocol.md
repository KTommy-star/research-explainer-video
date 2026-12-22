# 09 · Review protocol: cold read, second-model audit, sabotage battery

Automated gates (`qa.py`, `qa_layout.py`, `qa_art.py`, `qa_semantics.py`) only catch **literal / structural** errors. Two things they cannot judge: *does a first-time viewer understand the film?* and *does each sentence actually mean what the paper means?* This protocol covers both, with explicit honesty labels.

## 1. Cold read (first-time viewer test) — `tools/review_packet.py`

```bash
python tools/review_packet.py --storyboard storyboard.json --sheet qa/snap_all.jpg --video out/final.mp4
# → qa/review_packet.md (questions, scoring grid, audit checklist, sign-off; no answer keys in the cold-read section)
```
- **Viewers**: 3 independent LLM agents as a **proxy** when humans are unavailable (never call them human viewers), or ideally 3–5 people who have not read the paper. Each viewer gets **only** `script.md` + contact sheet (`qa/snap_all.jpg`) or the video — explicitly forbidden from opening the paper, ledger, digest or skill docs.
- **Play once** (script at ~143 wpm ≈ the film), answer from first impression, no re-reading:
  - Q1 What problem does this work solve? (one sentence)
  - Q2 What is the method/device called? What is the core idea?
  - Q3 How does it work — one concrete mechanism?
  - Q4 What is the headline number, **and under what condition** (comparator / environment / n)?
  - Q5 What would you do next / which line stuck?
  - plus trust / pacing / clarity scores (0–10) and jargon-or-advertising flags.
- **Pass bar** (07 §B): Q1–Q3 correct in ≥ 4/5 viewers (3/3 for a 3-viewer proxy); Q4 **with condition** in ≥ 3/5 (2/3 proxy).
- **Record verbatim criticisms** — they drive the next edit; do not average them away.

### Log — SoftLimb 150 s film (3 independent LLM cold-readers, 2026-12-20)
- Q1–Q3: **3/3 correct** (problem: bend a soft limb with no pump/motor using ambient heat + warm water; named idea: buoyancy-assisted phase-change actuation, pouch of HFE-71DE, buoyancy unloading the hinge; mechanism: ~45 °C vapour pressure pushes the hinge, 8.5 mm pouch expansion → 90°).
- Q4 with condition: **3/3 correct** (8.5 vs 5.8 mm under the same lamp in air, both 90°; warm 55 °C water 345 s → 90° at 1.84 °/kJ vs normal 25 °C water 600 s / 60 kJ → 33° at 0.55 °/kJ; thick pouch, partially submerged; 100 W lamp at 10 cm: 35 s / 3.5 kJ).
- Trust 7.5–8 / pacing 6.5–7 / clarity 7–7.5. Recurring criticisms: **56–116 s is number-dense and slightly rushed**; early 25 s is slow; "degrees per kilojoule" / "less thermal mass" pass by too fast; "Does thicker buy expansion?" sounds ungrammatical; "the environment does the rest" / "a small step toward amphibious soft robots" feel slogan-like; **no real action or thermal-camera footage** — the biggest trust gap for an experimental paper; HFE-71DE / basking lamp are unexplained at first mention.
- Actionable follow-ups (recorded, not yet applied to the film): simplify one chart scene in 56–116 s (or shift 6 s), rephrase the S08 title to "Does a thicker pouch expand more?", add one real thermal-camera frame (Fig. 6) as a full-bleed still or a 5 s P5 motion clip, gloss "HFE-71DE (a low-boiling working fluid)" on first mention.

**Long films (acts, `references/10`):** run the cold read on the merged film, but give each reader the act time ranges (e.g. 0–46 / 46–84 / 84–116 / 116–150 s) so a weak act is localised; `acts.py merge` already printed the per-act table. The second-model audit can be done act by act against the act's ledger claims.

## 2. Second-model fact & semantics audit

Give an independent auditor (another model or a careful colleague) read access to `paper.pdf`, `evidence-ledger.json`, `paper-digest.json`, `storyboard.json`, `script.md`, and the contact sheet, and ask (prompt in `04` P6 + the checklist below):
1. every on-screen/spoken number → ledger core number → paper table/abstract (sign, unit, condition, n, ±, derived math);
2. direction/order statements ("slightly more efficient", "stalls near 33°") vs the paper's own wording;
3. conditions & hedges that must survive on screen (protocol name, N = 2, single thick pouch, kettle pre-heating 14.4 kJ, "lower thermal mass" is the paper's explanation);
4. claims the paper itself hedges (feasibility study; "potential"; future work) — the film must not upgrade them;
5. semantic errors that are numerically invisible (equal number, different meaning; removed hedge; causal overreach).

### Log — SoftLimb 150 s audit
See `thirdparty-auditor` findings recorded in `05` §6 [J]: numbers verified against Tables I–III / abstract; follow-ups applied where needed (e.g. `condition` wording, narration/ledger sync).

## 3. Sabotage battery (regression for the gates themselves)

Run on a **copy in /tmp** every time you touch `qa_semantics.py` (expected: ALL FAIL; anything that passes is a hole to close or document):
| # | Mutation | Expected | Notes |
|---|---|---|---|
| 1 | flip a delta sign (`−84.67` → `+84.67`) | FAIL | signed comparison + `deltaSigns` |
| 2 | swap the two chart rows | FAIL | `better` / `ours_key` |
| 3 | reverse narration order / wrong verb ("climbs") | FAIL | per-scene order + verb check |
| 4 | fabricate a cast quote | FAIL | verbatim substring of digest |
| 5 | smuggle a number via `condition` | FAIL | core-number narrowing |
| 6 | copy the reference project's signature palette | FAIL | palette quarantine (identity_blocklist.local.json) |
| 7 | `brand = "<reference brand word>."` | FAIL | normalised identity check |
| 8 | put a URL/QR in an anonymized film | FAIL | anonymized gate |
| 9 | write "guarantees" | FAIL | overclaim watchdog |
| 10 | reuse a resized/JPEG seed image | FAIL | SHA + 16×16 dHash ≤ 24/256 |
| 11 | run the reference project without `--allow-reference-demo` | FAIL | CLI-only override |
| 12 | add a non-derived claim whose value is not in the digest | FAIL | all-values digest cross-check |
| 13 | **equal number, different meaning; delete a hedge sentence; non-numeric factual error** | *not caught* | must be caught by cold read + second-model audit — document as human/model-review items |

## 4. Sign-off block (paste into `script.md`)

```
Rubric (07): __/50 · Cold read: __/__ (Q1–Q3) · __/__ (Q4 with condition) · viewers: human / LLM-proxy
qa.py __ FAIL __ WARN · layout 0 / __ · semantics __ FAIL __ WARN · qa_art __ FAIL · qa_layout text-overflow clean
Sabotage battery: __/12 caught (document the rest)
Open risks / follow-ups: <…>      Reviewer: <…>      Date: <…>
```
