#!/usr/bin/env python3
"""Build a review packet for independent cold-readers & fact auditors (see references/09-review-protocol.md).

Writes qa/review_packet.md with: project facts, the 5 cold-read questions + scoring grid, audit checklist
(number → ledger → digest), sign-off table, and paths to the contact sheet / script / video.
The packet intentionally does NOT include answer keys (ledger/digest) in the cold-read section.

Usage:
  python tools/review_packet.py --storyboard storyboard.json [--sheet qa/snap_all.jpg] [--video out/final.mp4]
"""
import argparse, json
from pathlib import Path

COLD_QS = [
    "Q1 这篇工作解决什么问题？（一句话）",
    "Q2 方法/装置叫什么名字？核心思路是什么？（一句话）",
    "Q3 它是怎么工作的？说出一个具体机制/操作。",
    "Q4 最重要的数字是什么？在什么条件下得到的？（写出数字 + 条件/口径）",
    "Q5 看完你下一步会做什么 / 记住了哪一句话？",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--sheet", default="qa/snap_all.jpg")
    ap.add_argument("--video", default="out/final.mp4")
    ap.add_argument("--out", default="qa/review_packet.md")
    args = ap.parse_args()
    sbp = Path(args.storyboard).resolve(); base = sbp.parent
    sb = json.loads(sbp.read_text(encoding="utf-8")); meta = sb.get("meta", {})
    D = meta.get("duration"); n_sc = len(sb.get("scenes", [])); narr = (sb.get("audio") or {}).get("narration") or []
    words = sum(len(n.get("text", "").split()) for n in narr)
    out = base / args.out; out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Review packet — {meta.get('title', '')}",
        "",
        f"- duration: **{D} s** · scenes: **{n_sc}** · narration cues: **{len(narr)}** ({words} words)",
        f"- brand: `{meta.get('brand','')}` / `{meta.get('brandSub','')}` · referenceDemo: `{bool(meta.get('referenceDemo'))}`",
        f"- video: `{args.video}` · contact sheet: `{args.sheet}` · script: `script.md`",
        "",
        "## A. Cold-read (first-time viewers — do NOT open the paper, ledger or digest)",
        "Read `script.md` once at ~143 wpm or watch the video once; answer from first impression:",
        "",
    ] + [f"- {q}" for q in COLD_QS] + [
        "",
        "| viewer | Q1 | Q2 | Q3 | Q4 (+condition) | Q5 | trust /10 | pacing /10 | clarity /10 |",
        "|---|---|---|---|---|---|---|---|---|",
        "| A |  |  |  |  |  |  |  |  |",
        "| B |  |  |  |  |  |  |  |  |",
        "| C |  |  |  |  |  |  |  |  |",
        "",
        "Pass (references/07 §B): Q1–Q3 correct in ≥ 4/5 viewers (or 3/3 for a 3-reader proxy); Q4 **with its condition** in ≥ 3/5 (≥ 2/3 proxy).",
        "Also record: one-line memory, visuals remembered, phrases that felt like jargon / advertising.",
        "",
        "## B. Fact & semantics audit (auditor may open paper.pdf, evidence-ledger.json, paper-digest.json)",
        "- [ ] every on-screen / spoken number exists in `evidence-ledger.json` core numbers (value / screen_copy / direction / n) with signed comparison",
        "- [ ] every non-derived claim's core value appears verbatim in `paper-digest.json` (digest required; `derived_from` claims recompute correctly, e.g. 8.5−5.8=2.7, 90−33=57, 35−81=−46)",
        "- [ ] direction/sign/order binding: chart rows vs `better`/`ours_key`, `deltaSigns`, narration order & verbs; arithmetic in `n` (`a × b = c`)",
        "- [ ] conditions & hedges survive on screen (protocol, n, ±, `caution`); no overclaim wording (`guarantees`, `always`, `proves`…)",
        "- [ ] cast: every visual entity has `source` (builtin/generated/paper_figure/paper_page/site_screenshot) + verbatim grounding",
        "- [ ] identity: no reference-film brand / copy / palette / seed assets (SHA + 16×16 dHash); anonymized projects carry no URLs/QR/handles",
        "- [ ] semantics not expressible as number equality: does each sentence say what the paper says? (second-model / human judgement)",
        "",
        "Sabotage battery (run on a copy in /tmp): flip a delta sign · swap two rows · reverse narration order or verb · fabricate a cast quote · smuggle a number via `condition` · copy the reference palette · paste a reference brand word into `brand` · add a URL to an anonymized film · write an overclaim · reuse a resized seed image. All should FAIL `qa_semantics.py`.",
        "",
        "## C. Sign-off",
        "```",
        "Rubric (07-script-rubric): __/50 · Cold read: __/__ (Q1–Q3) · __/__ (Q4 with condition)",
        "qa.py: __ FAIL __ WARN · layout: 0 issues / __ samples · semantics: __ FAIL · qa_art: __ FAIL",
        "Open risks: <…>          Reviewer: <name/agent>   Date: <…>",
        "```",
        "",
        "> Honesty note: LLM cold-readers are a **proxy** for human viewers. Record them as such; a human cold read is still outstanding until 3–5 people have watched.",
    ]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("saved", out)


if __name__ == "__main__":
    main()
