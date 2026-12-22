# Contributing to research-explainer-video

Thanks for helping improve this skill. Issues and pull requests are welcome; we aim to reply within 72 hours.

## What belongs here

- **Tool fixes** under `assets/template/tools/` — keep them stdlib + the documented pip set, and say which command you ran to verify.
- **Engine / CSS fixes** under `assets/template/` — include a storyboard + two frames (before / after) that show the layout issue.
- **New examples** under `examples/` — follow the existing folder layout (storyboard, evidence-ledger, digest, script, QA logs, poster). Use **public third-party papers or synthetic demo content only**: no manuscripts under review, no unpublished work of your own, no third-party PDFs / figures unless their licence clearly allows redistribution (those stay out of git, see `.gitignore`).
- **Handbook improvements** under `references/` or `SKILL.md` — cite the evidence (a log line, a measured number, a failing case).
- **Corrections** to a number or claim in an example — include the ledger id and the paper location (table / figure / page).

Out of scope: promotional links, fabricated results or badges, private identity material (keep private blocklists in `*.local.json`, never in tracked files).

## Pull request checklist

- [ ] `python assets/template/tools/doctor.py` → 0 FAIL (16 PASS on macOS).
- [ ] `python assets/template/tools/pipeline.py preflight --storyboard assets/template/storyboard.demo.json --allow-reference-demo` → all gates pass (run `pipeline.py audio` first if wavs are missing).
- [ ] `python assets/template/tools/acts.py split --storyboard examples/softlimb-150s/storyboard.json --n 4 --out-dir /tmp/acts_chk --force` then `merge` → output equals the original storyboard JSON.
- [ ] README edits: `python3 scripts/readme_inventory.py README.md --compare docs/readme-baseline.json` passes (readme-refit tools) and `check_readme.py --type skill --min-score 90` stays ≥ 90.
- [ ] Site edits: change `site/src/index.src.html`, run `python3 site/src/build_site.py`, check light / dark / 390 px, and `python3 site/src/build_site.py --check`.
- [ ] No secrets, no author-identifying information for anonymized examples, no private identity lists in tracked files.

## Review

By contributing you agree that your contribution is released under the repository licence (MIT).
